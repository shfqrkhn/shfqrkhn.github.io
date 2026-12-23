# MellowMuffle Radio: spec, decisions and tests

MellowMuffle Radio (formerly HumHaven Radio) is the site page `sources/apps/APPS-LIFE-MellowMuffle-v0.3.1.html`. **That page is the source of truth**: edit it like any other app, then repair its CSP pins with `python builder/rename.py --repair-csp <file>`.

This folder keeps what a maintainer needs beyond the page:

| Path | What it is |
|---|---|
| `docs/SPEC.md` | The product spec: goals, decisions D1 to D7, test cases HV-001 onward, CSP |
| `docs/DECISIONS.md` | Build decisions B1 onward and their reasons |
| `tests/run_tests.py` | Browser tests (Python Playwright, Chromium); every outside service is a local fixture |

## Run

The tests run on the built page, because the source holds build markers (shared backup core, look bootstrap) and does not run on its own. Build first, from the repository root:

```bash
python builder/build.py
python sources/mellowmuffle/tests/run_tests.py --file site/apps/mellowmuffle-radio/index.html
python sources/mellowmuffle/tests/run_tests.py -k HV-033 --file site/apps/mellowmuffle-radio/index.html
```

The tests are not part of `selftest.py`. The builder runs this folder's gate only to check it exists.

By hand, before 1.0.0 (specification O5, O7): lock-screen play on one iPhone and one Android phone; cast to a real Chromecast from Chrome and let a sleep timer stop it.
