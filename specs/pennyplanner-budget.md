# PennyPlanner Budget (`frugal-ferret`)

## Job

Track accounts, transactions, budgets, reports, and retirement scenarios offline on this device, with optional CSV import and export.

## Non-goals

No accounts, sync, or bundled cloud AI SDK in the rebuild package. No uniform Omnevum skin; PennyPlanner keeps its money-app layout and hue 243.

## Group and budget

Home and Gear. Rebuild package must shed dead weight (`@faker-js/faker`, bundled `@google/generative-ai`) and meet parse and size budgets from `docs/rebuild/PLAN.md` (penny-minify carryover).

## Design rationale

**Category:** offline personal finance (envelope budgeting, account register).

**Peers:** `docs/rebuild/foss/peer-benchmarks.md#frugal-ferret` (Actual Budget, Firefly III; YNAB bar for clarity and envelope UX).

**Theme:** ledger blue accent on paper or charcoal, compact top bar, bottom nav on phones, retirement planner in a dialog.

**Shared frame:** hub link, update toast, About, and `id="factory-reset"` in themed footer chrome (`docs/rebuild/APP-FRAME.md`); `reset.js` clears the `frugal-ferret` namespace via `sources/rebuild/storage-map.json`.

## Acceptance criteria

- **AC-1:** `FrugalFerretDB`, legacy `nFireDB`, `pennyplanner.tz`, `frugalferret.look`, and `^nfire_` keys stay mapped; import, export, erase, and backup flows unchanged until source rebuild.
- **AC-2:** Themed `factory-reset` and `data-omnevum-about` in source replace injected frame footer; shared reset clears only this namespace.
- **AC-3:** Package rebuild drops faker and bundled Gemini SDK; user key path stays fetch-only when retained.
- **AC-4:** WCAG AA in all looks; 320 px reflow; retirement iframe lazy load unchanged.

## Storage and offline

IndexedDB `FrugalFerretDB` and legacy `nFireDB` under namespace `frugal-ferret`. Keys `pennyplanner.tz`, `frugalferret.look`, pattern `^nfire_`. Hub `hub.prefs.v1` look merge unchanged. No network except optional Gemini when the user saves a key.

## Accessibility

Skip link, labelled icon bars, dialog focus return, reduced motion via kit and app styles.

## Demo dataset and feature tour

Deferred to `omn-demo.js` rollout (bc-3dcb6de7); frame slot only until demo PR lands (P-24).

## Carryover (this PR)

- **penny-minify:** Spec and PLAN budget only; minify runs with the sourced package build, not a lone monolith edit.
- **safe-html:** Monolith sinks remain until the sourced rebuild; full lint gate ships with package sources, not this scaffold PR.
