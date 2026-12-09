# Rebuild plan

Last updated: 2026-12-02. Source of truth for staging the installable shell, shared vault, and per-app packages while the public site keeps working. FOSS decisions and per-app best-in-class bars live under `docs/rebuild/foss/` (see `index.md`).

## Goal

Turn the static hub into one installable shell plus packaged apps. Each app keeps its public address. Offline use, strict Content-Security-Policy, and WCAG 2.2 AA stay mandatory.

**Whole greater than sum:** one vault export, shared FSRS and chart vendors where they fit, one factory-reset contract, and explicit local-only hand-offs. Apps **do not share one visual skin**: each has a topic-fitting UI per `docs/rebuild/foss/ux-emulate-index.md`, plus a minimal common frame only. **KPI-first frame:** apps maximise their own requirement KPIs over default frame layout; see `docs/rebuild/APP-FRAME.md` (layout conformance warns, platform floor still fails).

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
| Shell | Manifest per app, shared services, optional sandboxed frame | None until Phase 6 default |
| Vault | One IndexedDB database, namespaces per app, OPFS for large blobs later | Export and import on the hub first (preview flag) |
| Worker | Versioned caches per app, shell hash, stale shell drop when complete | **Update ready** toast (D-05); applies on next cold launch; no standing Reload control mid-session (#49) |
| Design | Shared tokens plus per-app accent rules | Tabler + kit propagation (#32); anti-slop gate |
| Courses | Knowledge Distiller engine plus data packages | FSRS shared across readers |

Shell scripts ship in the worker shell cache. Phase 6 is **owner-approved** (2026-12-01, 8:26 PM America/Toronto) but **not started** until Phases 1 through 5 are merged to `main` and verified; then remove the preview flag for the Today-first default hub.

## Display groups (unchanged)

Four hub groups only. No search, filters, or fifth group on the **hub** (P-02, P-03). In-app search and filter inside a single page stay allowed (catalogues, cases, tools).

**Accepted stack:** serverless device sync (WebRTC plus QR or pasted codes, no third-party signalling, P-07), optional passphrase on vault export, plain web components with shared kit (no new React or Vue on expansion UI).

## App inventory (36 live pages)

Each row is one shipped HTML app. Slug is the address folder name. Rebuild `group` comes from the topic map in `builder/build.py`.

| Id | Title | Route kind | Group | Migration notes |
| --- | --- | --- | --- | --- |
| noodle-nudge | NoodleNudge Journal | apps | health-habits | IndexedDB plus local keys `nn.*` |
| humhaven-radio | HumHaven Radio | apps | health-habits | Prefix `humhaven:` keys |
| done-depot | TickleTodo Tasks | apps | health-habits | localStorage task data |
| strength-tracker | FlexxFiles Workout Log | apps | health-habits | IndexedDB `strength_tracker_v2` |
| stepsleuth-steps | StepSleuth Step Counter | tools | health-habits | Archived; storage only |
| apex-egg-salad | SpoonSpool Recipes | recipes | health-habits | Content on hold; structure only (registry slug `recipe*` until rename) |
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
| hades-eris-protocol | LevelLore Game Guides | guides | learning | Content on hold; structure only (registry slug `walkthrough*` until rename) |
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

SourceSifter (method catalogue page, formerly RepoRadar) and other method pages are out of scope for the 36-app count but gain entries when libraries are adopted.

### Survey additions (37+ planned)

37 shipped registry pages plus hub shell, three method tools, **new** IntelInsight and SlySolve (#53), TrimTuck unchanged on main, and rename targets per `docs/rebuild/names.md` (PR #50):

| Surface | Group | Notes |
| --- | --- | --- |
| IntelInsight Workbench | ai-tools | new app; spec in `docs/plans/IntelInsight-PLAN.md`; vault ns `intelinsight` |
| SlySolve Puzzle Parlour | home-gear | PR #53; L-058 PuzzleParlour fold |
| TrimTuck Tools | ai-tools (tools kind) | slug unchanged; batches B through E in expansion survey |
| PlaylistProf YouTube Channels | learning | rename of StreamScholar per names map (#50); rebuild in one PR, not a new tile |

RiffReady is live with documented 3.49 MB soft exception (`sources/riffready/SIZE.md`).

**Approved expansion (FOSS survey only):** SlySolve games host, ledger fold-ins L-055 through L-071, AuctionAcademy QR lobby, TrimTuck batches B through E. Detail in `docs/rebuild/foss/expansion-survey.md`. The inventory and roadmap tables for those ids are maintained in parallel on this file and `docs/BACKLOG.md`; this pass does not duplicate that table.

## Phase order ranked by user value

Phases reordered for **shared vault and export first**, then daily-use batches, then learning depth, then hub switch.

| Rank | Phase | Why first | Depends on |
| ---: | --- | --- | --- |
| 0 | Foundation | vault, SW rollback, storage-map | none |
| 1 | Shell services + vault UI | every app gains export, reset contract (#49), onboarding | 0; coordinate #30, #49 |
| 2 | Health and Habits | highest daily engagement | 1 migration path |
| 3 | Home and Gear | money + home jobs; SlySolve after #53 | 1 |
| 4 | AI and Tools | security pins (uPlot), IntelInsight MVP, RepoRadar #10 | 1; IntelInsight after shared vendors |
| 5 | Learning | FSRS engine, PlaylistProf rebuild, courses | 1; #50 name map for PlaylistProf tests |
| 6 | Hub switch | only after phases 1 through 5 verified plus safe SW and rollback tested | owner gate; #49 behaviour green |

Phase 0 and 1 may proceed in parallel with #10 and #50 only where docs and non-overlapping code paths agree; implementation PRs merge `main` after each merge (lesson 3: no rebase).

## Phases and measurable acceptance

### Phase 0: foundation (shipped, PR #12)

**Ships:** `docs/rebuild/*`, `sources/rebuild/storage-map.json`, `site/scripts/rebuild/*`, `builder/rebuild_assets.py`, worker shell rollback guard, `builder/sw-release.json`, vault and visual capture tests, concept JPEGs under `docs/design/concepts/`.

| AC | Measure |
| --- | --- |
| AC-P0-1 | `python3 builder/build.py` and `selftest.py` exit 0 |
| AC-P0-2 | Vault test migrates `hub.yours.v1` and round-trips backup |
| AC-P0-3 | Built hub HTML ≤ 300 KB |
| AC-P0-4 | Production URLs and 404 aliases unchanged |

**Acceptance (summary):** build and self-test green; hub layout unchanged without `omnevum.shell.preview=1` in `localStorage`.

### Phase 1: shell services on the hub (in progress, PR #30)

Wire rebuild styles, vault backup UI, namespace summary, and suggested next step from `hub.yours.v1` recents. Visible only when the preview flag is set. Factory reset wired per PR #49.

| AC | Measure |
| --- | --- |
| AC-P1-1 | Playwright vault export/import on hub offline |
| AC-P1-2 | `storage-map.json` covers every listed exactKey in map |
| AC-P1-3 | App factory reset clears only its namespace (fixture app) |
| AC-P1-4 | Hub size ≤ 300 KB; no default layout change without preview flag |

### Phase 2 (Health and Habits)

Package and tokenize: **NoodleNudge** (DailyVox-style ideas from `docs/PLAN-REPORADAR-2026-12.md`: optional mood chips, typed shortcut, bring-back lines, Web Speech only when CSP and browser allow), **HumHaven** (Chromecast casting and AirPlay where the platform supports it; automated or documented cast smoke tests), TickleTodo, FlexxFiles, **SpoonSpool** structure only (recipe content on hold), StepSleuth if restored.

**Apps:** NoodleNudge, HumHaven, TickleTodo, FlexxFiles, SpoonSpool structure hold.

| AC | Measure |
| --- | --- |
| AC-P2-1 | Each app opens offline; data survives reload |
| AC-P2-2 | Shared Chart.js + DOMPurify pins where adopted; CSP repaired |
| AC-P2-3 | Per-app best-in-class row in foss batch closed or deferred with reason |
| AC-P2-4 | Browser tests at 390 and 320 px green for touched UI |

### Phase 3 (Home and Gear)

**Apps:** PennyPlanner, GearGuardian, SproutScheduler, MeepleMentor, TrimTuck when on main.

| AC | Measure |
| --- | --- |
| AC-P3-1 | PennyPlanner dead deps removed or measured exception PR |
| AC-P3-2 | SproutScheduler Chart.js shared vendor byte-identical to Phase 2 |
| AC-P3-3 | TrimTuck export hash verify test if shipped |
| AC-P3-4 | Canadian crop source cited or US table flagged in UI |

### Phase 4 (AI and Tools)

**Apps:** ChartChomp/TrendTracker, PromptPlayground, RepoRadar v4.5.1+, IntelInsight MVP optional slice.

| AC | Measure |
| --- | --- |
| AC-P4-1 | uPlot ≥ 1.6.31 pinned; import/export round trip |
| AC-P4-2 | PromptPlayground connect-src diff reviewed; no new `*` |
| AC-P4-3 | IntelInsight MVP AC-1 through AC-4 from plan if shipped this phase |
| AC-P4-4 | SourceSifter catalogue digest verify pass |

### Phase 5 (Learning)

**Apps:** KD readers, ProjectPopQuiz, PlaylistProf upgrade, RiffReady lazy policy.

| AC | Measure |
| --- | --- |
| AC-P5-1 | FSRS engine in `sources/engine`; ladder migration test |
| AC-P5-2 | PlaylistProf offline catalogue AC-1; hls.js only lazy init |
| AC-P5-3 | BlueprintBuddy lazy game never precached; AuctionAcademy lobby uses plain WebRTC plus QR, not PeerJS |
| AC-P5-4 | RiffReady remains `lazy` + `big` registry flags |

### Phase 6: hub switch (approved; gated)

**Approval:** 2026-12-01, 8:26 PM America/Toronto. **Gate:** Phases 1 to 5 merged and verified on `main` first.

**Ships:** Today-first default, Yours row rules, mobile tabs and desktop vault panel. Replace default index per `docs/design/concepts/`. Remove the preview flag. Worker purges stale caches. Vault migration runs before paint.

| AC | Measure |
| --- | --- |
| AC-P6-1 | Phase 1 through 5 AC sets green on `main` |
| AC-P6-2 | SW update: toast, cold apply, data retained (rehearsal test) |
| AC-P6-3 | Rollback: previous shell cache serves if new shell incomplete |
| AC-P6-4 | Live smoke D-02 pass after deploy |
| AC-P6-5 | Preview flag removed; no hub search or filters added |

| Gate | Requirement |
| --- | --- |
| Data | Migration tests pass; moves are additive and backward-compatible |
| Rollback | Kill-switch worker rehearsal on a pinned ref documented in the PR |
| Staging | Feature flag or staged cohort before removing the preview-only path |
| Live | Smoke check from current production worker upgrade; results in the PR |
| Merge | Independent protected-path check against `main`; squash with neutral subject, empty body |

## Migration and vault

1. On first vault open, `migrate.js` copies every `localStorage` key through `storage-map.json` into `OmnevumVault` without deleting source keys.
2. IndexedDB databases listed in the map copy into namespaced records prefixed `idb:`.
3. Hub keys `hub.prefs.v1`, `hub.yours.v1`, and `hub.today.v1` use namespace `hub`.
4. Backup format: JSON `omnevum-vault` with optional encrypted wrapper in a later phase (WebCrypto PBKDF2 plus AES-GCM, same pattern as NoodleNudge).
5. OPFS paths: `opfs/<namespace>/<key>` for blobs over 256 KB (not wired in phase 0).

**Cross-app migrations:** FSRS promotion must migrate ladder state losslessly (AC in Phase 5). PlaylistProf keys additive per plan. Extend `storage-map.json` in the same PR as each batch.

**Round-trip tests:** `site/scripts/test_vault.py` (Playwright). Extend with per-app fixtures as batches land.

## Service worker

Per-app caches stay `app-<slug>-v<version>-<hash8>`. Shell cache stays content-addressed. Activate deletes other `hub-shell-*` caches only when the new shell cache is complete. Coordinate auto-update semantics with PR #49 before Phase 6.

## Design system

Base tokens: `site/scripts/ui.css`. Shell extensions: `site/scripts/rebuild/tokens.css` and `components.css` (see `docs/rebuild/COMPONENTS.md` and ADR-001). Tabler on all surfaces (#32). Shared vendors pinned in builder. Per-app rules: `docs/ANTI-SLOP-DESIGN.md` and `site/scripts/check_design_slop.py` (#8).

## Platform gates (main since Phase 0)

| Area | Mechanism |
| --- | --- |
| Privacy | `check_privacy.py` pattern rules; optional `PRIVACY_NAMES` scan in CI (#27) |
| Secrets | `check_secrets.py`, gitleaks in CI |
| Scout loop | `converge/scout_cycle.py`, `scout.yml` on demand (#23) |
| Sprawl | `check_sprawl.py` |
| Reporting | GitHub issues disabled; use PR descriptions and agent run summaries |

## Cross-app hand-offs (planned)

| Flow | Mechanism | Failure mode |
| --- | --- | --- |
| Full device backup | vault JSON export | user loses file; recoverable if exported |
| Budget → charts | user CSV import | no auto-read |
| TrimTuck → IntelInsight | user file + hash | reject auto-watch folder |
| FSRS → all readers | engine module | one app bug fixed in engine benefits all |
| Prompt assist → IntelInsight | optional BYOK | keys stay in vault ns |

## Risks (technical)

| Risk | Mitigation |
| --- | --- |
| Parallel agents on registry (#50, #32) | docs-only survey PR; small implementation PRs |
| PennyPlanner rebuild | data-loss tests before cutover |
| AuctionAcademy precache size | Never precache; lazy fetch; budget exception in FRAMEWORK |
| PlaylistProf instance churn | catalogue-first UX; CSP allowlist versioned |
| Wide PromptPlayground connect-src | Shrink host list where models allow |
| WebRTC without broker | RTCPeerConnection plus QR or paste; test ICE on LAN; no PeerJS cloud |
| Coupling via shared vault bug | namespace isolation tests; #49 |
| Installed user hub swap | Phase 6 after Phases 1 to 5; staged rollout and rollback rehearsal |

## Parallel work coordination

| PR | Action for rebuild |
| --- | --- |
| #10 | SourceSifter baseline v4.5.1; follow-up catalogue for new adopts after merge |
| #50 | Approved name map (`docs/rebuild/names.md`); merge `main` after land |
| #21 | audit gates; ignore in docs PR |
| #30 | Phase 1 implementation (merged to `main` 01bc0d3) |
| #32 | icons |
| #33 | governance |
| #49 | factory reset, PWA update toast; AC-P1-3, AC-P6-2 |

## Red-team (rebuild and cross-app coupling)

Findings below were attacked as licence traps, supply chain, size creep, privacy, CSP breaks, offline failure, coupling, and overlap with open PRs. Patches are **plan-only** in this PR (no redteam.md committed).

| Threat | Finding | Patch in plan |
| --- | --- | --- |
| Licence | GPL clients (FreeTube, Invidious code) in PlaylistProf | APIs only; never vendor AGPL |
| Licence | SponsorBlock CC BY-NC-SA | feature off default; no DB in repo |
| Abandoned dep | davidshimjs/qrcodejs 2024 | pin + small QR lib evaluation before Phase 5 |
| Size | hls.js full npm unpack large | light build lazy only |
| Size | PennyPlanner monolith | Phase 3 rebuild or strip |
| Privacy | Invidious logs IP and video id | disclose before Play; hash-prefix where API allows |
| Privacy | shared origin X-06 | no cross-app secret keys; session-only modes |
| CSP | IntelInsight PDF.js workers | bundle form switch planned |
| CSP | PlaylistProf googlevideo | prefer instance proxy |
| Offline | public instances down | catalogue + notes remain useful |
| Coupling | auto mood sync NoodleNudge → SproutScheduler | **reject** |
| Coupling | vault migration order | migrate hub keys before app ns; rollback via redeploy ref |
| One app fails | TrendTracker import breaks | isolated Dexie db; hub still lists tile |
| Open PR overlap | #49 reset vs storage-map docs | map extends in same PR as code |
| P-07 signalling | PeerJS default cloud | declined; WebRTC plus QR only |
| ODbL food data | Open Food Facts dump in repo | reference-only; user import only |
| CC BY-SA art | FlexxFiles L-093 | subset plus attribution block |
| Open PR overlap | #50 names vs PLAN inventory | merge `main` after #50; #39 survey only |
| Supply chain | unrecorded uPlot | Phase 4 pin mandatory |

**Coupling red-team summary:** Only **user-initiated file or export** hand-offs are allowed between apps v1. Automatic namespace reads are rejected. Hub factory reset requires confirmation separate from per-app reset.

## Acceptance checklist (every implementation PR)

- Build and self-test green
- Mobile and desktop browser tests when UI changes
- CSP repaired for touched inline scripts
- Privacy gate clean
- Rollback steps in PR description
- `docs/rebuild/foss/*` and FOSS-SHOPPING updated for touched apps
- No GitHub issues opened for reports (PR or run summary only)