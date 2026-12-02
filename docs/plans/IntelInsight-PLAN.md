# IntelInsight Workbench plan

Status: implementation plan for a new Omnevum app. Date: 2026-12-01. This plan supersedes the v0.2.0 MPES for delivery. Safety limits in that draft stay in force. Target release: 1.0.0.

## Purpose

IntelInsight is a local-first workbench for open source research, defensive OSINT, evidence preservation, verification, analysis and reporting. The core workflow runs offline, with no account and no backend. Online lookups are optional, user started and disclosed.

Discover openly. Collect on purpose. Analyse on the device. Verify independently. Report with limits stated. **Defend** helps the user reduce their own data-broker exposure through manual checks and offline letters, never through automated profiling of others. Public access is not permission to collect or publish. The app does not promise anonymity, legal admissibility or forensic certainty.

Work with systems and repeatable operations, not a pile of links.

## Group, topic and why it is a new app

Hub group: AI and Tools. Registry topic: `ai`. Kind: `apps`. Form: `single` for MVP. Switch to `form: bundle` in 1.0 if PDF.js workers or WASM need sibling files.

Do not use topic `work`. That topic is not in a live hub group, so the tile would not appear in AI and Tools.

P-04 case: no current app is an investigative workbench. TrendTracker charts a user CSV. PromptPlayground is BYOK chat. SourceSifter (RepoRadar) is a FOSS catalogue. DecisionDesk is archived briefing notes. None hold cases, evidence hashes, graphs or reports. Folding this into those apps would hide the job.

Held apps (SpoonSpool, LevelLore) are out of scope.

## Registry entry

Use this entry when the app is added. Do not add it in the docs-only plans PR.

```json
{
  "id": "intelinsight",
  "title": "IntelInsight Workbench",
  "kind": "apps",
  "slug": "intelinsight-workbench",
  "source": "apps/APPS-TOOL-IntelInsight-v*.html",
  "topic": "ai",
  "blurb": "Research, verify and connect open evidence on this device.",
  "keywords": "osint research evidence verify graph timeline map hash report investigation",
  "icon": "intelinsight",
  "lazy": true,
  "private": false,
  "archived": false,
  "hue": 204,
  "tagline": "Private open-source research",
  "former_names": [],
  "aliases": []
}
```

Address: `/apps/intelinsight-workbench/`. Icon: one Tabler outline glyph, suggested `topology-star-3` or `chart-dots-3`, mapped in the icon set. No Phosphor. Title form is Pun plus Subject (N-04). First word `Intel` is unique on the roster.

Scaffold with the current CLI, then fix the registry fields above:

```sh
python builder/new_app.py apps intelinsight "IntelInsight" --topic ai --blurb "Research, verify and connect open evidence on this device."
```

## What was weak in v0.2.0

The draft was a careful specification, not a buildable product. It used Phosphor and topic `work`, both wrong for current Omnevum. Size rules were left blocked, so PDF, maps and search were deferred. Dependencies were a survey, not a chosen stack. Twenty-three subsystems and thirteen workspaces are sprawl in a static app. The twelve-phase roadmap delayed a useful core.

This plan keeps the ethical baseline, collapses the UX, commits to named libraries, and ships in three increments.

## Safety limits (non-negotiable)

Do not add: credential collection, exploit tooling, active network scanning, covert or automated personal profiling, doxxing, or indiscriminate scraping. Anything that touches a real person is a deliberate, manual, proportionate step with a purpose log entry. No proxy tricks to bypass CORS, CSP or site terms. No claim of anonymity. Automated flags stay suggestions until a person reviews them. Hashes prove byte identity, not truth or legal custody.

## Feature set by release

### MVP

- Three modes only: Tools, Case, Academy. One desktop layout (nav, workspace, inspector). One mobile workspace plus an accessible inspector. Command palette for actions. No thirteen named workspaces.
- Tools mode: text extract and compare, encodings, Unicode and confusables, URL and query parse, public-suffix domains, IPv4/IPv6/CIDR checks, time and time zone conversion, CSV/JSON/JSONL, SHA-256, hex and signatures, EXIF and image dimensions. Transfer a result into a case when asked.
- Case mode: question, scope, sources, evidence (blob or reference, media type, size, digest), observations, entities, relationships, notes, tags. Purpose log on any step about a person.
- Append-only custody log: time, action, record ids, SHA-256 of bytes where present, hash of the previous entry. Local only. Not a trusted timestamp.
- Local full-text and field search with MiniSearch over the open case.
- Export and restore a versioned JSON/ZIP package. Session-only mode. Storage failures are visible and recoverable.
- Static methodology shortlist (Berkeley Protocol, Verification Handbook, OSINT Framework, Bellingcat toolkit) as links the user opens. No background fetch.
- Offline shell, look control via `hub.prefs.v1`, home link, Update-ready toast from the shared worker, factory reset of this app's keys only.

### 1.0

- Graph of evidence-backed entities and links, Cytoscape.js, with a table alternative.
- Timeline with vis-timeline, original date strings and uncertainty preserved, with a table alternative.
- Map with Leaflet plus a small Natural Earth 110m land layer vendored for offline use. No live tile network in the core. User may open a point in OpenStreetMap in a new tab.
- PDF text and page extract with PDF.js. Imported PDFs are inert (no script, no external loads).
- Typed operation recipes (CyberChef-style, built-in ids only). Recorded intermediates. No eval of imported scripts.
- Claims, competing hypotheses, corroboration states, contradiction list, source-independence notes.
- Reports in Markdown, inert HTML and printed PDF. Redaction preview. Never overwrite originals.
- Query notebook: user-started lookups only. Wayback availability API (`https://archive.org/wayback/available?url=`), then a new-tab open of the snapshot. archive.today and reverse-image sites are launchers, not silent uploads.
- Compact FollowTheMoney-inspired types and optional STIX 2.1 subset export (indicator, observed-data, relationship). Explicit field map, no full enterprise ontology.
- **Defend mode** (defensive OSINT; see below). Ships as a fourth mode beside Tools, Case and Academy.
- A full accessibility pass (see tests). Soft size at or under 3 MB, or a written exception.

### Later

- Tesseract.js OCR only if the model plus app stay inside the 25 MB file ceiling and the 3 MB soft budget is justified or the asset is a documented lazy/bundle extra. Measure first.
- Inert WARC/WACZ import with warcio after the repo licence file is re-checked at pin time. Never execute captures. Do not vendor ReplayWeb.page (AGPL, service worker).
- C2PA local read, with trust limits stated.
- Optional BYOK or local-model assist through the PromptPlayground pattern: keys in the vault, never in URLs, listed `connect-src` hosts, user-started, summarise only text the user already holds. Not required for 1.0.
- SunCalc, selected Turf functions, QR decode (never auto-follow), OpenRefine-style clustering, BagIt packages.

## Defend (defensive OSINT)

Defend protects the **user's own** footprint. It does not search third parties, scrape brokers or profile other people. It adapts the **workflow ideas** from [gary23w/f-ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers) (MIT licence; credit in `THIRD-PARTY-NOTICES` and the in-app About panel). Implementation is **clean-room**: no Python from that repo ships in the page; only patterns (checklists, letters, triage rules) and a **vendored, dated JSON snapshot** of broker metadata. The California broker roster in that project is a **California public record**; cite the state's source and terms separately from the MIT code credit.

### 1. Self-exposure audit

Guided checklist: each step tells the user what to search for **about themselves**, opens nothing automatically, and offers an explicit control to open a search in a **new tab** (top-level navigation only, never `fetch`). The user records what they saw (found / not found / skipped) locally. No automation, no scraping, no background polling.

### 2. Opt-out letters

Pick a jurisdiction (PIPEDA for Canada outside Quebec, Quebec Law 25, CCPA/CPRA, GDPR/UK GDPR, plus others named in the snapshot). Generate deletion and opt-out letter text **offline** from the vendored broker snapshot. Update the snapshot on the app's release cycle (pin hash in `sources/intelinsight/defend/brokers.vendor.json`); **no** runtime download of broker lists. Send via `mailto:` or copy-to-clipboard only; the app never sends mail or posts forms.

California residents: surface the state's **Delete Request and Opt-out Platform (DROP)** as the official route, with a plain link the user opens in a new tab ([California Attorney General DROP](https://privacy.ca.gov/drop)).

### 3. Reply triage

User pastes a broker reply. Offline rule tables classify common excuses and draft a suggested follow-up the user may edit. Chase list with due dates and a static list of where to complain (regulator links open in a new tab).

### 4. Minimum data

Collect only **name, email, city, jurisdiction** for letter generation. Never street address, birthday, government ID, or photos. Store only under the `intelinsight` vault namespace and listed `exactKeys` (for example `omn.apps.intelinsight-workbench.defend.v1`). Never put defend fields in URLs, query strings, `mailto` bodies beyond what the user copies, or the service worker cache. Factory reset clears defend keys. Demo mode uses a **synthetic persona** only; demo never reads or writes live defend data (same isolation pattern as Case demo vault).

### 5. Vendored broker snapshot and size

Pin a trimmed snapshot derived from upstream `brokers.json`, `more_brokers.json` and `platforms.json` (upstream total about **512 KB** raw JSON on 2026-12-01; target **under 600 KB** minified embedded data before letters). Re-measure at each pin; if Defend pushes the published page over the **3 MB soft budget**, split the snapshot to a lazy sibling JSON loaded only when the user opens Defend (bundle `form` only if CSP allows). Do **not** vendor the upstream Python tool (142 KB+); it is a reference implementation only.

### Defend red-team (plan gates)

| Check | Expectation |
| --- | --- |
| Safety limits ("do not add") | Manual, user-started steps about **self** only; not covert profiling, scraping or third-party dossiers. Consistent with the purpose log for Case when the user links an audit step to a case. |
| Network on first open | Defend UI and letter drafts work offline; zero `connect-src` in MVP, unchanged for first paint. |
| CORS / proxy | No bypass helpers; broker sites and DROP open in a new tab only. |
| Worker cache | SW caches the app shell, not defend persona, replies, or chase notes. |
| PII in URLs | mailto uses user-edited body text; no encoded private fields in the app address bar. |

## Architecture

Reuse the hub kit, Tabler icons, look tokens, vault, storage-map, factory-reset module and service worker. Do not fork a second store or worker.

Logical parts share one validated store: shell, case records, operation registry, inspectors, graph/timeline/map views, search index, reports, interchange, academy (isolated state), **defend** (persona, audit log, letters, replies, chase list). Commands check scope and revision before commit. Background work is fenced to the case revision and dropped if stale.

Use native APIs first: Web Crypto, URL, Intl, TextEncoder, Canvas, Blob, IndexedDB, the shared vault. Workers only if CSP allows `blob:` or same-origin files (bundle form).

CSP: strict, hashed scripts, no `'unsafe-inline'` in `script-src`, no `connect-src *` or `https:`. MVP `connect-src` is `'none'` or `'self'` only. 1.0 may add `https://archive.org` for the availability API. Image and reverse-image launchers are top-level navigations, not fetches.

## Vendored dependencies

No runtime CDN. Pin a version, digest and SPDX notice at implementation. Sizes are planning figures; measure the bytes actually vendored.

| Library | Licence (verified) | Role | When | Size note |
| --- | --- | --- | --- | --- |
| MiniSearch | MIT, [github.com/lucaong/minisearch](https://github.com/lucaong/minisearch) | Case search | MVP | Small, typically tens of KB |
| exifr | MIT, [github.com/MikeKovarik/exifr](https://github.com/MikeKovarik/exifr) | Image metadata | MVP | Prefer the slim build |
| PapaParse | MIT, [github.com/mholt/PapaParse](https://github.com/mholt/PapaParse) | CSV | MVP | Typically ~20 KB min |
| fflate | MIT, [github.com/101arrowz/fflate](https://github.com/101arrowz/fflate) | Bounded ZIP | MVP | Small |
| tldts | MIT, [github.com/remusao/tldts](https://github.com/remusao/tldts), 7.6.x in 2026 | Public suffix | MVP | Small |
| ipaddr.js | MIT, [github.com/whitequark/ipaddr.js](https://github.com/whitequark/ipaddr.js) | IP and CIDR | MVP | Small |
| jsdiff | BSD-3-Clause, [github.com/kpdecker/jsdiff](https://github.com/kpdecker/jsdiff) | Text compare | MVP | Small |
| Defend broker snapshot | MIT data hygiene from [gary23w/f-ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers); **CA roster is a public record** (cite state terms, not only MIT) | Opt-out letters, jurisdiction lists | 1.0 | About **512 KB** upstream JSON; budget **under 600 KB** pinned; lazy-load if needed |
| Cytoscape.js | MIT, [github.com/cytoscape/cytoscape.js](https://github.com/cytoscape/cytoscape.js), 3.35.0 (2026-11-10) | Graph | 1.0 | About 400 KB min, no runtime deps |
| vis-timeline | Apache-2.0 OR MIT, [github.com/visjs/vis-timeline](https://github.com/visjs/vis-timeline) | Timeline | 1.0 | Measure; drop if a native table plus simple SVG covers the need |
| Leaflet | BSD-2-Clause, [github.com/Leaflet/Leaflet](https://github.com/Leaflet/Leaflet) | Map | 1.0 | About 150 KB plus CSS |
| Natural Earth 110m land | public domain cartography, [naturalearthdata.com](https://www.naturalearthdata.com/) | Offline outline | 1.0 | Keep the layer small |
| PDF.js | Apache-2.0, [github.com/mozilla/pdf.js](https://github.com/mozilla/pdf.js) | PDF extract | 1.0 | Worker plus build; Latin only; no huge cmap set |

Reuse in-tree FSRS only if Academy later needs spaced drills; do not vendor a second scheduler in MVP.

Rejected as runtime (keep as references or later only): MapLibre (heavier, tile-oriented), sigma/graphology (Cytoscape already covers analysis and view), Ajv (code generation vs CSP), Dexie (vault is enough), SQLite WASM (no demonstrated need), libphonenumber (person-search risk, little value), TiddlyWiki or CyberChef forks, SpiderFoot or Maltego clones, ReplayWeb.page (AGPL), Autopsy/FFmpeg/ImageMagick as shipped code (use as test oracles only).

## Data model and storage keys

Records share id, schema version, case id, created time and revision. Keep originals apart from derived views. Do not invent identity, ownership, location or exact instants.

Record types: Case, Question, Task, Gap, Source, Evidence, Observation, Entity, Identifier, Relationship, Event, Location, Claim, Hypothesis, Assessment, Finding, Recipe, Activity, Report, PurposeLog, CustodyLog.

Vault namespace: `intelinsight`. Prefer the shared IndexedDB vault for cases and blobs. OPFS only later, after qualification, for large blobs.

Declare every key in `sources/rebuild/storage-map.json` before first ship.

| Key or store | Map | Notes |
| --- | --- | --- |
| `omn.apps.intelinsight-workbench.v1` | `exactKeys` to `intelinsight` | Preferences, last case id, schema version |
| `omn.apps.intelinsight-workbench.defend.v1` | `exactKeys` to `intelinsight` | Defend persona (name, email, city, jurisdiction only), audit log, chase list |
| IndexedDB `OmnevumVault` ns `intelinsight` | already namespaced | Cases, indexes, logs |
| `IntelInsightDB` (only if a dedicated IDB is required) | `indexedDB` to `intelinsight` | Avoid if the vault suffices |

Factory reset for this app deletes those keys and the namespace. It must not clear `hub.prefs.v1` or other apps. Export and restore stay available before reset. Schema changes need a tested, lossless migration (P-09).

## Offline behaviour

MVP and 1.0 core work with the network off, including Tools, Case, search, graph, timeline, offline map outline, reports and Academy fixtures. Optional lookups fail clearly when offline. The shared worker caches the app package, not case data, not exports, not query results. An Update-ready toast appears when a new shell is ready. Do not cache private evidence in the worker.

## Privacy and threat model

Threats: malicious files, HTML, PDF, XML, ZIP, recipes and URLs; parser bugs; resource exhaustion; cross-origin leaks; stale tabs; accidental export; overconfident inference; same-origin reads by other Omnevum pages.

Controls: inert parsing, safe DOM (`textContent`), bounded decompress and regex, path-traversal rejection, revision fencing, session-only mode, redaction preview, no secrets in fixtures, no private data in URLs or link previews, purpose log, CSP, listed `connect-src` only.

Shared origin is not a security boundary. Do not store passphrases or case data where another page can read them in the clear. Optional passphrase-protected export may use the vault crypto pattern. Encryption of an export does not encrypt live memory.

External services (Wayback, OSM, reverse-image sites) can log IP and the queried URL. Say so in the UI before the user goes. Never auto-submit files to VirusTotal or similar.

## Accessibility

WCAG 2.2 AA. Keyboard and visible focus for every action. Semantic names on icon buttons. Graph, timeline and map have text or table alternatives. Status is not colour alone. Support zoom, reflow, reduced motion and contrast. Errors explain recovery and do not echo sensitive input. axe-core in CI must pass on Tools, Case and Report views.

## Test plan

- Unit: operation vectors (encode, URL, domain, IP, time, CSV, hash), recipe replay, custody log chain, schema validation, redaction, package round trip, migration, purpose log.
- Adversarial fixtures: oversized and malformed ZIP, PDF, HTML, SVG, CSV formula injection, prototype pollution, path traversal, stale-tab writes.
- Playwright: offline case from question to report, export and restore, factory reset of this namespace only, look preference, Update-ready hook does not drop data, no network on first open.
- Defend: offline letter generation from pinned snapshot; self-audit logging without network; demo persona isolation; pasted-reply triage without `connect-src`.
- axe-core on the main views in CI, plus a manual keyboard and screen-reader pass before 1.0.
- Network trace test: MVP starts with zero connect; 1.0 connects to archive.org only after a click.

## Acceptance criteria

- AC-1: A synthetic offline case can be planned, evidenced, searched, reported, exported and restored without a network.
- AC-2: Every storage key is in the storage-map and is covered by per-app factory reset, without clearing hub prefs.
- AC-3: SHA-256 and the custody log match known files; a broken chain is reported.
- AC-4: Imported HTML, PDF and ZIP cannot run script or load outside resources.
- AC-5: Steps about a person require a purpose log entry and stay manual.
- AC-6: Graph, timeline and map have non-visual alternatives and pass axe-core.
- AC-7: Published bytes stay under the 3 MB soft budget, or the PR records why and stays under the 25 MB file ceiling.
- AC-8: CSP, privacy, icon, copy and docs gates pass. No private data in URLs.
- AC-9: Academy uses isolated state and only synthetic fixtures.
- AC-10: Optional network features are off until the user starts them and sees the destination.
- AC-11: Defend stores at most name, email, city and jurisdiction; factory reset and demo isolation clear defend data; DROP and broker links are user-opened tabs only.

## Risks

- Heavy libraries can blow the 3 MB soft budget. Mitigate by measuring each pin and dropping vis-timeline or shrinking PDF.js assets first.
- PDF.js workers may force `form: bundle`. Plan that switch rather than weakening CSP.
- Public lookups leak IP and URLs to third parties. Disclose, never default-on.
- Users may over-trust hashes and graphs. Copy must state the limits.
- Same-origin apps can read unencrypted storage. Document it. Offer session-only and encrypted export.
- Catalogue links go stale. Show review dates. No background health pings.
- Defend broker snapshot goes stale. Pin dates in the UI; refresh on release only, never background fetch.
- Defend plus graph/PDF pins may exceed 3 MB. Measure after broker pin; lazy-load snapshot or defer Cytoscape if needed.

## Plan alignment notes

- **Modes:** MVP stays at three modes; **1.0 adds Defend** as a fourth mode (updates the earlier "three modes only" MVP bullet, not a contradiction for ship order).
- **Safety limits:** Defend is defensive self-OSINT, not forbidden "personal profiling" of others or indiscriminate scraping.
- **Privacy / threat model:** External broker sites and DROP still log IP and queries; disclose before any new-tab open (extends AC-10).
- **No conflict** with rejected Maltego-style clones or SpiderFoot: no automated broker querying ships in the app.