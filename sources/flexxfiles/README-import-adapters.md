# FlexxFiles lift CSV adapters (scaffolding)

**Shipped today:** English **Strong** and **Hevy** workout CSV via `parseLiftCsv` in `APPS-LIFE-FlexxFiles-v*.html`.

**Not wired to UI yet:** FitNotes and StrongLifts-shaped exports. Synthetic fixtures and Python adapters below match future JS ports.

## Fixtures (`converge/fixtures/flexx/`)

| File | Role |
| --- | --- |
| `synthetic-strong-export.csv` | Same shape as Strong (works with live `parseLiftCsv`) |
| `synthetic-stronglifts-like.csv` | StrongLifts-style headers (adapter stub) |
| `synthetic-fitnotes-export.csv` | FitNotes backup shape (adapter stub) |

All rows are **hand-made synthetic**; filenames say so.

## Adapter module (tests)

`converge/tests/FlexxFiles/lift_import_adapters.py` — `detect_lift_csv_format`, `parse_fitnotes_csv`, `parse_stronglifts_csv` returning normalized row dicts. Run:

```bash
python -m pytest converge/tests/FlexxFiles/test_lift_import_adapters.py -q
```

When promoting to the app, mirror logic beside `parseLiftCsv` and extend History import UI.

## Exercise illustrations

Plan exercise art (inline SVG data-URI) is **not** added here; size and licence need owner picks. See `docs/BACKLOG.md`.