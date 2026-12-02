# TickleTodo Tasks (`done-depot`)

## Job

Capture tasks quickly, sort them into drawers, and finish them with due dates and a focus timer, all offline.

## Non-goals

No accounts, sync, or cloud NLP. No uniform Omnevum shell skin; this app keeps its own task-product layout.

## Group and budget

Health and Habits. Single HTML page; soft mobile budget per rebuild PLAN.

## Peers

`docs/rebuild/foss/peer-benchmarks.md#tickletodo-tasks-done-depot` (Things and GoodNotes bar from PR #39). UX north star: `docs/rebuild/foss/ux-emulate-index.md` (`done-depot` row).

## Design rationale

**Category:** offline task and checklist apps (Things, Google Tasks, paper day-planner).

**Theme:** warm paper on olive accent (`--hue:105`), large day numeral and underline rule so "today" is obvious without opening a calendar.

**UX choices:** quick add on top, drawer rail for contexts, fixed undo bar for mistakes, bundled checklists for move and travel. Benchmark: Things-style clarity with less chrome; faster add than multi-screen task apps.

**Shared frame:** hub link, update toast, About and reset, and demo entry use `app-frame` (`docs/rebuild/APP-FRAME.md`). Builder injects frame scripts until the source owns `app-frame-boot.js` and CSP `'self'` pins.

## Acceptance criteria

- **AC-1:** All `Done-Depot_*` keys unchanged; vault namespace `done-depot` per `sources/rebuild/storage-map.json`.
- **AC-2:** App frame wires hub back, update toast, themed `id="factory-reset"` and `data-omnevum-about`, and demo entry without restyling the task UI.
- **AC-3:** Tabler outline icons in chrome; kit tokens for looks and accent hue.
- **AC-4:** WCAG 2.2 AA contrast in auto, paper, charcoal, and black looks; keyboard path for add, edit, delete, drawers, views, search, and focus timer; 44 px targets; visible `:focus-visible`; `prefers-reduced-motion` honored.
- **AC-5 (export):** JSON export round-trips the live checklist; default download names stay `TickleTodo-*.json` (carryover from `docs/BACKLOG.md`).
- **AC-6 (import):** JSON and CSV import keep the safety copy and Restore control; CSV rejects formula injection (leading `=`, `+`, `-`, `@`); monthly repeats keep day-of-month behavior.
- **AC-7 (demo):** Demo session uses `sources/engine/demo-mode.js`; `OmnevumDemo.registerBeginHooks("done-depot", hooks)` seeds sample drawers and tasks, runs a tour that hits quick add, Today view, a drawer, focus timer, and Tools export controls; exit demo wipes `omn.demo.data.done-depot.*` only; factory reset calls `OmnevumDemo.factoryReset` before clearing app keys.
- **AC-8:** axe gate on built page; no new `innerHTML` sinks without safe-html carryover (`docs/rebuild/carryover.md`).

## Storage and offline

`Done-Depot_v1_base` and related keys under prefix `Done-Depot_` (`done-depot` namespace). `donedepot.look` and shared `hub.prefs.v1` for look. No network.

## Accessibility

Skip link to `#main`, labelled icon buttons, progressbar on checklist completion, focus panel with `role="timer"`, reflow at 320 px width, print stylesheet hides chrome.

## Demo dataset and feature tour

Registry id: `done-depot`. Hooks registered once at boot:

```javascript
OmnevumDemo.registerBeginHooks("done-depot", {
  onEnter: seedDemoChecklist,
  tourSteps: [
    { title: "Quick add", body: "Type a task and Add.", target: "#quickInput" },
    { title: "Today", body: "Filter to today.", target: '[data-view="today"]' },
    { title: "Drawer", body: "Switch context lists.", target: "#checklist" },
    { title: "Focus", body: "Start a focus timer on a task.", target: "#focusPanel" },
    { title: "Backup", body: "Export JSON from Tools.", target: "#exportBtn" }
  ]
});
```

Frame dispatches `OmnevumDemoReady`; demo entry calls `beginSession` when the user taps Try demo. See `sources/engine/demo-mode.README.md`.