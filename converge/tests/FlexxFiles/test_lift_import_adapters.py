"""Synthetic FitNotes / StrongLifts adapter scaffolding (+ Strong fixture format detect)."""
from pathlib import Path

from lift_import_adapters import (
    FIXTURES,
    detect_lift_csv_format,
    parse_fitnotes_csv,
    parse_stronglifts_csv,
)


def test_detect_strong_fixture():
    text = (FIXTURES / "synthetic-strong-export.csv").read_text(encoding="utf-8")
    assert detect_lift_csv_format(text) == "strong"


def test_fitnotes_adapter_parses_synthetic():
    text = (FIXTURES / "synthetic-fitnotes-export.csv").read_text(encoding="utf-8")
    assert detect_lift_csv_format(text) == "fitnotes"
    rows = parse_fitnotes_csv(text)
    assert len(rows) == 2
    assert rows[0]["source"] == "FitNotes"
    assert rows[0]["exercise"] == "Synthetic Row"
    assert rows[1]["weight"] == 32.5


def test_stronglifts_adapter_parses_synthetic():
    text = (FIXTURES / "synthetic-stronglifts-like.csv").read_text(encoding="utf-8")
    assert detect_lift_csv_format(text) == "stronglifts"
    rows = parse_stronglifts_csv(text)
    assert len(rows) == 2
    assert rows[0]["workout"] == "Synthetic SL 5x5"
    assert rows[0]["unit"] == "kg"