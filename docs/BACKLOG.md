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
- Shared look bootstrap: eleven apps use `@@LOOK-BOOTSTRAP:<legacy.key>@@` → `sources/engine/ENGN-Look-Bootstrap.js` (hub.prefs.v1 + legacy key, View Transition wipe when supported). Still custom (leave alone until next app release): AuctionAcademy URL sync, SpoonSpool `omnLook`, LevelLore/RootRoutine dual wire, YapYard dual head scripts, MusingMug/ProjectPopQuiz extras.
- The four drifted KIT blocks (RiffReady, FlexxFiles, MellowMuffle, SourceSifter) now live under `sources/kit/` as `KIT-RiffReady`, `KIT-Flexx`, `KIT-Radio`, and `KIT-Sifter` markers.
- StashSensei dashboard `.ff-total` uses a MutationObserver digit odometer outside the React bundle (ink / reduced-motion safe).
- Environment-blocked (no code ship without owner inputs): live YapYard providers and physical Safari playback; FlexxFiles exercise illustrations (licence/size); FitNotes/StrongLifts import adapters (need authentic anonymized fixtures); WebKit `file://` hub day-carousel (snapshot Today still works; sibling `today.json` fetch fails offline).
- Marketing transitions (text decode, drag-lift, avatar fan, carousel depth, swipe actions) stay out of hub/apps chrome: they fight ink zero-motion, `--shadow:none`, and offline clarity. Look wipe ships via View Transitions in the look bootstrap.
- Ontology Anything (https://github.com/gogoymh/ontology-anything, Apache-2.0, Rust CLI/HTTP/gRPC): useful as an **optional offline/local extraction sidecar** for owners who want schema-grounded graphs from exports (CSV, chats, PDFs) with provenance. Not a fit to embed in single-file Pages apps (native binary, optional LLM, not browser CSP). Candidates if pursued later: SourceSifter/IntelInsight research pipelines, StashSensei import cleaning. Never required for the 40 offline apps.
- In-app music without shipping full song WAVs: prefer Walzer (https://github.com/DominikScholz/walzer, MIT) JS scores + ~350KB gzipped WASM player. Instrument samples still ship when used; song text stays tiny. Pilot candidates: soft UI beds/completion cues (not RiffReady score sync, not MellowMuffle live radio). Needs CSP for WASM/AudioWorklet, sample licence pass, and ink/reduced-motion mute.

## Standing disclosures

- Reviews so far used same-model reviewers with partial page coverage each; Context7 was not available, so practice checks were web-checked.
- Local Python and zlib differ from CI; CI on Ubuntu is the reference.
- SourceSifter history exposure, PlaylistProf channel list, WidgetWhisperer and DiagramDuel rights notes remain documented disclosures.
- NestEggNinja source was recovered from the built page (`sources/nesteggninja/README.md`).
- MellowMuffle was verified in Chromium and Firefox (60/60); WebKit emits a `<select>` UA shadow-DOM CSP false-positive (`run_tests.py` skips it under `--browser webkit`) while Windows Playwright WebKit lacks WAV playback and physical Safari/mobile playback remain untested.
