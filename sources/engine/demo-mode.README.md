# Demo data engine (`demo-mode.js`)

Offline **data and tour logic** for Try demo (FRAMEWORK P-24). This file does **not** ship the shared app frame.

## Ownership (deconfliction)

| Piece | Owner | Notes |
| --- | --- | --- |
| App frame: back-to-hub, update toast, reset, demo entry control, exit demo control, frame a11y | **bc-f6358e37** (app-frame package) | Do not duplicate in this module or in apps long term |
| Demo **data** engine (this file) | Rebuild apps + RiffReady pilot | Isolated storage, session lifecycle, tour steps, wipe on exit |
| Sample datasets | Each app | e.g. RiffReady `fixtures/` |
| App look and chrome | Each app | Guitar theme for RiffReady; frame provides shared chrome only |

## Frame plug-in contract (`attachFrame`)

The frame package calls `OmnevumDemo.attachFrame(api)` once per page load. The engine calls into `api`; the frame owns DOM and styling.

```javascript
{
  getAppId: function () { return "registry-id"; },
  bindExitDemo: function (fn) { /* wire frame Exit demo to fn */ },
  setDemoActive: function (active, meta) { /* meta: { title?, body? } */ },
  openTourStep: function (step, controls) {
    /* step: { title, body }; controls: { isLast, labels:{skip,next,done}, onNext, onSkip } */
  },
  closeTour: function () {},
  focusTarget: function (selector, opts) { /* opts.panel switches tab if needed */ }
}
```

**Demo entry (frame):** user taps frame demo entry → frame calls `OmnevumDemo.beginSession(appId, { onEnter, tourSteps, banner, onDone, onStep, adapter })`.

**Exit (frame):** frame exit control → engine `endSession(appId)` (wipes `omn.demo.data.<appId>.*`, clears active bit, `setDemoActive(false)`, then `onAfterExit`).

**Factory reset (frame):** frame reset flow must call `OmnevumDemo.factoryReset(appId, realKeys)` before clearing app keys (#35).

Until the frame lands, an app may set `OmnevumDemo._uiSetDemoActive` and pass `hooks.adapter` for tour UI (RiffReady only). Remove adapters when frame is wired.

**Temporary reset UI (RiffReady):** mark with `data-omn-frame-placeholder="reset"`; export-first + two-step confirm; calls `factoryReset`. Remove when frame reset lands. Self-test fails if reset entry is missing from the built page.

## Storage contract

| Piece | Value |
| --- | --- |
| Active map | `omn.demo.active.v1` → `{ "<appId>": true }` |
| Demo data | `omn.demo.data.<appId>.<logicalKey>` |
| User data | Normal keys only when demo inactive; route reads/writes with `storageKey(appId, realKey)` |

Register keys in `sources/rebuild/storage-map.json`.

## App integration

1. Inline before app script (bundle for one CSP hash if needed).
2. `APP_ID` = registry `id`.
3. Seed samples in `hooks.onEnter` inside `beginSession`.
4. Tour steps: `{ title, body, target, panel? }` (selectors point at app DOM).
5. Optional `configure({ strings: { tourSkip, tourNext, tourDone } })`.

## API summary

- `attachFrame(api)` / `beginSession(appId, hooks)` / `endSession(appId)`
- `isActive` / `storageKey` / `enter` / `exit` / `factoryReset` / `clearAllDemo`
- `runTour(appId, steps, hooks)` (used from `beginSession` when `tourSteps` set)
- `highlightTarget` / `clearHighlights`
- `onAfterExit` hook on `global.OmnevumDemo` (optional)

## Pilot

RiffReady: full rebuild on branch `cursor/riffready-home-demo-2643`. Spec: `specs/riffready-music-practice.md`. Temporary RiffReady tour/strip UI lives in `sources/riffready/` until frame replaces it.

## Not in scope for this agent (bc-3dcb6de7)

- **Renames:** #20 superseded. Apply `docs/rebuild/names.md` atomically in each rebuild PR; bc-f6358e37 owns legacy in-place app work.
- **App frame:** bc-f6358e37 only. This module is the **demo data engine** (`attachFrame` contract above).
- **New apps:** survey order in `docs/rebuild/names.md` (SlySolve, SourceSifter, IntelInsight, PlaylistProf, and others).