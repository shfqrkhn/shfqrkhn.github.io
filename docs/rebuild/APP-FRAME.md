# App frame (shared, themeable)

One package for every rebuilt app. It does **not** impose a uniform Omnevum look; each app keeps a topic-fitting theme. The frame only wires mandatory platform chrome.

## Ships in

- `site/scripts/rebuild/app-frame.css`
- `site/scripts/rebuild/app-frame.js`
- Injected on every app by `builder/build.py` with vault, `reset.js`, and `reset-ui.js` (#35 factory reset).

## Responsibilities

| Piece | Owner | Notes |
| --- | --- | --- |
| Back to hub | App frame | Requires an obvious `href="../"` link; adds `omn-frame-home` and label if missing |
| Update toast | App frame (#36) | Toast only on app pages; same skip-waiting rules as the hub |
| Factory reset | `reset.js` / `reset-ui.js` | About dialog via `data-omnevum-about` |
| Demo entry | App frame slot | Button calls `window.OmnevumDemo.open()` when `site/scripts/omn-demo.js` is present (bc-3dcb6de7). **No second demo engine here.** |
| Accessibility baseline | App frame CSS + host app | AA contrast in every theme, 44 px targets, `:focus-visible`, `prefers-reduced-motion` |

## Theming

Apps set optional `--omn-frame-*` variables; otherwise the frame reads `--ink`, `--bg`, `--acc`, `--line`, and related app tokens.

## Per-app design

Record rationale in `specs/<slug>.md` (category benchmark, why this layout, non-goals). See `specs/tickletodo-tasks.md` for the first rebuild.