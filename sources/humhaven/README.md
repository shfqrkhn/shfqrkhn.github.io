# MellowMuffle Radio: spec, decisions and tests

MellowMuffle Radio is the site page `sources/apps/APPS-LIFE-MellowMuffle-v0.1.0.html`. **That page is the source of truth**: edit it like any other app, then repair its CSP pins with `python builder/rename.py --repair-csp <file>`.

This folder keeps what a maintainer needs beyond the page:

| Path | What it is |
|---|---|
| `docs/MPES.md` | The product spec: goals, decisions D1 to D7, test cases HV-001 onward, CSP |
| `docs/DECISIONS.md` | Build decisions B1 to B13 and their reasons |
| `tests/run_tests.py` | Browser tests (Python Playwright, Chromium); every outside service is a local fixture |
| `tools/check_curated.py` | Re-checks the curated Focus stations by a 4 second test play (contacts the broadcasters) |
| `src/curated.json` | The curated station list (the page holds a baked copy) |
| `src/humhaven.html`, `tools/build.py` | The original standalone build (before the site kit restyle); used only by `--mutants` |

## Run

```bash
python sources/humhaven/tests/run_tests.py --file sources/apps/APPS-LIFE-MellowMuffle-v0.1.0.html
python sources/humhaven/tests/run_tests.py -k HV-011 --file sources/apps/APPS-LIFE-MellowMuffle-v0.1.0.html
python sources/humhaven/tools/check_curated.py
```

On 2026-12-01 the site page passed 39 of 43. The 4 failures (HV-052, HV-053b, HV-054 and the 4.4 round trip) expect the standalone design: its own theme select (the site uses its shared look setting), a 960 px cap and a keyframe animation. Port them to the site design when you next touch the page. The tests are not part of `selftest.py`.

When the curated list changes, edit `src/curated.json`, run `check_curated.py`, then copy the list into the page's baked block.
