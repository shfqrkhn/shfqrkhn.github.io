# Frame stream ideas (hold)

Queued from (a) a repeat survey of catalogued resources and (b) a gap pass over projects not yet catalogued. **Ideas only:** clean-room design and build; no copied code unless a ledger row is **adopt** or **adapt** with a permissive licence. Any library ships only as an **unmodified latest-stable pin** when the idea actually lands.

**No open PR** while twenty or more PRs are open (declared hotfixes excepted). Fold into a single-concern PR after the current frame queue (**#49**, **#47**, **#59**, pedagogy audit hold) unless the cap allows sooner.

**App rebuild ownership:** the frame stream owns clean-room rebuild of every existing app (including approved renames in `docs/rebuild/names.md`). Survey ideas below fold into the matching **rebuild PR**, not a net-new app PR unless the owner approves a proposal in the community table. Earlier coordinator-only new or absorbable items stay with the coordinator.

**Product rules (unchanged):** no hub search or filters; no background network; Tabler icons only; factory reset and isolated demo with guided tour per app.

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
| 8 | RecipeRolodex Recipes | **SpoonSpool** Recipes | SpoonSpool rename or structure PR (P-06) | Cook mode (large text, step highlight, wake lock, per-step timers); servings scaler. |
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
| Neutral paper-trading lessons | Learning | Course-engine patterns only; no live markets. |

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

Status: proposal, held. It enters the build queue only when fewer than 20 PRs are open, after a transport test on real devices has passed. Implementation owner at that point: the apps stream (a new app).

**What:** ONE new app in Home and Gear, not a suite. Three views: Remote (infrared button profiles, learn, send saved codes), Mesh (channels, messages, offline outbox, node list), Deck (read-only device status and a rooted file list). Everything else is backlog.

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
- Pairing QR carries the device key fingerprint, a single-use short-lived secret and the exact app origin; the phone pins the device key.
- Non-extractable phone keys; session keys in memory only; session-only pairing by default, "remember" is opt-in under a passphrase-derived key in app-scoped storage; factory reset wipes it.
- Transmit and destructive actions need a single-use approval bound to the exact action, pressed on the device.
- No terminal, file write or package install in the app. Deck is read-only within one rooted folder.
- Device answers browsers only for the exact paired origin, checks the Host header (blocks DNS rebinding), and its only unauthenticated route changes nothing.
- Pairing lockout is per QR secret, not global; pairing only while the device's Pair screen is open.
- The service worker caches the shell only; device data is never cached; exports exclude keys; no map tiles in v1; position sharing off by default.

**Device-side component:** a separate small MIT daemon with its own version and release, kept in a subfolder outside the Pages artifact and outside the hub and app budgets. Creating a new repository, publishing to a device store or buying hardware are owner-only and not part of this record.

**Order:** (1) throwaway transport spike on a real iPhone, a real Android phone and a real device (held branch, no PR; needs the owner's devices); (2) wait for the PR cap to clear; (3) one clean-room app PR (transport interface and simulated backend, shell and three views, tour and reset, QR/file/sound, hardening); (4) daemon as its own release later.

**Backlog:** infrared sweep (dual-use, device-confirmed), sensor lab with chart import, radio scanner view, NFC and sub-GHz lab, team map with offline tiles, notes sync, camera viewfinder, remote desktop view. **Excluded by default:** terminal, package install, recon and payload tooling.

**Facts checked 2 Dec 2026 (public docs):** Safari has no Local Network Access; Chrome 142+ prompts and then lifts mixed-content blocking for local requests; Web Bluetooth, Web NFC and wired Web Serial are Chromium-on-Android enhancements. Unverified until the spike: WebRTC over LAN on iPhone, sound transfer on iPhone, X25519 support in target browsers.

Candidate source rows are being added to the catalogue by RADAR as reference or study only.

## Branch

Prepared on `cursor/frame-resource-survey-ideas-9808` (pushed, no PR).