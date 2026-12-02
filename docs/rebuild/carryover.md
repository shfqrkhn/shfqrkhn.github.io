# Rebuild carryover from hub-era passes

<<<<<<< HEAD
Last updated: 2026-12-02. Owner: app-frame rebuild stream (`bc-f6358e37`); design stream closed. Parent plan: `docs/rebuild/PLAN.md`.
=======
Last updated: 2026-12-02. Owner: rebuild stream (cloud agent `bc-f6358e37`). Parent plan: `docs/rebuild/PLAN.md`.
>>>>>>> origin/main

## Purpose

These items were queued as **standalone** fixes on `main` after pull request #32 (Tabler icon recut). They are **deferred to the rebuild stream** so each app is touched once when packaged, not twice (legacy pass, then migration).

Do **not** open separate "innerHTML cleanup", lesson-body, or PennyPlanner minify PRs on `main` unless this file is amended and the owner says otherwise.

## What #32 leaves behind (Tabler only)

Pull request #32 ships Tabler chrome across hand-built pages and gates. Until rebuild:

- **FlexxFiles** `renderTrain`, `renderLog`, and `renderData` still emit Phosphor SVG inside legacy `innerHTML` templates; **Tabler** icons are patched after render via `paintViewTablerIcons()` (DOM `createElementNS`, no new HTML parser sink).
- `site/scripts/check_icons.py` **skips** those three functions for the Phosphor viewBox check (`FLEXX_DEFER_RENDER`).
- Vendored **Phosphor** files and dual-licence copy in `builder/build.py` may remain for generator and map tooling until rebuild removes them.

Rebuild must: inline Tabler in Flexx views using the same safe patterns as other migrated apps, remove `paintViewTablerIcons`, drop the `check_icons` exemption, and delete unused Phosphor assets.

## Rebuild must implement (was: legacy passes)

| Id | Work | Acceptance |
| --- | --- | --- |
| **safe-html** | **Safe HTML rule and lint gate** | New or extended gate in `site/scripts/` (built into `builder/build.py`) that flags **new or changed** dangerous DOM sinks: `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, and `createContextualFragment` when fed non-literal strings. Apps rebuilt in the stream must pass without CodeQL-only waivers. Document the rule id in `docs/FRAMEWORK.md`. Prefer `textContent`, `createElement` / `createElementNS`, and existing in-tree esc helpers over parser sinks. Red-team per R-01. |
| **flexx-icons** | Flexx train / log / data Tabler in source | See #32 leftovers above; no Phosphor viewBox in shipped render output. |
| **phosphor-retire** | Tabler-only hygiene | Remove `builder/icons/phosphor/**` not needed for history, update README / HOWTO / rebuild docs, single ICONS licence block. |
| **recipe-lessons** | **RecipeRolodex** lesson bodies | Content and structure per rebuild content packages; no one-off HTML surgery on `sources/apps/APPS-GUID-RecipeRolodex-v*.html` outside the rebuild pipeline. |
| **walkthrough-lessons** | **WalkthroughWizard** lesson bodies | Same as recipes; migrate with guide packages, not ad hoc edits. |
| **penny-minify** | **PennyPlanner** script minify | Apply as part of PennyPlanner package build (size and parse budget), not a lone minify PR on the monolith file. |

## Sibling search and verification

For each row, the rebuild agent must:

1. Search `sources/apps/`, `sources/engine/`, `sources/method/`, and `site/scripts/rebuild/` for the same pattern before closing the row.
2. Run `python builder/build.py` and `python builder/selftest.py` on the integrated branch.
3. Keep pull request diffs CodeQL-clean on **new** sinks (V-08, M-03).

## Out of scope here

- Hub shell preview toggle and vault (see PLAN phases).
- RiffReady vendor DOM exceptions (`sources/riffready/VENDOR-DOM.md`): track separately; do not block safe-html on alphaTab upstream string render.
- Pull request #32 merge: owner action; this file lands independently on `main`.

## References

- `docs/rebuild/PLAN.md` app inventory (FlexxFiles, PennyPlanner, RecipeRolodex, WalkthroughWizard).
- `docs/STATUS.md` (innerHTML-sink warn gate note): implement fully under **safe-html** in rebuild, not as a partial warn-only stub on `main`.