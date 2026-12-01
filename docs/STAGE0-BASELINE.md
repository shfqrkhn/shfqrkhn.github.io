# Stage 0 baseline

Stage 0 freezes what production is today before a larger redesign. Use it to compare preview builds, roll back safely, and prove storage and routes still match.

## Source and live production

| Item | Value |
| --- | --- |
| Git commit (main) | `0611b2b0e5bce849e2bb67c471116e4d6f88bf6e` |
| Git tree | `e79bd75fad8d4afc7df3a062c28172fd3929ea1f` |
| Live URL | https://shfqrkhn.github.io/ |
| Live hub version | 1.4.3 (verified by `site/scripts/check_live.py` on 2026-12-01) |
| Inventory fingerprint | `873a8547` (from `docs/FRAMEWORK.md` build block) |

## Built artifact fingerprints (this commit)

These come from a local `python3 builder/build.py` on the commit above. The live hub SHA can differ until the next deploy; publish waits until live matches.

| Artifact | SHA-256 (first 16) |
| --- | --- |
| Hub `index.html` | `d47fec5ffc818bd3` (full hash in `docs/stage0-inventory.json`) |
| Worker shell cache | `hub-shell-v1.4.3-6fee05108ce2` |

## Tool versions

| Tool | Version |
| --- | --- |
| Python (CI and local gate) | 3.12 |
| Playwright (browser tests) | `playwright>=1.64.1` in `requirements.txt` |
| Builder entrypoint | `python3 builder/build.py` then `python3 builder/selftest.py` |

## Machine-readable inventory

`docs/stage0-inventory.json` lists routes, registry aliases, 404 forwards, manifest identity, worker cache names, hub storage keys, and heuristic lists of app `localStorage` keys and IndexedDB names seen in sources.

Regenerate after any change that alters routes, the worker, manifest, or storage contracts:

```bash
python3 builder/build.py
python3 builder/stage0_inventory.py
```

Commit an updated JSON only when those contracts intentionally change.

## Branch policy for redesign work

- Production deploys only from `main` via `.github/workflows/deploy.yml`.
- Use short-lived `preview/*` or `cursor/*` branches for experiments; delete them once merged. Do not commit personal backups or private handover files.
- Preview deploys use a separate GitHub Pages origin (see `docs/STAGE0-OWNER.md`).