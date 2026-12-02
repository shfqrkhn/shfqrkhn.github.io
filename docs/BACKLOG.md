# Backlog

Open work and standing disclosures. Queue and merge order: `docs/STATUS.md` (O-09). Fix an item, then delete its line in the same commit. Optional owner enhancements (W-05) never belong here or in STATUS gaps.

## Next goal

1. Triage the open defects below; fix in small batches: edit sources, repair CSP, `python builder/build.py`, browser-check at 390 and 1280 px, then ship each batch as a PR (M-01).
2. Assure: freeze the pushed HEAD (key = full SHA), serve the frozen `site/` on a free local port, run independent read-only reviewers (`converge/apps-brief.md`), verify each BLOCKING finding adversarially, and repeat until three clean rounds in a row.
3. Work through the FOSS audit (`converge/FOSS-AUDIT-2026-11-29.md`), smallest effort first.

## Rebuild approved expansion (plan only)

Tracked in `docs/rebuild/PLAN.md` (2026-12-02): **SlySolve** (formerly PuzzleParlour), ledger fold-ins **L-055 through L-071**, **AuctionAcademy QR lobby**, **TrimTuck** batches B to E, resilience and **ScopeScribe** acceptance gates, QR or WebRTC sync without third-party signalling, passphrase vault phase, Tabler-first icons. **Phase 6 cutover:** goes live automatically when every PLAN gate passes (Phases 1 to 5 verified, lossless migration test, safe SW upgrade, rehearsed rollback); **no owner ping or approval step**. **Do not re-plan Phases 2 to 6 here:** the per-app FOSS survey agent (`bc-7674bb92`) owns that refresh; rebase PLAN when its PR merges.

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
