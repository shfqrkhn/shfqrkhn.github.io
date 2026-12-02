# SlySolve Puzzle Parlour

**Job:** Home and Gear games tile hosting offline logic puzzles with demo data, undo, and accessibility.

**Group:** Home and Gear (`topic: home`).

**Owner:** bc-3dcb6de7 (new app; not on `main` before this PR). PuzzleParlour folds here (L-058).

**Non-goals:** Accounts, API keys, network, cloud signalling, third-party puzzle servers.

## Survey bar and FOSS references

PR **#39** / `docs/rebuild/foss/expansion-survey.md` sets the bar: emulate NYT daily variety plus **Simon Tatham Portable Puzzle Collection** (MIT; we reimplement mechanics in original puzzles, no code port). Commercial refs: NYT Games, Baba Is You (mechanics only, original content).

| Mechanic | Shipped in v0.1 | Why |
| --- | --- | --- |
| Association match grid | 3x3 and 4x4 curated | Core logic-grid bar |
| Latin square (Sudoku family) | Curated + daily generator | Seeded 4x4 from date (mulberry32, no seedrandom dep) |
| Light up (Akari family) | Two curated rooms | Tatham MIT collection includes Light Up; original layouts |
| Net, Loopy, Bridges | not yet | Next slices after frame and CI green |
| Party / sync modes | not yet | WebRTC pattern in survey; no PeerJS |

**Licence note:** Simon Tatham collection is MIT for his **programs**; Omnevum ships **original** puzzle data only (no puzzle file import).

## Demo dataset and feature tour

Demo pack: `match-tea`, `match-pets`, `latin-starter`, `lights-hall` (seeded on first visit via `SlySolve.seedDemoPack()`).

After **#46** and **#49** on `main`: merge `main`, wire `OmnevumDemo.beginSession`, frame `attachFrame`, factory reset placeholder, and tour steps (filters, board focus, pencil, undo, check).

## Acceptance criteria

- **AC-1:** Hub lists SlySolve under **Home and Gear** (`topic: home`).
- **AC-2:** Three puzzle **types** with easy and medium entries; latin **daily** from UTC date seed.
- **AC-3:** Undo and redo (48-deep); latin **pencil marks** mode.
- **AC-4:** Keyboard arrows, Space, digits 1 to 4 on latin; `aria-live` status; board `role=application`.
- **AC-5:** In-app type and difficulty filters (allowed per survey; not hub search).
- **AC-6:** After frame lands: demo isolated storage via `OmnevumDemo.storageKey`; tour hits every control.
- **AC-7:** `python3 builder/build.py` pass; storage-map lists app key.

**Storage:** `omn.games.slysolve-puzzle-parlour.v1`.

**Accessibility:** Skip link, 44px targets, labelled board cells, status `aria-live`.