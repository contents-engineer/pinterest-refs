# Browser Adapter: `playwriter`

Recommended on Linux or when staying inside an existing Chrome browser session. Works with both `playwriter` MCP (`session_new` + `execute`) and `playwriter` CLI.

## Playwriter MCP

Create a session with `patchright: true` because Pinterest is a logged-in production site:

```text
session_new({ patchright: true })
```

Open the target URL and reset `state.pins` so sequential collections in the same session never mix pins:

```js
state.page = await context.newPage();
state.pins = {};
await state.page.goto("<URL>", { waitUntil: "domcontentloaded" });
await waitForPageLoad({ page: state.page, timeout: 6000 });
console.log("URL:", state.page.url());
console.log(await snapshot({ page: state.page, search: /login|sign.in|pin/i }));
```

If redirected to a login screen or if `collectStep()` returns `authWall: true`, pause and ask the user to sign in inside that Chrome tab.

Once the grid is visible, run `collectStep()` in short calls until `added` is `0` twice in a row, `authWall` is `true`, or `done` is `true`. Use `max: 200` for boards and sections, and `max: 60` for keyword search candidates:

```js
const { pathToFileURL } = require("node:url");
const { collectStep } = await import(pathToFileURL("<ABS_SKILL_DIR>/scripts/collect.mjs").href);
state.pins ??= {};
console.log(JSON.stringify(await collectStep({ page: state.page, store: state.pins, max: 200 })));
```

If `authWall` is `true`, stop immediately and ask the user to complete login in that tab before resuming.

Save the collected JSON under `os.tmpdir()` (allowed by the Playwriter sandbox), close the tab you opened, and clear session state:

```js
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const dir = path.join(os.tmpdir(), "pinterest-refs");
fs.mkdirSync(dir, { recursive: true });
const outPath = path.join(dir, "<slug>.json");
fs.writeFileSync(outPath, JSON.stringify(state.pins), "utf-8");
console.log({ outPath, count: Object.keys(state.pins).length });
await state.page.close();
delete state.pins;
delete state.page;
```

## Playwriter CLI

Create a session and execute the same snippets with `-s <session-id> -e '...'` (wrap `-e` in single quotes):

```bash
playwriter session new
playwriter -s 1 -e 'state.page = await context.newPage(); state.pins = {}; await state.page.goto("<URL>", { waitUntil: "domcontentloaded" });'
```

Run the same `collectStep()` loop and save snippet above via `playwriter -s 1 -e '...'`.
