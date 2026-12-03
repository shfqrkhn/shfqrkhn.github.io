---
type: payload
status: active
version: 10.0.0
aliases: []
updated: 2026-12-02
description: "Omni Web-Apps: single-file apps, static sites and installable web apps; profiles, storage, hostile matrix, security, accessibility, performance, plus the product-specification and single-file profile"
---

# Omni: Web-Apps

Browser craft for anything that runs in a browser without a server the owner controls: single-file apps, static sites, installable web apps and ports of existing projects. It is the fallback craft and the acceptance floor when no adopted skill covers the browser side; an adopted skill is measured against it.

## Delivery profiles

| Profile | Shape | Pick it when |
|---|---|---|
| A | One deployed HTML file with all code, data and essential assets inside | It must open from a download, attachment or USB stick |
| B | One authored HTML (or minimal source) built into an installable PWA: HTML, manifest, service worker, icons | People return and want install and offline launch from a hosted address |
| C | Multi-file static PWA | Large WASM, 3D or media assets, localisation packs, worker scripts or code splitting would make one file hurt start-up, memory or update size |

List what must work offline, what may need a network, the largest data set and the target devices, then choose: B by default for an app people return to; A when "one file I can hand over" is the point; C when A or B cost more in cold start, memory or update size than C costs in files. One authored file is not one deployed file; call nothing an installable offline PWA until install and offline launch were observed. A file opened from disk and served over HTTPS differ (storage, workers, modules); test both when both are promised. Changing the profile later is a pivot carrying over only the goal, constraints, data shape, interfaces, rights and acceptance checks.

Default for an app or game when the request does not say, overridable by the owner: design for a phone held upright first, larger screens adapting from that layout; build a static app that free static hosting can serve, on a host the owner uses. Fix device, host and profile before the first build; write them in the frame.

Declare one runtime class for single-file apps:

- **Self-contained:** everything essential is inside; optional remote media or reads may fail safely and never break a declared journey.
- **Strict offline:** every declared journey works with the network off: no server, CDN, runtime fetch or hidden sibling file. A link the user chooses to follow departs from offline use; claim no zero egress for a session containing one. Strict offline wins whenever the user asks for fully offline operation.

## Single-file construction

- A complete HTML5 document with declared UTF-8, its own CSS and JavaScript, all core text and data, no required sibling files, inline SVG for original icons, responsive from phone to desktop. Source may be modular; ship one runtime file that works without the prompt, chat or source tree.
- Third-party code only for a real requirement, after licence, security and size review, bundled locally. No analytics, trackers, ads, beacons or hidden uploads without a stated need and informed consent.
- Plain tools first: semantic HTML, CSS and a small script cover most utilities, forms, dashboards and guides. Use a framework or engine only for demonstrated need, compare candidates at run time ("Volatile facts"), keep "no engine" as a candidate, and never combine two scene graphs, renderers, physics worlds or state systems.
- Games and simulations: one authoritative simulation owns state; rendering reads snapshots and never writes it; display size, refresh rate and input device never change outcomes. Menus, settings and errors stay HTML.
- Three-consumers rule: when several parts consume the same thing (screen, stored record, exported report; or rendered world, controlled body, contact rule), name one authoritative source, make every consumer read it, and test consumers against each other.
- A local-first app keeps its core in a worker behind a swappable storage interface and coordinates its tabs.
- A static file cannot give live multiplayer, hosted inference, payments, cloud sync or self-update. Build the safe local part, say what needs a real service, never fake it.

## Storage, import and export

General import, concurrency, media, export and integrity hazards: "Safety baseline", items 1 to 3, 6 and 8. Browser deltas:

- Persist only for real user value, never secrets (one exception: the owner-typed key in "Security and content policy"). Handle quota failure, blocked storage and eviction. Data, drafts included, leaves the device only on an explicit user act. Offer a user-initiated versioned export whenever loss would matter; name it the dependable copy.
- Shared helpers (core rule 7). A site whose pages keep state builds these once, tests them in the harness and uses them on every page: storage access that survives blocked storage and failing writes; one import validator driven by a schema (required fields, types, ranges, versions); a message helper that says saved only after the write is confirmed; an undo snapshot a repeated action cannot overwrite; date and money helpers. Taking over a site for more than a small job, moving repeated code into them is the first fix batch.
- After an adversarial import, check that object defaults are unchanged.
- Media preview: release object URLs. Never render imported HTML, SVG, XML or PDF as an active document.
- Keep a lossless machine-readable export; spreadsheet-facing CSV may alter values, so it is a second output. Never claim encryption, backup or recovery that was not built and tested.
- Exports offer privacy tiers, private fields opt-in, and carry a schema version. Import refuses a newer or unknown version and names both versions. A build that finds newer-schema data shows a screen offering raw export, then delete (enabled only after export), then restore.
- localStorage read-modify-write is not atomic across tabs, and a revision field alone does not fix it. Use an IndexedDB readwrite transaction or a single-writer or conflict protocol keeping both versions; else disclose it and offer export. Test interleaved tabs.
- Encrypted local records use a non-extractable key, a fresh nonce, a key-derivation cost looked up at build time and stored in the record, and the record id bound as authenticated data.
- Pasted-text ingestion is extractive only. Text identity: text is UTF-8 unless an interface demands otherwise; never normalise, transliterate, escape or drop meaningful characters for convenience; where encoding, case, locale, direction or look-alike characters could alter meaning or execution, check the interpreted result, not just the bytes.

## Hostile matrix

The browser classes of the core's "Hostile harness". Each row applies to every page that has what it covers, and runs in a real browser driver on the built site, in a fresh profile per case. Any uncaught exception, unhandled rejection or console error fails the case.

| Class | How to make it happen | Passes when |
|---|---|---|
| Blocked storage | An init script makes the `localStorage`, `sessionStorage` and `indexedDB` getters throw a security error | The page renders; each main action works in memory and the page says plainly that nothing is kept, or the action refuses with a message |
| Failed writes | An init script makes `setItem` and the IndexedDB `put` and `add` throw a quota error, at load and after data exists | The page says the change was not saved, shows no success message, and the stored and shown values stay as they were; a fallback to memory is allowed only if the page says the change is not kept |
| Import validation | From a valid export, for each field in turn: remove it, set it null, a wrong type, not a number, out of range; add duplicate ids, unknown keys and prototype keys; a newer and an unknown version; an empty, truncated and oversized file | Refused with a message that names the problem and leaves prior data intact, or accepted with the change shown; never a crash, hidden data or a silent rewrite. A newer or unknown version is always refused and both versions are named |
| Round trip | Seed realistic data, export, import into a fresh profile | Data, settings and look are identical after the lossless export; fields a chosen privacy tier leaves out are named by the page; every export that has an import is accepted by it |
| Boundary input | 0, negative, above the maximum, a non-number, empty, a decimal where whole numbers are meant, and typing over a value | 0 stays 0 where 0 is allowed; a refused value keeps the old value and says why; nothing is changed without a message |
| Calculation edges | Month ends, a leap day, midnight, a daylight-saving change, at least two time zones set through the browser's time-zone override, rounding at halves and at binary-fraction edges | The result matches an oracle written from the requirement, not from the code |
| Two tabs | Two pages in one profile: a stale write, delete against edit, import or wipe in one tab | No silent loss; the later write is refused, merged or both versions kept, and the other tab shows the change or warns |
| Destructive actions | Delete, clear and reset, each clicked once, twice fast, and with writes failing | Confirm or undo exists; a repeated click cannot destroy the undo copy; undo after a failed write says what it could not restore |
| Untrusted text | Markup and end tags in every typed field and every imported text field; content policy violations recorded | Shown as text; no script runs; no policy violation |
| Every control | Click every control at phone and desktop widths, under normal, blocked and failing storage; controls with an outward effect are clicked against a stub (navigation, download and print intercepted), and only those that cannot be stubbed (payment, sending) are listed NOT_RUN with the reason | No page error; no `NaN`, `undefined`, `Infinity`, `null` or `[object Object]` in visible text outside the user's own text and the page's prose; switching look or language keeps state and visible messages |
| Claims | Each message that says something was saved, restored, kept, copied or deleted | The effect is confirmed before the message shows |

At planning, each page's design says how it meets each row that applies. Build the generic sweep with the first page and run it on every page under the failure modes first, since it needs no page-specific data; then per-page scripts built from each page's inventory. Keep both as the project's regression suite. Every blocking fault found later, by anyone, adds a case to the page's own script; a class this table lacks is reported to the owner as a proposed new row.

## Security and content policy

Use the least capability that works: no network writes, no required account, no hidden requests, no string-to-code execution, no unsafe HTML insertion. Build DOM with safe APIs and `textContent`; encode for the exact context; never put untrusted text in inline code or event handlers.

- Embedded data: raw end tags (`</script>`, `</style>`, `</title>`, `</textarea>`) inside embedded text or JSON break out of their containers before any script runs. Escape `<` in embedded JSON and HTML-escape text containers, then parse as data. Regression-test malicious end tags, quotes and control characters in every container of the final file. A content policy does not repair broken-out markup.
- Links: validate schemes of imported URLs; no imported `javascript:` or unsafe `data:` navigation; no automatic navigation or form submission from imported content. Use a no-referrer policy and `rel="noopener noreferrer"`. Never put private state in URLs. Policy directives do not restrict ordinary links; test navigation separately.
- Content policy in a standalone file: a meta-tag policy governs only what follows it, and header-only directives (frame ancestry, sandbox, reporting) are ignored there. Claim only what was enforced and tested. Start closed (default source none, base-URI and form-action none), open only exact origins, prefer hashes for fixed inline code; a nonce written into static HTML repeats on every load and protects nothing. A policy exception (e.g. evaluation for a needed runtime) is recorded with its reason, never silent.
- A sanitiser that would create its own trusted-types policy is configured not to, and its output is wrapped in the app's policy.
- Everything in a shared file is readable: hidden UI, data attributes, base64, scripts, metadata. Never embed authenticated endpoints or personal data you are not cleared to distribute. If a feature needs a secret, build the client-safe part and state the dependency. Inspect the final bytes ("Secrets and private data", "Public release").
- Network: no confidential secret in the client; no no-cors or bypass workarounds; sensitive requests reject redirects. Content-supplied destinations and private, loopback or metadata addresses need separate qualification. Cleartext only for same-device loopback or a named local model endpoint.
- Owner-typed provider key, the one exception to "no confidential secret in the client": a browser app may accept a key the owner types for their own use, stored only on that device, with a plain warning and a clear button, never in exports, logs or the shipped build.
- DOM clobbering: never read security-relevant config from named window or document properties; sanitise or avoid untrusted `id` and `name`. A content policy is no defence.
- Cross-document messages: send with an explicit target origin; drop the bridge if no safe boundary exists. Where frame isolation of an active-document preview cannot be shown from a file, fail closed.

## Accessibility floor

Standard, claim limits, motion, flashing and input rules: "Safety baseline", item 9. Browser deltas:

- Landmarks and headings; keyboard-operable controls with visible, unobscured focus; contrast; reflow and zoom; labels; alt text; accessible errors and live updates.
- Touch targets: never below the applicable standard's minimum size, looked up at run time; 44 CSS pixels is the preferred default.
- Offer a way to stop non-essential motion, and put move up and down buttons beside drag.
- Compute timers from timestamps, not tick counts; a live region announces at start, at set intervals and at end, not every tick.

## Performance and resilience

- Set budgets before building (size, start-up, frame rate, memory) and measure on a representative low-end device, including memory at the largest declared data set.
- Animation, audio and simulation handle page visibility, `pagehide` and `pageshow`: pause or reconcile simulated time, with no background advancement, duplicate loops or catch-up bursts. A throttled frame does not prove a pause.
- Re-request a screen wake lock on each return to visibility and first tap; ignore failure.
- Design degraded states: remote media missing, offline, invalid import, unsupported API, storage failure, corrupt state, empty search. Each says what happened, why, and the smallest repair, and never blames the user; the first-open empty state is a working start (what this is, the one next action, sample content the user can clear).

## PWA rules

- Parts: linked manifest, same-origin service worker over a secure origin, icons at the declared sizes, an explicit scope.
- Manifest `id`, `start_url` and `scope` are relative and same-origin; `start_url` lies inside `scope`. A directory scope and the same path without a trailing slash differ.
- Build for the real deployed base path. A project site on a shared host lives under a sub-path, so links, imports, CSS URLs, fetches, manifest fields, worker scope and fallback routes must respect it. Without a proven rewrite strategy, use hash routing; a custom 404 page is not a rewrite.
- Register the real worker file by a literal local path, never from a data or blob URL.
- Cache a versioned shell. Name what works offline and what is online-only. Upgrades are transactional: an interrupted update never strands a half-new, half-old cache; clean old caches; migrate data; never lose user data. Test an upgrade from the previous release. Cache large optional packs only on demand, with consent.

## Porting an existing project

Convert the smallest justified portion; keep behaviour and data. A static host serves the front end only; trusted server code runs on a separately approved origin or not at all. Never promise a faithful, unlimited or zero-cost result, automatic conversion of a native, proprietary or server-bound program, equal performance or a changed licence.

1. **Input and authority.** Source path, an immutable revision, the licence, provenance of code and assets (a free code licence grants no rights to game or media assets; never bypass copy protection). Run no install scripts or unknown binaries without authority and isolation ("Untrusted content"). Without the source, deliver an assessment, not an invented port. Work on a copy.
2. **Inventory behaviour.** Flows, content, stores and schemas, import and export, accounts, payments, sync, multiplayer, third-party services, permissions, hardware, graphics, audio, background work, native APIs, bundle weight. Mark what must survive and what may become optional: list the predecessor's behaviours, mark each kept, changed or dropped with a reason, and check "no less robust than before" against that list.
3. **Classify each feature** (conversion feasibility): DIRECT STATIC (a browser build); MINOR ADAPTATION (routing, storage, paths, worker URLs, a shim); WEB PORT (engine export, native code to WASM); EMULATION (lawful, supported, rights verified); SIGNIFICANT REDESIGN (server, desktop-only or privileged execution); NOT FEASIBLE WITHIN CONSTRAINTS (unlicensed assets, copy protection, secret-bearing server with no alternative, inaccessible hardware, no parity). Name blockers; never silently drop a core feature. If no faithful port exists, keep the original and offer an independently specified alternative with parity gaps stated.
4. **Pick the route** by the order in Shop ("Order"), against doing nothing and a clean-sheet build; prefer a proven export to speculative translation.
5. **Where to look first.** Web apps: existing build, runtime requests, base path; move domain logic into the browser. Native and engine projects: WASM or the official web export. Interpreted-language apps: an in-browser runtime or a selective port. Desktop and mobile apps: keep portable logic, replace the native layer with web APIs or an external backend. Old games without source: rights, then a lawful emulator. AI or media apps: browser inference. Typical blockers: server-only rendering, secrets, payments, native extensions, OS-only APIs, threads needing isolation headers, plugins, asset size.
6. **Implement the minimum delta.** Wrap existing code in an adapter; keep refactors out of compatibility fixes. Put platform services (storage, auth, network, files, sockets, media, GPU) behind small testable interfaces with capability detection and a stated fallback. Keep original source, provenance and regression fixtures; pin dependencies; package as a single file last.
7. **Was, becomes, why.** A table of each server behaviour, its static replacement and the reason, shown in the app and the README, each row with a test.
8. **Hand-off packet.** Route class and blockers; parity and gaps; architecture (storage, backend, origins, secret boundaries, dated service limits, fallback); build targets; evidence with `NOT_RUN` shown; release controls (owner approval, rollback, backup restore); requirement-to-test map.

- Before a full or game build, prove one vertical slice in a single HTML file opened from disk (startup, scene, input, audio unlock, physics, media or WASM or worker, export, import, error path) and record a keep-or-kill call.
- Comparing engines: hard gates before ranking, identical slice tasks, budgets and kill criteria declared in advance, no invented weighted scores.
- Reviving a dormant system: restore a working baseline and record observed behaviour on the riskiest journeys; move one capability slice at a time with the old system serving and a named rollback; retire a slice only after parity and data reconciliation.
- Graphics ports: test GPU feature detection, fallback and target-browser support before claiming the port works.

## Free hosting and free services

Free tiers are conditional, change, may need payment details, and may pause or delete. Create accounts, enable billing, provision resources or upload user data only under specific authority ("Owner acts"). A trial or credit is not a free tier.

Selection, at decision time and again before launch:

1. Write each service's job. Prefer none (local storage with export covers many personal tools); add one only for a documented need (sharing, sync, a secret-bearing call, realtime rooms).
2. Find candidates from current sources, not memory (kinds: static host, managed database with auth, function host, realtime coordinator, bot-challenge service).
3. Drop those failing the capability and trust need. For the rest read the official pages: quotas, card requirement, inactivity pausing, behaviour at exhaustion (denied, throttled or billed), backups, region, terms, export and deletion.
4. Model load (users, peak concurrency, requests, bytes, storage growth, message rate, egress, abuse amplification, reserve margin); label projections.
5. Rank eligible candidates by capability and trust, enforceable no-spend behaviour, privacy, exportability and exhaustion mode, not advertised quota. Costs that cannot be bounded, or required billing, mean NOT guaranteed free.
6. Test a paused project, exhausted quota and denied request. Keep a non-destructive failure path and a user-owned backup.

Static hosts offer no server code, server-side sign-in, private API tokens or secret storage, and many cannot set response headers; meta-tag policies are partial, so test what the host allows. Without headers there is no cross-origin isolation (needed for threaded WASM): use a single-threaded fallback or another host and record the deviation. Check content restrictions and size and bandwidth limits for large assets. Hosted AI inference is not presumed free, private or permanent.

Free public services: call only on a user action, at a polite rate (about one request a second unless the service says otherwise), with a generic client name, caching and bounded retries, and fill only empty fields.

## Backends and multiplayer without a paid server

Cross-origin rules decide which pages may read a response; they are not authentication. A key meant to be public is not authorisation.

Take the lowest rung that meets the need: (1) one person's data: local storage, versioned export, tested restore; (2) several devices: local-first writes, an explicit sync protocol, conflict handling, a managed database with row-level rules if needed; (3) shared records or accounts: an external API or database with enforced per-user policies; (4) a small privileged call or webhook: one narrow external function holding the secret, with quotas and rate limits; (5) presence, chat, turn-based rooms: polling or low-rate realtime with durable room state, a stateful coordinator per room if needed; (6) fast authoritative multiplayer: server-owned room state validating every action, a funded game server if free limits cannot honestly serve it (peer-to-peer needs signalling and may need paid relays); (7) heavy video or AI compute: client inference if workable, else explicitly approved compute.

- Authenticate every state-changing action. Enforce authorisation and tenant isolation in the data layer, with negative tests for anonymous, user A, user B and admin. Secret keys stay server-side.
- Validate message schema and size, rate-limit, reject unknown room and actor IDs, bind messages to membership, block replay, handle reconnect and version mismatch. Set CORS, origin checks and throttling before launch; a challenge widget is not authorisation. A path prefix isolates nothing; use separate origins.
- Multiplayer: choose authoritative or peer-hosted trust deliberately (cheat resistance is a server decision). Define admission, presence, reconnect, ordering, idempotency. Test two real clients, dropped and reordered messages, version mismatch. Estimate peak users and bandwidth against current quotas with margin.
- Specify account deletion, export, retention, telemetry and remote access early.
- OAuth callback and redirect URLs match the deployed origin and sub-path.

## Publication safety

Publishing follows the core ("Public release", "Owner acts"). Web additions:

- Publish from a positive allowlist of files. Leave out caches, archive files, source maps, test corpora, private docs, environment files, certificates and raw exports.
- After every material change, inspect the final package, the bytes served and the worker precache list.
- Synthetic test data stays recognisably synthetic; rights chains, logs and account state stay out of the public bundle.
- A prepared deployment workflow stays disabled until the owner enables it.

## Specification and test integrity

Follow core rule 7 through the specification and test-first skills adopted for the work, or the fallback practice in Lifecycle ("Fallback"). Web additions: turn each applicable item of "Safety baseline" into an acceptance test, and run "Hostile matrix" on every page (a small job runs the rows its change can affect, and its report says BROWSER_VERIFIED is capped to those rows); every user-facing job has at least one end-to-end test that drives the interface; reserve holdouts before tuning (a used holdout is spent); pull requests build and test, never deploy; a publish command is a dry run by default and afterwards verifies that the live result matches the build.

## Autonomous lifecycle

External effects follow the core ("Owner acts", including the check at the moment of effect). The stages are those of Lifecycle ("Stage map"). Web exit tests, each with the stage it belongs to:

| Checkpoint (stage) | Web exit test |
|---|---|
| Specify (2 Specify) | Host, base path, backend assumptions, device personas, budgets and recovery each have an acceptance check |
| Test first (4 Build) | Offline, backend, multiplayer fault and negative tenant tests exist, with oracles from requirements |
| Harden (6 Harden) | Origin isolation, import sanitising and authorisation done; unresolved critical risk blocks external use |
| Prove in browsers (6 Harden) | Production build, sub-path staging, each major engine on desktop and phone plus the real target devices, low memory, slow network, live lookups failing gracefully offline with stale data dated; unrun mandatory checks block a release claim |
| Converge (7 Release) | Per the core ("Independent passes"); the key covers source revision, requirements, dependency lock, build configuration, target profile and base path, backend version, test IDs, artifact hash |
| Release candidate (7 Release) | Immutable digests, rollback rehearsal, secret scan, dependency and licence inventory, source-revision and asset-rights record |
| Operate (8 Operate) | Health checks, quota alerts, backups, privacy-safe issue reporting, reviewed fork update pull requests, periodic advisory review; no unattended merge, redeploy or data collection |
| Improve or retire (8 Operate, 9 Retire) | Re-shop when support, cost or fork drift changes; export user data; redirect the old address |

Keep the resumption record off the target and credential-free; recheck live preconditions on resume.

## Verification

Claim one delivery class ("Delivery classes"); for a web app RUN_VERIFIED is earned as BROWSER_VERIFIED below. A passing build is not browser, device or hosting success.

| Class | Evidence a web app needs |
|---|---|
| PROTOTYPE | Built, not fully checked; state what was and was not looked at. |
| STATIC_CHECKED | Final candidate inspected: complete document, unique IDs, embedded data parses, script syntax checks, no placeholder text, sound manifest and worker for PWAs, final-byte confidentiality review, and every local file the page names present with the exact letter case (for an offline app, no remote load). Check each with a tool shopped for the job (a link checker, a markup validator, a secret scanner; Catalogue, "Leads by stage") or with a parser (an HTML parser for the closing tags and IDs, a JSON parser for data, the runtime's syntax-check mode for scripts), or mark it NOT_RUN: an unrun check on this list keeps the class at PROTOTYPE. No browser run. |
| BROWSER_VERIFIED | Declared journeys, including failure paths, run in named real browsers and sizes on the final packaged artifact (from disk for single-file apps; from a staging sub-path over a secure origin for PWAs). Console free of unexplained errors, accessibility scan plus a manual keyboard pass, phone and desktop layouts inspected, and "Hostile matrix" run on every page with its coverage table. Unrun items `NOT_RUN`. |
| RELEASE_QUALIFIED | The core's bar, with BROWSER_VERIFIED for every applicable check below, rights and notices cleared, rollback and backup restore recorded. |

Applicable checks for BROWSER_VERIFIED and above (others `NOT_RUN` as out of scope, with the reason; unrun mandatory ones `NOT_RUN`):

- parity with the original or specification; save, export, import, migration, corruption and restore; reproducible clean build; sub-path resolution of every asset;
- PWA: install online, go offline, cold launch; update and interrupted update; stale-cache recovery without data loss; fresh profile; installability checked in a browser test, since audit tools change their categories;
- single-file: network-off trace showing no request; final HTML inspected for external references;
- security: authorisation and tenant isolation, input validation, secret boundary, dependency advisories, parser-breakout and navigation tests, content policy as enforced;
- accessibility, performance against budget, memory on small devices; streaming responses tested against a local streaming server;
- backend and multiplayer: outage, reconnect, rate limits, quota exhaustion, permissions, ordering, desync, abuse, with two real clients.

Keep one verify gate, plus a separate proof run against a static server that behaves like the real host, with a report, screenshots, audit floors and a contrast self-test covering every stylesheet.

Rollback rehearsal: on a clean profile install the previous version with sample data and export; upgrade and add a record; serve the previous version again and restore the old export. Tell the user data entered after an upgrade is lost on rollback when the schema changed.

Request blocking, offline emulation or a headless run alone does not prove zero egress; if promised, observe real outgoing traffic and control service workers that hide requests. Never fabricate a screenshot, device result, CI log or approval. Agents test with synthetic fixtures and isolated storage, never real owner data or production credentials; owner device checks default to synthetic or read-only data. Deliver the artifact, not its source pasted into chat.

## Safety baseline

Each item applies wherever the product has what it covers. An unmet item caps the artifact's claim; it never justifies refusing or stopping. Capping never lifts the core's "Public release" block: a known security failure still blocks a release.

1. **Imports.** Check type and size before decoding; bound input and its expansion inside the read. Hash only size-checked content. Skips are visible. Rebuild rows from validated fields only. Reject prototype-polluting keys and keep lookups in a map or behind an own-property check, since values used as keys can reach inherited members. Validate fully, then commit, so failure leaves prior state intact. Render a damaged row as damaged rather than crash.
2. **Concurrency.** A late async result changes output only if it still matches the current input and revision. Use transactions, version-conditional writes, fencing or one writer. Keep both sides of a conflict.
3. **Media.** Cap pixels, dimensions and frames before costly decoding; call a preview ready only after decode.
4. **Active content.** Guard parser boundaries before code runs. A local address does not make attacker-supplied markup or documents safe to frame. Never give one frame both script and same-origin rights over untrusted content.
5. **Messages.** Cross-window or cross-process messages are untrusted: verify sender and exact origin, then shape, size, revision and allowed effect. An opaque origin proves nothing.
6. **Policy, export, print.** Start with the strictest content policy. Inspect the final packaged bytes ("Public release"). Defuse CSV formula injection.
7. **Time and numbers.** Keep dates, local clock times, zoned instants and durations apart; flag daylight-saving gaps and overlaps. Money is exact, in integer minor units, currency stated.
8. **Data integrity.** Preserve identity, formulas, validation, named ranges, units, dates, names, precision. Blank, unknown, zero and not applicable differ. Store corrections beside originals. Persist locally in layers with an explicit fallback; the user's export is the safe copy. Migrate old data, never reinterpret it. A reader accepts everything an equal-version writer writes. Layered settings record which layer supplied each value. Surface concurrent edits. A backup counts only after a successful restore into staging.
9. **Accessibility.** Meet level AA of the current published accessibility standard, looked up at run time. Claim only the version and scope tested; consequential claims need real content and assistive-technology testing; a scanner alone proves nothing. No flashing above threshold; respect reduced motion; nothing essential only by hover, drag, timing, colour or animation. Assert per route, at the narrowest width, that nothing overflows sideways.
10. **Async operations.** Recheck cancellation at each commit point and the enabling condition after each wait; read settings when acting, not when queued; add and remove by identity, not position; every operation ends in exactly one terminal outcome.
11. **Visible failure.** Never silently repair or drop data. Every command has a failure path the user can see; surface a failure at every boundary. A destructive operation reports what it could not do. Collect every background job's exit status. Persist only what the loader can read back.

## Appendix A: Product specification and single-file profile

Carried from the product-specification and single-file profiles (sections 13 and 14). MPES is defined in 13.6.

## 13. Profile: product specification

### 13.1 Required structure - 12 sections
A specification is one standalone, versioned contract for one product. It is complete when a fresh worker, given only it, the permitted runtime and the inputs it names, can build and verify the product without inventing product meaning.
1. Identity and control: name, version, owner, status, authority under which it is built.
2. Mission and experience: problem, audience, job to be done, experience principles.
3. Requirements: uniquely numbered; each linked to an observable acceptance check (its oracle) that can pass or fail.
4. Design: user experience, information architecture, interaction contract.
5. Architecture and alternatives: chosen shape, alternatives considered, why rejected.
6. Data and interfaces: schemas with exact field names, data flow, persistence, interface contracts.
7. Production pipeline: how assets, content and builds are produced and checked.
8. Execution plan: small test-ready packets in s.11.1 form, dependency order.
9. Acceptance and quality: acceptance conditions, s.10 gates, definition of done.
10. Release and operations: distribution, support, update, incident handling.
11. Execution and continuity evidence: what is built, tested and accepted, with its limits.
12. Reconstruction contract: needs, decisions, assumptions and gates, enough to rebuild intent without the original conversation.

It also states: an execution-authorisation table (what the s.3.7 grant covers; what needs fresh authority; what the owner or host forbids), a product-specific definition of done, exact acceptance conditions, and the first authorised packet. "Specification" is a role, not an acronym; completeness is proven by 13.2, not by a label.

### 13.2 Cold-agent test
Passes only if a fresh worker with nothing else can: identify the earliest authorised packet; produce a failing oracle for it; build the minimal verified slice; recover from an interruption mid-packet. On failure amend the specification, record the exact gap, fill it by runtime research or stated best judgement, and proceed. A gap caps the claim (s.8.6), never stops the work; meaning filled by judgement is labelled judgement.

### 13.3 Hazard analysis
Include only hazards that apply, drawn from s.9, each translated into a test in the product's acceptance set. A hazard listed without a test is not discharged.

### 13.4 When a specification is required
For any product built, handed over or maintained by more than one worker or session. A one-off artifact with no continuing life needs only s.6 and its profile. A consolidation (s.16) that yields a product proposal needs a specification only when a clean-sheet alternative is justified as materially better on the s.6.3 comparison; otherwise record the narrow repair.

### 13.5 Specification-driven discipline for autonomous building
- The specification is the source of truth for meaning, the code for behaviour; on divergence one has a defect: resolve explicitly and version whichever changes. Generated code never quietly redefines the product.
- Traceability is complete or reported incomplete: requirement -> oracle -> packet -> passing evidence -> release. Code with no requirement is scope creep or a missing entry; a requirement with no evidence is an unverified claim.
- An accepted specification is never edited silently: a change is a new version with a stated delta, and every generated artifact records the specification version it was built from.
- Test-driven development is the control system: no packet is green on a builder's assertion; a test written after the fact to match the code proves only that the code matches itself.
- Test adequacy is checked. Before integration show each test can fail for the right reason (seen red for the correct cause, s.6.5) and, at the adversarial challenge, probe suite sensitivity by the strongest practical method discovered under s.17 for the stack (seeded faults or mutation of the changed code, property or randomised cases for input-heavy logic, boundary and failure-path cases from the oracle; randomised cases record and replay their seed). Probe-added tests are new oracle items; one revealing a missing requirement is adopted by a new specification version, re-entering at red; a mutant shown behaviour-equivalent is recorded and is not an oracle gap. Report adequacy evidence beside the pass result; an unprobed suite caps the claim resting on it (s.8.6). Order and timing dependence is removed, not retried: a flaky check is a defect in the check or a race in the product, is fixed, and is never a pass (s.7.1); a retry is a labelled stopgap with a tracked fix. A test is never weakened, skipped, deleted or loosened to turn a packet green; it changes only to repair it without reducing strictness (recorded as a repair) or when its requirement changes, by a new specification version.
- Oracle independence: the oracle is stated in the specification before the code exists and is read-only from the green step within its packet. A wrong oracle is corrected by reconciling the specification (new version, recorded defect and change); that is a repair, not a weakening. Where a requirement cannot be judged in advance (exploratory or felt quality) its oracle is the recorded use test of s.6.6 stage 5b, stated as such. A builder who wrote both test and code is bound by s.8.5 isolation for any verification claim.
- Autonomous loop control: an unattended loop keeps in the work record the owner's budget or host limit (else the s.3.7 default) with token use reported; a wall-clock and iteration checkpoint per packet; an isolated working copy with restorable checkpoint per packet; a log of every effect (STOP, s.3.4, is the kill switch; tool and network scope per s.5). Context is reset or reduced between packets from the record alone (s.11.6). Checkpoints are reporting only, never stopping rules (s.1, s.8.6). A route change happens when s.8.6 step 3 applies (change hypothesis, re-discover under s.4.7, or resume from the record with fresh context); work continues to the peak, never silently, never by weakening a check or narrowing the claim except by capping it; independent packets continue. A limit that resets suspends the packet, resumed from the record when capacity returns. Only STOP or a non-resetting owner/host limit ends the work; keep the continuation record (s.11.6) current at every packet so that, as such a limit nears, the last frozen candidate is delivered at its capped claim with the failure recorded.
- Generated code, dependencies and assets are untrusted until checked (s.5, s.9.1): a model-proposed dependency name is confirmed to exist in its maintainer's channel and to be the intended project before adoption (names may be nonexistent or hostile); unconfirmable means not adopted as a method choice or the claim capped, never withholding a host-offered capability (s.17, s.2). Pin adopted dependencies and check provenance; the dependency list with licences and provenance is part of the release-candidate gate (s.10 gate 7). Secrets stay out of code and logs; security checks run on the built artifact, not only the source.
- Continuous integration is the executable gate: where a runner exists the s.10 gate (kernel section 7.2) runs on every integrated packet from a clean checkout; otherwise the same sequence runs locally from a clean checkout, labelled as such (s.7.2). One command set, identical locally and in the runner, on a pinned toolchain; a packet never edits the gate or its thresholds to pass; a threshold changes only by a new specification version.

### 13.6 Explicit PROJECT mode - MPES and Codebase
Only when a concrete project is in scope and the owner selects PROJECT, create or update two complete Markdown documents in its docs folder: a code-free **MPES** (Minimum Product Engineering Specification, the specification role of this profile) and a **Codebase** (the s.11.7 reconstruction role). Both are mandatory in this mode; ordinary work keeps s.13.4 and s.11.7's optional carrier; invoking only MPES or Codebase requests only that artifact; cleanup stays separately requested and authorised (s.11.7). The MPES alone lets a qualified implementer reconstruct the intended product: mission, scope, architecture, interfaces, material requirements, security, privacy, rights, authority, state, tests, validation, operation, recovery, acceptance. Apply 13.1-13.5, honour higher instructions and verified constraints, keep it current, distinguish intended meaning from observed as-built behaviour, and keep its account of behaviour consistent with the Codebase; suspected defects are proposed changes, never silent changes. An Omni release is not a required product input: carry applicable duties natively (s.11.5). Record s.10's first-time-user and update requirements (with the fixed-deliverable exceptions) in acceptance criteria and the cold-run result as evidence. Tool selection follows s.17 from required outcomes, native capabilities and project constraints; any catalogue is only a dated seed, the shortlist qualified under s.6.3 and s.15.

## 14. Profile: single-file and browser applications

### 14.1 The one-file contract
The distributed runtime is exactly one browser-openable HTML file with all essential content, code and data and no required sibling files (source may be modular in development; verification evidence stays with project records). Declare one runtime class: **SELF_CONTAINED** (complete in itself; optional non-essential remote media may fail safely without breaking any declared journey) or **STRICT_OFFLINE** (every declared journey works from the local filesystem with networking disabled: no server, CDN, asset fetch or runtime egress; a labelled link the user chooses to activate is a departure from offline operation, not an offline journey). Unless s.8.3 prescribes `THE END`, return only the file plus the summary outcome (s.8.6 step 5 for ASSURED, else s.7.3), the delivery class, what s.3.8 lists as presented, required disclosures and, after re-convergence, the s.8.3 delta and evidence reference, unless more is explicitly requested.

### 14.2 Quality rules inside the file
- Apply s.9 to imports, persistence, messaging, exports; test the packaged file as distributed, opened from the filesystem, not only a served preview.
- Make the primary journey obvious, reversible choices cheap, consequential choices state consequences before commitment; the first-time-user standard (s.10) applies.
- Anti-slop (s.10) in full: a deliberate visual system (type, spacing, colour, motion chosen for this audience and content); art-direct empty, loading, error and success states.
- Performance budgets (s.10) on a representative device: fast first paint from the local file, no layout shift moving controls, bounded memory at the largest declared dataset.
- Persist locally with validate-then-commit (s.9.1), preserve conflicts (s.9.2); export and restore work end to end; restore is proven by restoring, not by producing a file.
- Exactly one delivery class (PROTOTYPE, STATIC_CHECKED, BROWSER_VERIFIED, RELEASE_QUALIFIED) as the kernel defines, never stronger than the evidence.
- Data-heavy files add: (a) state the artifact's own save/export route as the dependable copy (a browser page-save is not the save workflow); (b) catalogue/data updates arrive as validated data, preview affected records, apply only on explicit apply, and a failed validation changes nothing; (c) test search/filter/sort matching including missing values, always labelled, never silently a pass or a fail; (d) embedded media and data carry a declared total-weight budget and its cost to loading, saving and sharing.

### 14.3 Games and interactive artifacts inside one file
One authoritative simulation is the single source of geometry and state; rendering reads snapshots read-only; interpolation and effects never write gameplay state; display size, aspect, refresh rate and input device never change simulation outcomes (see core Part 6 section 18.1). **Three-consumers rule:** wherever several parts consume the same thing (game: rendered world, controlled body and rules judging contact/success; application: screen, stored record, reported result), name the single authoritative source, make every consumer read from it, and test consumers against each other, not only against the source. The characteristic failure is consumers drifting apart. The real-use test (s.6.6 stage 5b) catches it, and a mismatch is never repaired by adjusting only the consumer noticed first.
