# Design reset (apps stream)

Owner brief: square UI, kill slop tells, tool-first layouts. **Frame** lands shared `--radius:0` and the authored-CSS radius gate on **#49** first. Apps stream does **not** edit `builder/kit.css`, `site/scripts/ui.css`, or hub shell on app PRs.

## Apply order (apps)

| When | App | Branch / PR |
| --- | --- | --- |
| After #49 on `main` | RiffReady | #46 `cursor/riffready-home-demo-2643` |
| After #49 | SlySolve | #53 `cursor/slysolve-puzzleparlour-2643` |
| After #46 + #53 in | BlipBridge | held `cursor/blipbridge-device-companion-2643` |
| After queue + cap | IntelInsight, PlaylistProf (parked), RecallRoom, ToolTote | held branches |
| Sync on reopen | Parked #55, #58 | merge `main` then reset pass |

## Per-app checklist (each open or new PR)

1. Rebuild from post-#49 kit (square tokens; no `border-radius` except `50%` chart dots).
2. Remove slop: page wrapper card, intro essay above tool, pill button rows, circle icon toolbars, pastel washes, mixed display + UI type.
3. Ship: one dominant primary; ghost/text secondaries; tour-only help; one UI family + mono for data; 4/8 px grid; hairline rules; square selects or segments.
4. Attach **before/after** main-screen shots; grandma test and axe clean.

## Owned-app audit (pre-reset; `border-radius` in app-authored CSS)

| App | Primary surface | Notes |
| --- | --- | --- |
| RiffReady | `sources/riffready/app.css` | Serif headings + gradient body; many `var(--r)`; demo strip card |
| SlySolve | inline `.ss-*` in game HTML | Whole puzzle in hub `.card`; `#lead` prose; many `12px`/`50%` radii |
| BlipBridge | `sources/blipbridge/app.css` | Pills, rounded nav; three-tab chrome |
| IntelInsight | `sources/intelinsight/app.css` | Rounded nav and panels (branch) |
| PlaylistProf | inline app CSS | Same kit leakage as peers (parked) |

No implementation on app branches until **#49** merges to `main`, then each app follows the queue above on its existing PR or held branch (no extra PRs under the cap).