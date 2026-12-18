# FlexxFiles lift CSV adapters

English **Strong**, **Hevy**, **FitNotes**, and **StrongLifts**-shaped workout CSVs import via `parseLiftCsv` in `APPS-LIFE-FlexxFiles-v*.html`.

## Fixtures (`converge/fixtures/flexx/`)

| File | Role |
| --- | --- |
| `synthetic-strong-export.csv` | Strong-shaped export (live parser) |
| `synthetic-stronglifts-like.csv` | StrongLifts-style headers (live parser) |
| `synthetic-fitnotes-export.csv` | FitNotes backup shape (live parser) |

All rows are **hand-made synthetic**; filenames say so.

## Adapter module (tests)

`converge/tests/FlexxFiles/lift_import_adapters.py` — `detect_lift_csv_format`, `parse_fitnotes_csv`, `parse_stronglifts_csv` returning normalized row dicts. Run:

```bash
python -m pytest converge/tests/FlexxFiles/test_lift_import_adapters.py -q
```

Python adapters cover the same FitNotes/StrongLifts shapes as `parseLiftCsv` for fixture regression without opening the page. Strong/Hevy stay covered by the Playwright import suite.
