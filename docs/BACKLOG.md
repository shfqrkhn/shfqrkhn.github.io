# Backlog

Open work and standing disclosures. Queue and merge order: `docs/STATUS.md` (O-09). Fix an item, then delete its line in the same commit. Optional owner enhancements (W-05) never belong here or in STATUS gaps.

## Next goal

1. Land shared rebuild modules (#30, #36, demo-mode, factory reset, Tabler hub pass), then one small rebuild PR per app (`docs/rebuild/PLAN.md` rollout model, 2026-12-02).
2. Triage open defects below only when they block an app rebuild PR.
3. Per-app features come from #39 (`bc-7674bb92`); do not duplicate that survey here.

## Rebuild approved expansion (plan only)

Tracked in `docs/rebuild/PLAN.md`: fold-ins L-055 through L-071, AuctionAcademy QR lobby, TrimTuck B to E, resilience, SpecSpinner, passphrase vault. **Greenfield / owner runs** (not on this ship-order table): SlySolve, PuzzleParlour, **RiffReady** (bc-3dcb6de7; PRs #53, #46), IntelInsight, PlaylistProf. **SourceSifter** (RepoRadar rename on `repo-radar`) is bc-7b014dc4 (PR #10), not greenfield and not a numbered rebuild. Phase 6 cutover is automatic when PLAN gates pass.

## Rebuild ship order (after P0)

| # | Title (post-#20) | Slug | id | Group |
| --- | --- | --- | --- | --- |
| P0 | Modules (#30, #36, factory reset, demo slot, Tabler #32) | | | platform |
| 1 | TickleTodo Tasks | `tickletodo-tasks` | `done-depot` | health-habits |
| 2 | YapYard AI Chat (PromptPlayground rebuild) | `yapyard-ai-chat` | `yapyard-ai-chat` | ai-tools |
| 3 | MellowMuffle Radio | `mellowmuffle-radio` | `mellowmuffle-radio` | health-habits |
| 4 | MusingMug Journal | `musingmug-journal` | `musingmug-journal` | health-habits |
| 5 | FlexxFiles Workout Log | `flexxfiles-workout-log` | `strength-tracker` | health-habits |
| 6 | StashSensei Budget | `stashsensei-budget` | `stashsensei-budget` | home-gear |
| 7 | WidgetWhisperer Care Guides | `widgetwhisperer-care-guides` | `widgetwhisperer-care-guides` | home-gear |
| 8 | RootRoutine Planting Calendar | `rootroutine-planting-calendar` | `rootroutine-planting-calendar` | home-gear |
| 9 | DiceDigest Board Game Guides | `dicedigest-board-game-guides` | `dicedigest-board-game-guides` | home-gear |
| 10 | ChartChomp Charts | `chartchomp-charts` | `chartchomp-charts` | ai-tools |
| 11 | ProjectPopQuiz Exams | `projectpopquiz-exams` | `pmquiz` | learning |
| 12+ | KD readers (post-#20 names) | per registry | per registry | learning |
| | SpecSpinner Requirements Guide | `specspinner-requirements-guide` | `specspinner-requirements-guide` | learning |
| | AuctionAcademy (DiagramDuel embed) | | `diagramduel-systems-design` | learning |

**Next app PR:** #1 TickleTodo. **#2:** YapYard (rebuild of live `modeltab`; no-key prompt library; owner `prompts.json` pending). Rows use post-#20 slug and id where the registry still holds the legacy id on `main`. **#32** spread hub Tabler chrome; each rebuild swaps in themeable `app-frame` (`docs/rebuild/APP-FRAME.md`).

## Outside the numbered rebuild queue

Parallel owner runs only. Do not assign them BACKLOG sequence numbers.

| Item | Owner run | PR |
| --- | --- | --- |
| SlySolve, PuzzleParlour | bc-3dcb6de7 | #53 |
| RiffReady Music Practice | bc-3dcb6de7 | #46 |
| SourceSifter (RepoRadar rename) | bc-7b014dc4 | #10 |

## Open defects (all MINOR)

- YapYard: the import preview still counts an exact duplicate message; restoring prompts silently trims extra sections, tags beyond 20 and invalid variable names from hand-edited files.
- StashSensei: a false message after a failed erase; import accepts unrealistic dates and `{"data":{}}` (replaces all data after a confirm); stale success text beside "Not saved"; chart text alternatives missing.
- MusingMug: raw "boomidb" error text; an `__proto__` id is accepted (no pollution); two h1 elements per page; tags split on spaces.
- MellowMuffle: rename reports success after another tab removed the item; a malformed schema-1 file gets a generic refusal; saving a mix under an existing name overwrites without a confirm; 4 tests expect the standalone design (`sources/humhaven/README.md`).
- ChartChomp, SpoonSpool, RootRoutine, FixtureFortune: small wording and layout items; re-find them in the next review round.
- Study engine: the "Finish lesson" label. TickleTodo, FlexxFiles, MullMatrix: export file names. 404 page: no CSP. FlexxFiles: legacy imports keep the old stored time.
- `sources/engine/ENGN-KD-App-1.5.5.js`, `1.5.8.js`, `1.5.10.js`: no page uses them (1.6.0 is current); old change requests still cite them. Remove them with a note in those documents.

## Skipped on purpose

- SourceSifter bookmark folder title stays as is: changing it fails its Verify check.
- MellowMuffle "My streams" wording stays.

## App-specific owner follow-ups (not blockers)

Recorded only where an app spec names an owner-only external check; they are not repository gaps.

- MellowMuffle O1: check the name and trademark. O5: test background play on iPhone and Android. O6 (optional): ask SomaFM for permission.
- Repository settings drift: verify against X-04 (`docs/STAGE0-OWNER.md`); only the owner changes settings.

## Standing disclosures

- Reviews so far used same-model reviewers with partial page coverage each; Context7 was not available, so practice checks were web-checked.
- Local Python and zlib differ from CI; CI on Ubuntu is the reference.
- SourceSifter history exposure, PlaylistProf channel list, WidgetWhisperer and DiagramDuel rights notes stand as recorded in FRAMEWORK.md.
- NestEggNinja source was recovered from the built page (`sources/nesteggninja/README.md`).
- MellowMuffle was tested in Chromium only.
