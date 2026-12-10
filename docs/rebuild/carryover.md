# Rebuild carryover from hub-era passes

Last updated: 2026-12-02. Owner: app-frame rebuild stream. Parent plan: `docs/rebuild/PLAN.md`.

## Purpose

These items were queued as **standalone** fixes on `main` after pull request #32 (Tabler icon recut). They are **deferred to the rebuild stream** so each app is touched once when packaged, not twice (legacy pass, then migration).

Do **not** open separate "innerHTML cleanup", lesson-body, or PennyPlanner minify PRs on `main` unless this file is amended and the owner says otherwise.

## What #32 leaves behind (Tabler only)

Pull request #32 ships Tabler chrome across hand-built pages and gates. Until rebuild:

- **Completed (`flexx-icons`)**: **FlexxFiles** `renderTrain`, `renderLog`, and `renderData` now inline Tabler SVG directly, `paintViewTablerIcons()` has been removed, and the `FLEXX_DEFER_RENDER` exemption has been removed from `site/scripts/check_icons.py`.
- Vendored **Phosphor** files and dual-licence copy in `builder/build.py` may remain for generator and map tooling until rebuild removes them.

Rebuild must: delete unused Phosphor assets (`phosphor-retire`).

## Rebuild must implement (was: legacy passes)

| Id | Work | Acceptance |
| --- | --- | --- |
| **safe-html** | **Safe HTML rule and lint gate** | New or extended gate in `site/scripts/` (built into `builder/build.py`) that flags **new or changed** dangerous DOM sinks: `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, and `createContextualFragment` when fed non-literal strings. Apps rebuilt in the stream must pass without CodeQL-only waivers. Prefer `textContent`, `createElement` / `createElementNS`, and existing in-tree esc helpers over parser sinks. |
| **flexx-icons** | ~~Flexx train / log / data Tabler in source~~ **Completed** | Tabler SVGs inlined in `renderTrain`, `renderLog`, and `renderData`; `paintViewTablerIcons()` and `FLEXX_DEFER_RENDER` exemption in `site/scripts/check_icons.py` removed. |
| **phosphor-retire** | Tabler-only hygiene | Remove `builder/icons/phosphor/**` not needed for history, update README and rebuild docs, single ICONS licence block. |
| **recipe-lessons** | **RecipeRolodex** lesson bodies | Content and structure per rebuild content packages; no one-off HTML surgery on `sources/apps/APPS-GUID-RecipeRolodex-v*.html` outside the rebuild pipeline. |
| **walkthrough-lessons** | **WalkthroughWizard** lesson bodies | Same as recipes; migrate with guide packages, not ad hoc edits. |
| **penny-minify** | **PennyPlanner** script minify | Apply as part of PennyPlanner package build (size and parse budget), not a lone minify PR on the monolith file. |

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
- `docs/STATUS.md` (innerHTML-sink warn gate note): implement fully under **safe-html** in rebuild, not as a partial warn-only stub on `main`.