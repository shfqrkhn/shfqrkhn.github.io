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
- Shared look bootstrap: nineteen apps use `@@LOOK-BOOTSTRAP:<legacy.key>@@` → `sources/engine/ENGN-Look-Bootstrap.js` (hub.prefs.v1 + legacy key, View Transition wipe, `omnLook.last`, `#look-reset`, optional `data-omn-look-chrome` `bs`/`aa`, `__omnLookAfterPaint`). KD courses still use the shared KD engine look.
- The four drifted KIT blocks (RiffReady, FlexxFiles, MellowMuffle, SourceSifter) now live under `sources/kit/` as `KIT-RiffReady`, `KIT-Flexx`, `KIT-Radio`, and `KIT-Sifter` markers.
- StashSensei dashboard `.ff-total` uses a MutationObserver digit odometer outside the React bundle (ink / reduced-motion safe).
- Environment-blocked (owner checklist): live YapYard provider keys and spot-checks (`docs/YAPYARD-LIVE.md`); physical Safari stream playback (`docs/SAFARI-PLAYBACK.md`). FlexxFiles exercise illustrations (licence/size): stub only; FitNotes/StrongLifts UI import waits on owner validation (synthetic fixtures + adapter stubs: `sources/flexxfiles/README-import-adapters.md`).
- Hub `file://` day browse: snapshot Today in the built page works; prev/next need `today.json` over HTTP/PWA; hub JS skips fetch on `file:` with status text (`builder/build.py`). See `docs/STATUS.md`.
- Marketing motions: **gated** micro-motions only (hub Today date opacity on day change; prev/next disabled opacity). No text-decode, tile lift, avatar fan, or swipe libraries. TickleTodo and StepSleuth patterns unchanged; ink and `prefers-reduced-motion` stay zero-motion.
- Ontology Anything sidecar: owner runbook `docs/ONTOLOGY-SIDECAR.md` + fixture/tests. SourceSifter catalogue add for `gogoymh/ontology-anything` **deferred** until Verify digest tooling can update `omniData` release hashes safely.
- Walzer WASM: worklet + MIT licence at `sources/vendor/walzer/` (walzerjs 0.2.0); WASM and upstream third-party notice text stay out of tree (privacy). Clean WASM + app CSP pilot still open (`sources/walzer/README.md`, `ENGN-Cue-Walzer-Pilot.js`).

## Standing disclosures

- Reviews so far used same-model reviewers with partial page coverage each; Context7 was not available, so practice checks were web-checked.
- Local Python and zlib differ from CI; CI on Ubuntu is the reference.
- SourceSifter history exposure, PlaylistProf channel list, WidgetWhisperer and DiagramDuel rights notes remain documented disclosures.
- NestEggNinja source was recovered from the built page (`sources/nesteggninja/README.md`).
- MellowMuffle was verified in Chromium and Firefox (60/60); WebKit emits a `<select>` UA shadow-DOM CSP false-positive (`run_tests.py` skips it under `--browser webkit`) while Windows Playwright WebKit lacks WAV playback and physical Safari/mobile playback remain untested.
