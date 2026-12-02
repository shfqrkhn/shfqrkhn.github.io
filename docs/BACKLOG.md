# Backlog

Open work and standing disclosures. Queue and merge order: `docs/STATUS.md` (O-09). Fix an item, then delete its line in the same commit. Optional owner enhancements (W-05) never belong here or in STATUS gaps.

## Next goal

1. Land shared rebuild modules (#30, #36, demo-mode, factory reset, Tabler hub pass), then one small rebuild PR per app (`docs/rebuild/PLAN.md` rollout model, 2026-12-02).
2. Triage open defects below only when they block an app rebuild PR.
3. Per-app features come from #39 (`bc-7674bb92`); do not duplicate that survey here.

## Rebuild approved expansion (plan only)

Tracked in `docs/rebuild/PLAN.md`: SlySolve, L-055 through L-071 fold-ins, AuctionAcademy QR lobby, TrimTuck B to E, resilience, ScopeScribe, QR or WebRTC sync, passphrase vault phase, Tabler-first icons. Phase 6 cutover is automatic when PLAN gates pass (no owner ping).

## Rebuild ship order (merge sequence after shared modules)

ETA is whatever the routine merge cadence produces once each PR is green (no separate calendar gate). Order:

| # | App (slug) | Group |
| --- | --- | --- |
| P0 | Shared modules (#30, #36, demo-mode, factory reset, Tabler hub) | platform |
| 1 | TickleTodo (`done-depot`) | health-habits |
| 2 | HumHaven Radio (`humhaven-radio`) | health-habits |
| 3 | NoodleNudge (`noodle-nudge`) | health-habits |
| 4 | FlexxFiles (`strength-tracker`) | health-habits |
| 5 | PennyPlanner (`frugal-ferret`) | home-gear |
| 6 | GearGuardian (`gear-guardian`) | home-gear |
| 7 | SproutScheduler (`canadian-eco-garden`) | home-gear |
| 8 | MeepleMentor (`codex-ludus`) | home-gear |
| 9 | SlySolve (slug TBD) | home-gear |
| 10 | TrendTracker (`ts-dash`) | ai-tools |
| 11 | PromptPlayground (`modeltab`) | ai-tools |
| 12 | RiffReady (`riffready-music-practice`) | learning |
| 13 | ProjectPopQuiz (`pmquiz`) | learning |
| 14+ | KD course readers (per FOSS survey) | learning |
| 15 | ScopeScribe (`scope-scribe`) | learning |
| 16 | AuctionAcademy (BlueprintBuddy) | learning |

Phase 6 hub switch does not block rows 1 through 16. **Next app PR after blockers:** TickleTodo (#1); RiffReady is the demo-mode pilot reference (#12) but not the first ship.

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
