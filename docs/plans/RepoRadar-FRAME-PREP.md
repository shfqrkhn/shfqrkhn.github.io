# RepoRadar frame prep (branch `cursor/reporadar-frame-prep-1dae`)

**Blocked** until PR **#49** is on `main` (CSP-safe external frame for all big apps; **no** `FRAME_BIG_ALLOWLIST`). Platform work stays on bc-f6358e37 / #49 (lesson 1: do not vendor frame assets here).

## This branch keeps (catalogue only)

- CSP: `script-src` / `style-src` / `worker-src` include `'self'` for shared frame scripts after #49 (big-app `app-frame-boot.js` chain and `personalize.js`; #49 may add build-time `sha256-` pins instead of forking builder).
- `builder/test_reporadar_frame_csp.py`: fails when an injected frame script would be CSP-blocked; source check until #49 build injects boot.
- Themed `id="factory-reset"` hook (hidden until frame chrome replaces footer).
- `data-omnevum-app="repo-radar"` on `<html>`.
- `builder/test_app_frame_reporadar.py` (SKIP until built page has frame scripts).

## After #49 merges to `main`

1. `git merge origin/main` into this branch.
2. Delete any copied frame assets if still present (inherit from main).
3. Drop builder allowlist / forked `inject_frame` edits.
4. Add RepoRadar demo dataset + feature tour (P-24) in catalogue source only.
5. Wire `test_app_frame_reporadar` in `build.py` / `selftest.py`.
6. Open **draft PR** onto `main` or onto post-#10 line. Do not merge until owner.

## Not in this branch

- `site/scripts/rebuild/app-frame.*`, reset/vault copies, storage-map frame churn, or `check_demo` / `check_sw_release` from #49.