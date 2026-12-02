---
type: profile
status: active
version: 10.0.0
framework: "Omni 10.0.0"
description: "Omnevum cycle lessons, one line each, with the core rule that now carries the general part"
---

# Omnevum lessons

One line each. The detail is in `RULES.md` section 6.2 (anchors `agent-lesson-N`). The `Core` column names the core rule that states the general part.

Detail: [FRAMEWORK §6.2](RULES.md#agent-lesson-1) (rows link to matching anchors).

| # | Lesson | CI | Core |
| --- | --- | --- | --- |
| [1](RULES.md#agent-lesson-1) | Owning stream merges `main` into its PR; others ask coordinator (M-10). |  | CF-06 |
| [2](RULES.md#agent-lesson-2) | Base on `main`; no stacks (M-01). | check_pr_policy.py | CF-07 |
| [3](RULES.md#agent-lesson-3) | Merge `main`; no rebase; own-stream pushes only (M-07). |  | CF-03 |
| [4](RULES.md#agent-lesson-4) | Small PRs; renames apart (N-01 to N-05). | check_pr_policy.py | CF-08 |
| [5](RULES.md#agent-lesson-5) | Config moves; explicit storage-map keys (B-02). | check_config_paths.py | CF-22 |
| [6](RULES.md#agent-lesson-6) | Policy skips exit 0; queue labels only. | test_policy_skip_exit.py | CF-21 |
| [7](RULES.md#agent-lesson-7) | CI shard budgets (G-01). | ci_shard_budget_report.py | CF-23 |
| [8](RULES.md#agent-lesson-8) | Frame, embedded demo, no skipWaiting bypass. | check_app_frame.py |  |
| [9](RULES.md#agent-lesson-9) | One change per app rebuild. |  | CF-08 |
| [10](RULES.md#agent-lesson-10) | Registry, slug, storage aligned (N-01 to N-05). | check_registry_hub.py |  |
| [11](RULES.md#agent-lesson-11) | New rule triggers repo sweep (P-10). | check_access_policy.py | CF-24 |
| [12](RULES.md#agent-lesson-12) | Own-branch CI only. |  | CF-06 |
| [13](RULES.md#agent-lesson-13) | Real SHAs; no agent ids in public docs (G-06). |  | CF-19 |
| [14](RULES.md#agent-lesson-14) | Thin hot docs (O-09). |  | CF-26 |

| [15](RULES.md#agent-lesson-15) | `[hidden]` wins (P-20). | check_hidden_display.py (#52) |  |
| [16](RULES.md#agent-lesson-16) | Latest stable pins (P-15). |  |  |
| [17](RULES.md#agent-lesson-17) | Open PR cap (F-01). |  |  |
| [18](RULES.md#agent-lesson-18) | After merging `main`, run the merge-marker gate before every push. | check_merge_conflict_markers.py | CF-18 |
| [19](RULES.md#agent-lesson-19) | PR Receipt: delivered, rejects, checks, evidence, parked defaults (R-03). | check_pr_receipt.py | CF-13 |
| [20](RULES.md#agent-lesson-20) | Plan each item: definition of done plus chosen evidence (T-01). |  | CF-14 |
| [21](RULES.md#agent-lesson-21) | No done report until planned evidence exists; park reversibles (G-03, W-02). |  | CF-16 |
