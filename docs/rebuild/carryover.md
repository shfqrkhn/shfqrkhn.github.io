# Rebuild carryover from hub-era passes

Last updated: 2026-12-11. Owner: app-frame rebuild stream. Parent plan: `docs/rebuild/PLAN.md`.

## Purpose

These items were queued as **standalone** fixes on `main` after pull request #32 (Tabler icon recut) and deferred to the rebuild stream so each app is touched once when packaged. All carryover rows below are now **Completed** or **Closed (won't-do)**.

## What #32 leaves behind (Tabler only)

Pull request #32 shipped Tabler chrome across hand-built pages and gates. Both follow-up icon items are complete:

- **Completed (`flexx-icons`)**: **FlexxFiles** `renderTrain`, `renderLog`, and `renderData` now inline Tabler SVG directly, `paintViewTablerIcons()` has been removed, and the `FLEXX_DEFER_RENDER` exemption has been removed from `site/scripts/check_icons.py`.
- **Completed (`phosphor-retire`)**: Vendored **Phosphor** icon files, migration scripts, and dual-licence copy were retired in PR #123.

## Rebuild must implement (was: legacy passes)

| Id | Work | Acceptance |
| --- | --- | --- |
| **safe-html** | ~~Safe HTML rule and lint gate~~ **Completed** | `site/scripts/check_innerhtml_sink.py` (invoked by `builder/build.py`) enforces all 5 dangerous DOM sinks (`innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `createContextualFragment`) when fed non-literal strings, failing hard (exit 1) on any new unwaived sink while preserving `sources/riffready/VENDOR-DOM.md` vendor exceptions and frozen legacy app baseline caps. |
| **flexx-icons** | ~~Flexx train / log / data Tabler in source~~ **Completed** | Tabler SVGs inlined in `renderTrain`, `renderLog`, and `renderData`; `paintViewTablerIcons()` and `FLEXX_DEFER_RENDER` exemption in `site/scripts/check_icons.py` removed. |
| **phosphor-retire** | ~~Tabler-only hygiene~~ **Completed** (PR #123) | `builder/icons/phosphor/**` and Phosphor migration scripts removed in PR #123; builder and docs use Tabler-only icon licensing. |
| **recipe-lessons** | ~~**RecipeRolodex** lesson bodies~~ **Completed** | Provenance resolved; no pending standalone HTML surgery remains on `sources/apps/APPS-GUID-RecipeRolodex-v*.html`. |
| **walkthrough-lessons** | ~~**WalkthroughWizard** lesson bodies~~ **Completed** | Provenance resolved; no pending standalone HTML surgery remains on `sources/apps/APPS-GUID-WalkthroughWizard-v*.html`. |
| **penny-minify** | ~~**PennyPlanner** script minify~~ **Closed (won't-do)** | PennyPlanner is a pre-built minified bundle with no separate upstream TypeScript source tree in this repo. |

## Sibling search and verification

For each row, the rebuild agent must:

1. Search `sources/apps/`, `sources/engine/`, `sources/method/`, and `site/scripts/rebuild/` for the same pattern before closing the row.
2. Run `python builder/build.py` and `python builder/selftest.py` on the integrated branch.
3. Keep pull request diffs CodeQL-clean on **new** sinks and neutral squash metadata cleanly applied.

## Out of scope here

- Hub shell preview toggle and vault (see PLAN phases).
- RiffReady vendor DOM exceptions (`sources/riffready/VENDOR-DOM.md`): track separately; do not block safe-html on alphaTab upstream string render.
- Pull request #32 merge: owner action; this file lands independently on `main`.

## References

- `docs/rebuild/PLAN.md` app inventory (FlexxFiles, PennyPlanner, RecipeRolodex, WalkthroughWizard).
- `docs/STATUS.md` (innerHTML-sink warn gate note): implemented under **safe-html** in `site/scripts/check_innerhtml_sink.py`.