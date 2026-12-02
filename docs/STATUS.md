# Repository status (agent resumption)

Public snapshot only. No private names, handover text, or chat context (O-09, V-01). Refresh this file in the same PR as substantive app, builder, or workflow changes, or when the merge queue shifts.

**Updated:** 2026-12-02. **Default branch:** `main`. **Ship path:** squash PR with neutral title and empty or neutral body (V-08, M-11).

## Merge queue (priority)

1. **PR #28** (`cursor/framework-consolidation-5a39`): framework docs, rules gate, naming/sprawl, protected-path job, V-08 commit privacy. Rebased onto sharded deploy (#25 on `main`).
2. **PR #21** (`cursor/audit-gate-hardening-5650`): history gitleaks, TruffleHog, built `site/` secrets gate.
3. Design batch **#31** and **#32** after framework lands (anti-slop groups, Tabler recut of #6).
4. **#30** Phase 1 vault preview (phase 6 hub switch still needs owner go, W-01); **#29** SourceSifter rename batch B; **#22** RiffReady; **#10** RepoRadar refresh; **#19** Dependabot Playwright (agent: rebase, release-note check, squash if green).
5. **PR #20** held until explicit go (roster renames).

Squash merges: explicit subject; do not inherit branch bodies with `Co-authored-by` trailers. Profile display name as squash author is allowed.

## Open pull requests

| PR | Branch | Purpose |
| --- | --- | --- |
| 28 | `cursor/framework-consolidation-5a39` | Rulebook, HOWTO, `check_rules.py`, V-08, scout/update workflows |
| 21 | `cursor/audit-gate-hardening-5650` | Deep secrets CI and sanitization on built output |
| 32 | `cursor/tabler-icons-recut-b2cc` | Tabler chrome on all apps |
| 31 | `cursor/anti-slop-apps-combined-b2cc` | Launcher-group anti-slop (#13 to #17 combined) |
| 30 | `cursor/phase1-hub-vault-9808` | Hub vault preview, soft budgets, rebuild plan sync |
| 29 | `cursor/batch-b-sourcesifter-rename-2643` | RepoRadar → SourceSifter naming (stacked on batch A) |
| 22 | `cursor/riffready-feasibility-ffa8` | alphaTab offline shell slice |
| 20 | `cursor/file-foundry-batch-a-2643` | TrimTuck + roster renames (hold) |
| 19 | `dependabot/pip/python-316e6e6ba4` | Playwright bump |
| 10 | `cursor/reporadar-refresh-dec-2026-1dae` | RepoRadar metadata refresh |

Closed recently on `main`: **#25** sharded CI; **#8** anti-slop gate and first fixes; **#24** folded into #28.

## Rebuild phase

Hub rebuild plan: [docs/rebuild/PLAN.md](rebuild/PLAN.md). Phases 0 to 5 are incremental batches. **Phase 6** (today-first default hub) is documented in PLAN only; **no merge ships phase 6 until the owner explicitly approves** (W-01), regardless of earlier plan notes.

## Standing rules (read first)

| Doc | Role |
| --- | --- |
| [AGENTS.md](../AGENTS.md) | Router for agents |
| [FRAMEWORK.md](FRAMEWORK.md) | All rule IDs and gates |
| [PRIVACY.md](PRIVACY.md) | V-01 to V-08 |
| [BACKLOG.md](BACKLOG.md) | Defects and owner-step pointers |
| [HOWTO.md](HOWTO.md) | Commands and recipes |

Operating constraints: no GitHub Issues (O-08); required CI checks `secrets` and `build`; no history rewrite on `main` (M-07).

## Known gaps

- **`PRIVACY_NAMES` secret** is not set in Actions today. Pattern privacy gates still run. CI adds a **warn-only** step-summary notice; V-08 commit-name checks skip the name-list pass until the secret is added (no hard fail).
- **Dependabot:** auto-merge only for **pip patch** updates after a 7-day cooldown (once enabled on `main`). Minor/major (e.g. **#19** Playwright 1.65.2) needs agent review, rebase, full browser CI, then squash or close.
- Proposed gates still unwired: `check_gate_tests.py`, pin verify, settings audit, vendored lock (see FRAMEWORK X-* and G-05 rows).
- `docs/PRIVACY.md` over byte budget (warn-only); trim or raise budget in `check_docs.py`.
- FOSS audit and assure pass in [BACKLOG.md](BACKLOG.md) remain open.
- Live smoke rollback (D-03) and Dependabot auto-merge not yet on `main`.

## Next steps after #28

1. Green CI on #28, squash merge with neutral message.
2. Rebase #21, merge audit hardening.
3. Land #31/#32 design queue; continue SourceSifter rename (#29) without duplicating status here.
4. Keep STATUS and BACKLOG current per O-09.