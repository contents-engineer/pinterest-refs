# pinterest-refs

An agent skill that collects pins from a Pinterest board, section, or search page into a local visual reference pack (`img/`, `sheet-N.jpg`, `board.html`, `pins.json`, `palette.json`, and `BRIEF.md`).

Use it to ground UI, branding, or editorial design sessions in references the user actually selected instead of generic defaults.

## What It Produces

By default, packs are saved to `~/design-refs/pinterest/<slug>/` outside any Git repository:

| File | Purpose |
| --- | --- |
| `img/NN-<pin-id>.<ext>` | Downloaded pin images (prefers `736x`, then `originals`, `474x`, `236x`). |
| `sheet-N.jpg` | Numbered contact sheets (30 pins per sheet) for fast visual inspection. |
| `board.html` | Local HTML gallery with original pin links and color swatches. |
| `pins.json` | Pin metadata including order, source URL, dimensions, and per-pin palette. |
| `palette.json` | Overall 8-color hex palette extracted across the pack. |
| `BRIEF.md` | Structured visual brief written by the agent from the collected pins. |

`sheet-N.jpg` and `palette.json` require Pillow. When Pillow is absent, `build_pack.py` still downloads images and writes `pins.json` and `board.html`, while reporting a warning in its JSON output.

## Installation

Install with the Skills CLI:

```bash
npx skills add contents-engineer/pinterest-refs
```

Or copy `skills/pinterest-refs/` manually into your agent's skill directory:

| Tool | Typical location |
| --- | --- |
| Shared (Codex and symlinks) | `~/.agents/skills/pinterest-refs` |
| Claude Code | `~/.claude/skills/pinterest-refs` |
| Antigravity CLI | `~/.gemini/config/skills/pinterest-refs` |

## Prerequisites

1. **Python 3.9+** with **Pillow** recommended (`pip install pillow`), or `uv` to run `uv run --with pillow python3`.
2. **Node.js 18+** (used by `scripts/collect.mjs` and browser runners).
3. **One browser automation tool** from the table below.

## Browser Tool Support

Agent skills do not yet have a standard cross-CLI dependency installer. Instead of hard-locking to a single tool, this skill detects what is installed at runtime in the order below:

| Priority | Tool | Best for | Install guide |
| --- | --- | --- | --- |
| 1 (Recommended) | `ego-browser` ([citrolabs/ego-lite](https://github.com/citrolabs/ego-lite)) | macOS and Windows. Imports existing logins and supports smooth human handoff for login walls. | Install ego lite from [lite.ego.app](https://lite.ego.app/), complete onboarding, then run `npx skills add citrolabs/ego-lite`. |
| 2 | `playwriter` ([remorses/playwriter](https://github.com/remorses/playwriter)) | Linux or users who prefer staying inside their existing Chrome browser. | Install the Chrome extension from [playwriter.dev](https://playwriter.dev), then run `npm i -g playwriter`. |
| 3 | Playwright MCP or any browser-evaluate tool | Environments that already expose page evaluation and mouse scrolling without `ego-browser` or `playwriter`. | Uses `readVisiblePins` exported from `scripts/collect.mjs`. |

Only the matching adapter reference in `skills/pinterest-refs/references/` is loaded during a run.

## Usage Examples

English:

- "Gather references from this Pinterest board: `https://www.pinterest.com/<user>/<board>/`"
- "Build a moodboard for editorial brutalist landing pages from Pinterest."
- "Design this page using my Pinterest board as the visual baseline."

Korean:

- "이 Pinterest 보드에서 레퍼런스 모아줘: `https://www.pinterest.com/<user>/<board>/`"
- "핀터레스트에서 레퍼런스 모아줘. 키워드는 에디토리얼 미니멀 대시보드."
- "이 보드 기준으로 디자인해줘."

## Script CLI Reference

Build a pack from collected JSON:

```bash
python3 skills/pinterest-refs/scripts/build_pack.py <pins.json> <out-dir> --title "Board Name" --source "<url>"
```

Filter to selected pin numbers (useful after keyword search review):

```bash
python3 skills/pinterest-refs/scripts/build_pack.py <pins.json> <out-dir> --title "Board Name" --source "<url>" --only 1,4,7
```

If Pillow is not installed globally:

```bash
uv run --with pillow python3 skills/pinterest-refs/scripts/build_pack.py <pins.json> <out-dir> --title "Board Name" --source "<url>"
```

## Design Decisions

| Decision | Rationale |
| --- | --- |
| Pure DOM collector (`readVisiblePins`) plus small browser adapters | Pinterest uses virtual scrolling and requires a real logged-in browser. Separating DOM extraction from scroll/session control lets the same logic run on `ego-browser`, `playwriter`, and Playwright MCP without duplicating selectors. |
| Runtime detection instead of hard dependency lock-in | The `agentskills.io` `compatibility` field is informational text only, and `npx skills add` does not auto-install prerequisite skills. Detecting tools at runtime keeps the skill usable across macOS, Windows, and Linux while prioritizing `ego-browser` where supported. |
| Packs stored outside Git repositories (`~/design-refs/pinterest/<slug>/`) | Collected images belong to third-party creators. Keeping them out of project repositories prevents accidental commits and keeps repo history small. |
| Run `python3` without `-I` | Python isolated mode (`-I`) ignores user-site packages (`pip install --user pillow`), silently disabling contact sheets and palette extraction. |
| Tool-neutral `BRIEF.md` with optional Claude Design reference | Most agents can consume `BRIEF.md` and `sheet-1.jpg` directly. Isolating tool-specific handoff instructions in `references/handoff-claude-design.md` avoids coupling the core workflow to one design app. |
| Dynamic `os.tmpdir()` and `pathToFileURL()` | Avoids Unix-only `/tmp` paths, personal home paths, and Windows ESM `import()` path errors. |
| Strict URL and image validation in `build_pack.py` | Only downloads `image/*` responses from `https://i.pinimg.com/`, caps file size at 15 MB, validates decoded image bytes, escapes HTML output, and allows only `http://` and `https://` links in `board.html`. |
| Zero-padding nearest-neighbor tile strip (`64x64`) for overall palette extraction | Prevents `#ffffff` empty-cell contamination when pin counts are not multiples of 10 and keeps small accent colors from blurring during resampling. |
| Separate `max` defaults for boards/sections (`200`) vs. keyword searches (`60`) | Boards and sections represent user-curated sets that should be collected broadly, whereas keyword searches are infinite candidate feeds narrowed in Step 4. |

## Copyright and Terms Notice

Downloaded images remain the property of their original creators and are subject to Pinterest's terms of service. Use reference packs strictly as local visual inspiration and never commit, redistribute, or copy third-party artwork, logos, or layouts verbatim.

## License

MIT. See [LICENSE](LICENSE).
