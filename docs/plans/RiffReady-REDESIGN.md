# RiffReady #46 redesign pass

Waits for **#49** before merging `main` and re-running full CI. UI pass on branch only.

## Issues fixed (main screen)

| Issue | Change |
| --- | --- |
| Title breaks mid-word | Header shows **RiffReady** only (`white-space: nowrap`) |
| Mixed serif/sans | UI type is system-ui only; mono for samples and tuner readout |
| Pill/rounded chrome | App `--r:0`; square buttons; flat tabs |
| Loop control empty box | Row label with visible checkbox + copy |
| Equal-weight Import / Try | **Try practice room** full-width primary; Import and export as ghost links |
| Dashed sample wrapper | Hairline list rows, no dashed box |
| Detached transport | Transport sits on top of score in one pane |

## PR screenshots

Attach from `/opt/cursor/artifacts/`:

- `riffready-main-before.png` (pre pass)
- `riffready-main-after.png` (post pass)

Still waiting on **#49** before `main` merge and design-token kit sync from frame.