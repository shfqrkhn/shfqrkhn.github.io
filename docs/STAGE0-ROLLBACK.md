# Stage 0 rollback runbook

Use this when production is wrong but user data on devices must survive. Never clear all site data or uninstall the PWA as the main rollback step.

## When to roll back

- Live health (`health` workflow or `check_live.py`) fails after a deploy.
- Offline install shows the wrong hub version or missing pages.
- A change broke CSP, routes, or the worker but sources on `main` are already fixed.

## Before you act

1. Note the bad hub version on the live site (Today card or catalog in hub source).
2. Note the last known-good commit (see `docs/STAGE0-BASELINE.md` or the merge commit before the failure).
3. Confirm whether the problem is deploy-only or also in `main`.

## Option A: Revert PR (source is wrong)

```bash
git fetch origin
git switch -c revert-<short-sha> origin/main
git revert <bad-commit-sha>   # one revert per bad commit, newest first if several
python3 builder/build.py
python3 builder/selftest.py
git push -u origin HEAD       # a normal push of the new branch; then open a PR
```

The PR merges like any other (M-03). The deploy workflow then rebuilds and publishes. Wait until `check_live.py` reports OK.

## Option B: Redeploy a known-good commit (site is wrong, source is fine)

Redeploy by ref (D-03): run the deploy workflow on demand with the last good commit as its input, once that input exists. Until then, use Option A. Roll forward only (M-07, D-04); fix source with a revert PR, not a history rewrite.

## Verify live

```bash
python3 site/scripts/check_live.py
python3 site/scripts/check_live.py --version 1.4.3
```

Open https://shfqrkhn.github.io/ in a clean profile or after one reload:

- Hub title and version match the catalog.
- Offline status reaches ready after precache (large pages download in the background per P-11).
- One archived and one live app open offline.

## Worker and cache behavior

- Installed copies follow D-05: after a deploy, the worker precaches the new release, may show an **Update ready** toast. The hub offers **Reload** (`activate-now`); otherwise the update applies on the **next cold launch**. Install never auto-`skipWaiting`.
- Roll back does not require users to clear Cache Storage; the new deploy ships new cache names and the worker drops old `hub-shell-*` and `app-*` caches on activate.
- Do not instruct users to clear all storage; that deletes app data.

## User data integrity

- Hub keys `hub.prefs.v1` and `hub.today.v1` stay stable across hub updates.
- App keys and IndexedDB names are listed in `docs/stage0-inventory.json`. Redesigns must migrate forward, not rename silently.
- Export paths on each data app remain the recovery path for real user records.

## Automated rehearsals

`site/scripts/test_rehearsal.py` (run via `builder/selftest.py` when Playwright is installed) checks:

- Legacy-shaped hub preferences still load.
- Multi-tab preference updates stay consistent.
- Offline toggling does not wipe saved hub prefs.
- A synthetic “newer” app record survives reload (no blanket wipe).

Run locally before pushing risky storage or worker changes:

```bash
python3 builder/build.py
python3 builder/selftest.py
```

## Phase 6 rollback rehearsal receipt

- Date: 2026-12-10, branch `feat/hub-phase6-switch`.
- Pinned shell release: whatever `builder/sw-release.json` holds (hub version 1.4.3).
- Vault and CSP checks: `test_vault.py` (7/7), `test_app_frame_csp.py`, and `test_reset.py` passed.
- Rehearsal suite: `test_rehearsal.py` (6/6) passed with no mid-session `skipWaiting`.
- Kill-switch guard: `activate` keeps prior `hub-shell-*` caches if `shellComplete()` returns false.
- Update toast: `#upd` shows ready copy; `#updBtn` is shown when there is no unsaved edit and posts `activate-now`. `hub.prefs.v1` survives offline reload.

## Escalation

Repository settings and history are owner acts (W-01). See `docs/STAGE0-OWNER.md`.