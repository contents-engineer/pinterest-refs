#!/usr/bin/env python3
"""Build a local visual reference pack from a collected Pinterest pin JSON file.

Usage:
  python3 build_pack.py <pins.json> <out_dir> [--title "Board Name"] [--source <URL>] [--only 1,4,7]

Outputs inside <out_dir>:
  img/NN-<pin-id>.<ext>   Downloaded pin images (prefers 736px wide)
  sheet-N.jpg             Numbered contact sheets (30 pins per sheet, requires Pillow)
  board.html              Local HTML gallery with pin links and color swatches
  pins.json               Per-pin file paths, dimensions, and extracted palette
  palette.json            Overall 8-color palette (requires Pillow)
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
import urllib.request
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None

MAX_BYTES = 15 * 1024 * 1024
ALLOWED_HOST = "https://i.pinimg.com/"
SHEET_COLS, SHEET_CELL, SHEET_PER_PAGE = 6, 300, 30
HEX_DIGITS = frozenset("0123456789abcdefABCDEF")


def is_http_url(url: str) -> bool:
    return isinstance(url, str) and url.startswith(("http://", "https://"))


def is_hex_color(value: str) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 7
        and value[0] == "#"
        and all(c in HEX_DIGITS for c in value[1:])
    )


def download(url: str) -> bytes | None:
    if not isinstance(url, str) or not url.startswith(ALLOWED_HOST):
        return None
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            if not res.headers.get("Content-Type", "").startswith("image/"):
                return None
            data = res.read(MAX_BYTES + 1)
    except OSError:
        return None
    return data if len(data) <= MAX_BYTES else None


def ext_of(url: str) -> str:
    ext = Path(url.split("?")[0]).suffix.lower()
    return ext if ext in (".jpg", ".jpeg", ".png", ".gif", ".webp") else ".jpg"


def palette(img, n: int, sample_size: tuple[int, int] | None = (96, 96)) -> list[str]:
    rgb = img.convert("RGB")
    if sample_size is not None:
        rgb = rgb.resize(sample_size, Image.Resampling.NEAREST)
    q = rgb.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    if not pal:
        return []
    counts = sorted(q.getcolors() or [], reverse=True)
    return ["#%02x%02x%02x" % tuple(pal[i * 3 : i * 3 + 3]) for _, i in counts]


def make_sheets(items: list[dict], out: Path) -> list[str]:
    names = []
    for page, start in enumerate(range(0, len(items), SHEET_PER_PAGE), 1):
        chunk = items[start : start + SHEET_PER_PAGE]
        rows = -(-len(chunk) // SHEET_COLS)
        sheet = Image.new("RGB", (SHEET_COLS * SHEET_CELL, rows * SHEET_CELL), "#ffffff")
        draw = ImageDraw.Draw(sheet)
        for k, it in enumerate(chunk):
            x, y = (k % SHEET_COLS) * SHEET_CELL, (k // SHEET_COLS) * SHEET_CELL
            try:
                with Image.open(out / it["file"]) as im:
                    im = im.convert("RGB")
                    im.thumbnail((SHEET_CELL - 8, SHEET_CELL - 8))
                    sheet.paste(
                        im,
                        (x + (SHEET_CELL - im.width) // 2, y + (SHEET_CELL - im.height) // 2),
                    )
            except Exception:
                continue
            label = f"{it['order']:02d}"
            box_w = max(30, 12 + len(label) * 7)
            draw.rectangle([x + 4, y + 4, x + 4 + box_w, y + 22], fill="#000000")
            draw.text((x + 9, y + 7), label, fill="#ffffff")
        name = f"sheet-{page}.jpg"
        sheet.save(out / name, quality=85)
        names.append(name)
    return names


def write_html(items: list[dict], overall: list[str], title: str, source: str, out: Path) -> None:
    def sw(cols: list[str]) -> str:
        safe = [html.escape(c) for c in cols if is_hex_color(c)]
        return "".join(f'<span class="sw" style="background:{c}" title="{c}"></span>' for c in safe)

    card_parts = []
    for it in items:
        img_alt = html.escape(str(it.get("title") or ""))
        img_src = html.escape(str(it["file"]))
        img_tag = f'<img loading="lazy" src="{img_src}" alt="{img_alt}">'
        pin_url = str(it.get("pin") or "")
        if is_http_url(pin_url):
            media = f'<a href="{html.escape(pin_url)}" target="_blank" rel="noopener">{img_tag}</a>'
        else:
            media = img_tag
        card_parts.append(
            f"<figure>{media}"
            f'<figcaption><b>{it["order"]:02d}</b> {img_alt}'
            f'<div>{sw(it.get("palette", []))}</div></figcaption></figure>'
        )
    cards = "".join(card_parts)

    if source and is_http_url(source):
        escaped_src = html.escape(source)
        src_html = f' · <a href="{escaped_src}" target="_blank" rel="noopener">{escaped_src}</a>'
    elif source:
        src_html = f" · {html.escape(source)}"
    else:
        src_html = ""

    out.joinpath("board.html").write_text(
        f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>
body{{margin:24px;font:14px/1.5 system-ui,sans-serif;background:#f4f4f2;color:#1a1a1a}}
h1{{margin:0 0 4px;font-size:22px}} p{{margin:0 0 16px;color:#555}}
.grid{{columns:260px;column-gap:16px}} figure{{break-inside:avoid;margin:0 0 16px;background:#fff;border-radius:10px;overflow:hidden}}
img{{display:block;width:100%}} figcaption{{padding:8px 10px;font-size:12px;color:#444}}
.sw{{display:inline-block;width:18px;height:18px;border-radius:4px;margin:4px 4px 0 0;border:1px solid #0002}}
.all .sw{{width:40px;height:40px}}
</style>
<h1>{html.escape(title)}</h1><p>{len(items)} pins{src_html}</p>
<div class="all">{sw(overall)}</div><br>
<div class="grid">{cards}</div>
</html>
""",
        encoding="utf-8",
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a local Pinterest visual reference pack.")
    ap.add_argument("pins_json")
    ap.add_argument("out_dir")
    ap.add_argument("--title", default="Pinterest References")
    ap.add_argument("--source", default="")
    ap.add_argument(
        "--only",
        default="",
        help="Comma-separated pin numbers to keep (useful after reviewing search candidates).",
    )
    args = ap.parse_args()

    pins = json.loads(Path(args.pins_json).read_text(encoding="utf-8"))
    if isinstance(pins, dict):
        pins = list(pins.values())
    pins.sort(key=lambda p: p.get("order", 0))
    if args.only:
        keep = {int(x) for x in args.only.split(",") if x.strip()}
        pins = [p for p in pins if p.get("order") in keep]

    out = Path(args.out_dir).expanduser()
    # Only clean previous outputs inside folders created by this script.
    if (out / "pins.json").exists():
        shutil.rmtree(out / "img", ignore_errors=True)
        for old in out.glob("sheet-*.jpg"):
            old.unlink()
    (out / "img").mkdir(parents=True, exist_ok=True)

    warnings: list[str] = []
    if Image is None:
        warnings.append(
            "Pillow is not installed; skipped contact sheets (sheet-N.jpg) and palette extraction. "
            "Install Pillow or run with 'uv run --with pillow python3 ...'."
        )

    items, failed = [], []
    for idx, p in enumerate(pins, 1):
        n = p.get("order", idx)
        raw_id = p.get("id", n)
        pid = "".join(c for c in str(raw_id) if c.isalnum())[:40] or f"pin{n}"
        rel = None
        for url in p.get("images") or []:
            data = download(url)
            if data:
                rel = f"img/{n:02d}-{pid}{ext_of(url)}"
                (out / rel).write_bytes(data)
                break
        if not rel:
            failed.append(raw_id)
            continue

        it = {
            "order": n,
            "id": raw_id,
            "pin": p.get("pin", ""),
            "title": p.get("title", ""),
            "file": rel,
        }
        if Image is not None:
            try:
                with Image.open(out / rel) as im:
                    im.load()
                    it["width"], it["height"] = im.size
                    it["palette"] = palette(im, 5)
            except Exception:
                (out / rel).unlink(missing_ok=True)
                failed.append(raw_id)
                continue
        items.append(it)

    overall, sheets = [], []
    if Image is not None and items:
        tiles = []
        for it in items:
            try:
                with Image.open(out / it["file"]) as im:
                    tiles.append(im.convert("RGB").resize((64, 64), Image.Resampling.NEAREST))
            except Exception:
                continue
        if tiles:
            strip = Image.new("RGB", (64 * len(tiles), 64))
            for k, tile in enumerate(tiles):
                strip.paste(tile, (k * 64, 0))
            overall = palette(strip, 8, sample_size=None)
        sheets = make_sheets(items, out)

    (out / "pins.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "palette.json").write_text(json.dumps(overall), encoding="utf-8")
    write_html(items, overall, args.title, args.source, out)

    print(
        json.dumps(
            {
                "out": str(out),
                "saved": len(items),
                "failed": failed,
                "sheets": sheets,
                "palette": overall,
                "pillow": Image is not None,
                "warnings": warnings,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
