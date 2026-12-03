# Omnevum per-app FOSS survey (deep, 2026-12-03)

Method: **content-level** pass on each pick: README sections, repository tree, and up to 6 key source files via the GitHub API. Each item lists concrete features, UX flows, data or architecture notes, and **file paths as evidence**. Candidates come from the Reporadar fit matrix (study or adopt) with GitHub search fallback; repos are re-verified (public, not archived, no copyleft block). Pareto cap: **3 repos per page**. Fold into existing apps first; **no login or API keys** in shipped pages.

Output is public-safe (no private box). PC-only tooling is separated at the end.
## Compact index (top 3 per page)

- **apex-egg-salad**: `viettranx/3dviz-pro-max`, `sbmagar13/recipe-jar`
- **balance-buddy**: (none)
- **blueprint-buddy**: (none)
- **builder**: `GoogleChrome/lighthouse`, `pytest-dev/pytest`, `paragonie/csp-builder`
- **canadian-eco-garden**: (none)
- **cash-crunch**: (none)
- **codex-ludus**: `nvidia/openshell`, `bobeff/open-source-games`, `SabakiHQ/Sabaki`
- **config-compass**: (none)
- **deal-dojo**: (none)
- **debt-dial**: (none)
- **done-depot**: `tastejs/todomvc`, `HabitRPG/habitica`
- **frugal-ferret**: `actualbudget/actual`, `paperclipai/paperclip`, `vikd1000/investment-council`
- **gear-guardian**: `memvid/memvid`, `zainudinnoori/gitmanual`, `SciSharp/LLamaSharp`
- **global-gambit**: (none)
- **hades-eris-protocol**: `donchitos/claude-code-game-studios`, `bobeff/open-source-games`, `jakubkrehel/skills`
- **hub**: `GoogleChrome/lighthouse`, `GoogleChrome/workbox`, `vite-pwa/vite-plugin-pwa`
- **humhaven-radio**: `offline-music-player/offline-music-player.github.io`, `juliomauro/zerotrola`
- **lead-lantern**: (none)
- **modeltab**: `f/prompts.chat`, `leeoniya/uPlot`, `dice2o/BingGPT`
- **moral-map**: (none)
- **noodle-nudge**: `Eplisium/omega-journal`, `intrepidkarthi/dailyvox`
- **pmquiz**: `open-spaced-repetition/fsrs4anki`, `Aaryan1524/Visualize`, `emrealtindag/ai-path`
- **process-pilot**: (none)
- **riffready-music-practice**: `offline-music-player/offline-music-player.github.io`, `juliomauro/zerotrola`
- **scope-scribe**: `tractorjuice/arc-kit`, `doorstop-dev/doorstop`
- **sourcesifter-github-catalogue**: `sindresorhus/awesome`, `jaywcjlove/awesome-mac`
- **stat-safari**: (none)
- **strength-tracker**: `nextapps-de/flexsearch`, `Snouzy/workout-cool`, `ddebarr-gh/workout-app`
- **support-scout**: (none)
- **system-sage**: (none)
- **ts-dash**: `mholt/PapaParse`, `leeoniya/uPlot`, `rawgraphs/rawgraphs-app`
- **watt-watcher**: (none)
- **youtube-subscriptions**: `Ceyron/machine-learning-and-simulation`

**PC:** `ahujasid/mcp-for-blender`, `ollama/ollama`, `ggerganov/llama.cpp`, `modelcontextprotocol/python-sdk`

---

## RecipeRolodex Recipes (`apex-egg-salad`)

Goal: Make egg salad in an Instant Pot with correct servings and timing.
Fold first: Measure: Wake lock; Measure: timers that survive screen off; Measure: food-safety timing from primary sources

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-RecipeRolodex-v1.4.2.html` (178 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`viettranx/3dviz-pro-max`** (1614 stars, MIT, push 2026-09-11, relevance 2)
   - Layout roots: `.claude-plugin`, `.codex-plugin`, `.github`, `.gitignore`, `AGENTS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE`
   - README features / claims:
     - - **A workflow, not a lecture.** Ten steps in [`SKILL.md`](skills/3dviz-pro-max/SKILL.md): intent, object reasoning, grounding the representation, construction routing, quality tar
     - - **Creative direction before templates.** Silhouette, proportions, parts, connections and behavior are decided first; kits speed suitable work and their T0–T4 pipeline labels do n
     - - Recipes describe how to model and verify a subject; they **do not** imply that every recipe has been rendered. Anatomy still needs verified geometry, and ideal kinematics is dist
   - UX / flow hints (README):
     - - **A workflow, not a lecture.** Ten steps in [`SKILL.md`](skills/3dviz-pro-max/SKILL.md): intent, object reasoning, grounding the representation, construction routing, quality tar
     - - **Creative direction before templates.** Silhouette, proportions, parts, connections and behavior are decided first; kits speed suitable work and their T0–T4 pipeline labels do n
   - Data / architecture notes:
     - - **A workflow, not a lecture.** Ten steps in [`SKILL.md`](skills/3dviz-pro-max/SKILL.md): intent, object reasoning, grounding the representation, construction routing, quality tar
     - - **Creative direction before templates.** Silhouette, proportions, parts, connections and behavior are decided first; kits speed suitable work and their T0–T4 pipeline labels do n
   - Techniques (code evidence):
     - `README.md` L147: Plugin skills are namespaced, so the menu entry reads `/3dviz-pro-max:3dviz-pro-max`; the folder route is invoked as `/3dviz-pro-max`. The m
   - Files read: `evals/skill-behavior/before-after-2026-09/with-skill/src/village-model.js`, `evals/skill-behavior/before-after-2026-09/with-skill-run2/src/package.json`, `evals/skill-behavior/before-after-2026-09/with-skill-run3/src/package.json`, `evals/skill-behavior/before-after-2026-09/with-skill-run4/src/package.json`, `evals/skill-behavior/before-after-2026-09/with-skill/src/package.json`

2. **`sbmagar13/recipe-jar`** (64 stars, MIT, push 2026-10-27, relevance 2)
   - Layout roots: `.dockerignore`, `.github`, `.gitignore`, `.vscode`, `ARCHITECTURE.md`, `CHANGELOG.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`
   - README features / claims:
     - - **Paste any recipe URL** and get a clean card. Works with most recipe sites in
     - - **Type a dish instead** — "dal tadka", "chicken curry" — and pick from ranked
     - - **Scale servings** with real quantity math, including fractions and metric decimals.
   - UX / flow hints (README):
     - - **Paste any recipe URL** and get a clean card. Works with most recipe sites in
     - - **Type a dish instead** — "dal tadka", "chicken curry" — and pick from ranked
   - Data / architecture notes:
     - - **Paste any recipe URL** and get a clean card. Works with most recipe sites in
     - - **Type a dish instead** — "dal tadka", "chicken curry" — and pick from ranked
   - Techniques (code evidence):
     - `src/lib/db.ts` L1: import Dexie, { type EntityTable } from 'dexie'
     - `src/lib/storage.ts` L2: * Persistent storage: ask the browser not to evict our IndexedDB. Browsers
     - `package.json` L30: "dexie": "^4.4.4",
     - `README.md` L105: Vite + Svelte + TypeScript, Dexie (IndexedDB), Workbox (offline). Static site on
     - `README.md` L55: - **Save unlimited recipes** to your own device (IndexedDB). Search them by name
     - `README.md` L15: No account. No ads. Works offline. Open source.
   - Files read: `src/lib/db.ts`, `src/lib/storage.ts`, `package.json`, `docs/CI.md`, `docs/OBSERVABILITY.md`
   - Red team: Low star count; treat as niche reference.

## BalanceBuddy Accounting Reader (`balance-buddy`)

Goal: Teach accounting basics with examples and checks.
Fold first: Measure: Retrieval practice; Measure: worked-example fading; Measure: shared engine inheritance
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-BalanceBuddy-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 7 activity bundles, 63 glossary entries, 3 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This reader was not checked against the original course materials, a textbook, current accounting standards, or any assessment rules. Do not use it for filing, audit or investment decisions.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## BlueprintBuddy Systems Design (`blueprint-buddy`)

Goal: Teach systems design through a lab with templates, and let a class practise the ideas in an auction game.
Fold first: Measure: Worked examples; Measure: templates; Measure: critique checklists
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-BlueprintBuddy-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2024, 3 levels, 8 activity bundles, 50 glossary entries, 0 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Not verified for real equipment design, public MIT relicensing, institutional conformity, measured learner outcomes or a deployed multi-team service.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## Builder and gates (`builder`)

Goal: Builder and gates
Fold first: Measure: static; Measure: site; Measure: accessibility

### Built-in content audit

- **Inventory**: `builder/build.py`, `builder/selftest.py` (~47 `ok(` checks referenced).
- **Add / fix / cut (evidence-linked)**:
  - **Add**: CSP regression fixtures patterned on https://github.com/paragonie/csp-builder (survey cites `addDirective()` in README).



1. **`GoogleChrome/lighthouse`** (31285 stars, Apache-2.0, push 2026-12-02, relevance 0)
   - Layout roots: `.codecov.yml`, `.cz-config.js`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.mailmap`, `.npmignore`
   - README features / claims:
     - - Using Lighthouse
     - - [Using Lighthouse in Chrome DevTools](#using-lighthouse-in-chrome-devtools)
     - - [Dealing with variance](./docs/variability.md)
   - UX / flow hints (README):
     - - Using Lighthouse
     - - [Using Lighthouse in Chrome DevTools](#using-lighthouse-in-chrome-devtools)
   - Data / architecture notes:
     - - Using Lighthouse
     - - [Using Lighthouse in Chrome DevTools](#using-lighthouse-in-chrome-devtools)
   - Techniques (code evidence):
     - `cli/test/fixtures/manifest.json` L31: "start_url": "http://localhost:10503/offline-ready.html",
     - `core/gather/driver/storage.js` L14: * @description A warning that previously-saved data may have affected the measured performance and instructions on how to avoid the problem.
   - Files read: `cli/test/fixtures/manifest.json`, `clients/extension/manifest.json`, `build/build-ard-schema.js`, `cli/test/fixtures/simple-worker.js`, `core/gather/driver/storage.js`

2. **`pytest-dev/pytest`** (14859 stars, MIT, push 2026-12-02, relevance 2)
   - Layout roots: `.git-blame-ignore-revs`, `.git_archival.txt`, `.gitattributes`, `.github`, `.gitignore`, `.mailmap`, `.pre-commit-config.yaml`, `.readthedocs.yaml`
   - README features / claims:
     - - Detailed info on failing `assert statements <https://docs.pytest.org/en/stable/how-to/assert.html>`_ (no need to remember ``self.assert*`` names)
     - - `Auto-discovery
   - UX / flow hints (README):
     - - Detailed info on failing `assert statements <https://docs.pytest.org/en/stable/how-to/assert.html>`_ (no need to remember ``self.assert*`` names)
     - - `Auto-discovery
   - Data / architecture notes:
     - - Detailed info on failing `assert statements <https://docs.pytest.org/en/stable/how-to/assert.html>`_ (no need to remember ``self.assert*`` names)
     - - `Auto-discovery
   - Files read: `testing/example_scripts/customdirectory/tests/manifest.json`, `doc/en/example/customdirectory/tests/manifest.json`, `doc/en/_static/pytest-custom.css`, `doc/en/Makefile`

3. **`paragonie/csp-builder`** (540 stars, MIT, push 2026-11-18, relevance 2)
   - Layout roots: `.github`, `.gitignore`, `.travis.yml`, `LICENSE`, `README.md`, `bin`, `composer.json`, `phpcs.xml`
   - README features / claims:
     - * `addSource()`
     - * `addDirective()`
     - * $yourMessageHere is an instance of an object that implements
   - UX / flow hints (README):
     - * `addSource()`
     - * `addDirective()`
   - Data / architecture notes:
     - * `addSource()`
     - * `addDirective()`

## SproutScheduler Planting Calendar (`canadian-eco-garden`)

Goal: Tell a Canadian gardener what to plant when, and lay out beds.
Fold first: Measure: Climate data refresh from public sources; Measure: print stylesheets
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-SproutScheduler-v1.4.9.html` (425 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## CashCrunch Accounting Calculators (`cash-crunch`)

Goal: Teach accounting ratios through worked calculators.
Fold first: Measure: Formula test suite; Measure: accessible math rendering
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-CashCrunch-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 12 activity bundles, 31 glossary entries, 3 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Formulas were checked only against figures in three course study notes and against hand arithmetic. They were not checked against a textbook, current standards, or any assessment. Do not use results for filing, audit or …
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## MeepleMentor Board Game Guides (`codex-ludus`)

Goal: Teach board game rules, hiding strategy until asked.
Fold first: Measure: Progressive disclosure patterns; Measure: printable quick reference; Measure: rules verified against publisher text

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-MeepleMentor-v14.5.14.html` (296 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`nvidia/openshell`** (22166 stars, Apache-2.0, push 2026-12-03, relevance 2)
   - Layout roots: `.agents`, `.cargo`, `.claude`, `.config`, `.dockerignore`
   - README features / claims:
     - - **Kernel-level enforcement.** Each agent runs in an isolated sandbox. Kernel controls confine which files it can access and which system calls it can make, and every network conn
     - - **Formally verified policy changes.** Before a policy change is approved, OpenShell uses formal verification to flag risky new access it would grant, such as reaching a new host 
     - - [Sandboxes](https://docs.nvidia.com/openshell/latest/how-it-works/sandboxes/overview): images, runtimes, GPUs, and lifecycle.
   - UX / flow hints (README):
     - - **Kernel-level enforcement.** Each agent runs in an isolated sandbox. Kernel controls confine which files it can access and which system calls it can make, and every network conn
     - - **Formally verified policy changes.** Before a policy change is approved, OpenShell uses formal verification to flag risky new access it would grant, such as reaching a new host 
   - Data / architecture notes:
     - - **Kernel-level enforcement.** Each agent runs in an isolated sandbox. Kernel controls confine which files it can access and which system calls it can make, and every network conn
     - - **Formally verified policy changes.** Before a policy change is approved, OpenShell uses formal verification to flag risky new access it would grant, such as reaching a new host 
   - Files read: `.github/prompts/compatibility-review.schema.json`, `crates/openshell-driver-mxc/examples/README-ocsf-audit.txt`

2. **`bobeff/open-source-games`** (18885 stars, CC0-1.0, push 2026-02-25, relevance 3)
   - Layout roots: `CONTRIBUTING.md`, `LICENSE`, `README.md`, `scripts`
   - README features / claims:
     - - [Action games](#action-games)
     - - [Adventure games](#adventure-games)
     - - **[Hypersomnia](https://hypersomnia.io)** - Competitive top-down shooter with extreme dynamics and pixely nostalgia. Comes with a built-in map Editor. [[source]](https://github.c
   - UX / flow hints (README):
     - - [Action games](#action-games)
     - - [Adventure games](#adventure-games)
   - Data / architecture notes:
     - - [Action games](#action-games)
     - - [Adventure games](#adventure-games)
   - Techniques (code evidence):
     - `README.md` L261: - **[Warzone 2100](https://wz2100.net)** -  A free, open source, 3D real-time strategy game with a story-driven single-player campaign, onli

3. **`SabakiHQ/Sabaki`** (2804 stars, MIT, push 2026-12-02, relevance 2)
   - Layout roots: `.git-blame-ignore-revs`, `.gitattributes`, `.github`, `.gitignore`, `.nvmrc`, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE.md`
   - README features / claims:
     - - Fuzzy stone placement
     - - Read and save SGF games and collections, open wBaduk NGF and Tygem GIB files
     - - Display formatted SGF comments using a
   - UX / flow hints (README):
     - - Fuzzy stone placement
     - - Read and save SGF games and collections, open wBaduk NGF and Tygem GIB files
   - Data / architecture notes:
     - - Fuzzy stone placement
     - - Read and save SGF games and collections, open wBaduk NGF and Tygem GIB files
   - Files read: `test/resources/engine-transcripts/manifest.json`, `docs/guides/building-tests.md`, `docs/guides/create-themes.md`, `docs/guides/debugging.md`, `docs/guides/engine-analysis-integration.md`

## ConfigCompass Change Control (`config-compass`)

Goal: Teach and support configuration management and change control.
Fold first: Measure: Templates and checklists; Measure: retrieval practice for concepts
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-ConfigCompass-v1.6.0.html` KD reader; `meta.updated` 2026-11-29, `meta.asOf` 2025-08-13, 3 levels, 11 activity bundles, 32 glossary entries, 0 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: binding organizational procedures, safety-critical decisions, complete annex coverage, independent human accessibility acceptance, local-file automatic storage across browsers, or unrestricted MIT redistribution; source-…
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## DealDojo Negotiation Guide (`deal-dojo`)

Goal: Prepare a person for a negotiation and let them practise.
Fold first: Measure: Scenario practice; Measure: feedback on choices; Measure: deliberate practice loops
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-DealDojo-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-18, 4 levels, 10 activity bundles, 28 glossary entries, 19 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This guide was not checked against the original course documents, current Ontario law, or any assessment rules, and it is not legal advice.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## DebtDial Capital Structure (`debt-dial`)

Goal: Let a learner see how debt and equity mix changes cost of capital.
Fold first: Measure: Interactive visualization with accessible text equivalent
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-DebtDial-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 11 activity bundles, 12 glossary entries, 4 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: The filing figures were not checked against the original filings, current prices or ratings. The tools are not investment, tax or legal advice.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## TickleTodo Tasks (`done-depot`)

Goal: Keep tasks and focus time in one simple place.
Fold first: Measure: Notifications and badging where stable; Measure: wake lock; Measure: recurring-task models

### Built-in content audit

- **Inventory**: `sources/apps/APPS-LIFE-TickleTodo-v1.3.12.html`; 8 bundled checklist templates (date 2026-10-31, `script#dd-bundled-checklists`).
- **Templates**: Apartment & House Hunting, DJI Mini 3 Pro Flight, Daily Habit Tracker, Daily Habits & Workout, Destinations, Moving Checklist, One Bag Travel, Road Trip
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`tastejs/todomvc`** (28980 stars, NOASSERTION, push 2026-06-06, relevance 2)
   - Layout roots: `.editorconfig`, `.gitattributes`, `.gitignore`, `.jscsrc`, `.jshintignore`, `.jshintrc`, `.mailmap`, `.nojekyll`
   - README features / claims:
     - - [React 19](examples/react)
     - - [Vue 3.5](examples/vue)
   - UX / flow hints (README):
     - - [React 19](examples/react)
     - - [Vue 3.5](examples/vue)
   - Data / architecture notes:
     - - [React 19](examples/react)
     - - [Vue 3.5](examples/vue)
   - Files read: `examples/angularjs_require/js/services/todoStorage.js`, `bower_components/bootstrap/package.json`, `bower_components/webcomponentsjs/package.json`, `examples/angular-dart/package.json`, `examples/angular/package.json`

2. **`HabitRPG/habitica`** (14348 stars, NOASSERTION, push 2026-12-02, relevance 2)
   - Layout roots: `.babelrc`, `.buildpacks`, `.codeclimate.yml`, `.dockerignore`, `.ebextensions`, `.editorconfig`, `.eslintignore`, `.eslintrc.js`
   - README features / claims:
     - * [Guidance for Blacksmiths](https://habitica.fandom.com/wiki/Guidance_for_Blacksmiths) - an introduction to the technologies used and how the software is organized.
     - * [Setting up Habitica Locally](https://github.com/HabitRPG/habitica/wiki/Setting-Up-Habitica-for-Local-Development) - how to set up a local install of Habitica for development and
   - UX / flow hints (README):
     - * [Guidance for Blacksmiths](https://habitica.fandom.com/wiki/Guidance_for_Blacksmiths) - an introduction to the technologies used and how the software is organized.
     - * [Setting up Habitica Locally](https://github.com/HabitRPG/habitica/wiki/Setting-Up-Habitica-for-Local-Development) - how to set up a local install of Habitica for development and
   - Data / architecture notes:
     - * [Guidance for Blacksmiths](https://habitica.fandom.com/wiki/Guidance_for_Blacksmiths) - an introduction to the technologies used and how the software is organized.
     - * [Setting up Habitica Locally](https://github.com/HabitRPG/habitica/wiki/Setting-Up-Habitica-for-Local-Development) - how to set up a local install of Habitica for development and
   - Files read: `migrations/archive/2017/achievement-restore.js`, `test/api/unit/libs/mongodb.js`, `package.json`

## PennyPlanner Budget (`frugal-ferret`)

Goal: Show where money goes, keep spending within budgets, and explore when a person can stop working, all on the device.
Fold first: Measure: Integer money math; Measure: import of bank CSVs; Measure: local encryption options

### Built-in content audit

- **Inventory**: `sources/apps/APPS-FINA-PennyPlanner-v1.4.28.html`; content-meta v1.4.0, date 2026-11-20, source: Content as shipped in this version: the starting categories for a new install (the block named ff-defaults: Groceries, R.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`actualbudget/actual`** (30624 stars, MIT, push 2026-12-03, relevance 5)
   - Layout roots: `.actrc`, `.agents`, `.claude`, `.coderabbit.yaml`, `.codex`, `.cursor`, `.devcontainer`, `.dockerignore`
   - README features / claims:
     - - Actual [discord](https://discord.gg/pRYNYr4W5A) community.
     - - Actual [Community Documentation](https://actualbudget.org/docs)
     - - loot-core - The core application that runs on any platform
   - UX / flow hints (README):
     - - Actual [discord](https://discord.gg/pRYNYr4W5A) community.
     - - Actual [Community Documentation](https://actualbudget.org/docs)
   - Data / architecture notes:
     - - loot-core - The core application that runs on any platform
     - - desktop-client - The desktop UI
   - Techniques (code evidence):
     - `packages/api/browser-worker.ts` L9: // file system, or in IndexedDB where sync access handles are unavailable.
   - Files read: `packages/api/browser-worker.ts`, `packages/api/models.ts`, `packages/ci-actions/package.json`, `package.json`, `packages/api/package.json`

2. **`paperclipai/paperclip`** (119116 stars, MIT, push 2026-12-03, relevance 5)
   - Layout roots: `.agents`
   - README features / claims:
     - - ✅ You want to build **autonomous AI organizations**
     - - ✅ You **coordinate many different agents** (OpenClaw, Codex, Claude, Cursor) toward a common goal
     - - ✅ Plugin system (e.g. add a knowledge base, custom tracing, queues, etc)
   - UX / flow hints (README):
     - - ✅ You want to build **autonomous AI organizations**
     - - ✅ You **coordinate many different agents** (OpenClaw, Codex, Claude, Cursor) toward a common goal
   - Data / architecture notes:
     - - ✅ You want to build **autonomous AI organizations**
     - - ✅ You **coordinate many different agents** (OpenClaw, Codex, Claude, Cursor) toward a common goal
   - Techniques (code evidence):
     - `README.md` L313: **Secrets & Storage** — Company secrets and per-person secret values, encrypted credential storage, local or S3-compatible file storage, att
     - `README.md` L121: Any agent, any runtime, one org chart. If it can receive a heartbeat, it's hired.
   - Files read: `cli/src/commands/board/store.ts`, `cli/src/config/store.ts`, `cli/src/install-store.ts`, `cli/src/prompts/database.ts`, `cli/src/prompts/storage.ts`

3. **`vikd1000/investment-council`** (85 stars, MIT, push 2026-08-10, relevance 2)
   - Layout roots: `.gitignore`, `CLAUDE.md`, `CONTEXT.md`, `HOW_TO_USE.md`, `LICENSE`, `README.md`, `_config`, `archive`
   - README features / claims:
     - - **21 real investor styles, not just names.** Each investor has their own scoring rules, based on how they actually think about money. Michael Burry looks for hidden risk. Peter L
     - - **Math and opinions are kept separate.** A plain Python script does all the number crunching. The AI only adds the reasoning on top. A checker script (`validate.py`) makes sure t
     - - **It knows about taxes.** If you tell it what you already own, it's smart about which account to sell from first, so you don't pay tax you didn't need to. It recognizes both Cana
   - UX / flow hints (README):
     - - `TICKERS` — the stocks or funds you want to look at
     - - `CAPITAL` — how much money you have to invest
   - Data / architecture notes:
     - - `TICKERS` — the stocks or funds you want to look at
     - - `CAPITAL` — how much money you have to invest
   - Red team: Low star count; treat as niche reference.

## GearGuardian Care Guides (`gear-guardian`)

Goal: Get a person through setting up and caring for everyday gear (car, camera, espresso machine, VR headset, streamer, handheld PC, drum kit) with clear steps.
Fold first: Measure: source citations; Measure: Step state saved offline; Measure: device-specific variants

### Built-in content audit

- **Inventory**: `sources/apps/APPS-TECH-GearGuardian-v1.5.5.html` KD reader; `meta.updated` 2026-11-20, `meta.asOf` 2026-10-02, 10 levels, 22 activity bundles, 59 glossary entries, 14 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: No battery test, installation, camera, lens, drone flight or machine service was carried out. The exact LatteGo EP code and the RAV4 battery label are unknown. Prices are from 2026-10-02 for Ottawa. No procedure here was…
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/memvid/memvid (see FOSS survey evidence paths).



1. **`memvid/memvid`** (17449 stars, Apache-2.0, push 2026-07-14, relevance 3)
   - Layout roots: `.dockerignore`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `CHANGELOG.md`, `CLAUDE.md`, `CODE_OF_CONDUCT.md`
   - README features / claims:
     - -   Append-only writes without modifying or corrupting existing data
     - -   Queries over past memory states
     - -   Timeline-style inspection of how knowledge evolves
   - UX / flow hints (README):
     - -   Append-only writes without modifying or corrupting existing data
     - -   Queries over past memory states
   - Data / architecture notes:
     - -   Append-only writes without modifying or corrupting existing data
     - -   Queries over past memory states
   - Techniques (code evidence):
     - `docs/i18n/README.bn.md` L198: | `encryption`        | Password-based encryption capsules (.mv2e)     |
     - `docs/i18n/README.cs.md` L164: | `encryption`        | Kapsle šifrované pomocí hesla (.mv2e)                 |
     - `docs/i18n/README.cs.md` L111: Memvid je přenosná paměťová vrstva bez serveru, která poskytuje agentům AI trvalou paměť a rychlé vyvolání. Protože je modelově nezávislá, m
     - `docs/i18n/README.es.md` L177: | `encryption`        | Cápsulas cifradas con contraseña (.mv2e)                           |
     - `docs/i18n/README.es.md` L123: Memvid es una capa de memoria portable y serverless que da a los agentes de IA memoria persistente y recuerdo rápido. Como es agnóstica al m
     - `README.md` L156: | `encryption`        | Password-based encryption capsules (.mv2e)                       |
   - Files read: `docs/i18n/CONTRIBUTING_TRANSLATIONS.md`, `docs/i18n/README.ar.md`, `docs/i18n/README.bn.md`, `docs/i18n/README.cs.md`, `docs/i18n/README.es.md`

2. **`zainudinnoori/gitmanual`** (299 stars, MIT, push 2026-11-25, relevance 8)
   - Layout roots: `.env.example`, `.github`, `.gitignore`, `AGENTS.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `DESIGN.md`, `LICENSE`
   - README features / claims:
     - - **Before you start**: three quick answers. Is it free (its license)? Is it still maintained? How widely is it used?
     - - **Start here**: the best way in for your system. The options are a ready-made download, the maintainers' own setup guide (shown inline), the project's website and docs, a setup s
     - - **Will it work on my device?**: a yes, maybe or no for your system and chip, with reasons. It's based on the release files, install commands, Windows/WSL needs, separate devices 
   - UX / flow hints (README):
     - - **Before you start**: three quick answers. Is it free (its license)? Is it still maintained? How widely is it used?
     - - **Start here**: the best way in for your system. The options are a ready-made download, the maintainers' own setup guide (shown inline), the project's website and docs, a setup s
   - Data / architecture notes:
     - - **Before you start**: three quick answers. Is it free (its license)? Is it still maintained? How widely is it used?
     - - **Start here**: the best way in for your system. The options are a ready-made download, the maintainers' own setup guide (shown inline), the project's website and docs, a setup s
   - Files read: `extension/manifest.json`, `lib/advertise-store.ts`, `package.json`
   - Red team: Low star count; treat as niche reference.

3. **`SciSharp/LLamaSharp`** (3833 stars, MIT, push 2026-12-01, relevance 6)
   - Layout roots: `.editorconfig`, `.github`, `.gitignore`, `.gitmodules`, `Assets`, `CONTRIBUTING.md`, `LICENSE`, `LLama.Benchmark`
   - README features / claims:
     - - [Quick start](https://scisharp.github.io/LLamaSharp/latest/QuickStart/)
     - - [Ask AI via deep-wiki](https://deepwiki.com/SciSharp/LLamaSharp)
     - - [BotSharp](https://github.com/SciSharp/BotSharp): an open source machine learning framework for AI Bot platform builder.
   - UX / flow hints (README):
     - - [Quick start](https://scisharp.github.io/LLamaSharp/latest/QuickStart/)
     - - [Ask AI via deep-wiki](https://deepwiki.com/SciSharp/LLamaSharp)
   - Data / architecture notes:
     - - [Quick start](https://scisharp.github.io/LLamaSharp/latest/QuickStart/)
     - - [Ask AI via deep-wiki](https://deepwiki.com/SciSharp/LLamaSharp)
   - Techniques (code evidence):
     - `docs/AdvancedTutorials/CustomizeNativeLibraryLoading.md` L183: List<string> searchDirectoriesForDownload = [settings.LocalDir!];
     - `README.md` L156: await foreach ( // Generate the response streamingly.
   - Files read: `docs/xmldocs/llama.batched.conversation.state.md`, `docs/xmldocs/llama.llamacontext.state.md`, `docs/AdvancedTutorials/CustomizeNativeLibraryLoading.md`, `docs/Architecture.md`, `docs/ContributingGuide.md`

## GlobalGambit Strategy Reader (`global-gambit`)

Goal: Teach strategy, marketing and international business.
Fold first: Measure: Case analysis; Measure: interleaved practice; Measure: retrieval
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-GlobalGambit-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 11 activity bundles, 31 glossary entries, 6 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This reader was not checked against the original coursepacks, lectures, readings, rubrics or assignment guides. It is a study aid, not a substitute for the course.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## WalkthroughWizard Game Guides (`hades-eris-protocol`)

Goal: Guide a player through one Hades build in order.
Fold first: Measure: Version tagging of game patches; Measure: quick-glance layout

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-WalkthroughWizard-v1.2.2.html` (209 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`donchitos/claude-code-game-studios`** (41862 stars, MIT, push 2026-11-09, relevance 3)
   - Layout roots: `.claude`
   - README features / claims:
     - - **The first build.** In a blind comparison on three game ideas, the brief
     - - **Growing.** One game was grown from its first build through six stories
     - - **Not yet shown:** the engine route (Godot, Unity, Unreal) and deepening one
   - UX / flow hints (README):
     - - **Change it by asking.** Each change is checked against what you said to
     - - **Share it.** A clean copy without the panel and the working files, ready
   - Data / architecture notes:
     - - **Playable first** — a game you can play before documents about it
     - - **MDA Framework** — Mechanics, Dynamics, Aesthetics analysis for game design
   - Files read: `.claude/engines/web/scaffold/package.json`, `.claude/engines/web/starters/phaser/package.json`, `.claude/engines/web/starters/pixi/package.json`, `.claude/engines/web/starters/three/package.json`, `docs/CLAUDE.md`

2. **`bobeff/open-source-games`** (18885 stars, CC0-1.0, push 2026-02-25, relevance 2)
   - Layout roots: `CONTRIBUTING.md`, `LICENSE`, `README.md`, `scripts`
   - README features / claims:
     - - [Action games](#action-games)
     - - [Adventure games](#adventure-games)
     - - **[Hypersomnia](https://hypersomnia.io)** - Competitive top-down shooter with extreme dynamics and pixely nostalgia. Comes with a built-in map Editor. [[source]](https://github.c
   - UX / flow hints (README):
     - - [Action games](#action-games)
     - - [Adventure games](#adventure-games)
   - Data / architecture notes:
     - - [Action games](#action-games)
     - - [Adventure games](#adventure-games)
   - Techniques (code evidence):
     - `README.md` L261: - **[Warzone 2100](https://wz2100.net)** -  A free, open source, 3D real-time strategy game with a story-driven single-player campaign, onli

3. **`jakubkrehel/skills`** (13388 stars, MIT, push 2026-11-19, relevance 2)
   - Layout roots: `.claude-plugin`, `.gitattributes`, `AGENTS.md`, `CLAUDE.md`, `LICENSE`, `README.md`, `opencode.json`, `skills`
   - README features / claims:
     - - [**better-interface**](skills/better-interface/SKILL.md): Reviews a screen, flow or whole interface across **accessibility**, **layout**, **writing**, **typography**, **color**, 
     - - [**better-ui**](skills/better-ui/SKILL.md): Polishes surfaces and icons with exact values for **border radius**, **optical alignment**, **shadows** and **icon states**.
   - UX / flow hints (README):
     - - [**better-interface**](skills/better-interface/SKILL.md): Reviews a screen, flow or whole interface across **accessibility**, **layout**, **writing**, **typography**, **color**, 
     - - [**better-ui**](skills/better-ui/SKILL.md): Polishes surfaces and icons with exact values for **border radius**, **optical alignment**, **shadows** and **icon states**.
   - Data / architecture notes:
     - - [**better-interface**](skills/better-interface/SKILL.md): Reviews a screen, flow or whole interface across **accessibility**, **layout**, **writing**, **typography**, **color**, 
     - - [**better-ui**](skills/better-ui/SKILL.md): Polishes surfaces and icons with exact values for **border radius**, **optical alignment**, **shadows** and **icon states**.

## Omnevum hub (`hub`)

Goal: Omnevum hub
Fold first: Measure: pwa; Measure: offline; Measure: service

### Built-in content audit

- **Inventory**: Hub shell from `builder/build.py`; service worker template `builder/sw.template.js` (not Workbox).
- **Evidence read**: worker template is 169 lines; precache list built at compile time.
- **Add / fix / cut (evidence-linked)**:
  - **Add** (PWA): Study cache strategies in https://github.com/GoogleChrome/workbox (`demos/src/workbox-expiration/sw.js` in survey); fold into `builder/sw.template.js`, not a runtime CDN.
  - **Fix** (quality gate): Run Lighthouse PWA checks from https://github.com/GoogleChrome/lighthouse against built `site/` in CI.



1. **`GoogleChrome/lighthouse`** (31285 stars, Apache-2.0, push 2026-12-02, relevance 6)
   - Layout roots: `.codecov.yml`, `.cz-config.js`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.mailmap`, `.npmignore`
   - README features / claims:
     - - Using Lighthouse
     - - [Using Lighthouse in Chrome DevTools](#using-lighthouse-in-chrome-devtools)
     - - [Dealing with variance](./docs/variability.md)
   - UX / flow hints (README):
     - - Using Lighthouse
     - - [Using Lighthouse in Chrome DevTools](#using-lighthouse-in-chrome-devtools)
   - Data / architecture notes:
     - - Using Lighthouse
     - - [Using Lighthouse in Chrome DevTools](#using-lighthouse-in-chrome-devtools)
   - Techniques (code evidence):
     - `cli/test/fixtures/manifest.json` L31: "start_url": "http://localhost:10503/offline-ready.html",
     - `core/gather/driver/storage.js` L14: * @description A warning that previously-saved data may have affected the measured performance and instructions on how to avoid the problem.
   - Files read: `cli/test/fixtures/manifest.json`, `clients/extension/manifest.json`, `build/build-ard-schema.js`, `cli/test/fixtures/simple-worker.js`, `core/gather/driver/storage.js`

2. **`GoogleChrome/workbox`** (13073 stars, MIT, push 2026-12-03, relevance 6)
   - Layout roots: `.gitattributes`, `.github`, `.gitignore`, `.husky`, `.ncurc.js`, `.nvmrc`, `.prettierignore`, `CODE_OF_CONDUCT.md`
   - README features / claims:
     - - [Overview](https://developer.chrome.com/docs/workbox/)
     - - [Get started](https://developer.chrome.com/docs/workbox/what-is-workbox)
   - UX / flow hints (README):
     - - [Overview](https://developer.chrome.com/docs/workbox/)
     - - [Get started](https://developer.chrome.com/docs/workbox/what-is-workbox)
   - Data / architecture notes:
     - - [Overview](https://developer.chrome.com/docs/workbox/)
     - - [Get started](https://developer.chrome.com/docs/workbox/what-is-workbox)
   - Techniques (code evidence):
     - `demos/src/workbox-background-sync-demo/sw.js` L2: 'https://storage.googleapis.com/workbox-cdn/releases/6.1.5/workbox-sw.js',
     - `demos/src/workbox-broadcast-update-demo/sw.js` L2: 'https://storage.googleapis.com/workbox-cdn/releases/6.1.5/workbox-sw.js',
     - `demos/src/workbox-cacheable-response/sw.js` L2: 'https://storage.googleapis.com/workbox-cdn/releases/6.1.5/workbox-sw.js',
     - `demos/src/workbox-core/sw.js` L2: 'https://storage.googleapis.com/workbox-cdn/releases/6.1.5/workbox-sw.js',
     - `demos/src/workbox-expiration/sw.js` L2: 'https://storage.googleapis.com/workbox-cdn/releases/6.1.5/workbox-sw.js',
     - `demos/src/workbox-expiration/sw.js` L19: const openCache = await caches.open('demo-cache-for-expiration');
   - Files read: `demos/src/workbox-background-sync-demo/sw.js`, `demos/src/workbox-broadcast-update-demo/sw.js`, `demos/src/workbox-cacheable-response/sw.js`, `demos/src/workbox-core/sw.js`, `demos/src/workbox-expiration/sw.js`

3. **`vite-pwa/vite-plugin-pwa`** (4319 stars, MIT, push 2026-12-01, relevance 9)
   - Layout roots: `.github`, `.gitignore`, `.npmrc`, `.vscode`, `CONTRIBUTING.md`, `LICENSE`, `README.md`, `client.d.ts`
   - README features / claims:
     - - 📖 [**Documentation & guides**](https://vite-pwa-org.netlify.app/)
     - - 👌 **Zero-Config**: sensible built-in default configs for common use cases
     - - 🔩 **Extensible**: expose the full ability to customize the behavior of the plugin
   - UX / flow hints (README):
     - - 📖 [**Documentation & guides**](https://vite-pwa-org.netlify.app/)
     - - 👌 **Zero-Config**: sensible built-in default configs for common use cases
   - Data / architecture notes:
     - - 📖 [**Documentation & guides**](https://vite-pwa-org.netlify.app/)
     - - 👌 **Zero-Config**: sensible built-in default configs for common use cases
   - Techniques (code evidence):
     - `examples/vanilla-js-custom-sw/service-worker/sw.js` L1: import { clientsClaim } from 'workbox-core'
     - `examples/vanilla-js-custom-sw/service-worker/sw.js` L17: // to allow work offline
     - `examples/vue-router/src/my-worker.js` L7: self.postMessage({ msg: `${msg} - ${counter++}`, mode })
     - `docs/guide/register-service-worker.md` L38: if('serviceWorker' in navigator) {
     - `docs/guide/service-worker-precache.md` L2: title: Service Worker Precache | Guide
     - `docs/guide/service-worker-precache.md` L9: Since we are going to add PWA to your application, we need to configure the service worker so that your application can work offline. To do 
   - Files read: `examples/vanilla-js-custom-sw/service-worker/sw.js`, `examples/vue-router/src/my-worker.js`, `docs/guide/register-service-worker.md`, `docs/guide/service-worker-precache.md`, `docs/guide/service-worker-strategies-and-behaviors.md`

## HumHaven Radio (`humhaven-radio`)

Goal: Play ambient sound, focus mixes and offline-friendly radio without sending listening data away.
Fold first: Measure: Web Audio offline playback; Measure: local persistence; Measure: accessible controls

### Built-in content audit

- **Inventory**: `sources/apps/APPS-LIFE-HumHaven-v0.1.0.html` (125 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`offline-music-player/offline-music-player.github.io`** (1 stars, MIT, push 2026-08-03, relevance 11)
   - Layout roots: `LICENSE`, `README.md`, `assets`, `bar.html`, `changelog.html`, `contact.html`, `index.html`, `neon-music-player.apk`
   - README features / claims:
     - - 100% client-side: no servers, no accounts
     - - Supporst audio formats: MP3, WAV, OGG, M4A, FLAC
     - - Clean UIO with themes and light/dark mode
   - UX / flow hints (README):
     - - Simple to use (open a file and play music)
     - - Offline-friendly (no network needed for playback)
   - Data / architecture notes:
     - - `index.html` - main app
     - - `styles.css` - styles
   - Techniques (code evidence):
     - `README.md` L64: - Playlist and settings are stored in your browser (IndexedDB/local storage).
     - `README.md` L1: # Offline Music Player
   - Red team: Low star count; treat as niche reference.

2. **`juliomauro/zerotrola`** (0 stars, MIT, push 2026-12-01, relevance 3)
   - Layout roots: `.github`, `.gitignore`, `CMakeLists.txt`, `CMakePresets.json`, `LICENSE`, `README.md`, `app-builder.json`, `assets`
   - README features / claims:
     - - **Folder-based library** — one folder is one album; browse and play FLAC / MP3 / WAV.
     - - **Original track order** preserved by natural filename sort.
     - - **Screen-off playback** — the backlight blanks after an idle timeout (configurable)
   - UX / flow hints (README):
     - - **It plays with the screen fully off.** Press a key and the backlight comes back.
     - - **It keeps albums in their original track order** — tracks play in the natural
   - Data / architecture notes:
     - - **Model** — folder library and the audio engine.
     - - **ViewModel** (`BaseViewModel`) — owns playback and navigation state, exposes it
   - Files read: `docs/STORE_SUBMISSION.md`
   - Red team: Low star count; treat as niche reference.

## LeadLantern Leadership Reader (`lead-lantern`)

Goal: Teach perception, communication and leadership skills.
Fold first: Measure: Scenario practice; Measure: spaced retrieval; Measure: reflection
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-LeadLantern-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 9 activity bundles, 26 glossary entries, 7 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This reader was not checked against the original lecture slides, readings, textbook or any assessment rules. It is a study aid, not a substitute for the course.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## PromptPlayground AI Chat (`modeltab`)

Goal: Chat with an AI model on the user's own key, keep and reuse prompts, and turn AI chat exports into clean Markdown, privately.
Fold first: Measure: Streaming responses; Measure: current model price data; Measure: key storage safety

### Built-in content audit

- **Inventory**: `sources/apps/APPS-TOOL-PromptPlayground-v0.6.12.html`; content-meta v1, date 2026-10-31, source: No bundled content. The reading rules are code (see Help, Formats); content as shipped in this version..
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`f/prompts.chat`** (179169 stars, NOASSERTION, push 2026-12-03, relevance 2)
   - Layout roots: `.claude-plugin`, `.commandcode`, `.dockerignore`, `.env.example`, `.github`, `.gitignore`, `.vercelignore`, `AGENTS.md`
   - README features / claims:
     - - **[Bots](https://prompts.chat/bots)** — Share and discover bots (OpenClaw, Hermes Agent, Grok Bot, and more). Each bot page has install instructions per platform, the computer it
     - - **[Bot Teams](https://prompts.chat/bots/teams)** — Groups of bots that hand work off to each other, shown as an interactive graph. Upvote a team or install every bot in it at onc
     - - **Source code and site-authored content** is licensed under the [MIT License](LICENSE-MIT),
   - UX / flow hints (README):
     - - **[Bots](https://prompts.chat/bots)** — Share and discover bots (OpenClaw, Hermes Agent, Grok Bot, and more). Each bot page has install instructions per platform, the computer it
     - - **[Bot Teams](https://prompts.chat/bots/teams)** — Groups of bots that hand work off to each other, shown as an interactive graph. Upvote a team or install every bot in it at onc
   - Data / architecture notes:
     - - **[Bots](https://prompts.chat/bots)** — Share and discover bots (OpenClaw, Hermes Agent, Grok Bot, and more). Each bot page has install instructions per platform, the computer it
     - - **[Bot Teams](https://prompts.chat/bots/teams)** — Groups of bots that hand work off to each other, shown as an interactive graph. Upvote a team or install every bot in it at onc
   - Techniques (code evidence):
     - `packages/raycast-extension/package.json` L42: "description": "Download and cache all prompts for offline use",
   - Files read: `packages/prompts.chat/package.json`, `package.json`, `packages/raycast-extension/package.json`, `packages/prompts.chat/src/index.ts`, `src/app/api/prompts/[id]/restore/route.ts`

2. **`leeoniya/uPlot`** (10693 stars, MIT, push 2026-12-03, relevance 5)
   - Layout roots: `.editorconfig`, `.github`, `.gitignore`, `LICENSE`, `README.md`, `bench`
   - README features / claims:
     - - Multiple series w/toggle
     - - Multiple y-axes, scales & grids
     - - Temporal or numeric x-axis
   - UX / flow hints (README):
     - - Multiple series w/toggle
     - - Multiple y-axes, scales & grids
   - Data / architecture notes:
     - - Multiple series w/toggle
     - - Multiple y-axes, scales & grids
   - Techniques (code evidence):
     - `docs/data-modes.md` L3: uPlot supports two data modes. `mode: 1` is the default. `mode: 2` uses per-series facets.
     - `docs/investigations/adaptive-asinh-scan-simplification.md` L12: The public `uPlot.scan()` API is unreleased.
     - `docs/investigations/band-rendering-performance.md` L35: **Current work:** `fillStroke()` in `src/uPlot.js` constructs a bounds `Path2D` for each active pass.
     - `docs/investigations/band-scale-plan.md` L53: - [Core scales](../../src/uPlot.js): `initValToPct()`, `valToPos()`, and `posToVal()`.
     - `README.md` L35: - [Data streaming (live update)](https://leeoniya.github.io/uPlot/demos/stream-data.html)
     - `README.md` L1: <h2><img src="uPlot.svg" alt="uPlot logo" height="36" align="top"> μPlot</h2>
   - Files read: `docs/data-modes.md`, `docs/investigations/adaptive-asinh-scan-simplification.md`, `docs/investigations/axis-size-performance.md`, `docs/investigations/band-rendering-performance.md`, `docs/investigations/band-scale-plan.md`

3. **`dice2o/BingGPT`** (8838 stars, Apache-2.0, push 2024-02-08, relevance 3)
   - Layout roots: `.gitignore`, `LICENSE`, `README.md`, `bg.png`, `forge.config.js`, `icon.icns`, `icon.ico`, `icon.png`
   - README features / claims:
     - - Chat with new Bing without installing Microsoft Edge or browser plugins
     - - Export full conversation to Markdown, PNG or PDF
     - - Customize appearance (theme & font size)
   - UX / flow hints (README):
     - - Sign in to your Microsoft account
     - - Start chatting
   - Data / architecture notes:
     - - [BingGPT-0.3.7-win32-x64-Setup.exe](https://github.com/dice2o/BingGPT/releases/download/v0.3.7/BingGPT-0.3.7-win32-x64-Setup.exe) (Installer)
     - - [BingGPT-0.3.7-win32-x64.zip](https://github.com/dice2o/BingGPT/releases/download/v0.3.7/BingGPT-0.3.7-win32-x64.zip) (Portable)
   - Files read: `package.json`

## MoralMap Ethics Guide (`moral-map`)

Goal: Prepare learners to reason about business ethics and career choices.
Fold first: Measure: Case-based learning; Measure: reflection prompts; Measure: retrieval practice
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-MoralMap-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-18, 3 levels, 7 activity bundles, 27 glossary entries, 12 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This guide was not checked against the original course readings, lectures or cases, current law in any place, or any assessment rules, and it is not legal, compliance or career advice.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## NoodleNudge Journal (`noodle-nudge`)

Goal: Help a person reflect each day and notice change over time, privately.
Fold first: Measure: Local-first storage durability (persistent storage); Measure: export and restore; Measure: structured prompts from reflection research

### Built-in content audit

- **Inventory**: `sources/apps/APPS-LIFE-NoodleNudge-v1.7.10.html` (922 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`Eplisium/omega-journal`** (2 stars, MIT, push 2026-12-01, relevance 13)
   - Layout roots: `.github`, `.gitignore`, `.shellcheckrc`, `.swiftlint.yml`, `AGENTS.md`, `CHANGELOG.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`
   - README features / claims:
     - - **Writing first.** Open the app and start typing. A native Markdown editor with live split preview, focus and typewriter modes, templates, and daily prompts.
     - - **Yours, locally.** Entries live in a SQLite database on your Mac. Entry text, attachments, and automatic backups are encrypted with a key kept in your Keychain. No sign-up, no s
     - - [New in 1.3](#new-in-13)
   - UX / flow hints (README):
     - - **Writing first.** Open the app and start typing. A native Markdown editor with live split preview, focus and typewriter modes, templates, and daily prompts.
     - - **Yours, locally.** Entries live in a SQLite database on your Mac. Entry text, attachments, and automatic backups are encrypted with a key kept in your Keychain. No sign-up, no s
   - Data / architecture notes:
     - - [`DatabaseManager.swift`](Sources/OmegaJournal/Data/DatabaseManager.swift) and `DatabaseManager+*.swift`: connection, migrations, entries, tags, notebooks, FTS, attachments, chec
     - - [`JournalViewModel.swift`](Sources/OmegaJournal/ViewModels/JournalViewModel.swift) and extensions: published state, mutations, imports, search, reflection.
   - Techniques (code evidence):
     - `docs/app-store/SUBMISSION.md` L118: - [ ] No Keychain password prompt loop: the encryption key is read from the login keychain and copied to the app's keychain group.
     - `docs/app-store/metadata.md` L14: Private, encrypted Mac diary
     - `docs/app-store/metadata.md` L67: diary,journaling,private,encrypted,mood,tracker,markdown,gratitude,reflection,notes,writing,offline
     - `docs/app-store/review-notes.md` L10: Omega Journal is a private, offline journal for the Mac. There is no account, no sign-in and no server. The only network entitlement is outg
     - `docs/app-store/review-notes.md` L10: Omega Journal is a private, offline journal for the Mac. There is no account, no sign-in and no server. The only network entitlement is outg
     - `README.md` L39: - **Yours, locally.** Entries live in a SQLite database on your Mac. Entry text, attachments, and automatic backups are encrypted with a key
   - Files read: `docs/app-store/SUBMISSION.md`, `docs/app-store/metadata.md`, `docs/app-store/privacy-policy.md`, `docs/app-store/review-notes.md`, `docs/app-store/screenshots.md`
   - Red team: Low star count; treat as niche reference.

2. **`intrepidkarthi/dailyvox`** (25 stars, MIT, push 2026-12-03, relevance 5)
   - Layout roots: `.design-sync`, `.githooks`, `.github`, `.gitignore`, `.swiftlint.yml`, `ARCHITECTURE.md`, `CHANGELOG.md`, `CODE_OF_CONDUCT.md`
   - README features / claims:
     - - **Mind** — communication style, vocabulary, reasoning
     - - **Heart** — emotional signature, sentiment arc, mood triggers
     - - **Biometric lock** — Face ID / Touch ID
   - UX / flow hints (README):
     - - **Mind** — communication style, vocabulary, reasoning
     - - **Heart** — emotional signature, sentiment arc, mood triggers
   - Data / architecture notes:
     - - **Mind** — communication style, vocabulary, reasoning
     - - **Heart** — emotional signature, sentiment arc, mood triggers
   - Techniques (code evidence):
     - `README.md` L128: Zero network calls. Zero third-party SDKs. Zero analytics. Apple's strictest privacy label: **"Data Not Collected."** Your journal is encryp
     - `README.md` L101: | **Works offline** | Fully | Partial or none |
   - Red team: Low star count; treat as niche reference.

## ProjectPopQuiz Exams (`pmquiz`)

Goal: Prepare a learner to pass a project management certification exam.
Fold first: Measure: Spaced and interleaved retrieval; Measure: item analysis; Measure: adaptive weak-topic review

### Built-in content audit

- **Inventory**: `sources/apps/APPS-WORK-ProjectPopQuiz-v1.7.14.html`; 8 embedded banks, 1774 `questionText` occurrences, content date 2026-10-31 (`script#pmq-banks`).
- **Libraries**: FSRS-5 scheduler implemented in-page (Help cites published algorithm; no FSRS library bundle).
- **Add / fix / cut (evidence-linked)**:
  - **Fix**: Diff default FSRS weights against https://github.com/open-spaced-repetition/fsrs4anki (canonical parameter file in that repo); keep in-app parity note in Help.



1. **`open-spaced-repetition/fsrs4anki`** (4156 stars, MIT, push 2026-08-14, relevance 4)
   - Layout roots: `.all-contributorsrc`, `.github`, `.gitignore`, `CITATION.cff`, `LICENSE`, `README.md`, `archive`, `docs`
   - README features / claims:
     - - [Introduction](#introduction)
     - - [How to Get Started?](#how-to-get-started)
     - - The scheduler replaces Anki's built-in scheduler and schedules the cards according to the FSRS algorithm.
   - UX / flow hints (README):
     - - [Introduction](#introduction)
     - - [How to Get Started?](#how-to-get-started)
   - Data / architecture notes:
     - - [Introduction](#introduction)
     - - [How to Get Started?](#how-to-get-started)
   - Techniques (code evidence):
     - `docs/tutorial.md` L5: [![Star on GitHub](https://img.shields.io/github/stars/open-spaced-repetition/fsrs4anki.svg?style=social)](https://github.com/open-spaced-re
     - `README.md` L2: <a href="https://github.com/open-spaced-repetition/fsrs4anki/wiki">
   - Files read: `docs/tutorial.md`

2. **`Aaryan1524/Visualize`** (210 stars, MIT, push 2026-12-03, relevance 3)
   - Layout roots: `.github`, `.gitignore`, `CHANGELOG.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `LICENSE`, `README.md`, `SECURITY.md`
   - README features / claims:
     - - **Color Lock:** Structural hardware uses strictly 4 monochrome tokens (`clayLight`, `clayMid`, `clayDark`, `graphite`). Saturated accents (`orange`, `cobalt`, `ember`, `teal`, `g
     - - **Volumetric WebGL Over Rigid Tubes:** Invisible physical forces use real procedural GLSL shaders (`airVolume` fBM mist, `jetPlume` Mach-diamond exhaust, volumetric `combustorRin
     - - **Zero self-grading:** `studio-review.mjs` generates two disjoint fresh-context verifier briefs (one audits `model.mjs` + config without screenshots; one audits **only** the 4 fr
   - UX / flow hints (README):
     - - **Color Lock:** Structural hardware uses strictly 4 monochrome tokens (`clayLight`, `clayMid`, `clayDark`, `graphite`). Saturated accents (`orange`, `cobalt`, `ember`, `teal`, `g
     - - **Volumetric WebGL Over Rigid Tubes:** Invisible physical forces use real procedural GLSL shaders (`airVolume` fBM mist, `jetPlume` Mach-diamond exhaust, volumetric `combustorRin
   - Data / architecture notes:
     - - **Color Lock:** Structural hardware uses strictly 4 monochrome tokens (`clayLight`, `clayMid`, `clayDark`, `graphite`). Saturated accents (`orange`, `cobalt`, `ember`, `teal`, `g
     - - **Volumetric WebGL Over Rigid Tubes:** Invisible physical forces use real procedural GLSL shaders (`airVolume` fBM mist, `jetPlume` Mach-diamond exhaust, volumetric `combustorRin
   - Techniques (code evidence):
     - `README.md` L40: Every animation and screenshot below is captured directly from a standalone, offline HTML page built with **Visualize Studio v3.1**.
   - Files read: `examples/attention/model.ts`, `examples/lru/model.ts`, `examples/retries/model.ts`, `package.json`, `docs/roadmap/engineer-mode-issues.md`
   - Red team: Low star count; treat as niche reference.

3. **`emrealtindag/ai-path`** (85 stars, MIT, push 2026-12-01, relevance 2)
   - Layout roots: `.gitignore`, `3d-vision`, `LICENSE`, `README.md`, `autonomy-flight`, `cs`, `embedded`, `math`
   - README features / claims:
     - - **[math/linear-algebra/](./math/linear-algebra/)**: vector spaces, subspaces, linear independence, basis and dimension, inner product spaces, projections and orthogonalization (g
     - - **multivariate calculus**: scalar and vector fields, partial derivatives, gradients, directional derivatives, jacobian and hessian matrices, taylor series expansions, chain rule 
     - - **[cs/](./cs/)**: fundamental data structures (arrays, linked lists, trees, graphs, heaps, hash tables), algorithmic complexity and big-o analysis, sorting and searching algorith
   - UX / flow hints (README):
     - - **[math/linear-algebra/](./math/linear-algebra/)**: vector spaces, subspaces, linear independence, basis and dimension, inner product spaces, projections and orthogonalization (g
     - - **multivariate calculus**: scalar and vector fields, partial derivatives, gradients, directional derivatives, jacobian and hessian matrices, taylor series expansions, chain rule 
   - Data / architecture notes:
     - - **[math/linear-algebra/](./math/linear-algebra/)**: vector spaces, subspaces, linear independence, basis and dimension, inner product spaces, projections and orthogonalization (g
     - - **multivariate calculus**: scalar and vector fields, partial derivatives, gradients, directional derivatives, jacobian and hessian matrices, taylor series expansions, chain rule 
   - Red team: Low star count; treat as niche reference.

## ProcessPilot Operations Reader (`process-pilot`)

Goal: Teach operations, processes and project management.
Fold first: Measure: Worked examples; Measure: practice scenarios; Measure: retrieval practice
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-ProcessPilot-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-07, 3 levels, 8 activity bundles, 26 glossary entries, 2 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This reader was not checked against the original course readings, lectures or cases, and its practice numbers are made up for learning.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## RiffReady Music Practice (`riffready-music-practice`)

Goal: Let a musician practise offline with tab playback, a metronome, a tuner and local score import.
Fold first: Measure: alphaTab 1.9.0 (MPL-2.0) with worker blob URLs; Measure: Web Audio and AudioWorklet playback; Measure: SONiVOX sf3 soundfont size versus quality

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-RiffReady-v0.1.0.html` (3410 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`offline-music-player/offline-music-player.github.io`** (1 stars, MIT, push 2026-08-03, relevance 7)
   - Layout roots: `LICENSE`, `README.md`, `assets`, `bar.html`, `changelog.html`, `contact.html`, `index.html`, `neon-music-player.apk`
   - README features / claims:
     - - 100% client-side: no servers, no accounts
     - - Supporst audio formats: MP3, WAV, OGG, M4A, FLAC
     - - Clean UIO with themes and light/dark mode
   - UX / flow hints (README):
     - - Simple to use (open a file and play music)
     - - Offline-friendly (no network needed for playback)
   - Data / architecture notes:
     - - `index.html` - main app
     - - `styles.css` - styles
   - Techniques (code evidence):
     - `README.md` L64: - Playlist and settings are stored in your browser (IndexedDB/local storage).
     - `README.md` L1: # Offline Music Player
   - Red team: Low star count; treat as niche reference.

2. **`juliomauro/zerotrola`** (0 stars, MIT, push 2026-12-01, relevance 2)
   - Layout roots: `.github`, `.gitignore`, `CMakeLists.txt`, `CMakePresets.json`, `LICENSE`, `README.md`, `app-builder.json`, `assets`
   - README features / claims:
     - - **Folder-based library** — one folder is one album; browse and play FLAC / MP3 / WAV.
     - - **Original track order** preserved by natural filename sort.
     - - **Screen-off playback** — the backlight blanks after an idle timeout (configurable)
   - UX / flow hints (README):
     - - **It plays with the screen fully off.** Press a key and the backlight comes back.
     - - **It keeps albums in their original track order** — tracks play in the natural
   - Data / architecture notes:
     - - **Model** — folder library and the audio engine.
     - - **ViewModel** (`BaseViewModel`) — owns playback and navigation state, exposes it
   - Files read: `docs/STORE_SUBMISSION.md`
   - Red team: Low star count; treat as niche reference.

## ScopeScribe Requirements Guide (`scope-scribe`)

Goal: Help someone turn real needs into clear, testable requirements, then write a clear statement of work and evaluation criteria.
Fold first: Measure: plain-language checks

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-ScopeScribe-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-18, 6 levels, 14 activity bundles, 27 glossary entries, 15 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Levels 1 to 3 were written in plain words from public references observed on 2026-11-30; their wording was not rechecked line by line against those references, and no reference licence was confirmed. Levels 4 to 6 were n…
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/tractorjuice/arc-kit (see FOSS survey evidence paths).



1. **`tractorjuice/arc-kit`** (2293 stars, NOASSERTION, push 2026-12-03, relevance 3)
   - Layout roots: `.agents`, `.arckit`
   - README features / claims:
     - - [Architecture principles](https://arckit.org/guide/principles.html) and a [project plan](https://arckit.org/guide/plan.html)
     - - [Stakeholder analysis](https://arckit.org/guide/stakeholders.html): a stakeholder map with each group's drivers, goals and outcomes
     - - [Risk register](https://arckit.org/guide/risk.html) on HM Treasury Orange Book principles
   - UX / flow hints (README):
     - - [Architecture principles](https://arckit.org/guide/principles.html) and a [project plan](https://arckit.org/guide/plan.html)
     - - [Stakeholder analysis](https://arckit.org/guide/stakeholders.html): a stakeholder map with each group's drivers, goals and outcomes
   - Data / architecture notes:
     - - [Architecture principles](https://arckit.org/guide/principles.html) and a [project plan](https://arckit.org/guide/plan.html)
     - - [Stakeholder analysis](https://arckit.org/guide/stakeholders.html): a stakeholder map with each group's drivers, goals and outcomes
   - Techniques (code evidence):
     - `docs/guide/architecture-change.html` L393: <nav class="app-nav-bar" aria-label="Main navigation">
   - Files read: `docs/guide/architecture-change.html`, `certification/worker/package.json`, `docs/articles/2026-06-02-uk-tenders-procurement-intelligence-hero.svg`, `docs/articles/2026-06-02-uk-tenders-procurement-intelligence.md`

2. **`doorstop-dev/doorstop`** (707 stars, NOASSERTION, push 2026-12-02, relevance 2)
   - Layout roots: `.coveragerc`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.mypy.ini`, `.noserc`, `.pre-commit-hooks.yaml`
   - README features / claims:
     - - Publication: [JSEA Paper](http://www.scirp.org/journal/PaperInformation.aspx?PaperID=44268#.UzYtfWRdXEZ)
     - - Talks: [GRDevDay](https://speakerdeck.com/jacebrowning/doorstop-requirements-management-using-python-and-version-control), [BarCamp](https://speakerdeck.com/jacebrowning/strip-se
     - - Python 3.10+
   - UX / flow hints (README):
     - - Publication: [JSEA Paper](http://www.scirp.org/journal/PaperInformation.aspx?PaperID=44268#.UzYtfWRdXEZ)
     - - Talks: [GRDevDay](https://speakerdeck.com/jacebrowning/doorstop-requirements-management-using-python-and-version-control), [BarCamp](https://speakerdeck.com/jacebrowning/strip-se
   - Data / architecture notes:
     - - Publication: [JSEA Paper](http://www.scirp.org/journal/PaperInformation.aspx?PaperID=44268#.UzYtfWRdXEZ)
     - - Talks: [GRDevDay](https://speakerdeck.com/jacebrowning/doorstop-requirements-management-using-python-and-version-control), [BarCamp](https://speakerdeck.com/jacebrowning/strip-se
   - Files read: `docs/cli/validation.md`, `docs/requirements.txt`, `docs/about/changelog.md`, `docs/about/contributing.md`, `docs/about/license.md`

## SourceSifter GitHub Catalogue (`sourcesifter-github-catalogue`)

Goal: Give builders a trustworthy, searchable map of useful open projects.
Fold first: Measure: Weekly refresh report (radar.yml); Measure: checksum-pinned data; Measure: search relevance tests

### Built-in content audit

- **Inventory**: `sources/method/TECH-AINT-GH-SourceSifter-v4.5.1.html` omniData `artifact_version` 4.5.2, `generated_on` 2026-12-03, 616 embedded repositories (`script#omniData`).
- **Ledger**: `converge/reporadar-ledger.json` has 1441 vetting rows (reject, reference, study, adopt, and others); the embedded catalogue is the curated bookmark shortlist, not the full ledger.
- **Staleness**: catalogue `generated_on` 2026-12-03 vs survey 2026-12-03.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Borrow list-curation patterns from https://github.com/sindresorhus/awesome for taxonomy only; do not embed their data wholesale.



1. **`sindresorhus/awesome`** (546842 stars, CC0-1.0, push 2026-09-02, relevance 4)
   - Layout roots: `.editorconfig`, `.gitattributes`, `.github`, `awesome.md`, `code-of-conduct.md`, `contributing.md`, `create-list.md`, `license`
   - README features / claims:
     - - [Platforms](#platforms)
     - - [Programming Languages](#programming-languages)
     - - [Node.js](https://github.com/sindresorhus/awesome-nodejs#readme) - Async non-blocking event-driven JavaScript runtime built on Chrome's V8 JavaScript engine.
   - UX / flow hints (README):
     - - [Platforms](#platforms)
     - - [Programming Languages](#programming-languages)
   - Data / architecture notes:
     - - [Big Data](https://github.com/0xnr/awesome-bigdata#readme)
     - - [Public Datasets](https://github.com/awesomedata/awesome-public-datasets#readme)
   - Techniques (code evidence):
     - `README.md` L300: - [Service Workers](https://github.com/TalAter/awesome-service-workers#readme)
     - `README.md` L287: - [Offline-First](https://github.com/pazguille/offline-first#readme)

2. **`jaywcjlove/awesome-mac`** (120131 stars, CC0-1.0, push 2026-12-03, relevance 5)
   - Layout roots: `.gitattributes`, `.github`, `.gitignore`, `.travis.yml`, `Dockerfile`, `LICENSE`, `README-ja.md`, `README-ko.md`
   - README features / claims:
     - - [Awesome Mac](#awesome-mac)
     - - [Contents](#contents)
     - * [Aurora Editor](https://auroraeditor.com/) - Lightweight Code Editor (IDE) for macOS. [![][OSS]](https://github.com/AuroraEditor/AuroraEditor)
   - UX / flow hints (README):
     - - [Awesome Mac](#awesome-mac)
     - - [Contents](#contents)
   - Data / architecture notes:
     - - [Awesome Mac](#awesome-mac)
     - - [Contents](#contents)
   - Techniques (code evidence):
     - `docs/CODE-OF-CONDUCT.md` L49: representative at an online or offline event. Representation of a project may be
     - `README.md` L166: - [Encryption](#encryption)
     - `README.md` L312: * [Revu](https://revu.cards/) - Local-first spaced repetition app with FSRS scheduling and Anki import. [![][OSS]](https://github.com/Julius
     - `README.md` L11: <a href="https://amical.ai/?utm_source=awesome-mac">It comes out formatted for whatever app you're in. Local AI models, works offline, free 
   - Files read: `package.json`, `docs/CODE-OF-CONDUCT.md`, `docs/CONTRIBUTING.md`, `docs/ES6-IMPORT-GUIDE.md`, `docs/ISSUE_TEMPLATE.md`

## StatSafari Data Reader (`stat-safari`)

Goal: Teach statistics and business intelligence concepts with checks.
Fold first: Measure: Interactive simulations; Measure: retrieval practice; Measure: error-aware explanations
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-StatSafari-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-07, 3 levels, 7 activity bundles, 50 glossary entries, 19 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Course requirements, exam scope, reuse rights, and the behavior of any installed SAS version.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## FlexxFiles Workout Log (`strength-tracker`)

Goal: Record each set fast at the gym and show what plates to load.
Fold first: Measure: Large tap targets; Measure: wake lock during a session; Measure: progression models

### Built-in content audit

- **Inventory**: `sources/apps/APPS-LIFE-FlexxFiles-v2.5.16.html` (271 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`nextapps-de/flexsearch`** (13825 stars, Apache-2.0, push 2026-06-28, relevance 5)
   - Layout roots: `.gitattributes`, `.github`, `.gitignore`, `CHANGELOG.md`, `LICENSE`, `README.md`, `SECURITY.md`, `demo`
   - README features / claims:
     - - Browser
     - - Node.js
     - - [Load Library (Node.js, ESM, Legacy Browser)](#load-library)
   - UX / flow hints (README):
     - - Browser
     - - Node.js
   - Data / architecture notes:
     - - Browser
     - - Node.js
   - Techniques (code evidence):
     - `dist/module-debug/worker.js` L65: _self.worker.postMessage({
     - `dist/module-debug/worker.js` L147: return is_node_js ? "undefined" != typeof module ? (0,eval)('new(require("worker_threads")["Worker"])(__dirname+"/worker/node.js")') : impor
     - `dist/module-min/worker.js` L1: import{IndexOptions}from"./type.js";import{create_object}from"./common.js";import{searchCache}from"./cache.js";import handler from"./worker/
     - `dist/module-min/worker.js` L1: import{IndexOptions}from"./type.js";import{create_object}from"./common.js";import{searchCache}from"./cache.js";import handler from"./worker/
     - `dist/module/worker.js` L63: _self.worker.postMessage({
     - `dist/module/worker.js` L145: return is_node_js ? "undefined" != typeof module ? (0,eval)('new(require("worker_threads")["Worker"])(__dirname+"/worker/node.js")') : impor
   - Files read: `dist/module-debug/worker.js`, `dist/module-debug/worker/worker.js`, `dist/module-min/worker.js`, `dist/module-min/worker/worker.js`, `dist/module/worker.js`

2. **`Snouzy/workout-cool`** (8726 stars, MIT, push 2026-11-24, relevance 5)
   - Layout roots: `.cursorrules`, `.env.example`, `.github`, `.gitignore`, `.npmrc`, `.prettierrc`, `.vscode`, `AGENTS.md`
   - README features / claims:
     - - [About](#about)
     - - [Project Origin & Motivation](#-project-origin--motivation)
     - - 🏗️ **Original Contributor**: I was the main contributor to workout.lol
   - UX / flow hints (README):
     - - [About](#about)
     - - [Project Origin & Motivation](#-project-origin--motivation)
   - Data / architecture notes:
     - - **Feature-driven**: Each feature is independent and reusable
     - - **Clear domain isolation**: `shared` → `entities` → `features` → `widgets` → `app`
   - Techniques (code evidence):
     - `public/sw.js` L14: self.skipWaiting(); // 🔥 force install
     - `public/sw.js` L16: caches.open(CACHE_NAME).then((cache) => {
   - Files read: `public/sw.js`, `public/manifest.json`, `src/features/contact-feedback/model/contact-feedback.schema.ts`, `src/entities/user/schemas/get-user.schema.ts`, `src/entities/user/schemas/update-user.schema.ts`

3. **`ddebarr-gh/workout-app`** (0 stars, MIT, push 2026-12-01, relevance 7)
   - Layout roots: `.gitignore`, `LICENSE`, `README.md`, `app.js`, `icons`, `index.html`, `manifest.webmanifest`, `program.yaml`
   - README features / claims:
     - - YAML-defined exercises, training maxima, warm-ups, and prescriptions
     - - 5/3/1 weeks, including deload
     - - Boring But Big, First Set Last, and custom prescriptions
   - UX / flow hints (README):
     - - YAML-defined exercises, training maxima, warm-ups, and prescriptions
     - - 5/3/1 weeks, including deload
   - Data / architecture notes:
     - - YAML-defined exercises, training maxima, warm-ups, and prescriptions
     - - 5/3/1 weeks, including deload
   - Techniques (code evidence):
     - `service-worker.js` L16: event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
     - `service-worker.js` L16: event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
     - `README.md` L3: A lightweight, offline-capable workout checklist driven by a YAML program.
   - Files read: `service-worker.js`
   - Red team: Low star count; treat as niche reference.

## SupportScout Equipment Decisions (`support-scout`)

Goal: Help decide how to support equipment (repair, replace, contract).
Fold first: Measure: Decision analysis methods
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-SupportScout-v1.6.0.html` KD reader; `meta.updated` 2026-11-29, `meta.asOf` 2026-11-03, 3 levels, 7 activity bundles, 22 glossary entries, 0 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This is a general learning aid, not a complete technical manual, formal accessibility audit, licence clearance or approved legal, purchasing, financial or safety procedure.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## SystemSage Information Systems (`system-sage`)

Goal: Teach how firms manage information systems.
Fold first: Measure: Retrieval practice; Measure: case application; Measure: shared engine inheritance
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-SystemSage-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 6 activity bundles, 28 glossary entries, 10 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Exam scope, the accuracy of case details, and the self-assigned certainty tags.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## TrendTracker Charts (`ts-dash`)

Goal: Let anyone see patterns in their own CSV time series without uploading it.
Fold first: Measure: Off-main-thread parsing (Worker); Measure: streaming parse; Measure: canvas versus SVG cost

### Built-in content audit

- **Inventory**: `sources/apps/APPS-TOOL-TrendTracker-v1.5.17.html`; <!-- TrendTracker 1.5.17-single single-file build (7 and 30 day averages follow the data time zone; extra CSV fields are reported). Interface layer 1.5.17: tokens, Atkinson Hyperlegible Next and Fira Sans Condensed subsets (OFL-1.1), layout
- **Add / fix / cut (evidence-linked)**:
  - **Fix**: Bundled React 19 in `sources/apps/APPS-TOOL-TrendTracker-v1.5.17.html`; latest GitHub release tag 19.3.1 (https://github.com/facebook/react/releases/latest). Re-pin only after build + chart QA.
  - **Add**: Optional worker chart path from https://github.com/rawgraphs/rawgraphs-app (`src/worker/worker.js` in survey) for heavy packs; keep default path simple.



1. **`mholt/PapaParse`** (13613 stars, MIT, push 2026-11-12, relevance 7)
   - Layout roots: `.eslintrc.js`, `.github`, `.gitignore`, `.npmignore`, `CHANGELOG.md`, `Gruntfile.js`, `LICENSE`, `README.md`
   - README features / claims:
     - - Easy to use
     - - Parse CSV files directly (local or over the network)
   - UX / flow hints (README):
     - - Easy to use
     - - Parse CSV files directly (local or over the network)
   - Data / architecture notes:
     - - Easy to use
     - - Parse CSV files directly (local or over the network)
   - Techniques (code evidence):
     - `package.json` L4: "description": "Fast and powerful CSV parser for the browser that supports web workers and streaming large files. Converts CSV to JSON and J
     - `README.md` L57: Papa Parse can parse a [Readable Stream](https://nodejs.org/api/stream.html#stream_readable_streams) instead of a [File](https://www.w3.org/
   - Files read: `docs/resources/files/malformed.tsv`, `package.json`, `docs/CNAME`

2. **`leeoniya/uPlot`** (10693 stars, MIT, push 2026-12-03, relevance 8)
   - Layout roots: `.editorconfig`, `.github`, `.gitignore`, `LICENSE`, `README.md`, `bench`
   - README features / claims:
     - - Multiple series w/toggle
     - - Multiple y-axes, scales & grids
     - - Temporal or numeric x-axis
   - UX / flow hints (README):
     - - Multiple series w/toggle
     - - Multiple y-axes, scales & grids
   - Data / architecture notes:
     - - Multiple series w/toggle
     - - Multiple y-axes, scales & grids
   - Techniques (code evidence):
     - `docs/data-modes.md` L3: uPlot supports two data modes. `mode: 1` is the default. `mode: 2` uses per-series facets.
     - `docs/investigations/adaptive-asinh-scan-simplification.md` L12: The public `uPlot.scan()` API is unreleased.
     - `docs/investigations/band-rendering-performance.md` L35: **Current work:** `fillStroke()` in `src/uPlot.js` constructs a bounds `Path2D` for each active pass.
     - `docs/investigations/band-scale-plan.md` L53: - [Core scales](../../src/uPlot.js): `initValToPct()`, `valToPos()`, and `posToVal()`.
     - `README.md` L35: - [Data streaming (live update)](https://leeoniya.github.io/uPlot/demos/stream-data.html)
     - `README.md` L1: <h2><img src="uPlot.svg" alt="uPlot logo" height="36" align="top"> μPlot</h2>
   - Files read: `docs/data-modes.md`, `docs/investigations/adaptive-asinh-scan-simplification.md`, `docs/investigations/axis-size-performance.md`, `docs/investigations/band-rendering-performance.md`, `docs/investigations/band-scale-plan.md`

3. **`rawgraphs/rawgraphs-app`** (9067 stars, Apache-2.0, push 2026-10-08, relevance 9)
   - Layout roots: `.git-ftp-include`, `.github`, `.gitignore`, `.npmrc`, `.prettierrc`, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE`
   - README features / claims:
     - - App page: [app.rawgraphs.io](http://app.rawgraphs.io)
     - - Project official page: [rawgraphs.io](http://rawgraphs.io)
     - - [Git](https://git-scm.com/book/en/v2/Getting-Started-Installing-Git) (it could be used through the interface of [GitHub Desktop](https://desktop.github.com/))
   - UX / flow hints (README):
     - - App page: [app.rawgraphs.io](http://app.rawgraphs.io)
     - - Project official page: [rawgraphs.io](http://rawgraphs.io)
   - Data / architecture notes:
     - - App page: [app.rawgraphs.io](http://app.rawgraphs.io)
     - - Project official page: [rawgraphs.io](http://rawgraphs.io)
   - Techniques (code evidence):
     - `src/serviceWorker.js` L5: if ('serviceWorker' in navigator) {
     - `src/worker/worker.js` L18: const chartsInPack = requireRawChartsFromUrlWebWorker(customChart.url)
     - `src/worker/worker.js` L18: const chartsInPack = requireRawChartsFromUrlWebWorker(customChart.url)
     - `src/App.js` L142: if (currentChart.rawCustomChart) {
     - `README.md` L3: **RAWGraphs** is an open web tool to create custom vector-based visualizations on top of the amazing [d3.js](https://github.com/mbostock/d3)
   - Files read: `src/serviceWorker.js`, `public/manifest.json`, `src/worker/worker.js`, `package.json`, `src/App.js`

## WattWatcher Energy Audit (`watt-watcher`)

Goal: Help someone audit energy use and find savings.
Fold first: Measure: Current efficiency data; Measure: printable checklists
_No repo passed verification and depth bar this pass; widen matrix or search._

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-WattWatcher-v1.6.0.html` KD reader; `meta.updated` 2026-11-29, `meta.asOf` 2026-11-03, 3 levels, 11 activity bundles, 54 glossary entries, 0 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: current examination eligibility or logistics, local engineering rules, use on real equipment, third-party reuse rights, or formal accessibility conformance.
- **Add / fix / cut**: No FOSS pick and no rule hit; manual review against primary sources still required.



## StreamScholar YouTube Channels (`youtube-subscriptions`)

Goal: Point learners to good video channels by subject.
Fold first: Measure: Link health checks (offline list); Measure: dated entries

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-StreamScholar-v1.1.7.html` (81 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.



1. **`Ceyron/machine-learning-and-simulation`** (1213 stars, MIT, push 2026-05-22, relevance 3)
   - Layout roots: `.gitignore`, `CITATION.cff`, `FUNDING.yml`, `LICENSE.txt`, `README.md`, `deutsch`, `english`
   - README features / claims:
     - * English:
     - * 🧑‍🏫 **Math Basics** ([Playlist](https://www.youtube.com/watch?v=bYnT4wmXw4k&list=PLISXH-iEM4JnK1D8fkWMR2N0Sdw9QHfLb)): Things that are usually not taught in (engineering) math co
   - UX / flow hints (README):
     - * English:
     - * 🧑‍🏫 **Math Basics** ([Playlist](https://www.youtube.com/watch?v=bYnT4wmXw4k&list=PLISXH-iEM4JnK1D8fkWMR2N0Sdw9QHfLb)): Things that are usually not taught in (engineering) math co
   - Data / architecture notes:
     - * English:
     - * 🧑‍🏫 **Math Basics** ([Playlist](https://www.youtube.com/watch?v=bYnT4wmXw4k&list=PLISXH-iEM4JnK1D8fkWMR2N0Sdw9QHfLb)): Things that are usually not taught in (engineering) math co


## PC-only (optional; owner workstation)

### `ahujasid/mcp-for-blender`
   - Layout roots: `.claude-plugin`, `.codex`, `.dockerignore`, `.gitignore`, `.python-version`, `Dockerfile`, `LICENSE`, `LICENSE-MIT`
   - README features / claims:
     - - [Quickstart](#quickstart)
     - - [Features](#features)
     - - **Blender** 3.0 or newer
   - UX / flow hints (README):
     - - [Quickstart](#quickstart)
     - - [Features](#features)
   - Data / architecture notes:
     - - [Quickstart](#quickstart)
     - - [Features](#features)
   - Red team: Copyleft licence (GPL-3.0); study only, no paste-in.

### `ollama/ollama`
   - Layout roots: `.dockerignore`, `.gitattributes`, `.github`, `.gitignore`, `.golangci.yaml`, `AGENTS.md`, `CLAUDE.md`, `CMakeLists.txt`
   - README features / claims:
     - - [ollama-python](https://github.com/ollama/ollama-python)
     - - [ollama-js](https://github.com/ollama/ollama-js)
     - - [Discord](https://discord.gg/ollama)
   - UX / flow hints (README):
     - - [ollama-python](https://github.com/ollama/ollama-python)
     - - [ollama-js](https://github.com/ollama/ollama-js)
   - Data / architecture notes:
     - - [pgai](https://github.com/timescale/pgai) - PostgreSQL as a vector database ([guide](https://github.com/timescale/pgai/blob/main/docs/vectorizer-quick-start.md))
     - - [MindsDB](https://docs.mindsdb.com/integrations/ai-engines/ollama) - Connect Ollama with 200+ data platforms
   - Techniques (code evidence):
     - `README.md` L195: - [ConfiChat](https://github.com/1runeberg/confichat) - Privacy-focused with optional encryption
   - Files read: `app/ui/app/src/hooks/useFeaturedModels.ts`, `app/ui/app/src/hooks/useModels.ts`, `app/ui/app/src/hooks/useSelectedModel.ts`, `app/ui/app/src/lib/desktopModels.ts`, `app/ui/app/package.json`

### `ggerganov/llama.cpp`
   - Layout roots: `.clang-format`, `.clang-tidy`, `.devops`, `.dockerignore`, `.ecrc`, `.editorconfig`, `.flake8`, `.gemini`
   - README features / claims:
     - - Visit https://llama.app and follow the instructions
     - - Run with Docker - see our [Docker documentation](docs/docker.md)
     - - [cli](tools/cli/README.md)
   - UX / flow hints (README):
     - - Visit https://llama.app and follow the instructions
     - - Run with Docker - see our [Docker documentation](docs/docker.md)
   - Data / architecture notes:
     - - Visit https://llama.app and follow the instructions
     - - Run with Docker - see our [Docker documentation](docs/docker.md)
   - Files read: `docs/android.md`, `docs/backend/AOCL.md`, `docs/backend/BLIS.md`

### `modelcontextprotocol/python-sdk`
   - Layout roots: `.claude`, `.git-blame-ignore-revs`, `.gitattributes`, `.github`, `.gitignore`, `.pre-commit-config.yaml`, `AGENTS.md`, `CLAUDE.md`
   - README features / claims:
     - - **Build MCP servers** that expose tools, resources, and prompts to any MCP host
     - - **Build MCP clients** that connect to any MCP server
     - - Speak every standard transport: stdio, Streamable HTTP, and SSE
   - UX / flow hints (README):
     - - **Build MCP servers** that expose tools, resources, and prompts to any MCP host
     - - **Build MCP clients** that connect to any MCP server
   - Data / architecture notes:
     - - **Build MCP servers** that expose tools, resources, and prompts to any MCP host
     - - **Build MCP clients** that connect to any MCP server
   - Files read: `docs/.overrides/.icons/mcp.svg`, `docs/advanced/apps.md`, `docs/advanced/extensions.md`, `docs/advanced/header-parameters.md`, `docs/advanced/index.md`
