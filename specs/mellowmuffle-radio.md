# MellowMuffle Radio (`humhaven-radio` until rename)

## Job

Listen to ambient mixes and radio streams offline-capable, with calm chrome matching the audio app.

## Non-goals

No account sign-in. No always-on Cast discovery when idle.

## Group and budget

Health and Habits. Soft size budgets per FRAMEWORK; no feature trim for warn-only gates.

## FOSS peers

See `docs/rebuild/foss/peer-benchmarks.md` (Endel emulate; Softvelum Radio Browser, Moodist; CC0 clips).

## Acceptance criteria

- **AC-1:** `humhaven:` keys and IndexedDB `humhaven` unchanged through vault map.
- **AC-2:** PR #49 app frame: hub link, cold-launch update toast, factory reset, demo slot.
- **AC-3:** Media Session when supported; frame and app theme distinct.
- **AC-4:** WCAG AA on transport controls; keyboard path; reduced motion.

## Storage and offline

Prefix `humhaven:` and `humhaven` IndexedDB per `sources/rebuild/storage-map.json`.

## Demo dataset and feature tour

`OmnevumDemo.registerBeginHooks('humhaven-radio', …)` with a short tour of play, queue, and export where present.

## Rename

Ship approved title **MellowMuffle Radio** via `builder/rename.py` in this PR when implementation is complete (`docs/rebuild/names.md`).