# Browser Adapter: `ego-browser`

Recommended on macOS and Windows. Before running the first browser command, run `ego-browser skill` once in the session so you follow the installed version's exact usage guide.

## Key Constraints

- Use absolute paths for every file inside `ego-browser nodejs`; the script does not run in the shell's working directory.
- Do not read `process.env`; inline all inputs directly into the script.
- JavaScript variables do not persist across rounds, so run the entire collection loop in one round with `collectAll()`.
- If your shell or sandbox rejects heredocs, pass code via `ego-browser nodejs -e '<code>'` (single quotes outside, double quotes inside).

## 1. Open and collect pins

Replace `<ABS_SKILL_DIR>`, `<URL>`, and `<slug>` with concrete values. If the user's instructions (for example `AGENTS.md` or browser rules) specify a logged-in profile, pass it as `createTaskSpace("pinterest-refs-<slug>", { profileId: "<profile>" })`. Otherwise omit `profileId` to use the default profile.

Use `max: 200` for boards and sections, and change `max` to `60` for keyword search candidates:

```bash
ego-browser nodejs <<'EOF'
const fs = await import("node:fs/promises");
const os = await import("node:os");
const path = await import("node:path");
const { pathToFileURL } = await import("node:url");

const { collectAll } = await import(
  pathToFileURL("<ABS_SKILL_DIR>/scripts/collect.mjs").href
);

const task = await createTaskSpace("pinterest-refs-<slug>");
const page = task.page("p1");
await page.goto("<URL>");
console.log(await page.snapshot());

const url = await page.url();
if (/login|signin/i.test(url)) {
  console.log(JSON.stringify({ status: "needs_login", url }));
  await task.handOff();
} else {
  const result = await collectAll({
    page,
    max: 200,
    stepsPerRound: 4,
    maxIdleRounds: 2,
    wheelOptions: { label: "scroll pinterest grid" },
  });
  if (result.authWall) {
    console.log(JSON.stringify({
      status: "needs_login",
      url: result.url || url,
      count: result.count,
    }));
    await task.handOff();
  } else {
    const tmpDir = path.join(os.tmpdir(), "pinterest-refs");
    await fs.mkdir(tmpDir, { recursive: true });
    const outPath = path.join(tmpDir, "<slug>.json");
    await fs.writeFile(outPath, JSON.stringify(result.pins), "utf-8");
    console.log(JSON.stringify({
      status: "collected",
      outPath,
      count: result.count,
      scopedToBoard: result.scopedToBoard,
      authWall: result.authWall,
      done: result.done,
      url: result.url,
    }));
  }
}
EOF
```

If `status` is `"needs_login"` (or a CAPTCHA or 2FA prompt appears in the snapshot), stop and ask the user to sign in inside the browser window. After they confirm, resume the space with `takeOverTaskSpace("pinterest-refs-<slug>")` and re-run collection on `task.userPage()`.

## 2. Finish the task space

After collection succeeds, run a separate round to close your space cleanly:

```bash
ego-browser nodejs <<'EOF'
const task = await useTaskSpace("pinterest-refs-<slug>");
await task.finish({ keep: [] });
EOF
```

Do not call `finish()` when stopped for login handoff or an error.
