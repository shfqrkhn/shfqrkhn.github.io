# Rebuild plan

Last updated: 2026-12-01. Source of truth for staging the installable shell, shared vault, and per-app packages while the public site keeps working.

## Goal

Turn the static hub into one installable shell plus packaged apps. Each app keeps its public address. Offline use, strict Content-Security-Policy, and WCAG 2.2 AA stay mandatory. Size budgets stay: hub 300 KB, app page 3 MB, single file 25 MB, whole site 900 MB.

## Architecture summary

| Layer | Deliverable | User-visible change |
| --- | --- | --- |
| Shell | Manifest per app, shared services, optional sandboxed frame | None until the final switch |
| Vault | One IndexedDB database, namespaces per app, OPFS for large blobs later | Export and import on the hub first |
| Worker | Versioned caches per app, shell hash, previous shell kept if the new shell is incomplete | Same update button |
| Design | Shared tokens plus per-app accent rules | Gradual, app by app |
| Courses | Knowledge Distiller engine plus data packages | No meaning changes to lessons |

Shell scripts ship in the worker shell cache. Phase 6 removes the `omnevum.shell.preview` gate and makes the Today-first shell the default hub only after explicit owner approval (W-01); see [docs/STATUS.md](../STATUS.md).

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

RepoRadar and method pages are out of scope for the 36-app count but gain entries when libraries are adopted.

## Phases

### Phase 0 (this PR): foundation behind the live site

**Ships:** `docs/rebuild/PLAN.md`, `docs/rebuild/FOSS-SHOPPING.md`, `sources/rebuild/storage-map.json`, `site/scripts/rebuild/*`, `builder/rebuild_assets.py`, worker shell rollback guard, `builder/sw-release.json`, vault tests.

**Acceptance:** `python3 builder/build.py` passes; `python3 builder/selftest.py` passes; vault test migrates `hub.yours.v1` and round-trips backup; hub size under 300 KB; production URLs and 404 aliases unchanged; no hub UI change without preview flag.

**Rollback:** Revert the branch. Remove `scripts/rebuild` from the worker shell list in `build.py`. Previous hub shell cache name stays in `sw-release.json` for one release only.

### Phase 1: shell services on the hub

Wire theme tokens, export and import backup UI, vault namespace summary, and suggested next step from `hub.yours.v1` recents. Still no default layout change.

### Phase 2: Health and Habits batch

Package apps: NoodleNudge, HumHaven, TickleTodo, FlexxFiles, RecipeRolodex (structure), StepSleuth if restored.

### Phase 3: Home and Gear batch

PennyPlanner, GearGuardian, SproutScheduler, MeepleMentor, guides on hold.

### Phase 4: AI and Tools batch

TrendTracker library pins, PromptPlayground connect-src review, archived tools unchanged.

### Phase 5: Learning batch

KD engine evolution, course data packages, ProjectPopQuiz FSRS share, AuctionAcademy lazy load and WebRTC classroom join pattern.

### Phase 6: hub switch (planned; owner approval required to ship)

Replace default index with today-first shell home: Yours row, one local suggestion, four groups, mobile tabs and desktop vault panel per `docs/design/concepts/`. Remove the preview flag. Worker purges stale caches on next load. Vault migration runs before paint. Document rollback in the PR. **Do not merge the switch until the owner lifts the hold (W-01).** Track readiness in [docs/STATUS.md](../STATUS.md).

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

Base tokens remain `site/scripts/ui.css`. Shell extensions live in `scripts/rebuild/tokens.css`. Per-app identity rules (type pairing, one accent, spacing rhythm) will be enforced by build checks against `docs/ANTI-SLOP-DESIGN.md` when that file lands from the visual gate work.

Icons: Tabler on the hub; Phosphor inside legacy apps until each app migrates.

## Risks

| Risk | Mitigation |
| --- | --- |
| Parallel agents touch registry or icons | Small PRs, rebase on main often |
| PennyPlanner size and minified stack | Rebuild from sources only with data-loss tests |
| AuctionAcademy precache size | Never precache; lazy fetch; budget exception in FRAMEWORK |
| Wide PromptPlayground connect-src | Shrink host list where models allow |
| Course meaning drift | Structural migration only; no lesson text edits |
| Installed user hub swap | Phase 6 blocked on explicit owner approval (W-01); see [docs/STATUS.md](../STATUS.md) |

## Parallel work coordination

SourceSifter, icon refresh, anti-slop copy, and game links may land on `main` first. Rebase before each batch PR. Adopt libraries through the SourceSifter qualification protocol (`converge/RADAR.md`), not ad hoc links.

## Acceptance checklist (every PR)

- Build and self-test green
- Mobile and desktop browser tests when UI changes
- CSP repaired for touched inline scripts
- Privacy gate clean
- Rollback steps in PR description
- FOSS-SHOPPING section updated for touched apps