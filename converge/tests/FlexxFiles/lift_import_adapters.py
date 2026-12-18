"""Stub adapters for FitNotes / StrongLifts-shaped CSV (synthetic fixtures only)."""
from __future__ import annotations

import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "converge/fixtures/flexx"

STRONG_HEADERS = {"date", "workout name", "exercise name", "set order", "weight", "reps"}
FITNOTES_HEADERS = {"date", "exercise", "weight", "reps"}
STRONGLIFTS_HEADERS = {"date", "workout", "exercise", "sets", "reps", "weight", "unit"}


def _read_rows(text: str) -> tuple[list[str], list[list[str]]]:
    buf = io.StringIO(text.replace("\ufeff", ""))
    lines = [ln for ln in buf.readlines() if ln.strip() and not ln.lstrip().startswith("#")]
    buf = io.StringIO("".join(lines))
    reader = csv.reader(buf)
    headers = next(reader, None)
    if not headers:
        raise ValueError("empty csv")
    rows = [r for r in reader if any(cell.strip() for cell in r)]
    return [h.strip() for h in headers], rows


def detect_lift_csv_format(text: str) -> str:
    headers, _ = _read_rows(text)
    norm = {h.lower().replace("_", " ").strip() for h in headers}
    if STRONG_HEADERS <= norm or ("workout name" in norm and "exercise name" in norm):
        return "strong"
    if STRONGLIFTS_HEADERS <= norm or ("workout" in norm and "sets" in norm and "unit" in norm):
        return "stronglifts"
    if FITNOTES_HEADERS <= norm:
        return "fitnotes"
    return "unknown"


def parse_fitnotes_csv(text: str) -> list[dict]:
    headers, rows = _read_rows(text)
    idx = {h.lower(): i for i, h in enumerate(headers)}
    out = []
    for row in rows:
        if len(row) < len(headers):
            row = row + [""] * (len(headers) - len(row))
        note_i = idx.get("notes", idx.get("note"))
        out.append(
            {
                "source": "FitNotes",
                "date": row[idx["date"]],
                "exercise": row[idx["exercise"]],
                "weight": float(row[idx["weight"]] or 0),
                "reps": int(row[idx["reps"]] or 0),
                "note": row[note_i] if note_i is not None else "",
            }
        )
    return out


def parse_stronglifts_csv(text: str) -> list[dict]:
    headers, rows = _read_rows(text)
    idx = {h.lower(): i for i, h in enumerate(headers)}
    out = []
    for row in rows:
        if len(row) < len(headers):
            row = row + [""] * (len(headers) - len(row))
        unit = (row[idx.get("unit", 0)] or "kg").lower()
        out.append(
            {
                "source": "StrongLifts",
                "date": row[idx["date"]],
                "workout": row[idx["workout"]],
                "exercise": row[idx["exercise"]],
                "set": int(row[idx["sets"]] or 1),
                "reps": int(row[idx["reps"]] or 0),
                "weight": float(row[idx["weight"]] or 0),
                "unit": unit,
            }
        )
    return out