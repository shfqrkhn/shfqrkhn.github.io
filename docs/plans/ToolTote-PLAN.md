# ToolTote Utilities (held)

Status: owner approved; fit check complete; **held branch only**. Open **one PR** after #49, #47, repo move, BlipBridge, and RecallRoom (#3 in held queue). Ship **Secrets** (passphrase) and **Documents** (PDF) tabs here. Apps stream.

## Fit check (AI and Tools hub, `topic: ai`)

ToolTote is one offline utility belt with tabbed converters and inspectors. **TrendTracker Charts** ingests user CSV and draws series; it does not host encoders, hashers, or text tools (~15%). **PromptPlayground AI Chat** is BYOK network chat with vault keys, not a no-network utility shelf (~0%). **RepoRadar GitHub Catalogue** is a FOSS ledger browser, not calculators (~0%). **IntelInsight Workbench** (in flight) bundles analyst case work and a small offline tool strip; it is not a general-purpose utility-only surface and will grow graph, defend, and case modes rather than replace a neutral belt (~25%). No sibling reaches 70% overlap.

**Verdict: build as a new AI and Tools app** (ToolTote Utilities), not a view inside IntelInsight or TrendTracker.

## Ship bar (when unblocked)

Single-file app, MIT, Tabler, demo with tour, theme, factory reset, axe clean, `connect-src 'none'` core.

## Harvested proposals (2026-12-03)

### Passphrase generator

Offline random passphrase and diceware-style output with copy and strength hints. **ToolTote** (~85%): core utility-belt job. **PromptPlayground** (~15%): vault backup passphrase entry only, not generation. **IntelInsight** (~10%): optional export crypto, not a generator UI.

**Verdict: fold** as a ToolTote tab (Secrets); do not add a hub tile.

### PDF reader (view and extract text)

Local file open, page browse, text extract; no remote render. **IntelInsight** (~35%): case evidence PDF ingest in 1.0, not a neutral reader. **RepoRadar** (~20%): lazy readme extract only. **TrimTuck batch B** (~75%): merge or split plus extract on the frame-owned tools tile when it ships; share one PDF.js pin, avoid two hubs doing the same job. **TrendTracker**, **PromptPlayground** (~0%).

**Verdict: fold** as a ToolTote tab (Documents); coordinate pin with TrimTuck B on frame, no second catalogue tile.

### Cycle tracker (Health and Habits)

Private cycle dates and notes; not medical advice. Against **NoodleNudge Journal** (~50%): dated reflection and mood charts, not cycle-specific fields or predictions. **TickleTodo Tasks** (~35%): generic habits. **FlexxFiles Workout Log**, **HumHaven Radio**, **StepSleuth Step Counter** (~0 to 5%). **RecipeRolodex Recipes** (~5%): meals only.

**Verdict: no tile at 70%**. **CradleChronicle Care Log** (`cursor/cradlechronicle-private-log-2643`); see `docs/plans/CradleChronicle-PLAN.md`.

### Baby log (Health and Habits)

Feeds, sleep, diapers as local dated events. **NoodleNudge** (~45%): freeform journal could hold notes but no structured baby timelines. **TickleTodo** (~30%): checklists, not a care log. Other Health and Habits tiles (~0 to 10%).

**Verdict: no tile at 70%**. **CradleChronicle** baby view (same tile).

### Paper trading (Money; StashSensei host)

Simulated portfolio and fictional cash only; no broker deep links or investment advice. **PennyPlanner Budget / StashSensei** (~40%): real accounts, spending, budgets, NestEggNinja retirement math, not trade simulation or mark-to-market play money. **DecisionDesk Briefs** (~10%): decision notes, not markets.

**Verdict: fold** into **StashSensei (PennyPlanner)** as a Paper portfolio view on the frame rebuild (L-056); simulated balances only, no outbound broker URLs, no buy or sell recommendations. Not a new hub app.