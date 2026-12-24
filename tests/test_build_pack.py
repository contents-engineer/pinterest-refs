import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "skills" / "pinterest-refs" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import build_pack  # noqa: E402


def make_pin_png_bytes() -> bytes:
    img = Image.new("RGB", (300, 500), "#12131a")
    img.paste(Image.new("RGB", (120, 80), "#e8e4dc"), (100, 200))
    img.paste(Image.new("RGB", (60, 60), "#ff4d00"), (10, 10))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def make_pins_payload(count: int) -> list[dict]:
    return [
        {
            "order": idx,
            "id": str(100000 + idx),
            "pin": f"https://www.pinterest.com/pin/{100000 + idx}/",
            "title": f"Pin {idx}",
            "images": [f"https://i.pinimg.com/736x/aa/bb/{idx}.png"],
        }
        for idx in range(1, count + 1)
    ]


class BuildPackTests(unittest.TestCase):
    def test_overall_palette_no_white_padding_and_preserves_accent(self) -> None:
        png_bytes = make_pin_png_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pins_json = tmp_path / "pins.json"
            out_dir = tmp_path / "pack"
            pins_json.write_text(json.dumps(make_pins_payload(11)), encoding="utf-8")

            argv = [
                "build_pack.py",
                str(pins_json),
                str(out_dir),
                "--title",
                "Dark Board",
                "--source",
                "https://www.pinterest.com/user/dark-board/",
            ]
            with patch.object(build_pack, "download", return_value=png_bytes), patch.object(
                sys, "argv", argv
            ):
                exit_code = build_pack.main()

            self.assertEqual(exit_code, 0)
            overall = json.loads((out_dir / "palette.json").read_text(encoding="utf-8"))
            saved = json.loads((out_dir / "pins.json").read_text(encoding="utf-8"))

            self.assertNotIn("#ffffff", overall)
            self.assertIn("#12131a", overall)
            self.assertIn("#ff4d00", overall)
            self.assertEqual(len(saved), 11)
            self.assertTrue((out_dir / "sheet-1.jpg").exists())
            self.assertTrue((out_dir / "board.html").exists())

    def test_write_html_sanitizes_urls_and_colors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            items = [
                {
                    "order": 1,
                    "id": "1",
                    "pin": "javascript:alert(1)",
                    "title": "Unsafe Pin",
                    "file": "img/01-1.png",
                    "palette": ["#ff4d00", "#fff;background:url(x)"],
                }
            ]
            build_pack.write_html(
                items=items,
                overall=["#12131a", "#fff;background:url(x)"],
                title="Sanitize Check",
                source="javascript:evil()",
                out=out_dir,
            )
            rendered = (out_dir / "board.html").read_text(encoding="utf-8")

            self.assertNotIn("<a ", rendered)
            self.assertNotIn('href="javascript:', rendered)
            self.assertNotIn("javascript:alert(1)", rendered)
            self.assertNotIn("background:url", rendered)
            self.assertIn("#ff4d00", rendered)

    def test_only_filter_keeps_selected_orders(self) -> None:
        png_bytes = make_pin_png_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pins_json = tmp_path / "pins.json"
            out_dir = tmp_path / "pack"
            pins_json.write_text(json.dumps(make_pins_payload(6)), encoding="utf-8")

            argv = [
                "build_pack.py",
                str(pins_json),
                str(out_dir),
                "--title",
                "Filtered",
                "--only",
                "2,5",
            ]
            with patch.object(build_pack, "download", return_value=png_bytes), patch.object(
                sys, "argv", argv
            ):
                exit_code = build_pack.main()

            self.assertEqual(exit_code, 0)
            saved = json.loads((out_dir / "pins.json").read_text(encoding="utf-8"))
            self.assertEqual([it["order"] for it in saved], [2, 5])


if __name__ == "__main__":
    unittest.main()
