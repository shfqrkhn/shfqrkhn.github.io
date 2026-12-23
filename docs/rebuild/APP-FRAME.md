# App frame (shared, themeable)

One package for every rebuilt app. It does **not** impose a uniform Omnevum look; each app keeps a topic-fitting theme. The frame only wires mandatory platform chrome.

## Owner rule (floor, not layout)

Each app **maximises its own requirement KPIs and objectives** over conformance to the shared frame. The frame is a **minimal floor**, not a rigid layout: apps may choose their own layout, navigation, and interaction model when that measurably beats the default frame on app KPIs (record the trade-off in `specs/<slug>.md`).

**Non-negotiables (gates still fail):** obvious link back to the hub (`frame_gate.json` ids), factory reset, isolated demo plus tour (`demo-mode.js`), offline behaviour, square corners, `[hidden]` display rule, accessibility, privacy.

**Layout conformance (warn only):** default frame slots (injected `omn-frame-kit` footer, `.ph` About placement, loading `app-frame.css` / boot, legacy kit block and `hub.prefs.v1` on rebuild pages) are reported as **WARN** in `check_app_frame.py` and `check_kit.py`, not build failures.

## Ships in

- `site/scripts/rebuild/tokens.css` (loaded ahead of frame styles in head and boot tag)
- `site/scripts/rebuild/app-frame.css`
- `site/scripts/rebuild/app-frame.js` (exposes fail-closed `OmnevumFrameCaps.resolve`)
- `site/scripts/rebuild/app-frame-boot.js` (strict CSP: **one** external script tag)
- Vault and reset: `vault.js`, `reset.js`, `reset-ui.js` (same-origin files only; no inline frame code; About actions gated by declared `capabilities` in `app-manifests.json`)

## Builder injection

| App kind | Head | Footer `id="factory-reset"` |
| --- | --- | --- |
| Normal live app | Full frame bundle (vault, reset, demo-mode, CSS, app-frame.js) plus `personalize.js` | Injected when missing |
| `big: true` live app | **`app-frame-boot.js` only** (no `script-src 'self'` rewrite on CSP) | Injected when missing |
| Archived | None | None |

`builder/test_app_frame_factory_reset.py` requires every live non-archived app to expose `id="factory-reset"`.

`builder/test_app_frame_csp.py` checks that frame scripts use external load only and **WARN**s when `script-src` lacks `'self'` until the app owner lands the CSP fix.

`site/scripts/test_app_frame_csp.py` (Playwright, selftest) proves `app-frame-boot.js` loads under `script-src 'self'` with no inline frame code.

## Owner plug-in (big or hash-only CSP)

These apps ship the boot tag and reset footer from the builder today; **reset does not run** until `script-src` (and usually `style-src`) include `'self'`, added in the owner PR:

| App | Owner |
| --- | --- |
| RiffReady (`riffready-music-practice`) | owner PR #46 |
| RepoRadar / SourceSifter (`repo-radar`) | owner PR #10 |

Owner checklist:

1. Add `'self'` to `script-src` and `style-src` (keep existing `sha256-` pins for inline blocks).
2. Re-run `python builder/rename.py --repair-csp <app source>` after any inline edits.
3. Keep the single boot tag: `<script src="../../scripts/rebuild/app-frame-boot.js" defer></script>` (builder injects it until the app source owns it).
4. Themed `id="factory-reset"` replaces the injected footer when the rebuild ships.

Rebuilt apps use the full head bundle or a themed copy of this contract; they do not rely on builder injection.

## Responsibilities

| Piece | Owner | Notes |
| --- | --- | --- |
| Back to hub | App frame | Requires an obvious `href="../"` link; adds `omn-frame-home` and label if missing |
| Update toast | App frame | Toast on app pages only: "Update ready on next launch"; never skipWaiting mid-task |
| Factory reset | `reset.js` / `reset-ui.js` | About dialog via `data-omnevum-about` |
| Demo entry | App frame slot | Button calls `window.OmnevumDemo.open()` when `sources/engine/demo-mode.js` is present. No second demo engine here. |
| Accessibility baseline | App frame CSS plus host app | AA contrast in every theme, 44 px targets, `:focus-visible`, `prefers-reduced-motion` |

## Theming

Apps set optional `--omn-frame-*` variables; otherwise the frame reads `--ink`, `--bg`, `--acc`, `--line`, and related app tokens.

## Per-app design

Record rationale in `specs/<slug>.md`. See `specs/tickletodo-tasks.md` for the first rebuild.