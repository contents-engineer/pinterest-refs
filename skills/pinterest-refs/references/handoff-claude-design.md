# Optional Handoff: Claude Design

Read this file only when the user explicitly wants to pass the finished reference pack into Claude Design.

## 1. Check for conflicting design systems

Before attaching the pack, check whether the target Claude Design project already binds another brand's design system. If it does, inform the user that those rules will compete with the new references, and recommend creating a dedicated Design System or canvas for this project.

## 2. Choose the destination

- **Reusable visual direction**: create a Design System artifact grounded in `BRIEF.md`, `palette.json`, selected images, and the project's existing tokens. Subsequent Design tasks can select that system directly.
- **One-off exploration**: create a Design canvas grounded in `BRIEF.md` and place `sheet-1.jpg` on the first artboard as the anchor reference.
- **External project file upload** (when Claude Design file tools are connected in the session): upload only `BRIEF.md`, `sheet-N.jpg`, `img/`, and `palette.json` under `refs/pinterest/<slug>/`. Omit `board.html`.

If your session has no direct Claude Design tool connection, report that upload was skipped and ask the user to drag `<out-dir>` (without `board.html`) into the Claude Design chat.

## 3. Prompt to hand to the user

> Read `refs/pinterest/<slug>/BRIEF.md` and `sheet-1.jpg` first. Treat this reference pack as the visual baseline for this task. Do not invent colors, typography, or shapes that are not grounded in the brief, and explicitly call out any intentional departure.
