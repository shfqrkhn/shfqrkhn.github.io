# Frame stream ideas (hold)

Queued from (a) a repeat survey of catalogued resources and (b) a gap pass over projects not yet catalogued. **Ideas only:** clean-room design and build; no copied code unless a ledger row is **adopt** or **adapt** with a permissive licence. Any library ships only as an **unmodified latest-stable pin** when the idea actually lands.

**No open PR** while twenty or more PRs are open (declared hotfixes excepted). Fold into a single-concern PR after the current frame queue (**#49**, **#47**, **#59**, pedagogy audit hold) unless the cap allows sooner.

**App rebuild ownership:** the frame stream owns clean-room rebuild of every existing app (including approved renames in `docs/rebuild/names.md`). Survey ideas below fold into the matching **rebuild PR**, not a net-new app PR unless the owner approves a proposal in the community table. Earlier coordinator-only new or absorbable items stay with the coordinator.

**Product rules (unchanged):** no hub search or filters; no background network; Tabler icons only; factory reset and isolated demo with guided tour per app.

**Names in tables:** approved names are canonical; at first mention you may show `current → approved` (for example NoodleNudge → MusingMug, PennyPlanner → StashSensei). No rewrite of finished rows required.

| # | Target | Idea | Value | Effort | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | Course engine | **Predict-then-reveal** and **worked-example fading** as standard step types; a **failure-inspection** step ("why did this fail") after each check. | H | M | New step kinds in `ENGN-KD-App`; CSP pins per app. |
| 2 | Course engine | **FSRS-style review queue:** after each check, schedule retrieval practice in local storage; **daily five-card** session. | H | M | **Refined by gap G3** (vendored FSRS scheduler). Align with `batch-learning.md`; P-09 keys if extended. |
| 3 | Hub | Per-app **ready offline** badge and **storage-used** line from cache and storage estimate (no network); per-app **factory reset** link. | H | M | Builds on app frame (#49): vault, SW cache, demo isolation. |
| 4 | Course engine | **Prerequisite map** and **syllabus outline** per course (nodes, estimated minutes) as a printable roadmap; no scans or third-party content. | M | S | Topic labels only; cross-ref `shfqrkhn/syllabus-outline` ledger row and pedagogy hold. |
| 5 | Builder | **Inline-everything** build step with **render check:** single HTML output, no external requests, size report and asset-hash manifest. | H | M | Extends `builder/build.py` gates; whole-site budgets unchanged. |
| 6 | Course engine | Per-course **glossary drawer** with term-on-hover; cards generated from it for the review queue. | M | S | Reuse existing key-term markup where possible. |
| 7 | Course engine | **Progress export/import** as small JSON; **printable completion** summary. | M | S | Lossless round-trip; factory reset must not orphan exports (document in spec). |

## App survey (ten ideas; misrouted from apps stream)

Recorded here so they are not lost. Implement only inside the named rebuild; clean-room only.

| Survey # | Plan or registry name | Approved name | Fold into rebuild | Ideas |
| --- | --- | --- | --- | --- |
| 1 | NoodleNudge Journal | **MusingMug** Journal | MusingMug rebuild | "On this day" resurfacing; optional prompts; mood tags; local trends. |
| 2, 9 | FlexxFiles Workout Log | **FlexxFiles** (unchanged) | FlexxFiles rebuild | Next-set suggestions; rest timer that survives screen lock; personal-record badges; per-exercise volume sparkline; CSV export. |
| 3 | HumHaven Radio | **MellowMuffle** Radio | MellowMuffle rebuild | Sleep timer with fade-out; saved focus or sleep mix presets. |
| 4, 5 | PennyPlanner Budget | **StashSensei** Budget | StashSensei rebuild | Envelope or zero-based view with rollover and recurring-transaction detection; CSV or OFX import with saved column mappings, de-duplication and preview; no bank login. |
| 6 | TrendTracker Charts | **ChartChomp** Charts | ChartChomp rebuild | Downsampling and canvas rendering so large series stay smooth on a phone. |
| 7 | PromptPlayground AI Chat | **YapYard** AI Chat | **#47** YapYard rebuild (after frame) | Prompt templates with variables; saved sets; side-by-side compare on the user's own key. |
| 8 | RecipeRolodex Recipes | **SpoonSpool** Recipes | SpoonSpool rename or structure PR (P-06) | Cook mode and servings scaler (**held:** see P-06 feature hold below). |
| 10 | TickleTodo Tasks | **TickleTodo** Tasks | TickleTodo rebuild PR | Recurring rules; optional habit-style heatmap that never shames. |

## Community survey adoption (public)

Fold into **existing** apps first; same clean-room rules as above.

| # | App (approved name) | Ideas | Fold into |
| --- | --- | --- | --- |
| C1 | **TickleTodo** Tasks | Time-block day view; timestamp-exact timers that stay correct after tab suspend. | TickleTodo rebuild PR |
| C2 | **FlexxFiles** Workout Log | 5/3/1 program templates; 1RM-to-bar-loading (plate) calculator. | FlexxFiles rebuild |
| C3 | **ChartChomp** Charts, hub print styles | Hatch patterns so charts stay readable in greyscale print. | ChartChomp rebuild; shared print CSS if needed |
| C4 | **MusingMug** Journal | Private check-in with a clear not-a-diagnosis frame. | MusingMug rebuild |
| C5 | **StashSensei** Budget | Single portable CSV ledger; offline money-maths calculators; subscription list. | StashSensei rebuild |
| C6 | **ProjectPopQuiz** Exams, Learning readers | Markdown-authored courses with spaced review. | PopQuiz and course-engine work (after FSRS **G3**) |
| C7 | **WidgetWhisperer** Care Guides | Offline emergency checklists; recurring maintenance schedules. | WidgetWhisperer rebuild (`gear-guardian` row in name map) |
| C8 | **MullMatrix** Briefs | Canvas for connecting notes. | MullMatrix rebuild (`ledgersuite` / DecisionDesk legacy) |
| C9 | Builder, framework | Single-file app conventions (**study only**; verify licence before any reuse). | Builder or FRAMEWORK note when cap allows |

### New-app proposals (owner decides; held until open-PR cap clears)

Record only; not built by the frame stream without owner act. Coordinator triage may supersede or merge with earlier coordinator-only notes.

| Proposal | Hub group | Notes |
| --- | --- | --- |
| Local-only cycle tracker | Health and Habits | Private; no URL state for secrets. |
| Baby feeding log | Health and Habits | Same red-team as health logs. |
| Offline passphrase-strength tool (no breach lookup) | AI and Tools | No network; no credential upload. |
| Offline PDF or Markdown reader | AI and Tools | Check overlap with existing readers before any spec. |
| Neutral paper-trading lessons | Fold into **StashSensei** rebuild | Fictional money, not advice; not a new tile (apps stream fit check complete). |

### Red-team (keep with every row above)

- Reject **URL-hash storage** or any design that puts private data in URLs or query strings.
- **WASM** stays within the **3 MB** per-app soft budget (P-11).
- **Private health logs** must never cache or preview private data in the worker, hub tiles, or demo mode.

## Gap pass (uncatalogued leads)

| Id | Target | Idea | Value | Effort | Notes |
| --- | --- | --- | --- | --- | --- |
| G1 | Hub, builder | **Export all my data** as one zip plus **validated import** (schema check before any write); **save a copy of this app with my data** export. | H | M | Vault and per-app namespaces from app frame (#49); no network; zip built in-browser. |
| G2 | Builder | **Sanitise user-supplied Markdown or HTML** before render, tied to existing **innerHTML-scope** hardening. | M | S | Gate or shared helper in builder or `site/scripts`; CSP unchanged. |
| G3 | Course engine | **Vendored FSRS scheduler** as the review-queue engine (implements catalog **#2**). | H | M | Pin MIT FSRS in `sources/engine` only if shipped; no ESM or runtime fetch. |

## Suggested implementation order (after cap and frame queue)

1. **#5** builder inline manifest (unblocks size and CSP proof for engine changes).
2. **G2** sanitise before render (pairs with innerHTML-scope PRs when they land).
3. **#3** hub offline badge (depends on #49 frame).
4. **G1** hub zip export or import (after vault APIs from #49).
5. **#1** step types, then **#6** glossary, then **G3** and **#2** review queue.
6. **#4** roadmap (after syllabus-outline topics on pedagogy hold).
7. **#7** per-course progress export (may share schema pieces with **G1**).

App survey rows ship only inside each app's rebuild branch when that rebuild is active (same queue as `#49` and rename map **#50**).

## After **#49** merges (frame stream only)

1. **#47** YapYard and the open **TickleTodo** rebuild: add `Stream: frame` and declared `Depends on:` in the PR body; merge `origin/main`; fix the two failing YapYard restore and unknown-name tests; regenerate.
2. **#59** and other rebuild PRs: follow coordinator order (merge main, keep main's frame files).
3. Pedagogy hold (`cursor/course-engine-pedagogy-audit-9808`): `shfqrkhn/syllabus-outline` stays reference-only; no scans as course content.

## Hardware companion survey (held)

### Ideas to fold into existing apps (proposals, not commitments)

| Existing app | Idea | Notes |
| --- | --- | --- |
| ChartChomp Charts | Import sensor and logger files (CSV or JSON), small fast charts, a visible "stale" badge when data is older than a stated window | Pure static; no device link |
| StepSleuth Step Counter | Offline track log with GPX export, bearing arrow, breadcrumb trail | Sensor permissions need a user gesture on iOS; test there |
| WidgetWhisperer Care Guides | Read-only infrared code cheat sheet for common device brands, static data with per-dataset source and licence | Nothing transmits; data licence to be checked before use |
| MusingMug Journal | Plain Markdown and checklist export that other tools can read as files | Check existing export first; fold gaps only |
| AmpAuditor Energy Audit | Battery-draw and runtime worked example | Low priority |
| All apps with device sync | Pairing payload with a short lifetime, 128-bit token and a failed-attempt limit | Copy the numbers into the existing QR-and-WebRTC sync |

### Frame patterns (shared kit candidates)

1. **Transport abstraction.** One small interface (`send`, `receive`, `state`) with backends: Simulated (used by demo mode), QR, File, and WebRTC. Demo mode and real mode share code, so "works fully without hardware" is automatic.
2. **Animated multi-frame QR** for moving larger payloads between devices with no server. Library choice needs a licence and size check.
3. **Optional sound transfer** (data over audio) as a pairing aid when no camera is available. Never required, slow (about 10 bytes per second), tokens only, an MIT library exists; verify in browsers before any use.
4. **Action-bound confirmation.** A destructive action (factory reset, delete all) asks for a typed confirmation tied to the exact action, valid once for a short time, invalidated by any change to the action.
5. **Capability honesty.** Hide or disable-with-reason any control the current browser cannot support, so no tap reaches a dead end.

### BlipBridge Device Companion (proposal record, Home and Gear)

**Record:** this file is the **only** written spec for the device companion. The **apps stream** builds the app from this entry when the queue allows. The **frame stream** does not build it and must not duplicate it elsewhere.

Status: proposal, held. Enters the build queue only when fewer than 20 PRs are open, after a transport test on real devices has passed.

**What:** **One app, not nine.** One tile in the existing **Home and Gear** hub group (no fifth group). **First wave** ships three in-app views only: **Remote** (infrared profiles, learn, send saved codes), **Mesh** (channels, messages, offline outbox, node list), **Deck** (read-only device status and a rooted file list). **Second wave** ideas are **backlog views** inside the same app, not new hub tiles. **One** pairing flow, **one** transport layer, **one** demo mode, **one** theme, **one** factory reset. The **device daemon** ships separately (own release, outside the Pages artifact and outside hub or app size budgets).

**Name:** BlipBridge Device Companion (checked: no clash with the name map or the app list). Alternates: PocketPilot, TetherTinker. The name-map "New apps" row lands in the same PR as the app.

**Host check:** no existing Home and Gear app hosts it (the care-guides reader is a content reader; mixing in a live device client would break its shape and size). A cross-link and a static, read-only infrared cheat sheet in the care-guides app stay as separate small ideas.

**Hub rules:** single file, MIT, no login or key, Tabler icons, own theme, factory reset, soft 3 MB budget (target under 600 KB, heavy parts lazy), axe in CI, no third-party runtime requests.

**Demo:** fully usable with no hardware through a Simulated device backend behind the transport abstraction (fictional appliances and nodes, draining battery, stale toggle), isolated storage, plus a guided tour.

**Capability honesty:** only transports the current browser can use are shown; hidden ones are explained in one collapsed line.

**Transports (feature-detected):**

- Always: file export/import, QR (both directions), animated QR.
- Optional: sound transfer (tokens and small payloads), WebRTC data channel signalled by QR or sound.
- Android and desktop Chrome only: Wi-Fi LAN (after the Local Network permission prompt), Bluetooth, wired serial where the OS exposes ports, NFC read on Android.
- iPhone: no LAN HTTP/WS (Safari blocks mixed content, no Local Network Access). Live link only if the WebRTC test passes; otherwise store-and-forward over QR, sound and file. A third-party iOS browser with Bluetooth exists; mention only as an optional note.

**Security design (brief):**

- Authenticated, encrypted channel over every transport; no reusable bearer token exists.
- Pairing uses a **Noise handshake** with a pre-shared pairing secret (no libsodium wasm); QR carries device key fingerprint, single-use short-lived secret and exact app origin; phone pins the device key.
- Non-extractable phone keys; session keys in memory only; session-only pairing by default, "remember" is opt-in under a passphrase-derived key in app-scoped storage; factory reset wipes it.
- Transmit and destructive actions need a single-use approval bound to the exact action, pressed on the device.
- No terminal, file write or package install in the app. Deck is read-only within one rooted folder.
- Device answers browsers only for the exact paired origin, checks the Host header (blocks DNS rebinding), and its only unauthenticated route changes nothing.
- Pairing lockout is per QR secret, not global; pairing only while the device's Pair screen is open.
- The service worker caches the shell only; device data is never cached; exports exclude keys; no map tiles in v1; position sharing off by default.

**Device-side component:** separate small MIT daemon (default **Go** static binary: pion/webrtc, coder/websocket, brutella/dnssd, flynn/noise; **Python** fallback until binary size and RAM are measured), own version and release, subfolder outside the Pages artifact and outside hub and app budgets. Creating a new repository, publishing to a device store or buying hardware are owner-only and not part of this record.

**Library choices** (per-app survey of 90 repositories: adopt 12, adapt 2, study 29, reference 35, reject 12). Licences, last-push dates and sizes checked 2026-12-02 from the code host and package registry; sizes marked "measured" are minified test bundles. UNVERIFIED needs a real-device test. Full rows in RepoRadar.

| Piece | Choice | Licence | Size | Note |
| --- | --- | --- | --- | --- |
| Scan QR | nimiq/qr-scanner, with jsQR as fallback | MIT; Apache-2.0 | 15.7 KB gz (measured) plus 44 KB worker; jsQR 46 KB gz | Last push 2024-03: pin and carry. Native detector on iPhone UNVERIFIED |
| Generate QR | reuse hub vendored QR generator | MIT | 20 KB | No new dependency; confirm byte-mode capacity |
| Animated QR | clean-room frame protocol (header: id, index, count, checksum; repeat-until-complete or fountain) informed by two open projects | n/a | est. 2 to 3 KB | Reference projects archived or unclear licence; do not vendor |
| Sound | ggwave, lazy-loaded, optional | MIT | 61 KB gz (measured) | About 10 bytes per second; iPhone microphone UNVERIFIED |
| WebRTC | native RTCPeerConnection, offer and answer by QR or sound | n/a | 0 | Wrappers and cloud-signalling libraries declined |
| Pairing channel | Noise handshake with pairing secret and pinned device key; noble-curves, noble-ciphers, noble-hashes | MIT | about 18 KB gz (measured) | Run published Noise test vectors on both ends; review before live use. WebCrypto ECDH/HKDF/AES-GCM is zero-library fallback |
| IR data | curated CC0 infrared database subset, compact JSON with per-row provenance | CC0-1.0 | cap 300 KB (est.) | Data quality UNVERIFIED; custom-condition database rejected |
| Mesh (v1) | MeshCore first (MIT); read client library before adopt | MIT | not measured | API and transports UNVERIFIED |
| Sparklines | existing vendored uPlot | MIT | existing | No new dependency |
| Device component | Go static binary (see above) | MIT, MIT, ISC, MIT, BSD-style | binary and RAM UNVERIFIED | Python fallback until measured |

Estimated total new page JavaScript from libraries: about 120 KB gzipped (sound lazy-loaded) plus own code; under the 3 MB soft budget. IR data cap is the largest item.

**Plan changes (2026-12-02):**

1. Device daemon default language: Go (permissive stack, one static binary); Python remains fallback.
2. Pairing: Noise handshake with pre-shared pairing secret; no libsodium wasm.
3. **Licence boundary for mesh:** Meshtastic client libraries and message schemas are GPL-3.0. No GPL code and no code generated from GPL schemas in the MIT page or MIT device core; neutral JSON contract only. MeshCore (MIT) is first-class. Meshtastic support, if any, is a separate optional GPL-3.0 device plugin or subprocess around an installed tool. Legal reading UNVERIFIED; review before shipping that plugin.
4. QR scan: nimiq/qr-scanner plus jsQR fallback; wasm scanner rejected (946 KB wasm).
5. First transport test also covers: QR scan on real iPhone, sound on real iPhone, WebRTC data channel on real LAN, Noise vectors in browser, bundle size check.
6. Unchanged: one app, Home and Gear, name, simulated demo, capability honesty, no terminal or package install.

**Order:** (1) throwaway transport spike on real iPhone, real Android and real device (held branch, no PR; owner devices); spike includes plan change 5; (2) wait for PR cap below 20; (3) one clean-room app PR (transport interface and simulated backend, three views, tour and reset, QR, file, sound, hardening); (4) daemon release later.

**Backlog (BlipBridge):** infrared sweep (dual-use, device-confirmed), sensor lab with chart import, radio scanner view, NFC and sub-GHz lab, team map with offline tiles, notes sync, camera viewfinder, remote desktop view; plus connection state machine with plain-language errors; remote library by category and brand with search; unavailable versus stale cards with last-seen time; share remote profile as animated QR or file; typed word-code pairing as no-camera fallback (attack lockout or stronger key exchange); node freshness colours and hop display; airtime and duty-cycle meter. **Excluded by default:** terminal, package install, recon and payload tooling.

**Added ideas (fold elsewhere):**

- Care-guides app: read-only IR cheat sheet (CC0 subset); ChartChomp: stale-aware sparklines and logger CSV import (aligns fold-in table); AmpAuditor: airtime worked example; QR lobby and LAN-play: bind offer and answer to short shared code (review with owners).
- Framework and hub patterns (governance candidates): licence-boundary rule (copyleft only as optional packages or subprocesses, never linked into MIT pages); vendor-lock records with measured raw and gzip size; authenticated QR or sound exchange for peer-to-peer features; animated QR for vault export between phones (fold into existing sync before any new app).
- New-app tiles: none; appliance manual plus remote cheat sheet folds into care-guides; QR and sound sneakernet folds into hub sync.

**Red-team (BlipBridge survey):**

- Licence traps: Meshtastic GPL-3.0; one IR database custom conditions; one animated-QR project archived without licence; LGPL zeroconf notice duties.
- Size traps: wasm scanner 411 KB gz, crypto wasm about 550 KB, UR library 67 KB gz, full IR database 42 MB.
- iPhone: camera, microphone and LAN WebRTC untested; Bluetooth and NFC unavailable in Safari.
- Upkeep: several small libraries quiet since 2024; pin, record SHA-256, be ready to carry.

**Facts checked 2 Dec 2026 (public docs):** Safari has no Local Network Access; Chrome 142+ prompts and then lifts mixed-content blocking for local requests; Web Bluetooth, Web NFC and wired Web Serial are Chromium-on-Android enhancements. Unverified until spike: WebRTC over LAN on iPhone, sound transfer on iPhone, X25519 in target browsers.

Candidate source rows are being added to the catalogue by RADAR as reference or study only.

## Owner Pareto allocation (2026-12-02, Toronto)

Owner approved: **top existing-app ideas fold into that app's clean-room rebuild PR** (one app per PR, polished, demo and tour updated). No separate feature PRs. Merge order unchanged: **#49**, **#47**, then **one rebuild at a time** from the frame queue.

### App fold-in map (ship in rebuild PR)

| Rebuild PR order | App (`current → approved`) | Top ideas (source ids) |
| --- | --- | --- |
| **#47** (active) | PromptPlayground → **YapYard** AI Chat | Survey **7:** prompt templates with variables; saved prompt sets; side-by-side compare on the user's own key (optional online path). |
| After #47 | HumHaven → **MellowMuffle** Radio (**#59**) | Survey **3:** sleep timer with fade-out; saved focus or sleep mix presets. |
| Queue | TickleTodo Tasks (unchanged) | Survey **10** + **C1:** recurring rules; optional streak calendar (no shame copy); time-block day view; timers that stay correct after tab suspend. |
| Queue | FlexxFiles Workout Log (unchanged) | Survey **2,9** + **C2:** rest timer through screen lock; personal-record badges; CSV export; 5/3/1 templates; plate-loading calculator. |
| Queue | PennyPlanner → **StashSensei** Budget | Survey **4,5** + **C5:** envelope or zero-based view with rollover; recurring-transaction detection; one portable CSV import/export with column mapping and preview; subscription list; **neutral paper-trading lessons** (fictional money, not advice). OFX import deferred to a later rebuild pass. |
| Queue | NoodleNudge → **MusingMug** Journal | Survey **1** + **C4:** "On this day" resurfacing; mood tags; private check-in with a clear not-a-diagnosis frame. |
| Queue | TrendTracker → **ChartChomp** Charts | Survey **6** + **C3** + hardware fold-in: canvas downsampling for large series; greyscale hatch patterns for print; stale badge on old logger imports; CSV or JSON sensor file import. |
| Queue | RecipeRolodex → **SpoonSpool** Recipes | **P-06 / STATUS hold:** rename and **frame-only polish** only (merge routine blocks feature work here). |
| Queue | WalkthroughWizard → **LevelLore** Game Guides | **P-06 / STATUS hold:** rename and **frame-only polish** only (same standing hold as SpoonSpool). |
| Queue | GearGuardian → **WidgetWhisperer** Care Guides | **C7** + hardware fold-in: offline emergency checklists; recurring maintenance schedules; read-only infrared cheat sheet (CC0 subset, licence checked). |
| Queue | DecisionDesk → **MullMatrix** Briefs | **C8:** canvas for connecting notes. |
| Queue | StepSleuth Step Counter | Hardware fold-in: offline track log, GPX export, bearing arrow, breadcrumb trail (iOS gesture for sensors). |
| Queue | ProjectPopQuiz Exams | **C6** deferred until governance ships vendored FSRS (**G3**); until then rebuild is polish and frame only. |

**BlipBridge Device Companion:** remains **one new app** for the apps stream (this section only); no fold into nine hub tiles.

### Held: needs hold lifted (P-06)

Standing **no-feature-work** hold on SpoonSpool and LevelLore (`docs/STATUS.md`). Fold these into the matching rebuild **only after** the owner lifts the hold; until then they stay ranked here, not in the ship column above.

| App (`current → approved`) | Ideas (source ids) | While hold stands |
| --- | --- | --- |
| RecipeRolodex → **SpoonSpool** Recipes | Survey **8:** cook mode (large type, step highlight, wake lock, per-step timers); servings scaler. | Rename + frame-only polish only. |
| WalkthroughWizard → **LevelLore** Game Guides | No survey row yet; any guide UX features from future harvests. | Rename + frame-only polish only. |

**New-app proposals** in the community table above stay with the **apps stream** for fit checks; they are not listed under dropped below.

### Dropped or deferred (one line)

| Item | Reason |
| --- | --- |
| FlexxFiles next-set suggestions | Overlaps **C2** program templates; one training path is enough for v1. |
| FlexxFiles per-exercise volume sparkline | Low daily value; charting belongs in **ChartChomp**. |
| MusingMug optional prompts | Overlaps **C4** check-in and mood tags. |
| MusingMug local trends | Nice-to-have; defer to v2 after core journal ships. |
| StashSensei OFX import at first rebuild | High effort; **C5** CSV path covers most imports first. |
| AmpAuditor Energy Audit battery-draw example | Explicitly low priority in hardware survey. |

### Forwarded to governance (hub and framework)

Governance stream owns the canonical list (rebuild plan row **#33**, hub or vault PRs after **#49**). Frame stream does not implement these inside app rebuilds:

| Id | Item |
| --- | --- |
| #3 | Hub per-app ready-offline badge, storage-used line, factory-reset link. |
| #5 | Builder inline-everything render check and asset-hash manifest. |
| G1 | Export or import all data as zip plus per-app "save a copy" export. |
| G2 | Sanitise user Markdown or HTML before render (innerHTML-scope companion). |
| #1, #2, #4, #6, #7, G3 | Course-engine pedagogy, FSRS queue, glossary, progress export (pedagogy hold and **#59**+ learning wave). |
| C9 | Single-file app conventions study (licence verify before reuse). |
| Frame patterns 1 to 5 | Transport abstraction, animated QR, optional sound transfer, action-bound confirmation, capability honesty (shared kit). |
| BlipBridge "Added ideas" framework bullets | Licence-boundary rule, vendor-lock size records, vault animated QR export, peer authenticated QR or sound exchange. |
| Pairing payload limits (all apps with sync) | Shared contract when device sync lands; not per-app one-offs. |

## Branch

Prepared on `cursor/frame-resource-survey-ideas-9808` (pushed, no PR).