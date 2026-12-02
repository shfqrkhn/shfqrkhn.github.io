# RepoRadar fit matrix

Generated: 2026-12-02. Resources: 836. Apps: 40.

Re-run: `python3 converge/reporadar_fit_matrix.py`.

## Verdict counts (all cells)

- no_fit: 32419
- study: 866
- adapt: 152
- adopt: 3

## Per hub group (rollup)

| Hub group | Apps | adopt | adapt | study |
| --- | ---: | ---: | ---: | ---: |
| Health and Habits | 6 | 0 | 1 | 20 |
| Home and Gear | 9 | 0 | 3 | 118 |
| AI and Tools | 4 | 1 | 107 | 419 |
| Learning | 18 | 0 | 7 | 36 |
| Not a hub app | 3 | 2 | 34 | 273 |

## Governance findings (registry topic not in hub GROUP_OF)

- `commonground` topic `work`: Hub app is archived; registry topic is outside GROUP_OF and needs no hub group fix.

## Per-app counts

| App | Hub group | adopt | adapt | study |
| --- | --- | ---: | ---: | ---: |
| `repo-radar` | AI and Tools | 1 | 82 | 255 |
| `builder` | Not a hub app | 1 | 21 | 93 |
| `hub` | Not a hub app | 1 | 13 | 178 |
| `modeltab` | AI and Tools | 0 | 12 | 48 |
| `ts-dash` | AI and Tools | 0 | 8 | 43 |
| `intelinsight` | AI and Tools | 0 | 5 | 73 |
| `codex-ludus` | Home and Gear | 0 | 1 | 59 |
| `frugal-ferret` | Home and Gear | 0 | 1 | 17 |
| `rog-game-finder` | Home and Gear | 0 | 1 | 11 |
| `blueprint-buddy` | Learning | 0 | 1 | 3 |
| `scope-scribe` | Learning | 0 | 1 | 3 |
| `config-compass` | Learning | 0 | 1 | 1 |
| `deal-dojo` | Learning | 0 | 1 | 1 |
| `process-pilot` | Learning | 0 | 1 | 1 |
| `support-scout` | Learning | 0 | 1 | 1 |
| `watt-watcher` | Learning | 0 | 1 | 1 |
| `noodle-nudge` | Health and Habits | 0 | 1 | 0 |
| `hades-eris-protocol` | Home and Gear | 0 | 0 | 18 |
| `strength-tracker` | Health and Habits | 0 | 0 | 9 |
| `gear-guardian` | Home and Gear | 0 | 0 | 8 |
| `stepsleuth-steps` | Health and Habits | 0 | 0 | 6 |
| `apex-egg-salad` | Health and Habits | 0 | 0 | 5 |
| `riffready-music-practice` | Learning | 0 | 0 | 4 |
| `balance-buddy` | Learning | 0 | 0 | 3 |
| `pmquiz` | Learning | 0 | 0 | 3 |
| `build-boss` | Home and Gear | 0 | 0 | 2 |
| `canadian-eco-garden` | Home and Gear | 0 | 0 | 2 |
| `cash-crunch` | Learning | 0 | 0 | 2 |
| `commonground` | Not a hub app | 0 | 0 | 2 |
| `debt-dial` | Learning | 0 | 0 | 2 |
| `global-gambit` | Learning | 0 | 0 | 2 |
| `lead-lantern` | Learning | 0 | 0 | 2 |
| `moral-map` | Learning | 0 | 0 | 2 |
| `stat-safari` | Learning | 0 | 0 | 2 |
| `system-sage` | Learning | 0 | 0 | 2 |
| `ledgersuite` | Home and Gear | 0 | 0 | 1 |
| `youtube-subscriptions` | Learning | 0 | 0 | 1 |
| `done-depot` | Health and Habits | 0 | 0 | 0 |
| `fifa-wc-sim` | Home and Gear | 0 | 0 | 0 |
| `humhaven-radio` | Health and Habits | 0 | 0 | 0 |

## Ideas (study notes; clean-room unless ledger adopt or adapt)

### (unscoped)
- `stopbanning/larynx` (study): Clean-room offline pattern study for a matching registry app (idea only; MIT).

### apps
- `krisk/fuse` (study): In-app (not hub) fuzzy search for large lists such as recipes, exercise library, glossary; minisearch smallest
- `nextapps-de/flexsearch` (study): In-app (not hub) fuzzy search for large lists such as recipes, exercise library, glossary; minisearch smallest
- `lucaong/minisearch` (study): In-app (not hub) fuzzy search for large lists such as recipes, exercise library, glossary; minisearch smallest

### canadian-eco-garden
- `mourner/suncalc` (study): Sun position and day length offline: SproutScheduler day-length hint and a HumHaven sunrise/sunset-aware wind-down preset; BSD-2 (unread, from knowledge)

### decisiondesk
- `visjs/vis-timeline` (reference): Timeline view of decisions and review dates; also a case timeline in IntelInsight
- `nuknightlab/timelinejs3` (study): Timeline view of decisions and review dates; also a case timeline in IntelInsight

### framework
- `webrecorder/replayweb.page` (reference): Self-contained archive of a page: informs the single-file builder (inline all assets, hash manifest) and an offline "save a copy" export
- `webrecorder/warcio.js` (reference): Self-contained archive of a page: informs the single-file builder (inline all assets, hash manifest) and an offline "save a copy" export
- `gildas-lormeau/singlefile` (reference): Self-contained archive of a page: informs the single-file builder (inline all assets, hash manifest) and an offline "save a copy" export
- `tiddlywiki/tiddlywiki5` (reference): Single-file self-saving app model: "save a copy of this app with my data" export; plugin-free portability

### governance
- `gitleaks/gitleaks` (study): [Adopt candidate, clean-room only] Pre-push secret scan with allow-list; MIT; run as pinned binary in CI only, as one of the privacy gates

### humhaven-radio
- `mourner/suncalc` (study): Sun position and day length offline: SproutScheduler day-length hint and a HumHaven sunrise/sunset-aware wind-down preset; BSD-2 (unread, from knowledge)

### intelinsight
- `smicallef/spiderfoot` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `misp/misp` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `opencti-platform/opencti` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `alephdata/aleph` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `google/timesketch` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `log2timeline/plaso` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `dfir-iris/iris-web` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `sleuthkit/autopsy` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `huridocs/uwazi` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `gephi/gephi` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `archivebox/archivebox` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `webrecorder/browsertrix-crawler` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `accentusoft/linkscope_client` (reference): Server or desktop investigation platforms; borrow only the entity types and case-file layout; never run (active collection conflicts with defensive, no-network scope)
- `alephdata/followthemoney` (study): Entity/property schema as a model for a local case file (person, org, domain, document) exported as JSON
- `bellingcat/open-source-research-notebooks` (study): Method write-ups turned into offline checklists (verify an image, chronolocate, check a profile); links only
- `bellingcat/osm-search` (study): Method write-ups turned into offline checklists (verify an image, chronolocate, check a profile); links only
- `bellingcat/toolkit` (reference): Method write-ups turned into offline checklists (verify an image, chronolocate, check a profile); links only
- `lockfale/osint-framework` (study): Category tree of external resources as a link-only directory; static dashboard with per-category sections
- `osintshifu/awesome-osint-repos` (study): Category tree of external resources as a link-only directory; static dashboard with per-category sections
- `recuon/threat-intel-osint-dashboard` (study): Category tree of external resources as a link-only directory; static dashboard with per-category sections
- `obsidianforensics/unfurl` (study): Offline URL/timestamp decoder (UUID, Snowflake, base64, tracking params) as a local "what does this link reveal" panel
- `mikekovarik/exifr` (study): [Adopt candidate, clean-room only] Local EXIF/GPS reader with one-tap strip before sharing a photo (defensive); vendored pin, MPL for exifreader
- `mattiasw/exifreader` (study): [Adopt candidate, clean-room only] Local EXIF/GPS reader with one-tap strip before sharing a photo (defensive); vendored pin, MPL for exifreader
- `exiftool/exiftool` (reference): Metadata field catalogue and forensic views (ELA); no code
- `guidobartoli/sherloq` (reference): Metadata field catalogue and forensic views (ELA); no code
- `0x0806/image-forensics-tool` (reference): Zero-backend file triage: type from magic bytes, hashes, metadata, entropy; ELA view. Single static page: close pattern to a local file-check panel
- `kostajovanovic/universal-file-analyser` (reference): Zero-backend file triage: type from magic bytes, hashes, metadata, entropy; ELA view. Single static page: close pattern to a local file-check panel
- `afp-medialab/invid-verification-plugin` (reference): Verification checklist order (source, context, reverse search by link-out); browser plugin that calls services, not adoptable
- `contentauth/c2pa-js` (study): Read content credentials (provenance) in an image locally; wasm size to be measured
- `mediaarea/mediainfo` (reference): Media technical-metadata fields list
- `whitequark/ipaddr.js` (reference): Parsing helpers (IP, domain, phone, URLs) for a local paste-and-parse panel; small MIT, adopt only if the panel ships
- `remusao/tldts` (reference): Parsing helpers (IP, domain, phone, URLs) for a local paste-and-parse panel; small MIT, adopt only if the panel ships
- `catamphetamine/libphonenumber-js` (reference): Parsing helpers (IP, domain, phone, URLs) for a local paste-and-parse panel; small MIT, adopt only if the panel ships
- `hypercontext/linkifyjs` (reference): Parsing helpers (IP, domain, phone, URLs) for a local paste-and-parse panel; small MIT, adopt only if the panel ships

### learning
- `cytoscape/cytoscape-web` (study): Graph layout for relationship maps and for flow-course diagrams (alternative to hand SVG); size to be measured
- `cytoscape/cytoscape.js` (study): Graph layout for relationship maps and for flow-course diagrams (alternative to hand SVG); size to be measured
- `mauriciopoppe/function-plot` (study): Plot a function from an expression in math/finance courses
- `open-spaced-repetition/ts-fsrs` (study): [Adopt candidate, clean-room only] Reference FSRS scheduler in TypeScript: the review-queue and RecallRoom engine; MIT, small, vendored pin

### meeplementor
- `jhlywa/chess.js` (study): Rules-correct move validation, board rendering and puzzle generators as pattern for guide boards (chess/Go); sgt-puzzles is a mirror of a C collection, MIT
- `sabakihq/shudan` (study): Rules-correct move validation, board rendering and puzzle generators as pattern for guide boards (chess/Go); sgt-puzzles is a mirror of a C collection, MIT
- `medmunds/sgt-puzzles` (reference): Rules-correct move validation, board rendering and puzzle generators as pattern for guide boards (chess/Go); sgt-puzzles is a mirror of a C collection, MIT

### modeltab
- `xbotter/promptplayground` (reject): Windows desktop Semantic Kernel prompt tool; a name-collision check for PromptPlayground only; no idea beyond variable templates already listed

### none
- `pingdotgg/t3code` (reject): Isolated workspaces and per-step approval as a pattern for local agent receipts (clean-room; do not install remote harness).
- `tyrasd/overpass-turbo` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `leaflet/leaflet` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `maplibre/maplibre-gl-js` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `turfjs/turf` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `proj4js/proj4js` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `d3/d3-geo` (reference): Maps need tile downloads (network); only geometry maths (turf, proj4, d3-geo) could serve an offline coordinate converter in ToolTote
- `naptha/tesseract.js` (reference): Needs language-data download (network) and large wasm; reject for offline default; user-supplied bundle only
- `ffmpeg/ffmpeg` (reference): Build-time asset tools only
- `imagemagick/imagemagick` (reference): Build-time asset tools only
- `raspberrypifoundation/blockly` (reference): Visual blocks editor; large; idea only for a future coding course
- `peers/peerjs` (reject): WebRTC needs a signalling server (network); conflicts with local-only
- `en/actions` (reject): n/a

### omnevum
- `101arrowz/fflate` (study): [Adopt candidate, clean-room only] Tiny zip: multi-file backup export/import and a bundled "export all my data" for factory-reset safety
- `ajv-validator/ajv` (study): Schema-validate imported backups before applying; size is large, a 60-line validator may beat it
- `cure53/dompurify` (study): [Adopt candidate, clean-room only] Sanitise any user-supplied Markdown/HTML before render (innerHTML scope); Apache/MPL dual
- `cantoo-scribe/pdf-lib` (study): Local PDF fill/export (opt-out letters, inventory report) and read; pdf.js too large except lazy
- `mozilla/pdf.js` (study): Local PDF fill/export (opt-out letters, inventory report) and read; pdf.js too large except lazy
- `dexie/dexie.js` (reference): IndexedDB wrapper; apps use localStorage/IDB directly; idea: versioned schema migrations on update
- `moment/luxon` (study): Time-zone and duration maths; native Intl may suffice
- `validatorjs/validator.js` (reference): Input validators; native checks suffice
- `markdown-it/markdown-it` (study): Markdown render for notes/guides; Readability for "clean reading view" of pasted article text
- `mozilla/readability` (study): Markdown render for notes/guides; Readability for "clean reading view" of pasted article text
- `mjmirza/app-store-compliance` (reference): Conditional: store-readiness checklist only if Omnevum ever packages for stores; link only; non-open licence

### omni
- `yetone/magpie` (reference): Provider-pool routing; credential handling forbidden; study compatibility notes only if ever justified

### pennyplanner
- `mholt/papaparse` (study): [Adopt candidate, clean-room only] Streaming CSV parse with header detection for PennyPlanner import and TrendTracker; MIT

### riffready-music-practice
- `coderline/alphatab` (reference): Guitar Pro/MusicXML parse+render+playback is the canonical engine; MPL-2.0 file-level copyleft, so adopt only as an unmodified vendored pin after size check (large with soundfont)
- `vexflow/vexflow` (study): Lightweight notation rendering; compare size against a small custom tab renderer
- `paulrosen/abcjs` (study): Lightweight notation rendering; compare size against a small custom tab renderer
- `opensheetmusicdisplay/opensheetmusicdisplay` (study): Lightweight notation rendering; compare size against a small custom tab renderer
- `rism-digital/verovio` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `fluidsynth/fluidsynth` (reference): Reference for SoundFont semantics
- `audiveris/audiveris` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `musescore/musescore` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `perlence/pyguitarpro` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `helge17/tuxguitar` (reference): Format knowledge only (LGPL/GPL, desktop or wasm-heavy); no code
- `tonejs/tone.js` (study): Metronome click scheduling on the audio clock, MIDI parse, small SoundFont synth for tab playback
- `tonejs/midi` (study): Metronome click scheduling on the audio clock, MIDI parse, small SoundFont synth for tab playback
- `spessasus/spessasynth` (study): Metronome click scheduling on the audio clock, MIDI parse, small SoundFont synth for tab playback
- `spotify/basic-pitch` (reference): Note-transcription model; too heavy, idea only: show detected note names under the tuner
- `ianprime0509/pitchy` (study): [Adopt candidate, clean-room only] Tiny McLeod pitch detector for the tuner and a "hit the note" meter
- `martijnversluis/chordsheetjs` (reference): Chord-sheet parse and transpose
- `bubiche/fretwork` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `cgarst/majestictab` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `lumbeecheraw75/tabvault` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `louislam/its-mytabs` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `paulobrandaodev/guitarlab` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `tablatures/tablatures` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `grawl/tabrender` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `artemarius/pickhero` (reference): Practice UX: draggable loop handles, per-track mixer, per-section progress, count-in, tab-synced cursor; server/desktop shells excluded
- `monsterbat/score-player` (study): Single-HTML score player with loop, speed trainer, transposition and fretboard view: nearest existing pattern to RiffReady; read for single-file packaging
- `pjdoland/openvoicing` (study): Open bundle format (score, recording, sync map) and pitch-preserving slow-down synced to a recording
- `squarebow/orfeo` (reference): Wait-mode (play pauses until the right note), falling-notes view, per-bar loop and progress; MIDI-keyboard input via Web MIDI
- `kunalgehlot/opentiles` (reference): Wait-mode (play pauses until the right note), falling-notes view, per-bar loop and progress; MIDI-keyboard input via Web MIDI

### statsafari
- `josdejong/mathjs` (study): Expression parser (calculators) and descriptive stats/regression for StatSafari and TrendTracker; simple-statistics is small
- `simple-statistics/simple-statistics` (study): Expression parser (calculators) and descriptive stats/regression for StatSafari and TrendTracker; simple-statistics is small

### tooltote
- `cozmo/jsqr` (study): [Adopt candidate, clean-room only] QR make and scan locally (camera): ToolTote and GearGuardian labels; pick one scanner
- `nimiq/qr-scanner` (study): [Adopt candidate, clean-room only] QR make and scan locally (camera): ToolTote and GearGuardian labels; pick one scanner
- `kazuhikoarase/qrcode-generator` (study): [Adopt candidate, clean-room only] QR make and scan locally (camera): ToolTote and GearGuardian labels; pick one scanner
- `daninet/hash-wasm` (study): Streaming hashes of large files; small wasm
- `kpdecker/jsdiff` (study): [Adopt candidate, clean-room only] Text diff for DecisionDesk revision history and ToolTote
- `convert-units/convert-units` (study): [Adopt candidate, clean-room only] Unit conversion tables for ToolTote and recipe unit toggle
- `googlechromelabs/squoosh` (study): In-browser image compress/resize to keep per-app size budgets; wasm codecs
- `jamsinclair/jsquash` (study): In-browser image compress/resize to keep per-app size budgets; wasm codecs
- `sindresorhus/file-type` (study): Magic-byte detection for file-type check
- `gchq/cyberchef` (study): Operation-pipeline ("recipe") UX and tool list for ToolTote; it-tools GPL-3.0 so ideas only
- `iib0011/omni-tools` (study): Operation-pipeline ("recipe") UX and tool list for ToolTote; it-tools GPL-3.0 so ideas only
- `corentinth/it-tools` (reference): Operation-pipeline ("recipe") UX and tool list for ToolTote; it-tools GPL-3.0 so ideas only

### trendtracker
- `openrefine/openrefine` (study): Facet and cluster to clean messy CSV columns before charting; ideas only (BSD, Java)


## Top actionable (adopt or adapt, spread across groups)

- `googlechrome/lighthouse` → `repo-radar` (adopt): Audits performance and accessibility against our gate budgets.
- `googlechrome/lighthouse` → `hub` (adopt): Audits performance and accessibility against our gate budgets.
- `googlechrome/lighthouse` → `builder` (adopt): Audits performance and accessibility against our gate budgets.
- `leeoniya/uPlot` → `ts-dash` (adapt): Strong domain overlap; study row supports adapt for this app.
- `plugin87/ux-ui-agent-skills` → `builder` (adapt): Strong domain overlap; study row supports adapt for this app.
- `actualbudget/actual` → `frugal-ferret` (adapt): Strong domain overlap; study row supports adapt for this app.
- `bellingcat/open-source-research-notebooks` → `repo-radar` (adapt): Strong domain overlap; study row supports adapt for this app.
- `cantoo-scribe/pdf-lib` → `intelinsight` (adapt): Strong domain overlap; study row supports adapt for this app.
- `mozilla/pdf.js` → `intelinsight` (adapt): Strong domain overlap; study row supports adapt for this app.
- `altastor/abr-core` → `repo-radar` (adapt): Strong domain overlap; study row supports adapt for this app.
- `paragonie/csp-builder` → `builder` (adapt): Strong domain overlap; study row supports adapt for this app.
- `intrepidkarthi/dailyvox` → `noodle-nudge` (adapt): Strong domain overlap; study row supports adapt for this app.
- `jakubkrehel/skills` → `builder` (adapt): Strong domain overlap; study row supports adapt for this app.
- `donchitos/claude-code-game-studios` → `rog-game-finder` (adapt): Strong domain overlap; study row supports adapt for this app.
- `donchitos/claude-code-game-studios` → `codex-ludus` (adapt): Strong domain overlap; study row supports adapt for this app.
- `Aaryan1524/Visualize` → `deal-dojo` (adapt): Diagram-worthy process or flow course; build-time explainer fits offline SVG or CSS motion.
- `Aaryan1524/Visualize` → `process-pilot` (adapt): Diagram-worthy process or flow course; build-time explainer fits offline SVG or CSS motion.
- `Aaryan1524/Visualize` → `scope-scribe` (adapt): Diagram-worthy process or flow course; build-time explainer fits offline SVG or CSS motion.
- `Aaryan1524/Visualize` → `config-compass` (adapt): Diagram-worthy process or flow course; build-time explainer fits offline SVG or CSS motion.
- `Aaryan1524/Visualize` → `watt-watcher` (adapt): Diagram-worthy process or flow course; build-time explainer fits offline SVG or CSS motion.

## App gaps (zero adopt, adapt, or study)

- `done-depot` (Health and Habits): TickleTodo Tasks
- `fifa-wc-sim` (Home and Gear): WorldCupWizard Predictions
- `humhaven-radio` (Health and Habits): HumHaven Radio

## Reverse search

- Misses fixed (forward pass had already scored most): 0

### Sample rows (ai-path and hub)

- Hub in targets: `hub` (40 apps).
- `emrealtindag/ai-path` → `process-pilot`: **study** — Syllabus roadmap for future Learning-group math and robotics courses; not adoptable scanned content; improves course planning only.
- `emrealtindag/ai-path` → `hub`: **no_fit** — Reviewed: roadmap is for course apps, not navigation or PWA.

## Licence demotions (live GitHub check)

- `cursor/plugins` → `repo-radar` (was adapt): Demoted: GitHub API reports no SPDX licence (None) on 2026-12-02.
- `humanlayer/12-factor-agents` → `repo-radar` (was adapt): Demoted: GitHub API reports no SPDX licence ('NOASSERTION') on 2026-12-02.
- `bryllim/workout-guide` → `strength-tracker` (was adapt): Demoted: ledger limits cite CC BY-SA or share-alike bundled assets.
- `paulrosen/abcjs` → `repo-radar` (was adapt): Demoted: GitHub API reports no SPDX licence ('NOASSERTION') on 2026-12-02.
- `paulrosen/abcjs` → `builder` (was adapt): Demoted: GitHub API reports no SPDX licence ('NOASSERTION') on 2026-12-02.
- `recuon/threat-intel-osint-dashboard` → `repo-radar` (was adapt): Demoted: GitHub API reports no SPDX licence ('NOASSERTION') on 2026-12-02.
- `mattiasw/exifreader` → `repo-radar` (was adapt): Demoted: MPL-2.0 is not in the MIT-compatible adopt list.
- `nuknightlab/timelinejs3` → `repo-radar` (was adapt): Demoted: MPL-2.0 is not in the MIT-compatible adopt list.
- `daninet/hash-wasm` → `repo-radar` (was adapt): Demoted: GitHub API reports no SPDX licence ('NOASSERTION') on 2026-12-02.
- `convert-units/convert-units` → `repo-radar` (was adapt): Demoted: GitHub API reports no SPDX licence ('NOASSERTION') on 2026-12-02.

## Duplicate repo basenames

- `skills`: distinct_repos (10 rows)
- `agent-skills`: distinct_repos (3 rows)
- `container`: distinct_repos (2 rows)
- `plugins`: distinct_repos (2 rows)
- `flutter`: distinct_repos (2 rows)
- `claude-skills`: distinct_repos (2 rows)
- `server`: distinct_repos (2 rows)
