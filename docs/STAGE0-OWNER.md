# Stage 0 owner checklist

Steps only a human with account access can perform. Optional enhancements (such as `PRIVACY_NAMES` scanning) are documented in `docs/PRIVACY.md`; absence is not an open item.

## Production setup

Repository security settings and rulesets stay owner-managed. Agents check for drift and report it; only the owner changes settings.

`.github/workflows/deploy.yml`:

- Pull requests: secret scan, build, self-test, every gate; never deploy.
- `main` push: same checks, then deploy to production Pages.

**There is no separate preview org or preview workflow.** PR CI is the preview (D-01).

## Merge policy

All `main` changes ship as squash PRs with passing `secrets` and `build` checks and neutral squash metadata. Protected paths trigger owner notice in `protected-path` CI.

## Baseline upkeep

When storage keys, routes, or worker naming change on purpose:

```bash
python3 builder/build.py
python3 builder/stage0_inventory.py
```

Update `docs/STAGE0-BASELINE.md` when you record a new baseline commit.

## Escalation

Repository settings changes are owner acts (W-01, X-04). Leak response: V-07 in `docs/PRIVACY.md` (roll forward on `main`, M-07).