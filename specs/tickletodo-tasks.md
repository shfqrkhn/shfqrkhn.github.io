# TickleTodo Tasks (`done-depot`)

## Job

Capture tasks quickly, sort them into drawers, and finish them with due dates and a focus timer, all offline.

## Non-goals

No accounts, sync, or cloud NLP. No uniform Omnevum shell skin; this app keeps its own task-product layout.

## Group and budget

Health and Habits. Single HTML page; soft mobile budget per rebuild PLAN.

## Design rationale

**Category:** offline task and checklist apps (Things, Google Tasks, paper day-planner).

**Theme:** warm paper on olive accent (`--hue:105`), large day numeral and underline rule so "today" is obvious without opening a calendar.

**UX choices:** quick add on top, drawer rail for contexts, fixed undo bar for mistakes, bundled checklists for move and travel. Benchmark: Things-style clarity with less chrome; faster add than multi-screen task apps.

**Shared frame:** hub link, update toast, About or reset, and demo slot use `app-frame` (`docs/rebuild/APP-FRAME.md`); demo data and tour land via `omn-demo.js` (bc-3dcb6de7), not in this app.

## Acceptance criteria

- **AC-1:** All `Done-Depot_*` keys unchanged; import, export, and safety copy work as before.
- **AC-2:** App frame wires hub back, update toast, reset, and demo hook without restyling the task UI.
- **AC-3:** Tabler outline icons in chrome; kit tokens for looks and accent hue.
- **AC-4:** WCAG AA contrast in auto, charcoal, and black looks; keyboard path for add, edit, delete, and focus timer.

## Storage and offline

`Done-Depot_v1_base` and related keys per `sources/rebuild/storage-map.json`. No network.

## Accessibility

Skip link, labelled icon buttons, focus timer readable at 320 px, reduced motion respected via frame plus app styles.

## Demo dataset and feature tour

Deferred to bc-3dcb6de7 `omn-demo.js`; frame exposes `#omnDemoEntry` when the module is ready (P-24).