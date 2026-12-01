# Stage 0 owner checklist

Manual steps the repository cannot do by itself.

## Production setup

1. Settings > Pages > Source: GitHub Actions.
2. Settings > Actions: allow actions and reusable workflows.
3. Secret scanning and push protection: on.
4. Branch protection on `main`: optional.

`.github/workflows/deploy.yml`:

- Pull requests: secret scan, build, self-test, every gate; never deploy.
- `main` push: same checks, then deploy to production Pages.

**There is no separate preview org or preview workflow.** PR CI is the preview.

## Merge policy (suggested rulesets)

| Risk | Paths (examples) | Merge policy |
| --- | --- | --- |
| Low | `docs/STAGE0-*`, typos in `README.md`, Dependabot security patches that pass CI | Auto-merge when all checks pass |
| Medium | `sources/method/`, `converge/`, registry copy edits via `rename.py` / `archive.py` | One human review |
| High | `sources/apps/`, `builder/build.py`, `builder/registry.json`, `.github/workflows/`, worker template | Owner approval required |

## Baseline upkeep

When storage keys, routes, or worker naming change on purpose:

```bash
python3 builder/build.py
python3 builder/stage0_inventory.py
```

Update `docs/STAGE0-BASELINE.md` when you record a new baseline commit.

## Escalation

Branch protection and history remediation require the owner. See `docs/PRIVACY.md` for leak response.