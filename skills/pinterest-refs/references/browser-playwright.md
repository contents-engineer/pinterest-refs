# Browser Adapter: Generic Playwright MCP or Browser Evaluate

Use this fallback when neither `ego-browser` nor `playwriter` is available, but your environment provides Playwright MCP, Chrome DevTools MCP, or another browser tool capable of evaluating JavaScript and scrolling.

## Steps

1. Navigate to the target Pinterest URL and verify the user is signed in (if a login wall blocks the grid, pause and ask the user to sign in).
2. Read the body of `readVisiblePins()` from `<skill-dir>/scripts/collect.mjs` and evaluate it inside the page context (`page.evaluate(readVisiblePins)` or equivalent). It returns `{ pins, scopedToBoard, authWall, url }` and skips pins inside recommendation containers matching `more-ideas`, `related`, or `ideas-for`.
3. If `authWall` is `true`, stop immediately and ask the user to sign in manually before resuming.
4. Record each returned pin in a map keyed by `id`, assigning `order` sequentially starting from `1`.
5. Read `window.innerHeight` and scroll down by `Math.max(400, Math.round(innerHeight * 0.85))` pixels.
6. Wait roughly 700 ms for Pinterest's virtual grid to render the next batch, then evaluate `readVisiblePins()` again.
7. Repeat Steps 3 through 6 until two consecutive scroll rounds add zero new pins or your `max` target is reached (`200` for boards and sections, `60` for keyword search candidates).
8. Confirm `scopedToBoard` is `true` on board and section pages so recommendation pins below the board are excluded. If a section layout yields `false`, confirm the recommendation-container exclusion filtered lower sections and compare `count` against the header count.
9. Save the accumulated pin map as JSON to `path.join(os.tmpdir(), "pinterest-refs", "<slug>.json")` (use Node.js or Python if the browser tool cannot write files directly) and close any tab you opened.
