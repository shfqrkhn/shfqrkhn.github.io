# Omnevum per-app FOSS survey (deep, 2026-12-03)

Method: **content-level** pass on each pick: README sections, repository tree, and up to 6 key source files via the GitHub API. Each item lists concrete features, UX flows, data or architecture notes, and **file paths as evidence**. Candidates come from the Reporadar fit matrix (study or adopt) with GitHub search fallback; repos are re-verified (public, not archived, no copyleft block). Pareto cap: **3 repos per page**. Fold into existing apps first; **no login or API keys** in shipped pages. Each page also has a **built-in content audit** (shipped HTML/templates/catalogues vs the same evidence).

Output is public-safe (no private box). PC-only tooling is separated at the end.
## Compact index (top 3 per page)

- **apex-egg-salad**: `gchq/cyberchef`, `viettranx/3dviz-pro-max`, `doersino/nyum`
- **balance-buddy**: `openbq-org/OpenBB`, `QuantConnect/Lean`, `ledger/ledger`
- **blueprint-buddy**: `donnemartin/system-design-primer`, `DovAmir/awesome-design-patterns`, `shashank88/system_design`
- **builder**: `GoogleChrome/lighthouse`, `pytest-dev/pytest`, `paragonie/csp-builder`
- **canadian-eco-garden**: `kubernetes/community`, `bozp-pzob/digital-gardener`, `jupyter/nbviewer`
- **cash-crunch**: `openbq-org/OpenBB`, `QuantConnect/Lean`, `Valdecy/pyDecision`
- **codex-ludus**: `dietrichgebert/ponytail`, `thedotmack/claude-mem`, `donchitos/claude-code-game-studios`
- **config-compass**: `hashicorp/terraform`, `kubernetes/community`, `bpmn-io/bpmn-js`
- **deal-dojo**: `charlax/professional-programming`, `willdurand/Negotiation`, `vinid/NegotiationArena`
- **debt-dial**: `openbq-org/OpenBB`, `QuantConnect/Lean`, `Valdecy/pyDecision`
- **done-depot**: `tastejs/todomvc`, `HabitRPG/habitica`
- **frugal-ferret**: `actualbudget/actual`, `paperclipai/paperclip`, `mayswind/ezbookkeeping`
- **gear-guardian**: `ValveSoftware/SteamOS`, `FrameworkComputer/Framework-Laptop-13`, `gathin23/cleanyourtv`
- **global-gambit**: `shashank88/system_design`, `gnurio/porter-strategy-skills`, `ethen8181/Business-Analytics`
- **hades-eris-protocol**: `dair-ai/Prompt-Engineering-Guide`, `donchitos/claude-code-game-studios`, `bobeff/open-source-games`
- **hub**: `GoogleChrome/lighthouse`, `GoogleChrome/workbox`, `vite-pwa/vite-plugin-pwa`
- **humhaven-radio**: `offline-music-player/offline-music-player.github.io`, `juliomauro/zerotrola`
- **lead-lantern**: `charlax/professional-programming`, `kubernetes/community`, `thoughtbot/guides`
- **modeltab**: `Mintplex-Labs/anything-llm`, `f/prompts.chat`, `microsoft/generative-ai-for-beginners`
- **moral-map**: `charlax/professional-programming`, `DovAmir/awesome-design-patterns`, `thoughtbot/guides`
- **noodle-nudge**: `Eplisium/omega-journal`, `intrepidkarthi/dailyvox`
- **pmquiz**: `open-spaced-repetition/fsrs4anki`, `microsoft/Web-Dev-For-Beginners`, `chadyi/StudyOnTV`
- **process-pilot**: `kubernetes/community`, `bpmn-io/bpmn-js`, `bpmn-io/bpmn-moddle`
- **riffready-music-practice**: `coderline/alphatab`, `opensheetmusicdisplay/opensheetmusicdisplay`, `offline-music-player/offline-music-player.github.io`
- **scope-scribe**: `tractorjuice/arc-kit`, `json-schema-org/json-schema-spec`, `doorstop-dev/doorstop`
- **sourcesifter-github-catalogue**: `sindresorhus/awesome`, `jaywcjlove/awesome-mac`
- **stat-safari**: `scikit-learn/scikit-learn`, `jupyter/nbviewer`, `williamtroup/Heat.js`
- **strength-tracker**: `Snouzy/workout-cool`, `krisk/fuse`, `nextapps-de/flexsearch`
- **support-scout**: `charlax/professional-programming`, `bpmn-io/bpmn-js`, `Valdecy/pyDecision`
- **system-sage**: `scikit-learn/scikit-learn`, `kubernetes/community`, `jupyter/nbviewer`
- **ts-dash**: `leeoniya/uPlot`, `mholt/PapaParse`, `rawgraphs/rawgraphs-app`
- **watt-watcher**: `home-assistant/core`, `bpmn-io/bpmn-js`, `williamtroup/Heat.js`
- **youtube-subscriptions**: `ytdl-org/youtube-dl`, `Ceyron/machine-learning-and-simulation`, `emrealtindag/ai-path`

**PC:** `ahujasid/mcp-for-blender`, `ollama/ollama`, `ggerganov/llama.cpp`, `modelcontextprotocol/python-sdk`

---

## RecipeRolodex Recipes (`apex-egg-salad`)

Goal: Make egg salad in an Instant Pot with correct servings and timing.
Fold first: Measure: Wake lock; Measure: timers that survive screen off; Measure: food-safety timing from primary sources

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-RecipeRolodex-v1.4.2.html` (178 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`gchq/cyberchef`** (36654 stars, Apache-2.0, push 2026-12-03, relevance 1)
   - Layout roots: `.cspell.json`, `.devcontainer`, `.dockerignore`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.npmignore`
   - README features / claims:
     - - Drag and drop
     - - Operations can be dragged in and out of the recipe list, or reorganised.
     - - Files up to 2GB can be dragged over the input box to load them directly into the browser.
   - UX / flow hints (README):
     - - [Official website](#official-website)
     - - [Running Locally](#running-locally)
   - Data / architecture notes:
     - - [Official website](#official-website)
     - - [Running Locally](#running-locally)
   - Techniques (code evidence):
     - `src/core/ChefWorker.js` L24: self.postMessage({
     - `package.json` L4: "description": "The Cyber Swiss Army Knife for encryption, encoding, compression and data analysis.",
     - `README.md` L11: CyberChef is a simple, intuitive web app for carrying out all manner of "cyber" operations within a web browser. These operations include si
   - Files read: `src/core/ChefWorker.js`, `package.json`

2. **`viettranx/3dviz-pro-max`** (1617 stars, MIT, push 2026-09-11, relevance 2)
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

3. **`doersino/nyum`** (213 stars, MIT, push 2025-11-06, relevance 2)
   - Layout roots: `.github`, `.gitignore`, `.nojekyll`, `LICENSE`, `README.md`, `_assets`, `_recipes`, `_site`
   - README features / claims:
     - * [Pandoc](https://pandoc.org) – version 2.8 (released in November 2019) or later *(earlier versions don't support partials/subtemplates)*.
     - * `2 tbsp` chili flakes (gochugaru)
     - * `1 tbsp` gochujang
   - UX / flow hints (README):
     - * [Pandoc](https://pandoc.org) – version 2.8 (released in November 2019) or later *(earlier versions don't support partials/subtemplates)*.
     - * `2 tbsp` chili flakes (gochugaru)
   - Data / architecture notes:
     - * [Pandoc](https://pandoc.org) – version 2.8 (released in November 2019) or later *(earlier versions don't support partials/subtemplates)*.
     - * `2 tbsp` chili flakes (gochugaru)
   - Red team: Low star count; treat as niche reference.

## BalanceBuddy Accounting Reader (`balance-buddy`)

Goal: Teach accounting basics with examples and checks.
Fold first: Measure: Retrieval practice; Measure: worked-example fading; Measure: shared engine inheritance

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-BalanceBuddy-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 7 activity bundles, 63 glossary entries, 3 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This reader was not checked against the original course materials, a textbook, current accounting standards, or any assessment rules. Do not use it for filing, audit or investment decisions.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/openbq-org/OpenBB (see FOSS survey evidence paths).


1. **`openbq-org/OpenBB`** (76014 stars, NOASSERTION, push 2026-11-29, relevance 1)
   - Layout roots: `.codespell.ignore`, `.codespell.skip`, `.coveragerc`, `.gitattributes`, `.github`
   - README features / claims:
     - - You can learn more about adding data to the OpenBB workspace from the [docs](https://docs.openbb.co/workspace) or [this open source repository](https://github.com/OpenBB-finance/
     - - You can learn more about adding AI agents to the OpenBB workspace from [this open source repository](https://github.com/OpenBB-finance/agents-for-openbb).
     - - Install the packages.
   - UX / flow hints (README):
     - - You can learn more about adding data to the OpenBB workspace from the [docs](https://docs.openbb.co/workspace) or [this open source repository](https://github.com/OpenBB-finance/
     - - You can learn more about adding AI agents to the OpenBB workspace from [this open source repository](https://github.com/OpenBB-finance/agents-for-openbb).
   - Data / architecture notes:
     - - Install the packages.
     - - Start the API server over localhost.
   - Files read: `desktop/package.json`, `desktop/src/main.tsx`, `desktop/src/components/BackendLogsPage.tsx`, `desktop/src/components/EnvironmentActions.tsx`

2. **`QuantConnect/Lean`** (22854 stars, Apache-2.0, push 2026-12-02, relevance 1)
   - Layout roots: `.devcontainer`, `.dockerignore`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.nuget`, `.travis.yml`
   - README features / claims:
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)
     - - Install [Visual Studio Code for Mac](https://code.visualstudio.com/download)
   - UX / flow hints (README):
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)
   - Data / architecture notes:
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)

3. **`ledger/ledger`** (6080 stars, NOASSERTION, push 2026-12-02, relevance 1)
   - Layout roots: `.clang-format`, `.clang-tidy`, `.clangd`, `.dir-locals.el`, `.format`, `.github`, `.gitignore`, `.yamllint`
   - README features / claims:
     - - Python 3.10 or later (with development headers)
     - - Boost.Python (matching your Boost and Python versions)
     - - [Homepage]
   - UX / flow hints (README):
     - - Python 3.10 or later (with development headers)
     - - Boost.Python (matching your Boost and Python versions)
   - Data / architecture notes:
     - - Python 3.10 or later (with development headers)
     - - Boost.Python (matching your Boost and Python versions)
   - Files read: `doc/CMakeLists.txt`, `doc/GLOSSARY.md`, `doc/LedgerVersion.cmake`, `doc/apidoc.css`, `doc/grammar.y`

## BlueprintBuddy Systems Design (`blueprint-buddy`)

Goal: Teach systems design through a lab with templates, and let a class practise the ideas in an auction game.
Fold first: Measure: Worked examples; Measure: templates; Measure: critique checklists

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-BlueprintBuddy-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2024, 3 levels, 8 activity bundles, 50 glossary entries, 0 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Not verified for real equipment design, public MIT relicensing, institutional conformity, measured learner outcomes or a deployed multi-team service.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/donnemartin/system-design-primer (see FOSS survey evidence paths).


1. **`donnemartin/system-design-primer`** (380182 stars, NOASSERTION, push 2026-09-15, relevance 2)
   - Layout roots: `.gitattributes`, `.github`, `.gitignore`, `CONTRIBUTING.md`, `LICENSE.txt`, `README-ja.md`, `README-zh-Hans.md`, `README-zh-TW.md`
   - README features / claims:
     - * [Study guide](#study-guide)
     - * [How to approach a system design interview question](#how-to-approach-a-system-design-interview-question)
     - * [System design deck](https://github.com/donnemartin/system-design-primer/tree/master/resources/flash_cards/System%20Design.apkg)
   - UX / flow hints (README):
     - * [Study guide](#study-guide)
     - * [How to approach a system design interview question](#how-to-approach-a-system-design-interview-question)
   - Data / architecture notes:
     - * [Study guide](#study-guide)
     - * [How to approach a system design interview question](#how-to-approach-a-system-design-interview-question)
   - Techniques (code evidence):
     - `README.md` L53: The provided [Anki flashcard decks](https://apps.ankiweb.net/) use spaced repetition to help you retain key system design concepts.
   - Files read: `solutions/system_design/mint/README-zh-Hans.md`, `solutions/system_design/pastebin/README-zh-Hans.md`, `solutions/system_design/query_cache/README-zh-Hans.md`, `solutions/system_design/sales_rank/README-zh-Hans.md`, `solutions/system_design/scaling_aws/README-zh-Hans.md`

2. **`DovAmir/awesome-design-patterns`** (49983 stars, ?, push 2024-10-25, relevance 1)
   - Layout roots: `README.md`, `_config.yml`, `contributing.md`
   - README features / claims:
     - - [Programming language design patterns](#programming-language-design-patterns)
     - - [General Architecture](#general-architecture)
     - - AngularJS
   - UX / flow hints (README):
     - - [Programming language design patterns](#programming-language-design-patterns)
     - - [General Architecture](#general-architecture)
   - Data / architecture notes:
     - - AngularJS
     - - [design patterns](https://github.com/mgechev/angularjs-in-patterns)
   - Techniques (code evidence):
     - `README.md` L146: - [streaming-realtime-analytics](https://iwringer.wordpress.com/2015/08/03/patterns-for-streaming-realtime-analytics) - 13 Stream Processing

3. **`shashank88/system_design`** (9304 stars, ?, push 2024-05-10, relevance 1)
   - Layout roots: `README.md`
   - README features / claims:
     - * How to prepare for and answer system design questions
     - - [ ] [Starting point](#start)
     - - [ ] [basics](#basics)
   - UX / flow hints (README):
     - * I found [hiredintech](http://www.hiredintech.com/system-design) videos an excellent place to start with. The way how to approach a design question as given in the link is really 
     - * [system design in crack the coding interview](http://www.flipkart.com/cracking-coding-interview-150-programming-questions-solutions-english-5th/p/itmdz4pvzbhcv6uv): good approach
   - Data / architecture notes:
     - * How to prepare for and answer system design questions
     - * a) **Be absolutely sure you understand the problem being asked**, clarify on the onset rather than assuming anything

## Builder and gates (`builder`)

Goal: Builder and gates
Fold first: Measure: static; Measure: site; Measure: accessibility

### Built-in content audit

- **Inventory**: `builder/build.py`, `builder/selftest.py` (~47 `ok(` checks referenced).
- **Add / fix / cut (evidence-linked)**:
  - **Add**: CSP regression fixtures patterned on https://github.com/paragonie/csp-builder (survey cites `addDirective()` in README).


1. **`GoogleChrome/lighthouse`** (31286 stars, Apache-2.0, push 2026-12-02, relevance 0)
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

2. **`pytest-dev/pytest`** (14861 stars, MIT, push 2026-12-02, relevance 1)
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

3. **`paragonie/csp-builder`** (540 stars, MIT, push 2026-11-18, relevance 1)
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

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-SproutScheduler-v1.4.9.html` (425 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`kubernetes/community`** (13083 stars, Apache-2.0, push 2026-12-03, relevance 1)
   - Layout roots: `.generated_files`, `.github`, `.gitignore`, `CLA.md`, `CONTRIBUTING.md`, `LICENSE`, `Makefile`, `OWNERS`
   - README features / claims:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - UX / flow hints (README):
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Data / architecture notes:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Files read: `archive/wg-lts/README-2019.md`, `contributors/guide/contributor-cheatsheet/README-de.md`, `contributors/guide/contributor-cheatsheet/README-es.md`, `contributors/guide/contributor-cheatsheet/README-fr.md`, `contributors/guide/contributor-cheatsheet/README-hi.md`

2. **`bozp-pzob/digital-gardener`** (88 stars, ?, push 2026-04-07, relevance 5)
   - Layout roots: `.cursor`, `.env.example`, `.github`, `.gitignore`, `CLAUDE.md`, `README-images.md`, `README.md`, `config`
   - README features / claims:
     - - **Modular Plugin System**
     - - **Diverse Data Sources**
     - - Discord (raw messages, user details, AI-summarized conversations, media download)
   - UX / flow hints (README):
     - - **Modular Plugin System**
     - - **Diverse Data Sources**
   - Data / architecture notes:
     - - **Modular Plugin System**
     - - **Diverse Data Sources**
   - Techniques (code evidence):
     - `README.md` L115: 2. `SQLITE_ENCRYPTION_KEY` — strong password to encrypt the database.
   - Files read: `frontend/public/manifest.json`, `frontend/build/asset-manifest.json`, `frontend/build/manifest.json`, `src/plugins/storage/SQLiteStorage.ts`, `frontend/package.json`
   - Red team: Low star count; treat as niche reference.

3. **`jupyter/nbviewer`** (2283 stars, NOASSERTION, push 2026-11-05, relevance 1)
   - Layout roots: `.dockerignore`, `.flake8`, `.gitattributes`, `.github`, `.gitignore`, `.pre-commit-config.yaml`, `.travis.yml`, `CONTRIBUTING.md`
   - README features / claims:
     - - `github`
     - - `huggingface`
     - - `slides`
   - UX / flow hints (README):
     - - `github`
     - - `huggingface`
   - Data / architecture notes:
     - - `github`
     - - `huggingface`
   - Files read: `nbviewer/frontpage.schema.json`, `package.json`
   - Red team: README mentions API keys or mandatory login; not for shipped Omnevum pages.

## CashCrunch Accounting Calculators (`cash-crunch`)

Goal: Teach accounting ratios through worked calculators.
Fold first: Measure: Formula test suite; Measure: accessible math rendering

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-CashCrunch-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 12 activity bundles, 31 glossary entries, 3 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Formulas were checked only against figures in three course study notes and against hand arithmetic. They were not checked against a textbook, current standards, or any assessment. Do not use results for filing, audit or …
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/openbq-org/OpenBB (see FOSS survey evidence paths).


1. **`openbq-org/OpenBB`** (76014 stars, NOASSERTION, push 2026-11-29, relevance 1)
   - Layout roots: `.codespell.ignore`, `.codespell.skip`, `.coveragerc`, `.gitattributes`, `.github`
   - README features / claims:
     - - You can learn more about adding data to the OpenBB workspace from the [docs](https://docs.openbb.co/workspace) or [this open source repository](https://github.com/OpenBB-finance/
     - - You can learn more about adding AI agents to the OpenBB workspace from [this open source repository](https://github.com/OpenBB-finance/agents-for-openbb).
     - - Install the packages.
   - UX / flow hints (README):
     - - You can learn more about adding data to the OpenBB workspace from the [docs](https://docs.openbb.co/workspace) or [this open source repository](https://github.com/OpenBB-finance/
     - - You can learn more about adding AI agents to the OpenBB workspace from [this open source repository](https://github.com/OpenBB-finance/agents-for-openbb).
   - Data / architecture notes:
     - - Install the packages.
     - - Start the API server over localhost.
   - Files read: `desktop/package.json`, `desktop/src/main.tsx`, `desktop/src/components/BackendLogsPage.tsx`, `desktop/src/components/EnvironmentActions.tsx`

2. **`QuantConnect/Lean`** (22854 stars, Apache-2.0, push 2026-12-02, relevance 1)
   - Layout roots: `.devcontainer`, `.dockerignore`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.nuget`, `.travis.yml`
   - README features / claims:
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)
     - - Install [Visual Studio Code for Mac](https://code.visualstudio.com/download)
   - UX / flow hints (README):
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)
   - Data / architecture notes:
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)

3. **`Valdecy/pyDecision`** (374 stars, NOASSERTION, push 2026-10-15, relevance 1)
   - Layout roots: `LICENSE`, `README.md`, `examples`, `pyDecision`
   - README features / claims:
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))
     - - Fuzzy AHP ([ Colab Demo ](https://colab.research.google.com/drive/1RtEMOLGL5wtmheMRZv8emcO5wbjYVBCo?usp=sharing)) ( [ Paper ](https://doi.org/10.1016/S0165-0114(83)80082-7))
   - UX / flow hints (README):
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))
   - Data / architecture notes:
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))

## MeepleMentor Board Game Guides (`codex-ludus`)

Goal: Teach board game rules, hiding strategy until asked.
Fold first: Measure: Progressive disclosure patterns; Measure: printable quick reference; Measure: rules verified against publisher text

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-MeepleMentor-v14.5.14.html` (296 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`dietrichgebert/ponytail`** (204075 stars, MIT, push 2026-11-22, relevance 1)
   - Layout roots: `.agents`, `.claude-plugin`, `.clinerules`, `.codex-plugin`, `.cursor`, `.devin-plugin`, `.github`, `.gitignore`
   - Techniques (code evidence):
     - `README.md` L87: <img src="assets/v5/chart.png" width="880" alt="Share of the no-skill baseline. Lines of code: Ponytail v4.13 52%, Ponytail 5 47%. Output to
   - Files read: `package.json`, `pi-extension/package.json`, `docs/agent-portability.md`, `docs/cursor-hooks.md`, `i18n/README.es.md`

2. **`thedotmack/claude-mem`** (121522 stars, Apache-2.0, push 2026-12-02, relevance 1)
   - Layout roots: `.agents`, `.claude`, `.claude-plugin`, `.codex-plugin`, `.cursor-plugin`, `.dockerignore`, `.gitattributes`, `.github`
   - README features / claims:
     - - 🧠 **The next session starts where the last one left off.** Each session opens with a compact index of past observations, layered so the agent opens full details only when it need
     - - 🔍 **Find anything you worked on.** The mem-search skill searches your project history in three steps (index, timeline, details), so the agent spends tokens only on what it opens.
     - - 🖥️ **Watch it work, and keep track of yours.** My Work shows live requests, progress, human handoffs and a saved review queue at the worker URL printed on startup. [Guide](https:
   - UX / flow hints (README):
     - - **[Installation Guide](https://docs.claude-mem.ai/installation)** - Quick start & advanced installation
     - - **[Usage Guide](https://docs.claude-mem.ai/usage/getting-started)** - How Claude-Mem works automatically
   - Data / architecture notes:
     - - **[Overview](https://docs.claude-mem.ai/architecture/overview)** - System components & data flow
     - - **[Architecture Evolution](https://docs.claude-mem.ai/architecture-evolution)** - The journey from v3 to v5
   - Files read: `integrations/eve/template/apps/web/lib/chat/local-store.ts`, `docs/public/progressive-disclosure.mdx`, `dsh/transcript-schema.json`, `integrations/eve/template/apps/web/lib/db/schema.ts`, `dsh/package.json`

3. **`donchitos/claude-code-game-studios`** (41868 stars, MIT, push 2026-11-09, relevance 1)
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

## ConfigCompass Change Control (`config-compass`)

Goal: Teach and support configuration management and change control.
Fold first: Measure: Templates and checklists; Measure: retrieval practice for concepts

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-ConfigCompass-v1.6.0.html` KD reader; `meta.updated` 2026-11-29, `meta.asOf` 2025-08-13, 3 levels, 11 activity bundles, 32 glossary entries, 0 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: binding organizational procedures, safety-critical decisions, complete annex coverage, independent human accessibility acceptance, local-file automatic storage across browsers, or unrestricted MIT redistribution; source-…
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/hashicorp/terraform (see FOSS survey evidence paths).


1. **`hashicorp/terraform`** (50471 stars, NOASSERTION, push 2026-12-02, relevance 2)
   - Layout roots: `.changes`, `.changie.yaml`, `.copywrite.hcl`, `.git-blame-ignore-revs`, `.github`
   - README features / claims:
     - - Website: https://developer.hashicorp.com/terraform
     - - Forums: [HashiCorp Discuss](https://discuss.hashicorp.com/c/terraform-core)
     - - [Introduction](https://developer.hashicorp.com/terraform/intro)
   - UX / flow hints (README):
     - - [Introduction](https://developer.hashicorp.com/terraform/intro)
     - - [Documentation](https://developer.hashicorp.com/terraform/docs)
   - Data / architecture notes:
     - - Website: https://developer.hashicorp.com/terraform
     - - Forums: [HashiCorp Discuss](https://discuss.hashicorp.com/c/terraform-core)
   - Files read: `docs/resource-instance-change-lifecycle.md`, `docs/architecture.md`, `docs/debugging-configs/vscode/debug-automated-tests/launch.json`, `docs/debugging-configs/vscode/launch-from-vscode-debugger/launch.json`

2. **`kubernetes/community`** (13083 stars, Apache-2.0, push 2026-12-03, relevance 1)
   - Layout roots: `.generated_files`, `.github`, `.gitignore`, `CLA.md`, `CONTRIBUTING.md`, `LICENSE`, `Makefile`, `OWNERS`
   - README features / claims:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - UX / flow hints (README):
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Data / architecture notes:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Files read: `archive/wg-lts/README-2019.md`, `contributors/guide/contributor-cheatsheet/README-de.md`, `contributors/guide/contributor-cheatsheet/README-es.md`, `contributors/guide/contributor-cheatsheet/README-fr.md`, `contributors/guide/contributor-cheatsheet/README-hi.md`

3. **`bpmn-io/bpmn-js`** (9763 stars, NOASSERTION, push 2026-12-02, relevance 2)
   - Layout roots: `.github`, `.gitignore`, `.remarkignore`, `AGENTS.md`, `CHANGELOG.md`, `CLAUDE.md`, `LICENSE`, `README.md`
   - README features / claims:
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
     - * [bpmn-moddle](https://github.com/bpmn-io/bpmn-moddle): Read / write support for BPMN 2.0 XML in the browser
   - UX / flow hints (README):
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
   - Data / architecture notes:
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
   - Files read: `package.json`, `docs/architecture/overview.svg`, `docs/project/SETUP.md`, `docs/project/setup-alternative.sh`, `docs/project/setup.bat`

## DealDojo Negotiation Guide (`deal-dojo`)

Goal: Prepare a person for a negotiation and let them practise.
Fold first: Measure: Scenario practice; Measure: feedback on choices; Measure: deliberate practice loops

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-DealDojo-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-18, 4 levels, 10 activity bundles, 28 glossary entries, 19 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This guide was not checked against the original course documents, current Ontario law, or any assessment rules, and it is not legal advice.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/charlax/professional-programming (see FOSS survey evidence paths).


1. **`charlax/professional-programming`** (51719 stars, MIT, push 2026-11-25, relevance 1)
   - Layout roots: `.github`, `.pre-commit-config.yaml`, `CONTRIBUTING.md`, `LICENSE`, `README.md`, `antipatterns`, `cheatsheets`, `feature-flags.md`
   - README features / claims:
     - - [Professional Programming - about this list](#professional-programming---about-this-list)
     - - [Principles](#principles)
     - - This page is not meant to be comprehensive. I am trying to keep it light and not too overwhelming.
   - UX / flow hints (README):
     - - [Professional Programming - about this list](#professional-programming---about-this-list)
     - - [Principles](#principles)
   - Data / architecture notes:
     - - Read the [CLRS](https://mitpress.mit.edu/books/introduction-algorithms). You can watch and download the course on [OCW](http://ocw.mit.edu/courses/electrical-engineering-and-comp
     - - Or [The Algorithm Design Manual](https://www.amazon.com/Algorithm-Design-Manual-Steven-Skiena/dp/1849967202?ie=UTF8&qid=1297127794&ref_=sr_1_1&sr=8-1) (Skiena)

2. **`willdurand/Negotiation`** (1420 stars, MIT, push 2023-08-03, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `CONTRIBUTING.md`, `LICENSE`, `README.md`, `composer.json`, `phpunit.xml.dist`, `src`
   - README features / claims:
     - * `getValue()` returns the accept value (e.g. `text/html; z=y; a=b; c=d`)
     - * `getNormalizedValue()` returns the value with parameters sorted (e.g.
     - * Some parts of this library are inspired by:
   - UX / flow hints (README):
     - * `getValue()` returns the accept value (e.g. `text/html; z=y; a=b; c=d`)
     - * `getNormalizedValue()` returns the value with parameters sorted (e.g.
   - Data / architecture notes:
     - * `getValue()` returns the accept value (e.g. `text/html; z=y; a=b; c=d`)
     - * `getNormalizedValue()` returns the value with parameters sorted (e.g.
   - Techniques (code evidence):
     - `README.md` L46: $priorities   = array('text/html; charset=UTF-8', 'application/json', 'application/xml;q=0.5');

3. **`vinid/NegotiationArena`** (87 stars, ?, push 2024-03-26, relevance 1)
   - Layout roots: `.env.local`, `.gitignore`, `.pre-commit-config.yaml`, `README.md`, `UNDERSTANDING_THE_PLATFORM.md`, `figures`, `games`, `negotiationarena`
   - README features / claims:
     - * Sotopia: [GitHub](https://github.com/sotopia-lab/sotopia), [Arxiv](https://arxiv.org/abs/2310.11667)
     - * LLM-Deliberation: [GitHub](https://github.com/S-Abdelnabi/LLM-Deliberation), [Arxiv](https://arxiv.org/abs/2309.17234)
   - UX / flow hints (README):
     - * Sotopia: [GitHub](https://github.com/sotopia-lab/sotopia), [Arxiv](https://arxiv.org/abs/2310.11667)
     - * LLM-Deliberation: [GitHub](https://github.com/S-Abdelnabi/LLM-Deliberation), [Arxiv](https://arxiv.org/abs/2309.17234)
   - Data / architecture notes:
     - * Sotopia: [GitHub](https://github.com/sotopia-lab/sotopia), [Arxiv](https://arxiv.org/abs/2310.11667)
     - * LLM-Deliberation: [GitHub](https://github.com/S-Abdelnabi/LLM-Deliberation), [Arxiv](https://arxiv.org/abs/2309.17234)
   - Red team: Low star count; treat as niche reference.

## DebtDial Capital Structure (`debt-dial`)

Goal: Let a learner see how debt and equity mix changes cost of capital.
Fold first: Measure: Interactive visualization with accessible text equivalent

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-DebtDial-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 11 activity bundles, 12 glossary entries, 4 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: The filing figures were not checked against the original filings, current prices or ratings. The tools are not investment, tax or legal advice.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/openbq-org/OpenBB (see FOSS survey evidence paths).


1. **`openbq-org/OpenBB`** (76014 stars, NOASSERTION, push 2026-11-29, relevance 1)
   - Layout roots: `.codespell.ignore`, `.codespell.skip`, `.coveragerc`, `.gitattributes`, `.github`
   - README features / claims:
     - - You can learn more about adding data to the OpenBB workspace from the [docs](https://docs.openbb.co/workspace) or [this open source repository](https://github.com/OpenBB-finance/
     - - You can learn more about adding AI agents to the OpenBB workspace from [this open source repository](https://github.com/OpenBB-finance/agents-for-openbb).
     - - Install the packages.
   - UX / flow hints (README):
     - - You can learn more about adding data to the OpenBB workspace from the [docs](https://docs.openbb.co/workspace) or [this open source repository](https://github.com/OpenBB-finance/
     - - You can learn more about adding AI agents to the OpenBB workspace from [this open source repository](https://github.com/OpenBB-finance/agents-for-openbb).
   - Data / architecture notes:
     - - Install the packages.
     - - Start the API server over localhost.
   - Files read: `desktop/package.json`, `desktop/src/main.tsx`, `desktop/src/components/BackendLogsPage.tsx`, `desktop/src/components/EnvironmentActions.tsx`

2. **`QuantConnect/Lean`** (22854 stars, Apache-2.0, push 2026-12-02, relevance 1)
   - Layout roots: `.devcontainer`, `.dockerignore`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.nuget`, `.travis.yml`
   - README features / claims:
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)
     - - Install [Visual Studio Code for Mac](https://code.visualstudio.com/download)
   - UX / flow hints (README):
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)
   - Data / architecture notes:
     - * [VS Code](.vscode/readme.md)
     - * [VS](.vs/readme.md)

3. **`Valdecy/pyDecision`** (374 stars, NOASSERTION, push 2026-10-15, relevance 1)
   - Layout roots: `LICENSE`, `README.md`, `examples`, `pyDecision`
   - README features / claims:
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))
     - - Fuzzy AHP ([ Colab Demo ](https://colab.research.google.com/drive/1RtEMOLGL5wtmheMRZv8emcO5wbjYVBCo?usp=sharing)) ( [ Paper ](https://doi.org/10.1016/S0165-0114(83)80082-7))
   - UX / flow hints (README):
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))
   - Data / architecture notes:
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))

## TickleTodo Tasks (`done-depot`)

Goal: Keep tasks and focus time in one simple place.
Fold first: Measure: Notifications and badging where stable; Measure: wake lock; Measure: recurring-task models

### Built-in content audit

- **Inventory**: `sources/apps/APPS-LIFE-TickleTodo-v1.3.12.html`; 8 bundled checklist templates (date 2026-10-31, `script#dd-bundled-checklists`).
- **Templates**: Apartment & House Hunting, DJI Mini 3 Pro Flight, Daily Habit Tracker, Daily Habits & Workout, Destinations, Moving Checklist, One Bag Travel, Road Trip
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`tastejs/todomvc`** (28980 stars, NOASSERTION, push 2026-06-06, relevance 1)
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

2. **`HabitRPG/habitica`** (14348 stars, NOASSERTION, push 2026-12-02, relevance 1)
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


1. **`actualbudget/actual`** (30624 stars, MIT, push 2026-12-03, relevance 8)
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

2. **`paperclipai/paperclip`** (119140 stars, MIT, push 2026-12-03, relevance 5)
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

3. **`mayswind/ezbookkeeping`** (6203 stars, MIT, push 2026-12-01, relevance 2)
   - Layout roots: `.editorconfig`, `.gitea`, `.github`, `.gitignore`, `Dockerfile`, `LICENSE`, `README.md`, `build.bat`
   - README features / claims:
     - - **Open Source & Self-Hosted**
     - - Built for privacy and control
     - - **Lightweight & Fast**
   - UX / flow hints (README):
     - - **Open Source & Self-Hosted**
     - - Built for privacy and control
   - Data / architecture notes:
     - - **Open Source & Self-Hosted**
     - - Built for privacy and control
   - Techniques (code evidence):
     - `package.json` L42: "register-service-worker": "1.7.2",
   - Files read: `package.json`

## GearGuardian Care Guides (`gear-guardian`)

Goal: Get a person through setting up and caring for everyday gear (car, camera, espresso machine, VR headset, streamer, handheld PC, drum kit) with clear steps.
Fold first: Measure: source citations; Measure: Step state saved offline; Measure: device-specific variants

### Built-in content audit

- **Inventory**: `sources/apps/APPS-TECH-GearGuardian-v1.5.5.html` KD reader; `meta.updated` 2026-11-20, `meta.asOf` 2026-10-02, 10 levels, 22 activity bundles, 59 glossary entries, 14 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: No battery test, installation, camera, lens, drone flight or machine service was carried out. The exact LatteGo EP code and the RAV4 battery label are unknown. Prices are from 2026-10-02 for Ottawa. No procedure here was…
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/ValveSoftware/SteamOS (see FOSS survey evidence paths).


1. **`ValveSoftware/SteamOS`** (2709 stars, ?, push 2026-08-26, relevance 1)
   - Layout roots: `.github`, `README.md`
   - README features / claims:
     - - [Steam for Linux](https://github.com/ValveSoftware/steam-for-linux/issues) for Steam Client issues
     - - [Dota 2](https://github.com/ValveSoftware/Dota-2/issues) for issues regarding Dota 2 on Mac and Linux/SteamOS.
   - UX / flow hints (README):
     - - [Steam for Linux](https://github.com/ValveSoftware/steam-for-linux/issues) for Steam Client issues
     - - [Dota 2](https://github.com/ValveSoftware/Dota-2/issues) for issues regarding Dota 2 on Mac and Linux/SteamOS.
   - Data / architecture notes:
     - - [Steam for Linux](https://github.com/ValveSoftware/steam-for-linux/issues) for Steam Client issues
     - - [Dota 2](https://github.com/ValveSoftware/Dota-2/issues) for issues regarding Dota 2 on Mac and Linux/SteamOS.

2. **`FrameworkComputer/Framework-Laptop-13`** (2026 stars, CC-BY-4.0, push 2026-07-14, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `Battery`, `Display`, `Fingerprint Reader`, `Framework Laptop 13 CAD.stp`, `Framework Laptop 13 Pro CAD.stp`, `FrameworkContributionLicenseAgreement.md`
   - README features / claims:
     - - [Framework Laptop 13 Classic](Framework Laptop 13 CAD.stp)
     - - [Framework Laptop 13 Pro](Framework Laptop 13 Pro CAD.stp)
   - UX / flow hints (README):
     - - [Framework Laptop 13 Classic](Framework Laptop 13 CAD.stp)
     - - [Framework Laptop 13 Pro](Framework Laptop 13 Pro CAD.stp)
   - Data / architecture notes:
     - - [Framework Laptop 13 Classic](Framework Laptop 13 CAD.stp)
     - - [Framework Laptop 13 Pro](Framework Laptop 13 Pro CAD.stp)

3. **`gathin23/cleanyourtv`** (62725 stars, NOASSERTION, push 2026-12-01, relevance 7)
   - Layout roots: `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `AGENTS.md`, `CLAUDE.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`
   - README features / claims:
     - - If the list contains the app that owns Home and no other app on the TV answers HOME, it skips that
     - - The setup wizard, the settings apps, a vendor `FallbackHome` and factory-test apps (Xiaomi's
     - - 🍎 **macOS reports "No route to host" although the port is open**: Local Network privacy keeps the terminal app off the local subnet, and the permission belongs to that app rather
   - UX / flow hints (README):
     - - If the list contains the app that owns Home and no other app on the TV answers HOME, it skips that
     - - The setup wizard, the settings apps, a vendor `FallbackHome` and factory-test apps (Xiaomi's
   - Data / architecture notes:
     - - If the list contains the app that owns Home and no other app on the TV answers HOME, it skips that
     - - The setup wizard, the settings apps, a vendor `FallbackHome` and factory-test apps (Xiaomi's
   - Techniques (code evidence):
     - `README.md` L195: | [`tools/tv.py`](tools/tv.py) | Pure-Python ADB client: shell, batch, push, pull, reboot, and screenshots, optionally pressing remote keys 
     - `README.md` L197: | [`tools/b64push.py`](tools/b64push.py) | Uploads large files such as APKs in base64 chunks and verifies the checksum. |
     - `README.md` L211: | [`tools/flamechart.py`](tools/flamechart.py) | Draws a before/after flame chart from those traces, for a pull request: one lane per thread
     - `README.md` L202: | [`tools/match.py`](tools/match.py) | Reads a saved `pm list packages` and prints, for each package, how many lists in `examples/` disable 

## GlobalGambit Strategy Reader (`global-gambit`)

Goal: Teach strategy, marketing and international business.
Fold first: Measure: Case analysis; Measure: interleaved practice; Measure: retrieval

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-GlobalGambit-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 11 activity bundles, 31 glossary entries, 6 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This reader was not checked against the original coursepacks, lectures, readings, rubrics or assignment guides. It is a study aid, not a substitute for the course.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/shashank88/system_design (see FOSS survey evidence paths).


1. **`shashank88/system_design`** (9304 stars, ?, push 2024-05-10, relevance 1)
   - Layout roots: `README.md`
   - README features / claims:
     - * How to prepare for and answer system design questions
     - - [ ] [Starting point](#start)
     - - [ ] [basics](#basics)
   - UX / flow hints (README):
     - * I found [hiredintech](http://www.hiredintech.com/system-design) videos an excellent place to start with. The way how to approach a design question as given in the link is really 
     - * [system design in crack the coding interview](http://www.flipkart.com/cracking-coding-interview-150-programming-questions-solutions-english-5th/p/itmdz4pvzbhcv6uv): good approach
   - Data / architecture notes:
     - * How to prepare for and answer system design questions
     - * a) **Be absolutely sure you understand the problem being asked**, clarify on the onset rather than assuming anything

2. **`gnurio/porter-strategy-skills`** (81 stars, NOASSERTION, push 2026-08-30, relevance 2)
   - Layout roots: `.claude-plugin`, `.gitignore`, `LICENSE`, `README.md`, `assets`, `references`, `skills`
   - README features / claims:
     - - Step-by-step procedure using Porter's exact language
     - - Exhaustive sub-factor checklists (not summaries)
     - - Decision logic for synthesizing findings into recommendations
   - UX / flow hints (README):
     - - Step-by-step procedure using Porter's exact language
     - - Exhaustive sub-factor checklists (not summaries)
   - Data / architecture notes:
     - - Step-by-step procedure using Porter's exact language
     - - Exhaustive sub-factor checklists (not summaries)
   - Red team: Low star count; treat as niche reference.

3. **`ethen8181/Business-Analytics`** (94 stars, MIT, push 2017-07-12, relevance 1)
   - Layout roots: `LICENSE`, `R`, `README.md`, `ab_tests`, `articles`, `bandits`, `bayesian_statistics`, `finding_groups`
   - README features / claims:
     - - Radar chart with ggradar.
     - - View [[Rmarkdown](http://ethen8181.github.io/Business-Analytics/finding_groups/finding_groups.html)]
     - - Notes for frequentist statistics inference (t-test, anova, proportion test, chi-square, power). [[Rmarkdown](http://ethen8181.github.io/Business-Analytics/frequentist_statistics/
   - UX / flow hints (README):
     - - Radar chart with ggradar.
     - - View [[Rmarkdown](http://ethen8181.github.io/Business-Analytics/finding_groups/finding_groups.html)]
   - Data / architecture notes:
     - - Radar chart with ggradar.
     - - View [[Rmarkdown](http://ethen8181.github.io/Business-Analytics/finding_groups/finding_groups.html)]
   - Red team: Low star count; treat as niche reference.

## WalkthroughWizard Game Guides (`hades-eris-protocol`)

Goal: Guide a player through one Hades build in order.
Fold first: Measure: Version tagging of game patches; Measure: quick-glance layout

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-WalkthroughWizard-v1.2.2.html` (209 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`dair-ai/Prompt-Engineering-Guide`** (80537 stars, MIT, push 2026-03-11, relevance 3)
   - Layout roots: `.github`, `.gitignore`, `CITATION.cff`, `CLAUDE.md`, `LICENSE.md`, `README.md`, `ar-pages`
   - README features / claims:
     - - 🎓 We now offer self-paced prompt engineering courses under our DAIR.AI Academy. [Join Now](https://academy.dair.ai/pricing)!
     - - 🎓 New course on Prompt Engineering for LLMs announced! [Enroll here](https://academy.dair.ai/courses/introduction-prompt-engineering)!
     - - [Prompt Engineering - Introduction](https://www.promptingguide.ai/introduction)
   - UX / flow hints (README):
     - - 🎓 We now offer self-paced prompt engineering courses under our DAIR.AI Academy. [Join Now](https://academy.dair.ai/pricing)!
     - - 🎓 New course on Prompt Engineering for LLMs announced! [Enroll here](https://academy.dair.ai/courses/introduction-prompt-engineering)!
   - Data / architecture notes:
     - - 🎓 We now offer self-paced prompt engineering courses under our DAIR.AI Academy. [Join Now](https://academy.dair.ai/pricing)!
     - - 🎓 New course on Prompt Engineering for LLMs announced! [Enroll here](https://academy.dair.ai/courses/introduction-prompt-engineering)!
   - Files read: `package.json`

2. **`donchitos/claude-code-game-studios`** (41868 stars, MIT, push 2026-11-09, relevance 3)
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

3. **`bobeff/open-source-games`** (18888 stars, CC0-1.0, push 2026-02-25, relevance 2)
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

## Omnevum hub (`hub`)

Goal: Omnevum hub
Fold first: Measure: pwa; Measure: offline; Measure: service

### Built-in content audit

- **Inventory**: Hub shell from `builder/build.py`; service worker template `builder/sw.template.js` (not Workbox).
- **Evidence read**: worker template is 169 lines; precache list built at compile time.
- **Add / fix / cut (evidence-linked)**:
  - **Add** (PWA): Study cache strategies in https://github.com/GoogleChrome/workbox (`demos/src/workbox-expiration/sw.js` in survey); fold into `builder/sw.template.js`, not a runtime CDN.
  - **Fix** (quality gate): Run Lighthouse PWA checks from https://github.com/GoogleChrome/lighthouse against built `site/` in CI.


1. **`GoogleChrome/lighthouse`** (31286 stars, Apache-2.0, push 2026-12-02, relevance 6)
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

2. **`juliomauro/zerotrola`** (0 stars, MIT, push 2026-12-01, relevance 5)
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

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-LeadLantern-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 9 activity bundles, 26 glossary entries, 7 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This reader was not checked against the original lecture slides, readings, textbook or any assessment rules. It is a study aid, not a substitute for the course.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/charlax/professional-programming (see FOSS survey evidence paths).


1. **`charlax/professional-programming`** (51719 stars, MIT, push 2026-11-25, relevance 1)
   - Layout roots: `.github`, `.pre-commit-config.yaml`, `CONTRIBUTING.md`, `LICENSE`, `README.md`, `antipatterns`, `cheatsheets`, `feature-flags.md`
   - README features / claims:
     - - [Professional Programming - about this list](#professional-programming---about-this-list)
     - - [Principles](#principles)
     - - This page is not meant to be comprehensive. I am trying to keep it light and not too overwhelming.
   - UX / flow hints (README):
     - - [Professional Programming - about this list](#professional-programming---about-this-list)
     - - [Principles](#principles)
   - Data / architecture notes:
     - - Read the [CLRS](https://mitpress.mit.edu/books/introduction-algorithms). You can watch and download the course on [OCW](http://ocw.mit.edu/courses/electrical-engineering-and-comp
     - - Or [The Algorithm Design Manual](https://www.amazon.com/Algorithm-Design-Manual-Steven-Skiena/dp/1849967202?ie=UTF8&qid=1297127794&ref_=sr_1_1&sr=8-1) (Skiena)

2. **`kubernetes/community`** (13083 stars, Apache-2.0, push 2026-12-03, relevance 1)
   - Layout roots: `.generated_files`, `.github`, `.gitignore`, `CLA.md`, `CONTRIBUTING.md`, `LICENSE`, `Makefile`, `OWNERS`
   - README features / claims:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - UX / flow hints (README):
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Data / architecture notes:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Files read: `archive/wg-lts/README-2019.md`, `contributors/guide/contributor-cheatsheet/README-de.md`, `contributors/guide/contributor-cheatsheet/README-es.md`, `contributors/guide/contributor-cheatsheet/README-fr.md`, `contributors/guide/contributor-cheatsheet/README-hi.md`

3. **`thoughtbot/guides`** (9565 stars, ?, push 2026-11-20, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `.hound.yml`, `.markdownlint-cli2.jsonc`, `.tool-versions`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `README.md`
   - README features / claims:
     - - Be consistent.
     - - Don't rewrite existing code to follow this guide.
     - - "Avoid" means don't do it unless you have good reason.
   - UX / flow hints (README):
     - - Be consistent.
     - - Don't rewrite existing code to follow this guide.
   - Data / architecture notes:
     - - Be consistent.
     - - Don't rewrite existing code to follow this guide.
   - Files read: `package.json`

## PromptPlayground AI Chat (`modeltab`)

Goal: Chat with an AI model on the user's own key, keep and reuse prompts, and turn AI chat exports into clean Markdown, privately.
Fold first: Measure: Streaming responses; Measure: current model price data; Measure: key storage safety

### Built-in content audit

- **Inventory**: `sources/apps/APPS-TOOL-PromptPlayground-v0.6.12.html`; content-meta v1, date 2026-10-31, source: No bundled content. The reading rules are code (see Help, Formats); content as shipped in this version..
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`Mintplex-Labs/anything-llm`** (68882 stars, MIT, push 2026-11-24, relevance 10)
   - Layout roots: `.devcontainer`, `.dockerignore`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.gitmodules`, `.hadolint.yaml`
   - README features / claims:
     - - [Built-in local LLM engine](/docker/HOW_TO_USE_DOCKER.md#built-in-llm-engine-optional) - Run local models on your CPU or GPU (NVIDIA via CUDA, AMD and Intel via Vulkan) with no e
     - - [Dynamic Model Routing](https://docs.anythingllm.com/model-router/overview) - Automatically route chats to the best provider & model for the conversation based on rules you defin
     - - [Automatic & User Managed Memories](https://docs.anythingllm.com/features/memories) - Have your LLM remember important information about you or your workspace.
   - UX / flow hints (README):
     - - `yarn setup` To fill in the required `.env` files you'll need in each of the application sections (from root of repo).
     - - Go fill those out before proceeding. Ensure `server/.env.development` is filled or else things won't work right.
   - Data / architecture notes:
     - - [Any open-source llama.cpp compatible model](/server/storage/models/README.md#text-generation-llm-selection)
     - - [OpenAI](https://openai.com)
   - Files read: `frontend/public/manifest.json`, `frontend/src/hooks/usePromptInputStorage.js`, `frontend/src/hooks/useGetProvidersModels.js`, `collector/package.json`, `frontend/package.json`

2. **`f/prompts.chat`** (179171 stars, NOASSERTION, push 2026-12-03, relevance 2)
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

3. **`microsoft/generative-ai-for-beginners`** (124773 stars, MIT, push 2026-12-03, relevance 3)
   - Layout roots: `.devcontainer`, `.env.copy`, `.eslintrc.json`, `.github`, `.gitignore`, `.nojekyll`, `.prettierrc`, `.python-version`
   - README features / claims:
     - - [Azure OpenAI Service](https://aka.ms/genai-beginners/azure-open-ai?WT.mc_id=academic-105485-koreyst) - **Lessons:** "aoai-assignment"
     - - [Microsoft Foundry Models](https://ai.azure.com/catalog/models?WT.mc_id=academic-105485-koreyst) - **Lessons:** "githubmodels" (GitHub Models was retired at the end of July 2026 
     - - A short video introduction to the topic
   - UX / flow hints (README):
     - - [Azure OpenAI Service](https://aka.ms/genai-beginners/azure-open-ai?WT.mc_id=academic-105485-koreyst) - **Lessons:** "aoai-assignment"
     - - [Microsoft Foundry Models](https://ai.azure.com/catalog/models?WT.mc_id=academic-105485-koreyst) - **Lessons:** "githubmodels" (GitHub Models was retired at the end of July 2026 
   - Data / architecture notes:
     - - [Azure OpenAI Service](https://aka.ms/genai-beginners/azure-open-ai?WT.mc_id=academic-105485-koreyst) - **Lessons:** "aoai-assignment"
     - - [Microsoft Foundry Models](https://ai.azure.com/catalog/models?WT.mc_id=academic-105485-koreyst) - **Lessons:** "githubmodels" (GitHub Models was retired at the end of July 2026 
   - Techniques (code evidence):
     - `README.md` L64: - [Foundry Local](https://foundrylocal.ai?WT.mc_id=academic-105485-koreyst) - Run models fully offline on your own device, no cloud subscrip
   - Files read: `06-text-generation-apps/js-githubmodels/package.json`, `06-text-generation-apps/typescript/recipe-app/package.json`, `07-building-chat-applications/js-githubmodels/package.json`, `07-building-chat-applications/typescript/chat-completions-app/package.json`, `08-building-search-applications/js-githubmodels/package.json`

## MoralMap Ethics Guide (`moral-map`)

Goal: Prepare learners to reason about business ethics and career choices.
Fold first: Measure: Case-based learning; Measure: reflection prompts; Measure: retrieval practice

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-MoralMap-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-18, 3 levels, 7 activity bundles, 27 glossary entries, 12 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This guide was not checked against the original course readings, lectures or cases, current law in any place, or any assessment rules, and it is not legal, compliance or career advice.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/charlax/professional-programming (see FOSS survey evidence paths).


1. **`charlax/professional-programming`** (51719 stars, MIT, push 2026-11-25, relevance 2)
   - Layout roots: `.github`, `.pre-commit-config.yaml`, `CONTRIBUTING.md`, `LICENSE`, `README.md`, `antipatterns`, `cheatsheets`, `feature-flags.md`
   - README features / claims:
     - - [Professional Programming - about this list](#professional-programming---about-this-list)
     - - [Principles](#principles)
     - - This page is not meant to be comprehensive. I am trying to keep it light and not too overwhelming.
   - UX / flow hints (README):
     - - [Professional Programming - about this list](#professional-programming---about-this-list)
     - - [Principles](#principles)
   - Data / architecture notes:
     - - Read the [CLRS](https://mitpress.mit.edu/books/introduction-algorithms). You can watch and download the course on [OCW](http://ocw.mit.edu/courses/electrical-engineering-and-comp
     - - Or [The Algorithm Design Manual](https://www.amazon.com/Algorithm-Design-Manual-Steven-Skiena/dp/1849967202?ie=UTF8&qid=1297127794&ref_=sr_1_1&sr=8-1) (Skiena)

2. **`DovAmir/awesome-design-patterns`** (49983 stars, ?, push 2024-10-25, relevance 1)
   - Layout roots: `README.md`, `_config.yml`, `contributing.md`
   - README features / claims:
     - - [Programming language design patterns](#programming-language-design-patterns)
     - - [General Architecture](#general-architecture)
     - - AngularJS
   - UX / flow hints (README):
     - - [Programming language design patterns](#programming-language-design-patterns)
     - - [General Architecture](#general-architecture)
   - Data / architecture notes:
     - - AngularJS
     - - [design patterns](https://github.com/mgechev/angularjs-in-patterns)
   - Techniques (code evidence):
     - `README.md` L146: - [streaming-realtime-analytics](https://iwringer.wordpress.com/2015/08/03/patterns-for-streaming-realtime-analytics) - 13 Stream Processing

3. **`thoughtbot/guides`** (9565 stars, ?, push 2026-11-20, relevance 2)
   - Layout roots: `.github`, `.gitignore`, `.hound.yml`, `.markdownlint-cli2.jsonc`, `.tool-versions`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `README.md`
   - README features / claims:
     - - Be consistent.
     - - Don't rewrite existing code to follow this guide.
     - - "Avoid" means don't do it unless you have good reason.
   - UX / flow hints (README):
     - - Be consistent.
     - - Don't rewrite existing code to follow this guide.
   - Data / architecture notes:
     - - Be consistent.
     - - Don't rewrite existing code to follow this guide.
   - Files read: `package.json`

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

2. **`microsoft/Web-Dev-For-Beginners`** (97228 stars, MIT, push 2026-12-02, relevance 3)
   - Layout roots: `.devcontainer`, `.gitattributes`, `.github`, `.gitignore`, `.nojekyll`, `1-getting-started-lessons`, `10-ai-framework-project`, `2-js-basics`
   - README features / claims:
     - - Lessons covering everything from basics to RAG.
     - - Interact with historical characters using GenAI and our companion app.
     - - optional sketchnote
   - UX / flow hints (README):
     - - Lessons covering everything from basics to RAG.
     - - Interact with historical characters using GenAI and our companion app.
   - Data / architecture notes:
     - - Lessons covering everything from basics to RAG.
     - - Interact with historical characters using GenAI and our companion app.
   - Techniques (code evidence):
     - `README.md` L211: ## 🧭 Offline access
   - Files read: `5-browser-extension/solution/package.json`, `5-browser-extension/start/package.json`, `6-space-game/2-drawing-to-canvas/solution/package.json`, `6-space-game/2-drawing-to-canvas/your-work/package.json`, `6-space-game/3-moving-elements-around/solution/package.json`

3. **`chadyi/StudyOnTV`** (1905 stars, NOASSERTION, push 2026-11-30, relevance 8)
   - Layout roots: `.github`, `.gitignore`, `AGENTS.md`, `CONTRIBUTING.md`, `LICENSE`, `LLM.md`, `README.en.md`, `README.md`
   - README features / claims:
     - - [**手机/平板/TV GitHub 下载（首选）**](https://github.com/chadyi/StudyOnTV/releases/latest)
     - - [**Gitee 镜像**](https://gitee.com/chadyi/StudyOnTV)（国内访问 GitHub 慢时用这个：代码、tag 和每次版本的安装包都一样）
     - - **开放题型**：单选、多选、判断、填空、主观题；题干和选项支持 LaTeX 公式，离线显示。
   - UX / flow hints (README):
     - - [**手机/平板/TV GitHub 下载（首选）**](https://github.com/chadyi/StudyOnTV/releases/latest)
     - - [**Gitee 镜像**](https://gitee.com/chadyi/StudyOnTV)（国内访问 GitHub 慢时用这个：代码、tag 和每次版本的安装包都一样）
   - Data / architecture notes:
     - - [**手机/平板/TV GitHub 下载（首选）**](https://github.com/chadyi/StudyOnTV/releases/latest)
     - - [**Gitee 镜像**](https://gitee.com/chadyi/StudyOnTV)（国内访问 GitHub 慢时用这个：代码、tag 和每次版本的安装包都一样）
   - Techniques (code evidence):
     - `parent-ui/public/sw.js` L10: .then(() => self.skipWaiting()),
     - `parent-ui/public/sw.js` L45: // Hashed Vite chunks are immutable -> cache-first
     - `parent-ui/public/sw.js` L37: caches.open(CACHE).then((cache) => cache.put('./', copy));
     - `integrations/telegram/worker.js` L105: headers: { "Content-Type": "application/json" },
     - `parent-ui/src/schema.ts` L23: spacedScope:z.enum(['all','wrong_only']).default('all'),
   - Files read: `parent-ui/public/sw.js`, `integrations/home-assistant/custom_components/studyontv/manifest.json`, `integrations/telegram/worker.js`, `parent-ui/src/session-storage.ts`, `parent-ui/src/schema.ts`

## ProcessPilot Operations Reader (`process-pilot`)

Goal: Teach operations, processes and project management.
Fold first: Measure: Worked examples; Measure: practice scenarios; Measure: retrieval practice

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-ProcessPilot-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-07, 3 levels, 8 activity bundles, 26 glossary entries, 2 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This reader was not checked against the original course readings, lectures or cases, and its practice numbers are made up for learning.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/kubernetes/community (see FOSS survey evidence paths).


1. **`kubernetes/community`** (13083 stars, Apache-2.0, push 2026-12-03, relevance 1)
   - Layout roots: `.generated_files`, `.github`, `.gitignore`, `CLA.md`, `CONTRIBUTING.md`, `LICENSE`, `Makefile`, `OWNERS`
   - README features / claims:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - UX / flow hints (README):
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Data / architecture notes:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Files read: `archive/wg-lts/README-2019.md`, `contributors/guide/contributor-cheatsheet/README-de.md`, `contributors/guide/contributor-cheatsheet/README-es.md`, `contributors/guide/contributor-cheatsheet/README-fr.md`, `contributors/guide/contributor-cheatsheet/README-hi.md`

2. **`bpmn-io/bpmn-js`** (9763 stars, NOASSERTION, push 2026-12-02, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `.remarkignore`, `AGENTS.md`, `CHANGELOG.md`, `CLAUDE.md`, `LICENSE`, `README.md`
   - README features / claims:
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
     - * [bpmn-moddle](https://github.com/bpmn-io/bpmn-moddle): Read / write support for BPMN 2.0 XML in the browser
   - UX / flow hints (README):
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
   - Data / architecture notes:
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
   - Files read: `package.json`, `docs/architecture/overview.svg`, `docs/project/SETUP.md`, `docs/project/setup-alternative.sh`, `docs/project/setup.bat`

3. **`bpmn-io/bpmn-moddle`** (516 stars, MIT, push 2026-12-02, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `CHANGELOG.md`, `LICENSE`, `README.md`, `eslint.config.js`, `lib`, `package-lock.json`
   - README features / claims:
     - * [Issues](https://github.com/bpmn-io/bpmn-moddle/issues)
     - * [Examples](https://github.com/bpmn-io/bpmn-moddle/tree/master/test/spec/xml)
   - UX / flow hints (README):
     - * [Issues](https://github.com/bpmn-io/bpmn-moddle/issues)
     - * [Examples](https://github.com/bpmn-io/bpmn-moddle/tree/master/test/spec/xml)
   - Data / architecture notes:
     - * [Issues](https://github.com/bpmn-io/bpmn-moddle/issues)
     - * [Examples](https://github.com/bpmn-io/bpmn-moddle/tree/master/test/spec/xml)
   - Files read: `package.json`

## RiffReady Music Practice (`riffready-music-practice`)

Goal: Let a musician practise offline with tab playback, a metronome, a tuner and local score import.
Fold first: Measure: alphaTab 1.9.0 (MPL-2.0) with worker blob URLs; Measure: Web Audio and AudioWorklet playback; Measure: SONiVOX sf3 soundfont size versus quality

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-RiffReady-v0.1.0.html` (3410 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`coderline/alphatab`** (1961 stars, NOASSERTION, push 2026-12-03, relevance 13)
   - Layout roots: `.editorconfig`, `.github`, `.gitignore`, `.vscode`, `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `LICENSE`
   - README features / claims:
     - - **One score, every notation.** Standard notation, guitar and bass tablature, drum tabs, slash notation and numbered notation (jianpu), alone or side by side.
     - - **Plays what it shows.** A built-in SoundFont2/SoundFont3 synthesizer, or playback synced to a backing track, an audio file or a video.
     - - **Interactive by design.** Beat-accurate cursor, click to seek, range selection and looping, tempo control, count-in and metronome, all exposed as events you subscribe to.
   - UX / flow hints (README):
     - - **One score, every notation.** Standard notation, guitar and bass tablature, drum tabs, slash notation and numbered notation (jianpu), alone or side by side.
     - - **Plays what it shows.** A built-in SoundFont2/SoundFont3 synthesizer, or playback synced to a backing track, an audio file or a video.
   - Data / architecture notes:
     - - **One score, every notation.** Standard notation, guitar and bass tablature, drum tabs, slash notation and numbered notation (jianpu), alone or side by side.
     - - **Plays what it shows.** A built-in SoundFont2/SoundFont3 synthesizer, or playback synced to a backing track, an audio file or a video.
   - Techniques (code evidence):
     - `packages/alphatab/src/alphaTab.worker.ts` L3: alphaTab.Environment.initializeWorker();
     - `packages/alphatab/src/platform/worker/AlphaSynthWebWorker.ts` L34: new AlphaSynthWebWorker(Environment.getGlobalWorkerScope<IAlphaSynthWorkerMessage>());
     - `packages/alphatab/src/platform/worker/AlphaSynthWebWorker.ts` L186: const chunk = exporter.render(data.milliseconds);
     - `packages/alphatab/src/platform/worker/AlphaTabWebWorker.ts` L37: new AlphaTabWebWorker(Environment.getGlobalWorkerScope<IAlphaTabWorkerMessage>());
   - Files read: `packages/alphatab/src/alphaTab.worker.ts`, `packages/alphatab/src/platform/worker/AlphaSynthWebWorker.ts`, `packages/alphatab/src/platform/worker/AlphaTabWebWorker.ts`, `packages/alphatab/scripts/TypeSchema.ts`, `packages/alphatab/src/generated/SerializerSchema.ts`

2. **`opensheetmusicdisplay/opensheetmusicdisplay`** (2042 stars, BSD-3-Clause, push 2026-12-02, relevance 6)
   - Layout roots: `.czrc`, `.editorconfig`, `.gitattributes`, `.github`, `.gitignore`, `.husky`, `.nvmrc`, `.well-known`
   - README features / claims:
     - * Displays MusicXML sheet music in a browser(less) environment (Javascript, Typescript, server-side: headless/browserless NodeJS script)
     - * Audio playback: the OSMD Audio Player is available in early access for [Github sponsors](https://github.com/sponsors/opensheetmusicdisplay), see [below](#sponsor-osmd-and-get-ear
     - * Uses [Vexflow](https://www.vexflow.com/) for rendering and (partly) layout
   - UX / flow hints (README):
     - * Available as [NPM module](https://www.npmjs.com/package/opensheetmusicdisplay), can be used with plain javascript or module managers like webpack
     - * [Getting Started: Detailed instructions in our Wiki](https://github.com/opensheetmusicdisplay/opensheetmusicdisplay/wiki/Getting-Started)
   - Data / architecture notes:
     - * Displays MusicXML sheet music in a browser(less) environment (Javascript, Typescript, server-side: headless/browserless NodeJS script)
     - * Audio playback: the OSMD Audio Player is available in early access for [Github sponsors](https://github.com/sponsors/opensheetmusicdisplay), see [below](#sponsor-osmd-and-get-ear
   - Files read: `package.json`, `src/VexFlowPatch/src/index.js`, `src/index.ts`, `src/Common/DataObjects/Fraction.ts`, `src/Common/DataObjects/Matrix2D.ts`

3. **`offline-music-player/offline-music-player.github.io`** (1 stars, MIT, push 2026-08-03, relevance 7)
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

## ScopeScribe Requirements Guide (`scope-scribe`)

Goal: Help someone turn real needs into clear, testable requirements, then write a clear statement of work and evaluation criteria.
Fold first: Measure: plain-language checks

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-ScopeScribe-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-18, 6 levels, 14 activity bundles, 27 glossary entries, 15 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Levels 1 to 3 were written in plain words from public references observed on 2026-11-30; their wording was not rechecked line by line against those references, and no reference licence was confirmed. Levels 4 to 6 were n…
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/tractorjuice/arc-kit (see FOSS survey evidence paths).


1. **`tractorjuice/arc-kit`** (2293 stars, NOASSERTION, push 2026-12-03, relevance 4)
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

2. **`json-schema-org/json-schema-spec`** (5243 stars, NOASSERTION, push 2026-11-19, relevance 1)
   - Layout roots: `.dockerignore`, `.github`, `.gitignore`, `.remarkrc-lint.js`, `.remarkrc.js`, `CONTRIBUTING.md`, `Dockerfile`, `LICENSE`
   - README features / claims:
     - - [remark-lint](https://github.com/remarkjs/remark-lint) -- Enforce markdown
     - - [remark-validate-links](https://github.com/remarkjs/remark-validate-links) --
     - - Link text will use "Section" or "Appendix" as needed
   - UX / flow hints (README):
     - - [remark-lint](https://github.com/remarkjs/remark-lint) -- Enforce markdown
     - - [remark-validate-links](https://github.com/remarkjs/remark-validate-links) --
   - Data / architecture notes:
     - - [remark-lint](https://github.com/remarkjs/remark-lint) -- Enforce markdown
     - - [remark-validate-links](https://github.com/remarkjs/remark-validate-links) --
   - Files read: `specs/meta/meta.schema.json`, `specs/meta/test-suite/test-suite.schema.json`, `specs/meta/test-suite/tests/schema.json`, `specs/output/schema.json`, `specs/output/test-suite/test-suite.schema.json`

3. **`doorstop-dev/doorstop`** (708 stars, NOASSERTION, push 2026-12-02, relevance 2)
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

- **Inventory**: `sources/method/TECH-AINT-GH-SourceSifter-v4.5.1.html` omniData `artifact_version` 4.5.2, `generated_on` 2026-12-03, 615 embedded repositories (`script#omniData`).
- **Ledger**: `converge/reporadar-ledger.json` has 1441 vetting rows (reject, reference, study, adopt, and others); the embedded catalogue is the curated bookmark shortlist, not the full ledger.
- **Staleness**: catalogue `generated_on` 2026-12-03 vs survey 2026-12-03.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Borrow list-curation patterns from https://github.com/sindresorhus/awesome for taxonomy only; do not embed their data wholesale.


1. **`sindresorhus/awesome`** (546870 stars, CC0-1.0, push 2026-09-02, relevance 4)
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

2. **`jaywcjlove/awesome-mac`** (120142 stars, CC0-1.0, push 2026-12-03, relevance 6)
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

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-StatSafari-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-10-07, 3 levels, 7 activity bundles, 50 glossary entries, 19 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Course requirements, exam scope, reuse rights, and the behavior of any installed SAS version.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/scikit-learn/scikit-learn (see FOSS survey evidence paths).


1. **`scikit-learn/scikit-learn`** (68450 stars, BSD-3-Clause, push 2026-12-03, relevance 3)
   - Layout roots: `.binder`, `.circleci`, `.codecov.yml`, `.coveragerc`, `.devcontainer`, `.git-blame-ignore-revs`, `.gitattributes`, `.github`
   - README features / claims:
     - - Python (>= |PythonMinVersion|)
     - - NumPy (>= |NumPyMinVersion|)
   - UX / flow hints (README):
     - - Python (>= |PythonMinVersion|)
     - - NumPy (>= |NumPyMinVersion|)
   - Data / architecture notes:
     - - Python (>= |PythonMinVersion|)
     - - NumPy (>= |NumPyMinVersion|)
   - Techniques (code evidence):
     - `README.md` L44: .. |PlotlyMinVersion| replace:: 5.24.0
   - Files read: `doc/images/intel-small.png`, `doc/images/intel.png`, `doc/Makefile`, `doc/about.rst`, `doc/api/deprecated.rst.template`

2. **`jupyter/nbviewer`** (2283 stars, NOASSERTION, push 2026-11-05, relevance 1)
   - Layout roots: `.dockerignore`, `.flake8`, `.gitattributes`, `.github`, `.gitignore`, `.pre-commit-config.yaml`, `.travis.yml`, `CONTRIBUTING.md`
   - README features / claims:
     - - `github`
     - - `huggingface`
     - - `slides`
   - UX / flow hints (README):
     - - `github`
     - - `huggingface`
   - Data / architecture notes:
     - - `github`
     - - `huggingface`
   - Files read: `nbviewer/frontpage.schema.json`, `package.json`
   - Red team: README mentions API keys or mandatory login; not for shipped Omnevum pages.

3. **`williamtroup/Heat.js`** (911 stars, MIT, push 2026-05-30, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `.npmignore`, `BUILD.sh`, `BUILD_INSTRUCTIONS.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `LICENSE.txt`
   - README features / claims:
     - - 😏 Zero-dependencies and extremely lightweight!
     - - 🦾 100% TypeScript, allowing greater support for React, Angular, and other libraries!
   - UX / flow hints (README):
     - - 😏 Zero-dependencies and extremely lightweight!
     - - 🦾 100% TypeScript, allowing greater support for React, Angular, and other libraries!
   - Data / architecture notes:
     - - 😏 Zero-dependencies and extremely lightweight!
     - - 🦾 100% TypeScript, allowing greater support for React, Angular, and other libraries!
   - Files read: `dist/locale/sw.js`, `src/ts/area/local-storage.ts`, `package.json`, `docs/images/icon.png`

## FlexxFiles Workout Log (`strength-tracker`)

Goal: Record each set fast at the gym and show what plates to load.
Fold first: Measure: Large tap targets; Measure: wake lock during a session; Measure: progression models

### Built-in content audit

- **Inventory**: `sources/apps/APPS-LIFE-FlexxFiles-v2.5.16.html` (271 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`Snouzy/workout-cool`** (8726 stars, MIT, push 2026-11-24, relevance 7)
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

2. **`krisk/fuse`** (20549 stars, Apache-2.0, push 2026-11-24, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `.husky`, `.npmrc`, `.nvmrc`, `.prettierignore`, `.prettierrc.cjs`, `CHANGELOG.md`
   - README features / claims:
     - - **Typo tolerance per word** — each term is fuzzy-matched independently
     - - **Relevance ranking** — rare terms are weighted higher than common ones
     - - **[fuse-swift](https://github.com/krisk/fuse-swift)**: Swift port for iOS, macOS, tvOS, watchOS, visionOS, and Linux. Byte-equivalent results, idiomatic Swift API, syncs with eac
   - UX / flow hints (README):
     - - **Typo tolerance per word** — each term is fuzzy-matched independently
     - - **Relevance ranking** — rare terms are weighted higher than common ones
   - Data / architecture notes:
     - - **Typo tolerance per word** — each term is fuzzy-matched independently
     - - **Relevance ranking** — rare terms are weighted higher than common ones
   - Techniques (code evidence):
     - `docs/public/service-worker.js` L4: // service worker at /service-worker.js. After dropping PWA in the VitePress
     - `bench/parallel-browser/worker.js` L13: self.postMessage({ id, results })
     - `src/workers/FuseWorker.ts` L189: private _spawnWorker(): Worker {
     - `src/workers/FuseWorker.ts` L223: const chunkSize = Math.ceil(this._docs.length / numWorkers)
     - `src/workers/worker.ts` L64: self.postMessage({ id, result })
     - `README.md` L37: const fuse = new FuseWorker(docs, {
   - Files read: `docs/public/service-worker.js`, `bench/parallel-browser/worker.js`, `src/workers/FuseWorker.ts`, `src/workers/worker.ts`, `src/tools/KeyStore.ts`

3. **`nextapps-de/flexsearch`** (13825 stars, Apache-2.0, push 2026-06-28, relevance 5)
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

## SupportScout Equipment Decisions (`support-scout`)

Goal: Help decide how to support equipment (repair, replace, contract).
Fold first: Measure: Decision analysis methods

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-SupportScout-v1.6.0.html` KD reader; `meta.updated` 2026-11-29, `meta.asOf` 2026-11-03, 3 levels, 7 activity bundles, 22 glossary entries, 0 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: This is a general learning aid, not a complete technical manual, formal accessibility audit, licence clearance or approved legal, purchasing, financial or safety procedure.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/charlax/professional-programming (see FOSS survey evidence paths).


1. **`charlax/professional-programming`** (51719 stars, MIT, push 2026-11-25, relevance 1)
   - Layout roots: `.github`, `.pre-commit-config.yaml`, `CONTRIBUTING.md`, `LICENSE`, `README.md`, `antipatterns`, `cheatsheets`, `feature-flags.md`
   - README features / claims:
     - - [Professional Programming - about this list](#professional-programming---about-this-list)
     - - [Principles](#principles)
     - - This page is not meant to be comprehensive. I am trying to keep it light and not too overwhelming.
   - UX / flow hints (README):
     - - [Professional Programming - about this list](#professional-programming---about-this-list)
     - - [Principles](#principles)
   - Data / architecture notes:
     - - Read the [CLRS](https://mitpress.mit.edu/books/introduction-algorithms). You can watch and download the course on [OCW](http://ocw.mit.edu/courses/electrical-engineering-and-comp
     - - Or [The Algorithm Design Manual](https://www.amazon.com/Algorithm-Design-Manual-Steven-Skiena/dp/1849967202?ie=UTF8&qid=1297127794&ref_=sr_1_1&sr=8-1) (Skiena)

2. **`bpmn-io/bpmn-js`** (9763 stars, NOASSERTION, push 2026-12-02, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `.remarkignore`, `AGENTS.md`, `CHANGELOG.md`, `CLAUDE.md`, `LICENSE`, `README.md`
   - README features / claims:
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
     - * [bpmn-moddle](https://github.com/bpmn-io/bpmn-moddle): Read / write support for BPMN 2.0 XML in the browser
   - UX / flow hints (README):
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
   - Data / architecture notes:
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
   - Files read: `package.json`, `docs/architecture/overview.svg`, `docs/project/SETUP.md`, `docs/project/setup-alternative.sh`, `docs/project/setup.bat`

3. **`Valdecy/pyDecision`** (374 stars, NOASSERTION, push 2026-10-15, relevance 4)
   - Layout roots: `LICENSE`, `README.md`, `examples`, `pyDecision`
   - README features / claims:
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))
     - - Fuzzy AHP ([ Colab Demo ](https://colab.research.google.com/drive/1RtEMOLGL5wtmheMRZv8emcO5wbjYVBCo?usp=sharing)) ( [ Paper ](https://doi.org/10.1016/S0165-0114(83)80082-7))
   - UX / flow hints (README):
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))
   - Data / architecture notes:
     - * [Preview -- **pyDecision - MCDA Studio** -- in Google Colab](https://colab.research.google.com/drive/1Q01IwtZUiLSiV6E8ygOhSauXxhOKsquC?usp=sharing)
     - - AHP ([ Colab Demo ](https://colab.research.google.com/drive/1qwFQs5xkTZ8K-Ul_wWcCtPjLH0QooU9g?usp=sharing)) ( [ Paper ](http://dx.doi.org/10.1016/0377-2217(90)90057-I))

## SystemSage Information Systems (`system-sage`)

Goal: Teach how firms manage information systems.
Fold first: Measure: Retrieval practice; Measure: case application; Measure: shared engine inheritance

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-SystemSage-v1.6.0.html` KD reader; `meta.updated` 2026-12-01, `meta.asOf` 2026-11-07, 3 levels, 6 activity bundles, 28 glossary entries, 10 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: Exam scope, the accuracy of case details, and the self-assigned certainty tags.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/scikit-learn/scikit-learn (see FOSS survey evidence paths).


1. **`scikit-learn/scikit-learn`** (68450 stars, BSD-3-Clause, push 2026-12-03, relevance 1)
   - Layout roots: `.binder`, `.circleci`, `.codecov.yml`, `.coveragerc`, `.devcontainer`, `.git-blame-ignore-revs`, `.gitattributes`, `.github`
   - README features / claims:
     - - Python (>= |PythonMinVersion|)
     - - NumPy (>= |NumPyMinVersion|)
   - UX / flow hints (README):
     - - Python (>= |PythonMinVersion|)
     - - NumPy (>= |NumPyMinVersion|)
   - Data / architecture notes:
     - - Python (>= |PythonMinVersion|)
     - - NumPy (>= |NumPyMinVersion|)
   - Techniques (code evidence):
     - `README.md` L44: .. |PlotlyMinVersion| replace:: 5.24.0
   - Files read: `doc/images/intel-small.png`, `doc/images/intel.png`, `doc/Makefile`, `doc/about.rst`, `doc/api/deprecated.rst.template`

2. **`kubernetes/community`** (13083 stars, Apache-2.0, push 2026-12-03, relevance 1)
   - Layout roots: `.generated_files`, `.github`, `.gitignore`, `CLA.md`, `CONTRIBUTING.md`, `LICENSE`, `Makefile`, `OWNERS`
   - README features / claims:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - UX / flow hints (README):
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Data / architecture notes:
     - * **Committees** are named sets of people that are chartered to take on sensitive topics.
     - * **Special Interest Groups (SIGs)** are persistent open groups that focus on a part of the project.
   - Files read: `archive/wg-lts/README-2019.md`, `contributors/guide/contributor-cheatsheet/README-de.md`, `contributors/guide/contributor-cheatsheet/README-es.md`, `contributors/guide/contributor-cheatsheet/README-fr.md`, `contributors/guide/contributor-cheatsheet/README-hi.md`

3. **`jupyter/nbviewer`** (2283 stars, NOASSERTION, push 2026-11-05, relevance 1)
   - Layout roots: `.dockerignore`, `.flake8`, `.gitattributes`, `.github`, `.gitignore`, `.pre-commit-config.yaml`, `.travis.yml`, `CONTRIBUTING.md`
   - README features / claims:
     - - `github`
     - - `huggingface`
     - - `slides`
   - UX / flow hints (README):
     - - `github`
     - - `huggingface`
   - Data / architecture notes:
     - - `github`
     - - `huggingface`
   - Files read: `nbviewer/frontpage.schema.json`, `package.json`
   - Red team: README mentions API keys or mandatory login; not for shipped Omnevum pages.

## TrendTracker Charts (`ts-dash`)

Goal: Let anyone see patterns in their own CSV time series without uploading it.
Fold first: Measure: Off-main-thread parsing (Worker); Measure: streaming parse; Measure: canvas versus SVG cost

### Built-in content audit

- **Inventory**: `sources/apps/APPS-TOOL-TrendTracker-v1.5.17.html`; <!-- TrendTracker 1.5.17-single single-file build (7 and 30 day averages follow the data time zone; extra CSV fields are reported). Interface layer 1.5.17: tokens, Atkinson Hyperlegible Next and Fira Sans Condensed subsets (OFL-1.1), layout
- **Add / fix / cut (evidence-linked)**:
  - **Fix**: Bundled React 19 in `sources/apps/APPS-TOOL-TrendTracker-v1.5.17.html`; GitHub API `releases/latest` for `facebook/react` returned tag **v19.3.1** on 2026-12-03 (https://github.com/facebook/react/releases/tag/v19.3.1). Re-pin only after build + chart QA.
  - **Add**: Optional worker chart path from https://github.com/rawgraphs/rawgraphs-app (`src/worker/worker.js` in survey) for heavy packs; keep default path simple.


1. **`leeoniya/uPlot`** (10693 stars, MIT, push 2026-12-03, relevance 9)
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

2. **`mholt/PapaParse`** (13613 stars, MIT, push 2026-11-12, relevance 7)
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

### Built-in content audit

- **Inventory**: `sources/apps/APPS-EDUC-WattWatcher-v1.6.0.html` KD reader; `meta.updated` 2026-11-29, `meta.asOf` 2026-11-03, 3 levels, 11 activity bundles, 54 glossary entries, 0 cited sources (`template data-kd=base`).
- **Accuracy flag (in app)**: current examination eligibility or logistics, local engineering rules, use on real equipment, third-party reuse rights, or formal accessibility conformance.
- **Add / fix / cut (evidence-linked)**:
  - **Add**: Tighten worked-example layout using offline study surface patterns from https://github.com/home-assistant/core (see FOSS survey evidence paths).


1. **`home-assistant/core`** (92697 stars, Apache-2.0, push 2026-12-03, relevance 1)
   - Layout roots: `.agents`, `.claude`, `.core_files.yaml`, `.devcontainer`, `.dockerignore`, `.gemini`, `.git-blame-ignore-revs`, `.gitattributes`
   - Files read: `homeassistant/components/3_day_blinds/manifest.json`, `homeassistant/components/abode/manifest.json`, `homeassistant/components/abrp/manifest.json`, `homeassistant/components/acaia/manifest.json`, `homeassistant/components/accuweather/manifest.json`

2. **`bpmn-io/bpmn-js`** (9763 stars, NOASSERTION, push 2026-12-02, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `.remarkignore`, `AGENTS.md`, `CHANGELOG.md`, `CLAUDE.md`, `LICENSE`, `README.md`
   - README features / claims:
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
     - * [bpmn-moddle](https://github.com/bpmn-io/bpmn-moddle): Read / write support for BPMN 2.0 XML in the browser
   - UX / flow hints (README):
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
   - Data / architecture notes:
     - * [Demo](http://demo.bpmn.io)
     - * [Issues](https://github.com/bpmn-io/bpmn-js/issues)
   - Files read: `package.json`, `docs/architecture/overview.svg`, `docs/project/SETUP.md`, `docs/project/setup-alternative.sh`, `docs/project/setup.bat`

3. **`williamtroup/Heat.js`** (911 stars, MIT, push 2026-05-30, relevance 1)
   - Layout roots: `.github`, `.gitignore`, `.npmignore`, `BUILD.sh`, `BUILD_INSTRUCTIONS.md`, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `LICENSE.txt`
   - README features / claims:
     - - 😏 Zero-dependencies and extremely lightweight!
     - - 🦾 100% TypeScript, allowing greater support for React, Angular, and other libraries!
   - UX / flow hints (README):
     - - 😏 Zero-dependencies and extremely lightweight!
     - - 🦾 100% TypeScript, allowing greater support for React, Angular, and other libraries!
   - Data / architecture notes:
     - - 😏 Zero-dependencies and extremely lightweight!
     - - 🦾 100% TypeScript, allowing greater support for React, Angular, and other libraries!
   - Files read: `dist/locale/sw.js`, `src/ts/area/local-storage.ts`, `package.json`, `docs/images/icon.png`

## StreamScholar YouTube Channels (`youtube-subscriptions`)

Goal: Point learners to good video channels by subject.
Fold first: Measure: Link health checks (offline list); Measure: dated entries

### Built-in content audit

- **Inventory**: `sources/apps/APPS-GUID-StreamScholar-v1.1.7.html` (81 KB source); no standard content-meta or KD base block found.
- **Add / fix / cut**: No automated gap fired; use FOSS survey repos above before expanding bundled content.


1. **`ytdl-org/youtube-dl`** (141727 stars, Unlicense, push 2026-11-28, relevance 5)
   - Layout roots: `.github`, `.gitignore`, `AUTHORS`, `CONTRIBUTING.md`, `ChangeLog`, `LICENSE`, `MANIFEST.in`, `Makefile`
   - README features / claims:
     - - [INSTALLATION](#installation)
     - - [DESCRIPTION](#description)
     - - `id` (string): Video identifier
   - UX / flow hints (README):
     - - [INSTALLATION](#installation)
     - - [DESCRIPTION](#description)
   - Data / architecture notes:
     - - [INSTALLATION](#installation)
     - - [DESCRIPTION](#description)
   - Techniques (code evidence):
     - `docs/module_guide.rst` L19: >>> info = ydl.extract_info('http://www.youtube.com/watch?v=BaW_jenozKc', download=False)
     - `README.md` L343: --prefer-insecure                    Use an unencrypted connection to
     - `README.md` L217: --http-chunk-size SIZE               Size of a chunk for chunk-based HTTP
   - Files read: `docs/.gitignore`, `docs/Makefile`, `docs/conf.py`, `docs/index.rst`, `docs/module_guide.rst`

2. **`Ceyron/machine-learning-and-simulation`** (1213 stars, MIT, push 2026-05-22, relevance 6)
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

3. **`emrealtindag/ai-path`** (85 stars, MIT, push 2026-12-01, relevance 1)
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
