# Repository status (agent resumption)

Public snapshot only. No private names, handover text, or chat context (O-09, V-01). Refresh when substantive app, builder, or workflow land, or when durable gaps change.

**Updated:** 2026-12-12. **Default branch:** `main`. **Ship path:** squash PR with neutral title and empty or neutral body (V-08, M-11).

**Open PRs:** use `gh pr list` (O-09). This file does not mirror the queue.

**Security alerts:** use GitHub Security for live CodeQL, Dependabot, and secret-scanning counts. This file does not mirror alert queues.

## Hub status

The hub is the ADR-001 tab/desk shell with Paper Day/Soft Night Look, thirteen selectable visual themes (default Precision slab), accent/size, Vault, and Hub & App Data under Settings; Yours reorder and Today VT/badging remain. `check_site.py` enforces a 300000-byte hub shell budget excluding `today.json` and a 170000-byte `today.json` cap; PWA `theme_color` is Paper Day (`#f7f4ee`). Rollback runbook: `docs/STAGE0-ROLLBACK.md`.

## Standing pointers

| Doc | Role |
| --- | --- |
| [PRIVACY.md](PRIVACY.md) | V-01 to V-08 |
| [BACKLOG.md](BACKLOG.md) | Defects and app follow-ups |

Operating constraints: no GitHub Issues; required checks `secrets` and `build`; no force-push on `main`. Optional owner enhancements are not gaps.

## Known gaps (durable)

- Dependabot policy: pip patch classified after cooldown; merge routine squashes when green, no GitHub auto-merge; minors and Actions bumps need agent review.

The deploy cache key covers `converge/` so ledger and privacy input changes rerun the build gates. The hub accessibility check uses Playwright Chromium and integrity-pinned axe-core.
