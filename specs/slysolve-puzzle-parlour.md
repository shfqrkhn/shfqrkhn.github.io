# SlySolve Puzzle Parlour

**Job:** Offline 3 by 3 logic grids with clues, hints, and original demo puzzles.

**Group:** Home and Gear (`topic: games`).

**Non-goals:** Accounts, cloud sync, network fetch, logins, or API keys.

## Demo dataset and feature tour

**Demo pack (embedded):** `demo-tea` and `demo-pets` in page script `PACK`; original wording only.

After **#46** and **#49** merge to `main`, wire `OmnevumDemo.beginSession` `onEnter` to call `SlySolve.seedDemoPack()` and register tour steps (puzzle picker, clue list, grid cell, hint, check).

Until then, first visit seeds demo-tea locally.

## Acceptance criteria

- **AC-1:** Hub lists the page under Home and Gear (topic games).
- **AC-2:** Two demo puzzles ship in-page; no network.
- **AC-3:** User marks cells yes or no; check validates one match per row and column.
- **AC-4:** Hint reveals one correct match; export saves JSON backup.
- **AC-5:** After frame lands, demo session uses isolated storage via `OmnevumDemo.storageKey`; tour covers every control.

**Storage:** `omn.games.slysolve-puzzle-parlour.v1` (see `sources/rebuild/storage-map.json`).

**Accessibility:** Skip link, 44px targets, grid cells keyboard activatable, status `aria-live`.