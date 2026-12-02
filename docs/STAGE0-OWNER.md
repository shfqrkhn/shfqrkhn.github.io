# Stage 0 owner checklist

Steps only a human with account access can perform. Optional enhancements (e.g. V-03 private name list via `PRIVACY_NAMES`) are documented in `docs/PRIVACY.md`; absence is not an open item (W-05).

## Production setup

The expected repository settings are listed once, in rule X-04 of `docs/FRAMEWORK.md`. Agents check them and report drift; only the owner changes them.

`.github/workflows/deploy.yml`:

- Pull requests: secret scan, build, self-test, every gate; never deploy.
- `main` push: same checks, then deploy to production Pages.

**There is no separate preview org or preview workflow.** PR CI is the preview (D-01).

## Merge policy

Rules M-01 to M-11 in `docs/FRAMEWORK.md`. Protected paths (M-05) and Dependabot (M-06) have their own rules there.

## Baseline upkeep

When storage keys, routes, or worker naming change on purpose:

```bash
python3 builder/build.py
python3 builder/stage0_inventory.py
```

Update `docs/STAGE0-BASELINE.md` when you record a new baseline commit.

## Escalation

Repository settings changes are owner acts (W-01, X-04). Leak response: V-07 in `docs/PRIVACY.md` (roll forward on `main`, M-07).