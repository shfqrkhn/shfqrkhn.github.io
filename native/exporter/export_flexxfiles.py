"""Canonical FlexxFiles content exporter for ESP32-C3 X3/X4 microSD streaming.

Parses the embedded workout plans and form guides in ``sources/apps/APPS-LIFE-FlexxFiles-v*.html``
and emits:
  - ``flexxfiles.idx``: fixed-offset binary index (16-byte header + N x 16-byte entries)
    for O(1) microSD seeks without loading the full catalogue into RAM (ND-04).
  - ``flexxfiles.dat``: compact UTF-8 JSONL exercise records addressed by ``flexxfiles.idx``.
  - ``flexxfiles_parity.json``: canonical exercise keys, workout boundaries, SHA-256 digests,
    text sample vectors, barbell plate calculator vectors, warmup ramp vectors, and
    unit-conversion vectors matching the web app.

Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import re
import struct
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_APPS_DIR = REPO_ROOT / "sources" / "apps"

LB_TO_KG = 0.45359237
DEFAULT_PLATES_LB = (45.0, 35.0, 25.0, 10.0, 5.0, 2.5)
DEFAULT_PLATES_KG = (25.0, 20.0, 15.0, 10.0, 5.0, 2.5, 1.25)

# Entry flag bitmask
FLAG_TRACK_PROGRESS = 1 << 0
FLAG_IS_CORE = 1 << 1
FLAG_HAS_GUIDE = 1 << 2

# Binary index layout (little-endian), matching export_pmquiz.py:
# Header (16 bytes): magic(4s) version(H) flags(H) record_count(I) data_version(I)
# Entry  (16 bytes): offset(I) length(I) eid_hash(I) workout_code(B) pair_index(B) entry_flags(H)
IDX_MAGIC = b"FLXX"
IDX_VERSION = 1
IDX_HEADER_STRUCT = struct.Struct("<4sHHII")
IDX_ENTRY_STRUCT = struct.Struct("<IIIBBH")


def find_flexxfiles_source(apps_dir: pathlib.Path | None = None) -> pathlib.Path:
    """Locate the canonical FlexxFiles HTML source file."""
    search_dir = pathlib.Path(apps_dir) if apps_dir is not None else DEFAULT_APPS_DIR
    matches = sorted(search_dir.glob("APPS-LIFE-FlexxFiles-v*.html"))
    if not matches:
        raise FileNotFoundError(f"No FlexxFiles source found in {search_dir}")
    return matches[-1]


def fnv1a_32(text: str) -> str:
    """32-bit FNV-1a over UTF-16 code units, matching the canonical Omnevum hash."""
    raw = str(text).encode("utf-16-le")
    h = 0x811C9DC5
    for i in range(0, len(raw), 2):
        code_unit = raw[i] | (raw[i + 1] << 8)
        h ^= code_unit
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def _js_round(value: float) -> int:
    """Match JavaScript ``Math.round`` for non-negative values."""
    return int(math.floor(value + 0.5))


def load_mode_for(variant: str) -> str:
    """Classify exercise load mode, matching web ``loadModeFor()``."""
    v = str(variant or "").lower()
    if "assisted" in v:
        return "assistance"
    if "db " in v or "dumbbell" in v:
        return "per-hand"
    if any(k in v for k in ("push-up", "plank", "dead bug", "side plank")):
        return "bodyweight"
    return "total"


def canonical_load_kg(value: float | int | str | None, unit: str = "lb") -> float | None:
    """Convert entered load to canonical kilograms, matching web ``canonicalLoadKg()``."""
    if value is None or value == "":
        return None
    n = float(value)
    if not math.isfinite(n) or n < 0:
        return None
    return n if unit == "kg" else n * LB_TO_KG


def plate_step(unit: str = "lb") -> float:
    """Smallest bilateral load step, matching web ``plateStep()``."""
    return 1.25 if unit == "kg" else 2.5


def warmup_ramp(work: float, unit: str = "lb") -> list[dict[str, Any]]:
    """Compute warmup set ramp for a working weight, matching web ``warmupRamp()``."""
    w = float(work)
    if not (w > 0):
        return []
    step = plate_step(unit)
    out: list[dict[str, Any]] = []
    seen: set[float] = set()
    for pct, reps in ((40, 8), (60, 5), (80, 3)):
        load = round(_js_round((w * pct / 100.0) / step) * step, 4)
        if 0 < load < w and load not in seen:
            seen.add(load)
            out.append({"pct": pct, "load": load, "reps": reps})
    return out


def plates_per_side(
    target: float,
    bar: float,
    plates: list[float] | tuple[float, ...],
) -> dict[str, Any]:
    """Compute minimal-count barbell plates per side, matching web ``window.__platesPerSide``."""
    scale = 1000
    per = (float(target) - float(bar)) / 2.0
    p_units = max(0, _js_round(per * scale))
    plate_units = sorted(
        (u for u in (_js_round(float(x) * scale) for x in plates) if u > 0),
        reverse=True,
    )

    cnt: list[int | None] = [None] * (p_units + 1)
    prev: list[int] = [0] * (p_units + 1)
    cnt[0] = 0

    for s in range(1, p_units + 1):
        for q in plate_units:
            if q <= s and cnt[s - q] is not None:
                cand = cnt[s - q] + 1  # type: ignore[operator]
                cur = cnt[s]
                if cur is None or cand < cur:
                    cnt[s] = cand
                    prev[s] = q

    best = p_units
    while best > 0 and cnt[best] is None:
        best -= 1

    use: list[float] = []
    c = best
    while c > 0:
        use.append(prev[c] / scale)
        c -= prev[c]

    left = (p_units - best) / scale
    loaded = float(bar) + 2.0 * (best / scale)
    return {
        "perSide": use,
        "loaded": _js_round(loaded * 1000.0) / 1000.0,
        "short": _js_round(left * 1000.0) / 1000.0,
    }


def _resolve_sub(sub: str, name_by_id: dict[str, str]) -> str:
    if isinstance(sub, str) and sub.startswith("@"):
        ref_id = sub[1:]
        return name_by_id.get(ref_id, ref_id)
    return str(sub)


def parse_flexxfiles_source(source_path: pathlib.Path | None = None) -> dict[str, Any]:
    """Extract workout plans, resolved substitutes, and form guides from the web HTML."""
    src = pathlib.Path(source_path) if source_path is not None else find_flexxfiles_source()
    html = src.read_text(encoding="utf-8")

    match = re.search(
        r'<script\s+type="application/json"\s+id="strength-content">(.*?)</script>',
        html,
        re.S,
    )
    if not match:
        raise ValueError(f"Missing embedded strength-content JSON block in {src.name}")

    content = json.loads(match.group(1))
    plan = content.get("plan")
    guides = content.get("guides") or {}
    if not isinstance(plan, dict) or not plan:
        raise ValueError(f"Embedded strength-content block has no workouts in {src.name}")

    schema_match = re.search(
        r'<meta\s+name="strength-tracker-schema"\s+content="(\d+)"',
        html,
    )
    schema_id = int(schema_match.group(1)) if schema_match else 1

    # Build lookup for @id substitute references matching web exNameById()
    name_by_id: dict[str, str] = {}
    for w_obj in plan.values():
        for pair in w_obj.get("pairs") or []:
            for ex in pair.get("ex") or []:
                if ex.get("id") and ex.get("name"):
                    name_by_id.setdefault(str(ex["id"]), str(ex["name"]))
        core = w_obj.get("core")
        if isinstance(core, dict) and core.get("id") and core.get("name"):
            name_by_id.setdefault(str(core["id"]), str(core["name"]))
    for gid, gobj in guides.items():
        if isinstance(gobj, dict) and gobj.get("name"):
            name_by_id.setdefault(str(gid), str(gobj["name"]))

    workouts_meta: list[dict[str, Any]] = []
    records: list[tuple[str, int, int, int, dict[str, Any]]] = []

    for w_idx, (w_key, w_obj) in enumerate(plan.items(), start=1):
        w_name = str(w_obj.get("name") or f"Workout {w_key}").strip()
        start_index = len(records)

        entries: list[tuple[int, str, bool, dict[str, Any]]] = []
        for p_idx, pair in enumerate(w_obj.get("pairs") or [], start=1):
            p_name = str(pair.get("name") or f"Pair {p_idx}").strip()
            for ex in pair.get("ex") or []:
                entries.append((p_idx, p_name, False, ex))
        core = w_obj.get("core")
        if isinstance(core, dict):
            entries.append((0, "Core", True, core))

        if not entries:
            raise ValueError(f"Workout {w_key!r} has no exercises")

        for pair_idx, pair_name, is_core, ex in entries:
            ex_id = str(ex.get("id") or "").strip()
            ex_name = str(ex.get("name") or "").strip()
            reps = str(ex.get("reps") or "").strip()
            cue = str(ex.get("cue") or "").strip()
            if not ex_id or not ex_name:
                raise ValueError(f"Invalid exercise in workout {w_key!r}")

            resolved_subs = [_resolve_sub(s, name_by_id) for s in (ex.get("subs") or [])]
            track_progress = ex.get("trackProgress", True) is not False
            guide_raw = guides.get(ex_id)
            guide = (
                {
                    "equipment": str(guide_raw.get("equipment") or ""),
                    "setup": str(guide_raw.get("setup") or ""),
                    "do": str(guide_raw.get("do") or ""),
                    "avoid": str(guide_raw.get("avoid") or ""),
                }
                if isinstance(guide_raw, dict)
                else None
            )

            eid = f"{w_key}:{ex_id}"
            h_hex = fnv1a_32(eid)
            flags = (
                (FLAG_TRACK_PROGRESS if track_progress else 0)
                | (FLAG_IS_CORE if is_core else 0)
                | (FLAG_HAS_GUIDE if guide is not None else 0)
            )
            rec: dict[str, Any] = {
                "eid": eid,
                "workout": w_key,
                "workoutName": w_name,
                "pairIndex": pair_idx,
                "pairName": pair_name,
                "isCore": is_core,
                "id": ex_id,
                "name": ex_name,
                "reps": reps,
                "cue": cue,
                "subs": resolved_subs,
                "trackProgress": track_progress,
                "loadMode": load_mode_for(ex_name),
                "guide": guide,
            }
            records.append((h_hex, w_idx, pair_idx, flags, rec))

        workouts_meta.append(
            {
                "workout": w_key,
                "workoutCode": w_idx,
                "name": w_name,
                "startIndex": start_index,
                "count": len(records) - start_index,
            }
        )

    return {
        "sourceFile": src.name,
        "dataVersion": str(content.get("dataVersion", "1")),
        "schemaId": schema_id,
        "date": str(content.get("date", "")),
        "workouts": workouts_meta,
        "records": records,
    }


def _build_plate_vectors() -> list[dict[str, Any]]:
    cases = [
        ("lb_225_exact", "lb", 225.0, 45.0, list(DEFAULT_PLATES_LB)),
        ("lb_135_exact", "lb", 135.0, 45.0, list(DEFAULT_PLATES_LB)),
        ("lb_bar_only", "lb", 45.0, 45.0, list(DEFAULT_PLATES_LB)),
        ("lb_closest_under", "lb", 137.0, 45.0, list(DEFAULT_PLATES_LB)),
        ("kg_100_exact", "kg", 100.0, 20.0, list(DEFAULT_PLATES_KG)),
        ("kg_82_5_exact", "kg", 82.5, 20.0, list(DEFAULT_PLATES_KG)),
    ]
    return [
        {
            "case": case,
            "unit": unit,
            "target": target,
            "bar": bar,
            "plates": plates,
            "expected": plates_per_side(target, bar, plates),
        }
        for case, unit, target, bar, plates in cases
    ]


def _build_warmup_vectors() -> list[dict[str, Any]]:
    return [
        {
            "case": "lb_200_work",
            "unit": "lb",
            "work": 200.0,
            "expected": warmup_ramp(200.0, "lb"),
        },
        {
            "case": "kg_100_work",
            "unit": "kg",
            "work": 100.0,
            "expected": warmup_ramp(100.0, "kg"),
        },
    ]


def _build_load_conversion_vectors() -> list[dict[str, Any]]:
    cases = [
        ("lb_100", 100.0, "lb"),
        ("kg_60", 60.0, "kg"),
        ("empty_null", "", "lb"),
    ]
    out = []
    for case, val, unit in cases:
        kg = canonical_load_kg(val, unit)
        out.append(
            {
                "case": case,
                "value": val,
                "unit": unit,
                "expectedKg": round(kg, 6) if kg is not None else None,
            }
        )
    return out


def export_flexxfiles(
    out_dir: pathlib.Path | str,
    source_path: pathlib.Path | str | None = None,
) -> dict[str, Any]:
    """Export FlexxFiles workout plans into microSD-streamable ``flexxfiles.idx``,
    ``flexxfiles.dat``, and ``flexxfiles_parity.json`` parity vectors.
    """
    target = pathlib.Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    parsed = parse_flexxfiles_source(pathlib.Path(source_path) if source_path is not None else None)
    records = parsed["records"]
    count = len(records)

    idx_path = target / "flexxfiles.idx"
    dat_path = target / "flexxfiles.dat"
    parity_path = target / "flexxfiles_parity.json"

    idx_entries = bytearray()
    offset = 0
    max_record_bytes = 0
    exercise_keys = []

    with dat_path.open("wb") as dat_fp:
        for i, (h_hex, w_code, pair_idx, entry_flags, rec) in enumerate(records):
            line = (json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
            length = len(line)
            dat_fp.write(line)

            idx_entries.extend(
                IDX_ENTRY_STRUCT.pack(
                    offset,
                    length,
                    int(h_hex, 16),
                    w_code,
                    pair_idx,
                    entry_flags,
                )
            )
            exercise_keys.append(
                {
                    "index": i,
                    "eid": rec["eid"],
                    "workout": rec["workout"],
                    "id": rec["id"],
                    "name": rec["name"],
                    "pairIndex": rec["pairIndex"],
                    "isCore": rec["isCore"],
                    "trackProgress": rec["trackProgress"],
                    "loadMode": rec["loadMode"],
                    "subCount": len(rec["subs"]),
                }
            )
            if length > max_record_bytes:
                max_record_bytes = length
            offset += length

    header = IDX_HEADER_STRUCT.pack(IDX_MAGIC, IDX_VERSION, 0, count, parsed["schemaId"])
    idx_bytes = header + bytes(idx_entries)
    idx_path.write_bytes(idx_bytes)

    dat_sha256 = hashlib.sha256(dat_path.read_bytes()).hexdigest()
    idx_sha256 = hashlib.sha256(idx_bytes).hexdigest()

    # Sample full-text parity vectors: first, middle, and last exercise from each workout
    vectors = []
    seen_indices: set[int] = set()
    for wk in parsed["workouts"]:
        s = wk["startIndex"]
        c = wk["count"]
        for idx in (s, s + c // 2, s + c - 1):
            if idx not in seen_indices:
                seen_indices.add(idx)
                _, _, _, _, rec = records[idx]
                vectors.append({"index": idx, **rec})

    parity_payload = {
        "schemaVersion": 1,
        "sourceFile": parsed["sourceFile"],
        "dataVersion": parsed["dataVersion"],
        "schemaId": parsed["schemaId"],
        "date": parsed["date"],
        "count": count,
        "maxRecordBytes": max_record_bytes,
        "idxSha256": idx_sha256,
        "datSha256": dat_sha256,
        "workouts": parsed["workouts"],
        "exerciseKeys": exercise_keys,
        "vectors": vectors,
        "plateVectors": _build_plate_vectors(),
        "warmupVectors": _build_warmup_vectors(),
        "loadConversionVectors": _build_load_conversion_vectors(),
    }
    parity_path.write_text(
        json.dumps(parity_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "count": count,
        "dataVersion": parsed["dataVersion"],
        "schemaId": parsed["schemaId"],
        "workouts": len(parsed["workouts"]),
        "maxRecordBytes": max_record_bytes,
        "idxSha256": idx_sha256,
        "datSha256": dat_sha256,
        "idxPath": str(idx_path),
        "datPath": str(dat_path),
        "parityPath": str(parity_path),
    }


def read_indexed_record(out_dir: pathlib.Path | str, index: int) -> dict[str, Any]:
    """Perform an O(1) seek read of a single exercise record from ``flexxfiles.idx`` + ``flexxfiles.dat``."""
    base = pathlib.Path(out_dir)
    idx_path = base / "flexxfiles.idx"
    dat_path = base / "flexxfiles.dat"

    with idx_path.open("rb") as idx_fp:
        header_raw = idx_fp.read(IDX_HEADER_STRUCT.size)
        if len(header_raw) != IDX_HEADER_STRUCT.size:
            raise ValueError("Truncated flexxfiles.idx header")
        magic, version, _, record_count, _ = IDX_HEADER_STRUCT.unpack(header_raw)
        if magic != IDX_MAGIC or version != IDX_VERSION:
            raise ValueError(f"Unsupported flexxfiles.idx format: magic={magic!r} version={version}")
        if index < 0 or index >= record_count:
            raise IndexError(f"Record index {index} out of range (0..{record_count - 1})")

        idx_fp.seek(IDX_HEADER_STRUCT.size + index * IDX_ENTRY_STRUCT.size)
        entry_raw = idx_fp.read(IDX_ENTRY_STRUCT.size)
        offset, length, _, _, _, _ = IDX_ENTRY_STRUCT.unpack(entry_raw)

    with dat_path.open("rb") as dat_fp:
        dat_fp.seek(offset)
        payload = dat_fp.read(length)
        if len(payload) != length:
            raise ValueError(f"Truncated record {index} in flexxfiles.dat")

    return json.loads(payload.decode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export FlexxFiles workout plans for microSD streaming.")
    parser.add_argument("--out", required=True, help="Output directory for flexxfiles.idx, flexxfiles.dat, and parity JSON.")
    parser.add_argument("--source", default=None, help="Optional path to APPS-LIFE-FlexxFiles-v*.html.")
    args = parser.parse_args(argv)
    summary = export_flexxfiles(args.out, args.source)
    print(
        "flexxfiles export: OK (%d exercises across %d workouts; max record %d bytes)"
        % (summary["count"], summary["workouts"], summary["maxRecordBytes"])
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
