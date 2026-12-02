# Rebuild plan

Last updated: 2026-12-02. Source of truth for staging the installable shell, shared vault, and per-app packages while the public site keeps working.

## Goal

Turn the static hub into one installable shell plus packaged apps. Each app keeps its public address. Offline use, strict Content-Security-Policy, and WCAG 2.2 AA stay mandatory.

## Size budgets

Loose targets for design and phone performance. **Enforced gates** only warn from 50 MB per published file and fail hard at 100 MB (GitHub Pages). Hub, app, and 25 MB targets are guidelines: `check_pages.py` prints warnings when a page exceeds them but does not fail the build.

| Target | Guideline | Enforced gate |
| --- | --- | --- |
| Hub HTML | 300 KB | warn only (`check_pages.py`) |
| App or group page | 3 MB | warn only (worker `big` marks exceptions) |
| Single shipped file | 25 MB | none (guideline in docs) |
| Any file under `site/` | 50 MB | warn (`check_site.py`) |
| Any file under `site/` | 100 MB | hard fail (`check_site.py`) |
| Whole site | 900 MB | warn at 900 MB, hard fail at 1 GB (`check_site.py`) |

## Architecture summary

| Layer | Deliverable | User-visible change |
| --- | --- | --- |
| Shell | Manifest per app, shared services, **plain web components** (no SPA framework), optional sandboxed frame | None until Phase 6 |
| Vault | One IndexedDB database, namespaces per app, OPFS for large blobs later; **passphrase encryption** is a dedicated phase (WebCrypto PBKDF2 plus AES-GCM) | Export and import on the hub first (preview flag) |
| Worker | Versioned caches per app, shell hash, stale shell drop when complete | **Update ready** toast (D-05); release applies on the **next cold launch**; optional in-tab reload only when a session blocks auto-apply |
| Device sync | Serverless **QR or WebRTC** data channels on LAN; **no third-party signalling** (no PeerJS cloud or paid relay) | AuctionAcademy QR lobby; AST-RIX-style rooms in Phase 5 |
| Design | `ui.css`, rebuild tokens, anti-slop gate; **Tabler** icons on the hub, app by app elsewhere | Gradual, app by app |
| Courses | Knowledge Distiller engine plus data packages | No meaning changes to lessons |

Shell scripts ship in the worker shell cache. Phase 6 **scope** is recorded (2026-12-01, W-05); work **does not start** until Phases 1 through 5 are merged to `main` and verified. **Cutover is not owner-gated:** the default hub goes live automatically once every Phase 6 gate passes (no ping or post-gate approval).

## Display groups (unchanged semantics)

Hub rows stay in four groups. Registry `topic` maps as today in `builder/build.py`:

| Group id | Title | Topics |
| --- | --- | --- |
| health-habits | Health and Habits | health, food |
| home-gear | Home and Gear | home, money, games |
| ai-tools | AI and Tools | ai |
| learning | Learning | learning |

Work and travel topics only appear inside archived rows or future content. No new hub search, filters, or fifth group.

## App inventory (36 live pages)

Each row is one shipped HTML app. Slug is the address folder name. Rebuild `group` comes from the topic map above.

| Id | Title | Route kind | Group | Migration notes |
| --- | --- | --- | --- | --- |
| noodle-nudge | NoodleNudge Journal | apps | health-habits | IndexedDB plus local keys `nn.*` |
| humhaven-radio | HumHaven Radio | apps | health-habits | Prefix `humhaven:` keys |
| done-depot | TickleTodo Tasks | apps | health-habits | localStorage task data |
| strength-tracker | FlexxFiles Workout Log | apps | health-habits | IndexedDB `strength_tracker_v2` |
| stepsleuth-steps | StepSleuth Step Counter | tools | health-habits | Archived; storage only |
| apex-egg-salad | RecipeRolodex Recipes | recipes | health-habits | Content on hold; structure only |
| frugal-ferret | PennyPlanner Budget | apps | home-gear | IndexedDB `FrugalFerretDB`, legacy `nFireDB` |
| gear-guardian | GearGuardian Care | guides | home-gear | localStorage |
| canadian-eco-garden | SproutScheduler Planting Calendar | guides | home-gear | localStorage |
| codex-ludus | MeepleMentor Board Game Guides | games | home-gear | localStorage |
| fifa-wc-sim | WorldCupWizard Predictions | games | home-gear | Archived; `wc26_data` |
| rog-game-finder | HandheldHunter PC Games | references | home-gear | Archived |
| build-boss | BuildBoss Workstation | guides | home-gear | Archived |
| ts-dash | TrendTracker Charts | tools | ai-tools | Dexie, uPlot, PapaParse |
| modeltab | PromptPlayground AI Chat | tools | ai-tools | Vault crypto, wide connect-src |
| pmquiz | ProjectPopQuiz Exams | courses | learning | FSRS, large question bank |
| youtube-subscriptions | StreamScholar YouTube Channels | references | learning | Link catalogue |
| hades-eris-protocol | WalkthroughWizard Game Guides | guides | learning | Content on hold; structure only |
| blueprint-buddy | BlueprintBuddy Systems Design Lab | courses | learning | KD reader plus lazy game extra |
| balance-buddy | BalanceBuddy Accounting | courses | learning | KD reader |
| cash-crunch | CashCrunch Accounting | courses | learning | KD reader |
| config-compass | ConfigCompass Change | courses | learning | KD reader |
| deal-dojo | DealDojo Negotiation | courses | learning | KD reader |
| debt-dial | DebtDial Capital | courses | learning | KD reader |
| global-gambit | GlobalGambit Strategy | courses | learning | KD reader |
| lead-lantern | LeadLantern Leadership | courses | learning | KD reader |
| moral-map | MoralMap Ethics | courses | learning | KD reader |
| process-pilot | ProcessPilot Operations | courses | learning | KD reader |
| scope-scribe | ScopeScribe Requirements | courses | learning | KD reader |
| stat-safari | StatSafari Data | courses | learning | KD reader |
| support-scout | SupportScout Equipment | courses | learning | KD reader |
| system-sage | SystemSage Info Systems | courses | learning | KD reader |
| watt-watcher | WattWatcher Energy | courses | learning | KD reader |
| ledgersuite | DecisionDesk Briefs | apps | home-gear | Archived |
| commonground | MeetingMediator Sessions | apps | ai-tools | Archived |
| AuctionAcademy | Classroom game (inside BlueprintBuddy) | embedded | learning | 14.8 MB lazy extra; documented budget exception |

SourceSifter (method catalogue page, formerly RepoRadar) and other method pages are out of scope for the 36-app count but gain entries when libraries are adopted. The live catalogue rename is owned by **bc-7b014dc4** (PR #10), not the per-app rebuild queue in `docs/BACKLOG.md`.

## Approved expansion (2026-12-01)

Record every approved item so parallel agents do not drop work. **Phases 2 to 6 ordering will be refreshed** when the per-app FOSS survey lands (`bc-7674bb92`); rebase this plan onto that PR instead of duplicating a full phase rewrite here.

| Track | Item | Phase (initial) |
| --- | --- | --- |
| New apps (Home and Gear) | **SlySolve**, **PuzzleParlour**, **RiffReady** (`riffready-music-practice`; bc-3dcb6de7; PRs #53, #46) | not sequential rebuild queue |
| New apps (other) | IntelInsight, PlaylistProf | **bc-3dcb6de7** (not sequential rebuild queue) |
| Method catalogue | SourceSifter (rename of live `repo-radar`; bc-7b014dc4; PR #10) | separate from greenfield and numbered rebuild queue |
| Fold-ins | Ledger **L-055 through L-071** (14 rows) into existing host apps | Phases 2 to 5 by host group |
| Multiplayer lobby | **AuctionAcademy QR lobby** (LAN QR plus WebRTC data, no cloud signalling) | Phase 5 (with BlueprintBuddy) |
| TrimTuck / FileFoundry | Batch **B**: PDF; **C**: image codecs; **D**: diagrams; **E**: later OCR | Phase 4 (AI and Tools) and follow-on |
| Resilience | Storage fault-tolerance wrappers, quota and eviction surfacing on the hub | Platform work through Phases 1 to 3 |
| ScopeScribe | Levels 1 to 3 acceptance checks (requirements traceability, SOW builder smoke) | Phase 5 (Learning) |

## Rollout model (2026-12-02)

**One rebuild per app.** Each live app is rebuilt exactly once at full quality: final name, per-app theme (not uniform Omnevum chrome), themeable **app-frame** (hub link, update toast, reset, demo slot; `docs/rebuild/APP-FRAME.md`), demo data via `omn-demo.js` (bc-3dcb6de7), factory reset, D-05 auto-update (#36), #39 survey features, vault migration, axe and budgets. **#32** propagated hub Tabler chrome to legacy pages; rebuilds replace it with the minimal frame. No legacy polish passes.

**YapYard (#2 after TickleTodo):** works with **no API key**: built-in Omni prompt library (owner `prompts.json` pending), browse, search, `{{variable}}` fill-in, copy-out, local saves and export; optional on-device model; user key only as an extra, never required (P-10, no-login rule).

**Progressive Pages deploy.** Each app merges to `main` on its own small PR when its gates pass, same URL, data kept. Phase 6 hub checklist does **not** block individual app swaps.

**Parallel work.** One PR per app (or a tight pair). Shared modules first: #30, #36, demo-mode, factory reset, Tabler hub pass.

**Group order:** Health and Habits, Home and Gear, AI and Tools, Learning. Per-app merge sequence is in `docs/BACKLOG.md`.

**Outside the numbered rebuild queue** (parallel owner runs; merge `main` when their PRs land; do not slot them into BACKLOG rows 1 through N):

| Item | Owner run | PR |
| --- | --- | --- |
| SlySolve, PuzzleParlour | bc-3dcb6de7 | #53 |
| RiffReady Music Practice | bc-3dcb6de7 | #46 |
| SourceSifter (RepoRadar rename) | bc-7b014dc4 | #10 |

## Phases

### Phase 0: foundation (shipped)

**Ships:** `docs/rebuild/*`, `sources/rebuild/storage-map.json`, `site/scripts/rebuild/*`, `builder/rebuild_assets.py`, worker shell rollback guard, `builder/sw-release.json`, vault and visual capture tests, concept JPEGs under `docs/design/concepts/`.

**Acceptance:** build and self-test green; vault migrates `hub.yours.v1` and round-trips backup; hub near 300 KB guideline; production URLs unchanged; hub layout unchanged without `omnevum.shell.preview=1` in `localStorage`.

### Phase 1: shell services on the hub (in progress)

Wire rebuild styles, vault backup UI, namespace summary, and suggested next step from `hub.yours.v1` recents. Visible only when the preview flag is set. No default layout change.

### Phase 2: Health and Habits (per-app PRs)

One PR each per `docs/BACKLOG.md` (TickleTodo #1, then **YapYard #2**, then MellowMuffle, MusingMug, FlexxFiles). SpoonSpool structure only; StepSleuth if restored. Fold-ins L-055 through L-071 ship inside the host app's single rebuild.

### Phase 3: Home and Gear (per-app PRs)

StashSensei, WidgetWhisperer, RootRoutine, DiceDigest. SpoonSpool structure only. **SlySolve**, **PuzzleParlour**, and **RiffReady** are bc-3dcb6de7 only (see table above). SourceSifter is bc-7b014dc4 only.

### Phase 4: AI and Tools (per-app PRs)

ChartChomp (YapYard ships at backlog #2). TrimTuck batches B through E per approved expansion.

### Phase 5: Learning (per-app PRs)

ProjectPopQuiz, KD readers (post-#20 names), AuctionAcademy lazy load and QR lobby, SpecSpinner checks. AST-RIX LAN sync without third-party signalling. LevelLore structure only.

### Phase 6: hub switch (verification-gated; automatic cutover)

**Scope note:** 2026-12-01 (W-05). **Cutover:** ships when all gates below are green on `main`; the merge routine proceeds with **no owner ping or approval step** (`docs/STAGE0-ROLLBACK.md`).

Replace default index with the today-first shell home per `docs/design/concepts/`. Remove the preview flag. Worker purges stale caches. Vault migration runs before paint.

| Gate | Requirement |
| --- | --- |
| Phases 1 to 5 | Merged and verified on `main` |
| Data | **Lossless** vault migration test; moves additive and backward-compatible |
| Worker | Safe service-worker upgrade path proven (D-05 transactional shell plus release gate) |
| Rollback | **Rehearsed** kill-switch worker on a pinned ref |
| Live | Production worker smoke in CI or self-test; results in the PR |
| Merge | Independent protected-path check against `main`; squash with neutral subject, empty body |

## Migration and vault

1. On first vault open, `migrate.js` copies every `localStorage` key through `storage-map.json` into `OmnevumVault` without deleting source keys.
2. IndexedDB databases listed in the map copy into namespaced records prefixed `idb:`.
3. Hub keys `hub.prefs.v1`, `hub.yours.v1`, and `hub.today.v1` use namespace `hub`.
4. Backup format: JSON `omnevum-vault` with optional encrypted wrapper in a later phase (WebCrypto PBKDF2 plus AES-GCM, same pattern as NoodleNudge).
5. OPFS paths: `opfs/<namespace>/<key>` for blobs over 256 KB (not wired in phase 0).

**Round-trip tests:** `site/scripts/test_vault.py` (Playwright). Extend with per-app fixtures as batches land.

## Service worker

Per-app caches stay `app-<slug>-v<version>-<hash8>`. Shell cache stays content-addressed. Activate deletes other `hub-shell-*` caches only when the new shell cache is complete. App updates stay per page. Atomic rollback: failed `fill` deletes the incomplete cache (existing behaviour).

## Design system

Base tokens: `site/scripts/ui.css`. Shell extensions: `site/scripts/rebuild/tokens.css` and `components.css` (see `docs/rebuild/COMPONENTS.md` and ADR-001). Per-app rules: `docs/ANTI-SLOP-DESIGN.md` and `site/scripts/check_design_slop.py`. Icons: **Tabler** on the hub; legacy apps migrate app by app.

## Risks

| Risk | Mitigation |
| --- | --- |
| Parallel agents touch registry or icons | Small PRs, rebase on main often |
| PennyPlanner size and minified stack | Rebuild from sources only with data-loss tests |
| AuctionAcademy precache size | Never precache; lazy fetch; budget exception in FRAMEWORK |
| Wide PromptPlayground connect-src | Shrink host list where models allow |
| Course meaning drift | Structural migration only; no lesson text edits |
| Installed user hub swap | Automatic Phase 6 cutover once PLAN gates pass; rehearsed rollback and lossless migration test in CI |

## Parallel work coordination

SourceSifter catalogue updates, Tabler refresh, anti-slop design (#8), scouting (#23), faster CI (#25), and framework fixes (#28) may land on main first. The **per-app FOSS survey** (`bc-7674bb92`) replans Phases 2 to 6: when its PR merges, rebase this file and defer duplicate phase edits. Rebase before each batch PR. Do not edit the same app HTML another open design PR owns.

## Acceptance checklist (every PR)

- Build and self-test green
- Mobile and desktop browser tests when UI changes
- CSP repaired for touched inline scripts
- Privacy gate clean
- Rollback steps in PR description
- `FOSS-SHOPPING.md` updated for touched apps
- No GitHub issues opened for reports (PR or run summary only)