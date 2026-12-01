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

## Option A: Revert on main (history preserved)

```bash
git checkout main
git pull origin main
git revert <bad-commit-sha>   # one revert per bad commit, oldest first if several
python3 builder/build.py
python3 builder/selftest.py
git push origin main
```

The deploy workflow rebuilds and publishes. Wait until `check_live.py` reports OK.

## Option B: Redeploy a known-good commit

If `main` already matches a good commit but Pages is stale or corrupted:

```bash
git checkout main
git reset --hard <good-commit-sha>   # only with owner approval; prefer revert when possible
git push origin main                 # must not be force-push if branch protection blocks it
```

If you cannot move `main`, cherry-pick fixes forward instead of resetting.

## Verify live

```bash
python3 site/scripts/check_live.py
python3 site/scripts/check_live.py --version 1.4.3
```

Open https://shfqrkhn.github.io/ in a clean profile or after one reload:

- Hub title and version match the catalog.
- Offline status reaches ready after precache (or tap for large pages).
- One archived and one live app open offline.

## Worker and cache behavior

- A new worker does not take control until the user taps update on the hub.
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

## Escalation

Repository settings changes, branch protection, force-push, or org secrets require the owner. See `docs/STAGE0-OWNER.md`.