# Scouting cycle report

Generated 2026-12-01. Mechanical pass only; an agent decides adopt, reject or watch using converge/RADAR.md.

## Summary (cycle 1, 2026-12-01)

| Disposition | Item |
| --- | --- |
| Adopt (separate PR) | TrendTracker: pin uPlot to 1.6.32 and bump PapaParse and Dexie minors (FOSS-AUDIT item 1; GHSA on old uPlot). |
| Reject | New hub app this cycle: none met fold-first, distinct job, and justification bar. |
| Watch | RepoRadar bulk metadata refresh (PR #10, owned elsewhere until merge); ledger adopt/adapt rows with unclear SPDX until readme pass. |
| Do nothing | Hub and live app sizes under budgets; sprawl gate green on 30 live pages. |

## 1. Vendored dependencies

- Tabler Icons release 3.54.0, commit b017fb60d39c, 69 files

## 2. Size and budgets

- Hub index.html: 110451 bytes (ok, budget 300 KB)
- apps/pennyplanner-budget: 2805130 bytes (ok, app budget 3 MB)
- references/reporadar-github: 2344021 bytes (ok, app budget 3 MB)
- courses/projectpopquiz-exams: 1356736 bytes (ok, app budget 3 MB)
- references/handheldhunter-pc-games: 1092929 bytes (ok, app budget 3 MB)
- apps/noodlenudge-journal: 948136 bytes (ok, app budget 3 MB)

## 3. Sprawl gate

- sprawl gate: 30 live pages, 4 hub groups, topics frozen at 11


## 4. RepoRadar ledger recheck (adopt, adapt, study)

- none rejected this pass

### Watch (archived, unclear licence, or budget stop)
- feder-cr/git-ai: licence unclear (study)
- cursor/plugins: licence unclear (study)
- oraios/serena: licence unclear (study)
- athevon/genjutsu: licence unclear (study)
- mksglu/context-mode: licence unclear (study)
- stopped at lookup budget (60)

Looked up 59 ledger repos (60 API ok, 0 failed).

## 5. Sample search leads (permissive licence)

- none (or API budget exhausted)

## Agent next steps

1. Search order: this repo, RepoRadar, then primary sources (MDN, Baseline, vendor docs).
2. Vet candidates without cloning untrusted code; record in converge/reporadar-ledger.json.
3. Prefer fold-ins over new apps; new apps need registry new_app_justification and sprawl-baseline page_ids update.
4. Skip work already in flight: FileFoundry, PuzzleParlour, RiffReady, and assigned fold-ins.

