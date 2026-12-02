# TrendTracker Charts (`ts-dash`)

## Job

Import personal CSV time series, chart them offline with zoom and rolling averages, and export packages or images without sending data anywhere.

## Non-goals

No cloud sync, accounts, or live market feeds. No full spreadsheet editor. Library rebundling and React major bumps land in follow-on PRs; this slice wires vault, reset, and storage map only.

## Group and budget

AI tools. Single-file page (`big: true`, boot loader). Soft mobile budget per rebuild PLAN.

## Design rationale

**Category:** personal metrics dashboards (Grafana local, Apple Health trends, paper log plus graph).

**Theme:** teal accent on kit Paper look (`--hue:138`), sidebar datasets and full-width uPlot canvas; dense numeric readouts with Atkinson Hyperlegible and condensed KPI type.

**UX choices:** CSV import first, dataset rail, range presets and drag zoom. Benchmark: Grafana-style time brush without a server; faster import than spreadsheet chart wizards.

**Shared frame:** hub link, update toast, About or reset, and demo slot use `app-frame` (`docs/rebuild/APP-FRAME.md`); demo tour deferred to shared demo-mode (P-24).

## Peer benchmarks (FOSS bar)

| Library | Shipped | Target (FOSS-SHOPPING) | Decision |
| --- | --- | --- | --- |
| uPlot | 1.6.32 | 1.6.32 | adopt (pinned; GHSA prototype pollution fix) |
| PapaParse | 5.5.3 | 5.7.1 | adopt (hygiene bump in bundle PR) |
| Dexie | 4.4.2 | 4.4.7 | adopt (hygiene bump in bundle PR) |
| React | 19.2.5 | 19.3.1 | adopt (stay on current major) |

## Acceptance criteria

- **AC-1:** Dexie schema, package import or export, and CSV paths unchanged for existing users.
- **AC-2:** `script-src` and `style-src` include `'self'`; `app-frame-boot.js` loads reset and update chrome without relaxing hash pins on inline app code.
- **AC-3:** `TSDashDB` and every `tsdash.*` key appear in `sources/rebuild/storage-map.json`; per-app factory reset clears chart data only.
- **AC-4:** WCAG AA in all looks; keyboard path for import, dataset switch, range controls, and dialogs at 320 px.

## Storage and offline

IndexedDB `TSDashDB` (datasets, points, metric_settings). `localStorage`: `tsdash.look`, `tsdash.lastDataset`. `sessionStorage`: `tsdash.range`, `tsdash.sel`. Namespace `ts-dash` in `sources/rebuild/storage-map.json`. No network.

## Accessibility

Skip targets on chart toolbar, labelled icon buttons, chart frame reflow on narrow viewports, reduced motion via frame plus app tokens.

## Demo dataset and feature tour

Deferred to shared demo-mode; frame exposes demo entry when rollout includes `ts-dash` (P-24).
