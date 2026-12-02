## What changed and why

If this adds a registry page: state why no existing app could host it, the distinct everyday job, budget fit, and duplication check. Add `new_app_justification` and update `builder/sprawl-baseline.json` `page_ids`.

## Checks

- [ ] `python builder/build.py` passes
- [ ] `python builder/selftest.py` passes
- [ ] `docs/PRIVACY.md` rules met (no private handover material, no forbidden tracked files)
- [ ] Stop and report if anything would expose private data or secrets; do not merge until cleared
- [ ] Sources edited, not generated files in `site/`
