# StashSensei Budget (`frugal-ferret` until rename)

## Job

Household budget and envelopes offline with export and import.

## FOSS peers

`docs/rebuild/foss/peer-benchmarks.md` (YNAB emulate; Actual Budget MIT, Firefly III reference).

## Carryover closes

**penny-minify**, **safe-html** (`docs/rebuild/carryover.md`).

## Acceptance criteria

- **AC-1:** Vault ns `frugal-ferret`, FrugalFerretDB and legacy nFireDB migration unchanged.
- **AC-2:** PR #49 frame; Dexie 4.4.7 pin in rebuild (drop faker and bundled Gemini SDK).
- **AC-3:** CSV and QIF export; WCAG 320px.
- **AC-4:** Demo tour via `sources/engine/demo-mode.js`.

## Rename

**StashSensei Budget** via `builder/rename.py` per `docs/rebuild/names.md`.