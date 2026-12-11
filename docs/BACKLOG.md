# Backlog

Open work and standing disclosures. Queue and merge order: `docs/STATUS.md` (O-09). Fix an item, then delete its line in the same commit. Optional owner enhancements (W-05) never belong here or in STATUS gaps.

## Current status

There are no open engineering defects and no pending FOSS audit items. All 15 items in `converge/FOSS-AUDIT-2026-11-29.md` are resolved or closed.

## Skipped on purpose

- SourceSifter bookmark folder title stays as is: changing it fails its Verify check.
- MellowMuffle "My streams" wording stays.

## Owner-only external follow-ups (not blockers)

Recorded only where an app spec or hardware plan names an owner-only external check. They are not repository gaps.

- Native-device hardware measurement ([Native device plan](plans/embedded-device-PLAN.md)): P1 microSD exporters for TickleTodo, FlexxFiles, and RecipeRolodex shipped in PR #128. Physical device installation, recovery, and hardware budget measurements remain owner-only external checks.
- MellowMuffle O1: check the name and trademark. O5: test background play on iPhone and Android. O6 (optional): ask SomaFM for permission.
- Repository settings drift: check against owner defaults (`docs/STAGE0-OWNER.md`); only the owner changes settings.

## Standing disclosures

- Reviews so far used same-model reviewers with partial page coverage each; Context7 was not available, so practice checks were web-checked.
- Local Python and zlib differ from CI; CI on Ubuntu is the reference.
- SourceSifter history exposure, PlaylistProf channel list, WidgetWhisperer and DiagramDuel rights notes remain documented disclosures.
- NestEggNinja source was recovered from the built page (`sources/nesteggninja/README.md`).
- MellowMuffle was tested in Chromium only.
