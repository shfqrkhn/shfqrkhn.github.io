# Backlog

Open work and standing disclosures. Queue and merge order: `docs/STATUS.md` (O-09). Fix an item, then delete its line in the same commit. Optional owner enhancements (W-05) never belong here or in STATUS gaps.

## Current status

There are no open engineering defects and no pending FOSS audit items. All 15 items in `converge/FOSS-AUDIT-2026-11-29.md` are resolved or closed.

## Skipped on purpose

- SourceSifter bookmark folder title stays as is: changing it fails its Verify check.
- MellowMuffle "My streams" wording stays.

## Standing disclosures

- Reviews so far used same-model reviewers with partial page coverage each; Context7 was not available, so practice checks were web-checked.
- Local Python and zlib differ from CI; CI on Ubuntu is the reference.
- SourceSifter history exposure, PlaylistProf channel list, WidgetWhisperer and DiagramDuel rights notes remain documented disclosures.
- NestEggNinja source was recovered from the built page (`sources/nesteggninja/README.md`).
- MellowMuffle was verified in Chromium and Firefox (60/60); WebKit emits a `<select>` UA shadow-DOM CSP false-positive (`run_tests.py` skips it under `--browser webkit`) while Windows Playwright WebKit lacks WAV playback and physical Safari/mobile playback remain untested.
