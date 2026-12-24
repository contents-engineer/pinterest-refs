---
name: pinterest-refs
description: Collect pins from a Pinterest board, section, or search query into a local visual reference pack and BRIEF.md. Use to gather Pinterest references, build a moodboard, or design from a Pinterest board ("핀터레스트 레퍼런스 모아줘", "이 보드 기준으로 디자인해줘", "무드보드 만들어줘").
compatibility: Requires Python 3.9+ (Pillow recommended, or uv), Node.js 18+, and one browser tool (ego-browser recommended on macOS/Windows, or playwriter / Playwright MCP).
---

# Pinterest Reference Pack

Download pins the user chose on Pinterest and turn them into a local visual reference pack and `BRIEF.md` so this session (or a downstream design tool) treats those pins as the visual baseline. Keep the user's selected pins as the source of truth rather than substituting default taste.

Let `<skill-dir>` denote the directory containing this `SKILL.md`. All bundled scripts and references live under `<skill-dir>`:

- `<skill-dir>/scripts/collect.mjs`: DOM pin extractor (`readVisiblePins`), stepped collector (`collectStep`), and single-round loop (`collectAll`).
- `<skill-dir>/scripts/build_pack.py`: Image downloader, contact-sheet builder, palette extractor, and gallery generator.
- `<skill-dir>/references/`: Per-browser adapters and optional handoff guides.

## 1. Choose the source

- **Board or section URL provided**: collect all pins in that board or section (preferred, since the user curated them).
- **Keyword only**: open `https://www.pinterest.com/search/pins/?q=<encoded-keyword>`. Search results are candidates only; narrow them with the user in Step 4.
- **Neither provided**: open `https://www.pinterest.com/<username>/_boards/` (or find the user's profile link via `[data-test-id="boards-tab"]`), list board names with pin counts, and ask which board to collect.

## 2. Detect a browser tool and collect pins

Do not use `curl` or raw HTML fetching; Pinterest requires a rendered, usually authenticated browser session. Check available browser tools in this order and read only the matching adapter guide:

1. **`ego-browser`** (recommended on macOS and Windows): read `<skill-dir>/references/browser-ego.md`.
2. **`playwriter`** (MCP or CLI; recommended on Linux or when staying in existing Chrome): read `<skill-dir>/references/browser-playwriter.md`.
3. **Playwright MCP or another browser-evaluate tool**: read `<skill-dir>/references/browser-playwright.md`.

If none of these tools is available, stop and tell the user how to install one:

- macOS or Windows: install `ego-browser` (ego lite) from `https://lite.ego.app/`, finish onboarding, and run `npx skills add citrolabs/ego-lite`.
- Linux or existing Chrome: install the Playwriter extension from `https://playwriter.dev` and run `npm i -g playwriter`.

Completion criteria for Step 2:

- Pin JSON is saved to `path.join(os.tmpdir(), "pinterest-refs", "<slug>.json")`.
- Use `max: 200` by default for boards and sections (raise `max` if the board header reports more than 200 pins and the full set is needed, and report if collection stopped at the cap). Use `max: 60` for keyword search candidates.
- On board and section pages, verify `scopedToBoard` is `true`. If a section layout returns `false`, verify that recommendation containers (`more-ideas`, `related`, `ideas-for`) were excluded and compare `count` against the header count to rule out extra recommendation pins.
- Compare `count` with the pin count shown in the board header and report any mismatch.
- If `authWall` is `true`, or if a login wall, CAPTCHA, or 2FA appears, pause and ask the user to complete it manually before resuming.
- Close any tab you opened or finish the task space you created before moving on.

## 3. Build the reference pack

Save packs outside any Git repository, defaulting to `~/design-refs/pinterest/<slug>/`. Third-party images must never be added or committed to a project repository.

Run `build_pack.py` without `-I` so user-installed Pillow is visible (use `py -3` on Windows if `python3` is unavailable):

```bash
python3 "<skill-dir>/scripts/build_pack.py" "<tmp-json>" "<out-dir>" --title "<Board Name>" --source "<URL>"
```

If the JSON summary reports `"pillow": false`, re-run with `uv run --with pillow python3 ...` when `uv` is available, or install Pillow (`pip install pillow`) and re-run.

Output files inside `<out-dir>`:

- `img/NN-<pin-id>.<ext>`: downloaded pin images.
- `sheet-N.jpg`: numbered contact sheets (30 pins per page, requires Pillow).
- `board.html`: local gallery with original pin links and color swatches.
- `pins.json`: per-pin metadata, dimensions, and 5-color palette.
- `palette.json`: 8-color overall palette (requires Pillow).

Report every pin ID in `failed` (deleted on Pinterest or unreadable image data) and any message in `warnings`.

## 4. Inspect and align

- Inspect `sheet-N.jpg` using your agent's image viewing capability. Open individual files in `img/` only when a pin is ambiguous or when Pillow was unavailable and no contact sheets were generated.
- **For keyword candidates**: open `board.html` in the user's browser with `python3 -m webbrowser "<abs-path-to-board.html>"` (or print its path if opening fails). Ask which pin numbers to keep, then re-run Step 3 with `--only 1,4,7`.
- If pins split into conflicting visual directions (for example, half dark neon and half warm paper editorial), pause and ask which direction to follow instead of blending them.

## 5. Write `BRIEF.md`

Write `<out-dir>/BRIEF.md` in the user's language so any agent or designer can understand the direction from this single file:

```markdown
# <Board or Topic Name>: Visual Reference
Source: <URL> | Pins: <N> | Collected: <YYYY-MM-DD>

## One-line direction
## Shared patterns (observed in 3+ pins)
- Color: values from palette.json with roles (#hex for background, text, accent)
- Typography: weight, size contrast, tracking, serif vs. sans (mark font names as guesses unless certain)
- Shape: corner radius, stroke weight, shadow, texture
- Layout: spacing, density, alignment, hierarchy
- Motion and mood
## Borrow / Avoid
## Per-pin notes
- <number>: one specific trait to borrow from this pin
## Project integration notes
```

Rules for the brief:

- Describe only what is visible in the images; label uncertain details (exact fonts, pixel values) as estimates.
- Capture visual direction rather than instructing anyone to copy a specific pin's artwork, logo, or layout verbatim.
- If a target project exists, check its `README.md`, `AGENTS.md`, `CLAUDE.md`, and design token files, and record any conflicts under "Project integration notes".

## 6. Apply or hand off

- **Default (tool-neutral)**: use `<out-dir>/BRIEF.md`, `palette.json`, and `sheet-1.jpg` directly in the current session as the visual spec. Treat colors, type, and shapes not grounded in the brief as deviations to call out explicitly.
- **Optional Claude Design handoff**: if the user asks to pass the pack into Claude Design, read `<skill-dir>/references/handoff-claude-design.md`.

## 7. Report

Summarize:

1. Collected pin count, saved count, failed IDs, and any `warnings` (plus header count mismatch if any).
2. Reference pack folder path (`<out-dir>`).
3. One-line visual direction from `BRIEF.md`.
4. How the pack was applied or handed off (or why handoff was skipped).
5. Any decision still needed from the user.
