# SlySolve Puzzle Parlour

**Job:** Home and Gear games tile hosting offline logic puzzles with demo data, undo, and accessibility.

**Group:** Home and Gear (`topic: home`).

**Owner:** bc-3dcb6de7 (new app; not on `main` before this PR). Planned name PuzzleParlour is merged here (L-058); no second puzzle app.

**Non-goals:** Accounts, API keys, network, cloud signalling, third-party puzzle servers.

## Survey bar and FOSS references

PR **#39** / `docs/rebuild/foss/expansion-survey.md` and **Simon Tatham Portable Puzzle Collection** (MIT on his programs; we reimplement mechanics with **original** puzzle data only).

| Mechanic | v0.1 | Why |
| --- | --- | --- |
| Association match grid | Curated + seeded easy, medium, hard (3 to 4) | Core logic-grid bar; CSP uniqueness check |
| Latin square | Curated + seeded levels + **daily** from **local** calendar date | mulberry32; unique-solution peel |
| Light up (Akari family) | Curated + seeded bank; solver uniqueness on boards <= 12 white cells, else hand-verified clued boards | Tatham Light Up; bank rotated by seed |
| Net (rotate pipes) | Curated intro + seeded 3x3 trees | Tatham Net; rotation solver uniqueness |
| Loopy | Curated box plus seeded rectangle loops with uniqueness check | Simon Tatham Loopy |
| Bridges | Curated chain plus seeded layouts with solver check | Simon Tatham Bridges |

**Daily puzzles:** `localDateSeed()` uses `getFullYear`, `getMonth`, and `getDate` (not UTC) so the daily pack flips at local midnight.

**Code layout:** `sources/slysolve/engine.js` (generators and solvers), `app-ui.js` (DOM), `build_page.py` assembles `sources/apps/APPS-GAME-SlySolve-v*.html`.

## Demo dataset and feature tour

Curated starters plus generated packs per type and difficulty. Daily entry per type (medium difficulty) from local date seed.

After **#46** and **#49** on `main`: merge `main`, wire `OmnevumDemo.beginSession`, frame `attachFrame`, factory reset placeholder, and tour steps.

## Acceptance criteria

- **AC-1:** Hub lists SlySolve under **Home and Gear** (`topic: home`).
- **AC-2:** Six types; **easy, medium, hard** generated packs; daily per type (local date).
- **AC-3:** Undo and redo (48-deep); latin **pencil marks**.
- **AC-4:** Keyboard arrows, Space, digits 1 to 4 on latin; `aria-live` status; board `role=application`.
- **AC-5:** In-app type and difficulty filters.
- **AC-6:** After frame lands: demo isolated storage via `OmnevumDemo.storageKey`; tour hits every control.
- **AC-7:** `python3 builder/build.py` pass; storage-map lists app key; `builder/test_slysolve.py` pass in self-test.

**Storage:** `omn.games.slysolve-puzzle-parlour.v1`.

**Accessibility:** Skip link, 44px targets, labelled board cells, status `aria-live`.