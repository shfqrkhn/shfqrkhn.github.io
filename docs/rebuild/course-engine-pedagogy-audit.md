# Course engine pedagogy audit (hold)

Hold until PR **#49** (app frame) merges. No open PR for this work yet. Engine hotfix **#64** must be on `main` before the reader audit runs.

## RepoRadar reference

Ledger: `shfqrkhn/syllabus-outline` in `converge/reporadar-ledger.json` (disposition **reference**, evidence **metadata-only** on 2026-12-02). RepoRadar owns the row; the next catalogue release folds it in.

| Rule | Detail |
| --- | --- |
| Purpose | Topic order checklist for the **Learning** hub group (`topic: learning` in `builder/registry.json`). |
| Allowed use | Compare topic labels from the public outline to shipped readers. Record covered vs not covered. |
| Forbidden | Handwritten scans as course content; any copy of scan text or images into `sources/apps`, `sources/engine`, or method docs. |

Public URL when published: `https://github.com/shfqrkhn/syllabus-outline`

## Reader inventory (engine 1.6.0)

Fifteen Knowledge Distiller readers (`APPS-EDUC-*-v1.6.0.html`) plus ProjectPopQuiz and other Learning tiles are out of scope for the syllabus map unless they carry a distinct topic line in the outline.

| Registry id | Reader | Declared topic (meta) |
| --- | --- | --- |
| balance-buddy | BalanceBuddy Accounting Reader | Financial accounting basics, operating decisions and managerial accounting |
| blueprint-buddy | BlueprintBuddy Systems Design | Systems thinking, traceable requirements, evidence and design options |
| cash-crunch | CashCrunch Accounting Calculators | Cost-volume-profit, costing, variances, return measures and statement ratios |
| config-compass | ConfigCompass Change Control | Generic configuration management for products and software |
| deal-dojo | DealDojo Negotiation Guide | Principled negotiation, mediation and labour-bargaining background |
| debt-dial | DebtDial Capital Structure | PepsiCo capital-structure case and course formulas |
| global-gambit | GlobalGambit Strategy Reader | Strategy, marketing and international business (three courses) |
| lead-lantern | LeadLantern Leadership Reader | Perception, bias, communication, learning and leadership theories |
| moral-map | MoralMap Ethics Guide | Workplace ethics and career management |
| process-pilot | ProcessPilot Operations Reader | Operations and project management basics |
| scope-scribe | ScopeScribe Requirements Guide | Requirements engineering and procurement SOW or SOR |
| stat-safari | StatSafari Data Reader | Data, basic statistics and BI for managers |
| system-sage | SystemSage Information Systems | IS governance, infrastructure and sourcing |
| support-scout | SupportScout Equipment Decisions | Equipment and support decisions (reader on registry) |
| watt-watcher | WattWatcher Energy Audit | Energy auditing foundations |

## Syllabus topic coverage (worksheet)

Fill from the public `syllabus-outline` topic list only (no scan OCR). One row per outline topic.

| Outline topic | Shipped in Learning group? | Matching registry id(s) | Notes |
| --- | --- | --- | --- |
| *(pending repo visibility)* | | | |

When the repo is readable, complete this table before proposing any engine change.

## Pedagogy audit (after #64 on main)

Per reader, check engine **1.6.0** behavior: optional pre-test, worked examples, got-it / review-again marks, mastery state, retrieval cards, immediate feedback, and source IDs on claims. Summarise gaps in the future PR body with evidence quotes from built HTML.

**Reversible change budget:** at most **one** engine or reader change, only if a measured gap exists, with old-state restore and export/import fixtures (P-09). If no gap, close with "no change" and the audit table. **None proposed on this hold branch.**

## Fold-in

After **#49** merges: open a single-concern PR from this branch (`cursor/course-engine-pedagogy-audit-9808`), merge `origin/main`, run `build.py` and `selftest.py`, then complete the worksheet and audit.