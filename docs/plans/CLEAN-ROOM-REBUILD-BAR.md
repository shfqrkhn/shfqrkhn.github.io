# Clean-room app rebuild bar (owner)

Each remaining app rebuild is a benchmark of the best work possible for that job. One PR per app. **WIP cap:** 20 open PRs; do not open a new app rebuild PR until there is headroom (track with `gh pr list`).

**Excluded:** SpoonSpool (RecipeRolodex) and LevelLore (WalkthroughWizard) are rename-only holds (P-06). No feature work there.

**In flight (not queued for a second PR):** #46 RiffReady, #101 ProjectPopQuiz FSRS pin; complete those before duplicating scope.

## Process (per app)

1. **KPIs first** — Write app-specific objectives before layout (core task speed, clarity, grandma test, offline robustness, accessibility, shipped size). See per-app `docs/plans/<App>-CLEAN-ROOM.md`.
2. **Design** — Best-in-class UI and workflow for that job; layout is free. Distinctive and non-generic; no AI slop (`docs/ANTI-SLOP-DESIGN.md`, `check_design_slop.py`).
3. **Frame floor only** — Shared minimum, not a layout template: obvious home link, factory reset, isolated demo plus tour, offline, square corners, `[hidden]{display:none!important}`, axe clean, privacy gates. App PRs do not own hub shell or kit tokens (#49).
4. **Prove it** — PR body includes a measured **before / after** table (same metrics, same environment). After must beat before on every KPI row or explain one intentional trade with owner sign-off in the PR.
5. **Verify** — `python3 builder/build.py`, self-test, Playwright where the app has converge tests; attach viewport screenshots (390 and 1280 px) for the core task screen.

## Before / after table template (paste in PR)

| KPI | Before (main) | After (branch) | Target |
| --- | --- | --- | --- |
| Core task (name the task) | e.g. steps / wall time | | fewer steps or faster |
| Clarity (grandma test) | pass/fail notes | | pass |
| Offline robustness | export/restore/demo isolation | | pass |
| a11y (axe serious+) | count | | 0 |
| Shipped HTML (KB) | | | not larger without reason |
| App-authored `border-radius` (count) | | | 0 except allowed chart dots |
| Primary UI slop gate | warn count | | 0 |

## Traffic-priority queue (live apps, legacy-alias count)

After #46 and #101, start at the top. Skip holds and archived tiles.

| Order | Registry id | Page | Aliases | Clean-room plan |
| --- | --- | --- | ---: | --- |
| 1 | frugal-ferret | PennyPlanner Budget | 6 | `PennyPlanner-CLEAN-ROOM.md` (branch `cursor/pennyplanner-clean-room-2643`, no PR until cap) |
| 2 | strength-tracker | FlexxFiles Workout Log | 4 | TBD |
| 3 | ts-dash | TrendTracker Charts | 3 | TBD |
| 4 | noodle-nudge | NoodleNudge Journal | 1 | TBD |
| 5 | done-depot | TickleTodo Tasks | 2 | #59 (existing rebuild PR) |
| — | modeltab | PromptPlayground AI Chat | 7 | #47 (open) |

Held new apps (BlipBridge, RecallRoom, ToolTote, CradleChronicle) follow apps-stream cap rules; apply this bar when each opens.