# Repository status (agent resumption)

Public snapshot only. No private names, handover text, or chat context (O-09, V-01). Refresh when substantive app, builder, or workflow land, or when durable gaps change.

**Updated:** 2026-12-02. **Default branch:** `main`. **Ship path:** squash PR with neutral title and empty or neutral body (V-08, M-11).

**Open PRs:** use `gh pr list` (O-09). This file does not mirror the queue.

## Rebuild and Phase 6

Hub plan: [docs/rebuild/PLAN.md](rebuild/PLAN.md). **Phase 6** (today-first default hub) is **approved** (2026-12-01, W-05). Ship only after phases 1 to 5 are verified in CI, rollout is staged, and rollback is rehearsed (D-04, `docs/STAGE0-ROLLBACK.md`).

**Rename-only holds (P-06):** SpoonSpool, LevelLore only.

## Standing pointers

| Doc | Role |
| --- | --- |
| [AGENTS.md](../AGENTS.md) | Agent router |
| [FRAMEWORK.md](FRAMEWORK.md) | Rule IDs and gates (W-05 minimal owner role; W-01 reserved acts) |
| [PRIVACY.md](PRIVACY.md) | V-01 to V-08 |
| [BACKLOG.md](BACKLOG.md) | Defects and app follow-ups |

Operating constraints: no GitHub Issues (O-08); required checks `secrets` and `build`; no force-push on `main` (M-07). Optional owner enhancements are not gaps (W-05).

## Known gaps (durable)

- Dependabot policy: **M-06** (pip patch auto-merge after cooldown on `main`; minors and Actions bumps need agent review).
- Proposed gates still unwired: `check_gate_tests.py`, pin verify, settings audit, vendored lock (FRAMEWORK G-05, X-*).
- `docs/PRIVACY.md` over byte budget (warn-only); trim or adjust budget in `check_docs.py`.
- FOSS audit and assure pass: [BACKLOG.md](BACKLOG.md).
- Live smoke auto-rollback (D-03) and Dependabot auto-merge workflow not yet on `main`.
- Embedded demo mode (P-24): `check_demo.py` warn-only until `site/scripts/omn-demo.js` lands (pilot RiffReady, bc-3dcb6de7). RiffReady catalog topic is `home` (Home and Gear), owner 2026-12-02.

## Follow-up after this consolidation PR

S1 follow-up branch: Dependabot 7-day cooldown, release-age check, CodeQL hold on M-03, innerHTML-sink warn gate, refresh workflow hard-fail, `ship.py --auto` squash flags, converge doc privacy scan.