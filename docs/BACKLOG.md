# Backlog

Open work and standing disclosures. Queue and merge order: `docs/STATUS.md` (O-09). Fix an item, then delete its line in the same commit. Optional owner enhancements (W-05) never belong here or in STATUS gaps.

## Current status

No pending FOSS audit items: all 15 in `converge/FOSS-AUDIT-2026-11-29.md` are resolved or closed. The defects reproduced 2026-12-15 on 609d94c (notes in the local, git-ignored `docs/superpowers/research/2026-12-15-*/evidence.md`) are fixed; see CHANGELOG 2026-12-15.

## Open defects

None open.

## Skipped on purpose

- SourceSifter bookmark folder title stays as is: changing it fails its Verify check.
- MellowMuffle "My streams" wording stays.
- No shared CSV, DOM or session-feedback engine: every CSV export already neutralises formula cells (FlexxFiles, TickleTodo, SourceSifter, StashSensei, ChartChomp), app code has no unwaived HTML sink, and the wake-lock and chime code differs per app in sound and lifecycle, so a shared copy would save bytes only.
- Inline look scripts (13 active apps) still set the look before paint with distinct storage keys (`fifawcsim.look`, `rog.look`, `strengthtracker.look`, … plus `hub.prefs.v1`). A shared look inliner needs a per-app legacy-key parameter and screenshot check; do it when that app is next released.
- The four drifted KIT blocks (RiffReady, FlexxFiles, MellowMuffle, SourceSifter) now live under `sources/kit/` as `KIT-RiffReady`, `KIT-Flexx`, `KIT-Radio`, and `KIT-Sifter` markers.
- StashSensei dashboard totals stay snap-update: the React budget bundle is not a clean place for a digit odometer; calculator results already refresh on input.

## Standing disclosures

- Reviews so far used same-model reviewers with partial page coverage each; Context7 was not available, so practice checks were web-checked.
- Local Python and zlib differ from CI; CI on Ubuntu is the reference.
- SourceSifter history exposure, PlaylistProf channel list, WidgetWhisperer and DiagramDuel rights notes remain documented disclosures.
- NestEggNinja source was recovered from the built page (`sources/nesteggninja/README.md`).
- MellowMuffle was verified in Chromium and Firefox (60/60); WebKit emits a `<select>` UA shadow-DOM CSP false-positive (`run_tests.py` skips it under `--browser webkit`) while Windows Playwright WebKit lacks WAV playback and physical Safari/mobile playback remain untested.
