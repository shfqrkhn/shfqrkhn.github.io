"""Canonical RecipeRolodex content exporter for ESP32-C3 X3/X4 microSD streaming.

Parses the embedded recipe catalogue in ``sources/apps/APPS-GUID-RecipeRolodex-v*.html``
and emits:
  - ``reciperolodex.idx``: fixed-offset binary index (16-byte header + N x 16-byte entries)
    for O(1) microSD seeks without loading full recipes into RAM (ND-04).
  - ``reciperolodex.dat``: compact UTF-8 JSONL records (recipe overview, individual
    ingredients, and individual method steps with timers) addressed by ``reciperolodex.idx``.
  - ``reciperolodex_parity.json``: canonical record keys, recipe boundaries, SHA-256 digests,
    sample vectors, exact rational servings-scaling vectors, and kitchen timer vectors
    matching the web app.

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

RECORD_KIND_RECIPE = 0
RECORD_KIND_INGREDIENT = 1
RECORD_KIND_STEP = 2

# Binary index layout (little-endian), matching export_pmquiz.py:
# Header (16 bytes): magic(4s) version(H) flags(H) record_count(I) data_version(I)
# Entry  (16 bytes): offset(I) length(I) rid_hash(I) recipe_idx(B) record_kind(B) timer_sec(H)
IDX_MAGIC = b"RCRX"
IDX_VERSION = 1
IDX_HEADER_STRUCT = struct.Struct("<4sHHII")
IDX_ENTRY_STRUCT = struct.Struct("<IIIBBH")


def find_reciperolodex_source(apps_dir: pathlib.Path | None = None) -> pathlib.Path:
    """Locate the canonical RecipeRolodex HTML source file."""
    search_dir = pathlib.Path(apps_dir) if apps_dir is not None else DEFAULT_APPS_DIR
    matches = sorted(search_dir.glob("APPS-GUID-RecipeRolodex-v*.html"))
    if not matches:
        raise FileNotFoundError(f"No RecipeRolodex source found in {search_dir}")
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


def _encode_semver(version_str: str) -> int:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", str(version_str).strip())
    if not m:
        return 1
    return int(m.group(1)) * 10000 + int(m.group(2)) * 100 + int(m.group(3))


def parse_frac(spec: str) -> tuple[int, int]:
    """Parse ``n`` or ``n/d`` into a reduced ``(n, d)`` rational, matching web ``frac()``."""
    parts = str(spec).split("/")
    n = int(parts[0])
    d = int(parts[1]) if len(parts) > 1 else 1
    g = math.gcd(abs(n), abs(d)) or 1
    return (n // g, d // g)


def mul_frac(a: tuple[int, int], b: tuple[int, int]) -> tuple[int, int]:
    """Exact rational multiplication, matching web ``mulFrac()``."""
    n = a[0] * b[0]
    d = a[1] * b[1]
    g = math.gcd(abs(n), abs(d)) or 1
    return (n // g, d // g)


def fmt_frac(f: tuple[int, int]) -> str:
    """Format reduced rational ``(n, d)``, matching web ``fmtFrac()`` (uses NBSP)."""
    n, d = f
    w = n // d
    r = n - w * d
    if r == 0:
        return str(w)
    if w == 0:
        return f"{r}/{d}"
    return f"{w}\u00a0{r}/{d}"


def amt_to_q(amt: str) -> str:
    """Convert recipe amount string to rational spec, matching web ``amtToQ()``."""
    out: list[str] = []
    for raw_part in str(amt).strip().split("-"):
        x = raw_part.strip()
        m_mixed = re.fullmatch(r"(\d+)\s+(\d+)/(\d+)", x)
        m_frac = re.fullmatch(r"(\d+)/(\d+)", x)
        m_dec = re.fullmatch(r"(\d+)(?:\.(\d{1,3}))?", x)
        if m_mixed:
            d = int(m_mixed.group(3))
            n = int(m_mixed.group(1)) * d + int(m_mixed.group(2))
        elif m_frac:
            n = int(m_frac.group(1))
            d = int(m_frac.group(2))
        elif m_dec:
            frac_digits = m_dec.group(2) or ""
            n = int(m_dec.group(1) + frac_digits)
            d = 10 ** len(frac_digits)
        else:
            raise ValueError(f"Invalid amount {amt!r}")
        if not (n > 0 and d > 0):
            raise ValueError(f"Invalid amount {amt!r}")
        g = math.gcd(n, d)
        out.append(f"{n // g}/{d // g}")
    return "-".join(out)


def round_tsp(f: tuple[int, int]) -> tuple[int, int]:
    """Under 1/4 teaspoon: round to nearest 1/8 teaspoon, halves up, never to zero."""
    v = f[0] / f[1]
    if v >= 0.25:
        return f
    k = max(1, int(math.floor(v * 8.0 + 0.5)))
    return parse_frac(f"{k}/8")


def scale_quantity(amt: str, unit: str, units: str, halves: int) -> str:
    """Scale an ingredient amount by ``halves/2`` (0.5x..4x), matching web ``qText()``."""
    q_spec = amt_to_q(amt)
    mult = parse_frac(f"{halves}/2")
    if mult == (1, 1):
        mx = q_spec.split("-")[-1].split("/")
        big = (int(mx[0]) / int(mx[1])) > 1.0
        return f"{str(amt).strip()} {units if big else unit}"

    is_tsp = unit == "teaspoon"
    scaled_parts = []
    for part in q_spec.split("-"):
        f = mul_frac(parse_frac(part), mult)
        if is_tsp:
            f = round_tsp(f)
        scaled_parts.append(f)

    text = " to ".join(fmt_frac(p) for p in scaled_parts)
    max_val = scaled_parts[-1][0] / scaled_parts[-1][1]
    out = f"{text} {units if max_val > 1.0 else unit}"
    if unit == "cup" and "-" not in q_spec and max_val < 0.25:
        tbsp = mul_frac(mul_frac(parse_frac(q_spec), mult), (16, 1))
        out += f" ({fmt_frac(tbsp)} tablespoons)"
    return out


def fmt_timer_sec(sec: int) -> str:
    """Format kitchen timer seconds as M:SS or H:MM:SS."""
    s = max(0, int(sec))
    h = s // 3600
    m = (s % 3600) // 60
    r = s % 60
    return f"{h}:{m:02d}:{r:02d}" if h else f"{m}:{r:02d}"


def parse_reciperolodex_source(source_path: pathlib.Path | None = None) -> dict[str, Any]:
    """Extract metadata, ingredients, steps, and timers from the web HTML."""
    src = pathlib.Path(source_path) if source_path is not None else find_reciperolodex_source()
    html = src.read_text(encoding="utf-8")

    match = re.search(
        r'<script\s+type="application/json"\s+id="recipe-content">(.*?)</script>',
        html,
        re.S,
    )
    if not match:
        raise ValueError(f"Missing embedded recipe-content JSON block in {src.name}")

    recipes_raw = json.loads(match.group(1))
    if not isinstance(recipes_raw, list) or not recipes_raw:
        raise ValueError(f"Embedded recipe-content block has no recipes in {src.name}")

    recipes_meta: list[dict[str, Any]] = []
    records: list[tuple[str, int, int, int, dict[str, Any]]] = []
    timer_vectors: list[dict[str, Any]] = []

    for r_idx, recipe in enumerate(recipes_raw, start=1):
        recipe_id = str(recipe.get("id") or "").strip()
        title = str(recipe.get("title") or "").strip()
        ingredients = recipe.get("ingredients")
        steps = recipe.get("steps")
        if not recipe_id or not title:
            raise ValueError(f"Recipe #{r_idx} missing id or title")
        if not isinstance(ingredients, list) or not ingredients:
            raise ValueError(f"Recipe {recipe_id!r} has no ingredients")
        if not isinstance(steps, list) or not steps:
            raise ValueError(f"Recipe {recipe_id!r} has no steps")

        total_timers = sum(len(st.get("timers") or []) for st in steps)
        start_index = len(records)

        # 1. Recipe overview record
        meta_rid = f"{recipe_id}:meta"
        meta_rec: dict[str, Any] = {
            "rid": meta_rid,
            "recipeId": recipe_id,
            "kind": "recipe",
            "title": title,
            "name": str(recipe.get("name") or title),
            "tagline": str(recipe.get("tagline") or ""),
            "dataVersion": str(recipe.get("dataVersion") or "1.0.0"),
            "date": str(recipe.get("date") or ""),
            "ingredientsHeading": str(recipe.get("ingredientsHeading") or "Ingredients"),
            "methodHeading": str(recipe.get("methodHeading") or "Method"),
            "ingredientCount": len(ingredients),
            "stepCount": len(steps),
            "timerCount": total_timers,
            "intro": list((recipe.get("intro") or {}).get("paras") or []),
        }
        records.append((fnv1a_32(meta_rid), r_idx, RECORD_KIND_RECIPE, 0, meta_rec))

        # 2. Individual ingredient records
        ing_start = len(records)
        for ing_order, ing in enumerate(ingredients, start=1):
            ing_id = str(ing.get("id") or f"ing-{ing_order}").strip()
            amt = ing.get("amt")
            q_spec = amt_to_q(str(amt)) if amt is not None else None
            ing_rid = f"{recipe_id}:ing:{ing_id}"
            ing_rec: dict[str, Any] = {
                "rid": ing_rid,
                "recipeId": recipe_id,
                "kind": "ingredient",
                "order": ing_order,
                "id": ing_id,
                "amt": str(amt) if amt is not None else None,
                "q": q_spec,
                "unit": str(ing.get("unit") or ""),
                "units": str(ing.get("units") or ""),
                "lead": str(ing.get("lead") or ""),
                "name": str(ing.get("name") or ""),
                "short": str(ing.get("short") or ""),
            }
            records.append((fnv1a_32(ing_rid), r_idx, RECORD_KIND_INGREDIENT, 0, ing_rec))

        # 3. Individual step records
        step_start = len(records)
        for step_num, st in enumerate(steps, start=1):
            st_title = str(st.get("title") or "").strip()
            st_text = str(st.get("text") or "").strip()
            if not st_title or not st_text:
                raise ValueError(f"Recipe {recipe_id!r} step {step_num} missing title or text")

            timers = []
            for t in st.get("timers") or []:
                sec = int(t.get("sec", 0))
                if sec <= 0:
                    raise ValueError(f"Recipe {recipe_id!r} step {step_num} has invalid timer sec={sec}")
                t_name = str(t.get("name") or "Timer").strip()
                timers.append({"name": t_name, "sec": sec})
                timer_vectors.append(
                    {
                        "recipeId": recipe_id,
                        "stepNumber": step_num,
                        "name": t_name,
                        "sec": sec,
                        "formatted": fmt_timer_sec(sec),
                    }
                )

            primary_timer = min(65535, timers[0]["sec"]) if timers else 0
            step_rid = f"{recipe_id}:step:{step_num}"
            step_rec: dict[str, Any] = {
                "rid": step_rid,
                "recipeId": recipe_id,
                "kind": "step",
                "stepNumber": step_num,
                "title": st_title,
                "text": st_text,
                "timers": timers,
                "why": str(st.get("why") or ""),
            }
            records.append((fnv1a_32(step_rid), r_idx, RECORD_KIND_STEP, primary_timer, step_rec))

        recipes_meta.append(
            {
                "recipeIndex": r_idx,
                "id": recipe_id,
                "title": title,
                "dataVersion": meta_rec["dataVersion"],
                "date": meta_rec["date"],
                "startIndex": start_index,
                "count": len(records) - start_index,
                "ingredientStart": ing_start,
                "ingredientCount": len(ingredients),
                "stepStart": step_start,
                "stepCount": len(steps),
                "timerCount": total_timers,
            }
        )

    first_recipe = recipes_meta[0]
    return {
        "sourceFile": src.name,
        "dataVersion": first_recipe["dataVersion"],
        "dataVersionInt": _encode_semver(first_recipe["dataVersion"]),
        "date": first_recipe["date"],
        "recipes": recipes_meta,
        "records": records,
        "timerVectors": timer_vectors,
    }


def _build_scaling_vectors(records: list[tuple[str, int, int, int, dict[str, Any]]]) -> list[dict[str, Any]]:
    """Deterministic exact-rational scaling vectors matching web ``window.__eggScale``."""
    by_ing_id: dict[str, dict[str, Any]] = {}
    for _, _, kind, _, rec in records:
        if kind == RECORD_KIND_INGREDIENT and rec.get("amt") is not None:
            by_ing_id.setdefault(rec["id"], rec)

    preferred_ids = ["eggs", "mayo", "paprika", "lemon", "worcestershire"]
    chosen = [by_ing_id[i] for i in preferred_ids if i in by_ing_id]
    if not chosen:
        chosen = list(by_ing_id.values())[:5]

    out: list[dict[str, Any]] = []
    for ing in chosen:
        scaled = {}
        for halves in (1, 2, 3, 4, 8):
            label = f"{fmt_frac(parse_frac(f'{halves}/2'))}x"
            scaled[label] = scale_quantity(ing["amt"], ing["unit"], ing["units"], halves)
        out.append(
            {
                "recipeId": ing["recipeId"],
                "ingredientId": ing["id"],
                "amt": ing["amt"],
                "q": ing["q"],
                "unit": ing["unit"],
                "units": ing["units"],
                "scaled": scaled,
            }
        )
    return out


def export_reciperolodex(
    out_dir: pathlib.Path | str,
    source_path: pathlib.Path | str | None = None,
) -> dict[str, Any]:
    """Export RecipeRolodex into microSD-streamable ``reciperolodex.idx``,
    ``reciperolodex.dat``, and ``reciperolodex_parity.json`` parity vectors.
    """
    target = pathlib.Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    parsed = parse_reciperolodex_source(pathlib.Path(source_path) if source_path is not None else None)
    records = parsed["records"]
    count = len(records)

    idx_path = target / "reciperolodex.idx"
    dat_path = target / "reciperolodex.dat"
    parity_path = target / "reciperolodex_parity.json"

    idx_entries = bytearray()
    offset = 0
    max_record_bytes = 0
    record_keys = []

    with dat_path.open("wb") as dat_fp:
        for i, (h_hex, recipe_idx, rec_kind, timer_sec, rec) in enumerate(records):
            line = (json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
            length = len(line)
            dat_fp.write(line)

            idx_entries.extend(
                IDX_ENTRY_STRUCT.pack(
                    offset,
                    length,
                    int(h_hex, 16),
                    recipe_idx,
                    rec_kind,
                    timer_sec,
                )
            )
            record_keys.append(
                {
                    "index": i,
                    "rid": rec["rid"],
                    "recipeId": rec["recipeId"],
                    "kind": rec["kind"],
                    "timerSec": timer_sec,
                }
            )
            if length > max_record_bytes:
                max_record_bytes = length
            offset += length

    header = IDX_HEADER_STRUCT.pack(IDX_MAGIC, IDX_VERSION, 0, count, parsed["dataVersionInt"])
    idx_bytes = header + bytes(idx_entries)
    idx_path.write_bytes(idx_bytes)

    dat_sha256 = hashlib.sha256(dat_path.read_bytes()).hexdigest()
    idx_sha256 = hashlib.sha256(idx_bytes).hexdigest()

    # Sample full-text parity vectors: overview, first/last ingredient, first/last step per recipe
    vectors = []
    seen_indices: set[int] = set()
    for rmeta in parsed["recipes"]:
        candidates = [
            rmeta["startIndex"],
            rmeta["ingredientStart"],
            rmeta["ingredientStart"] + rmeta["ingredientCount"] - 1,
            rmeta["stepStart"],
            rmeta["stepStart"] + rmeta["stepCount"] - 1,
        ]
        for idx in candidates:
            if idx not in seen_indices:
                seen_indices.add(idx)
                _, _, _, _, rec = records[idx]
                vectors.append({"index": idx, **rec})

    parity_payload = {
        "schemaVersion": 1,
        "sourceFile": parsed["sourceFile"],
        "dataVersion": parsed["dataVersion"],
        "date": parsed["date"],
        "count": count,
        "maxRecordBytes": max_record_bytes,
        "idxSha256": idx_sha256,
        "datSha256": dat_sha256,
        "recipes": parsed["recipes"],
        "recordKeys": record_keys,
        "vectors": vectors,
        "scalingVectors": _build_scaling_vectors(records),
        "timerVectors": parsed["timerVectors"],
    }
    parity_path.write_text(
        json.dumps(parity_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "count": count,
        "dataVersion": parsed["dataVersion"],
        "recipes": len(parsed["recipes"]),
        "maxRecordBytes": max_record_bytes,
        "idxSha256": idx_sha256,
        "datSha256": dat_sha256,
        "idxPath": str(idx_path),
        "datPath": str(dat_path),
        "parityPath": str(parity_path),
    }


def read_indexed_record(out_dir: pathlib.Path | str, index: int) -> dict[str, Any]:
    """Perform an O(1) seek read of a single record from ``reciperolodex.idx`` + ``reciperolodex.dat``."""
    base = pathlib.Path(out_dir)
    idx_path = base / "reciperolodex.idx"
    dat_path = base / "reciperolodex.dat"

    with idx_path.open("rb") as idx_fp:
        header_raw = idx_fp.read(IDX_HEADER_STRUCT.size)
        if len(header_raw) != IDX_HEADER_STRUCT.size:
            raise ValueError("Truncated reciperolodex.idx header")
        magic, version, _, record_count, _ = IDX_HEADER_STRUCT.unpack(header_raw)
        if magic != IDX_MAGIC or version != IDX_VERSION:
            raise ValueError(f"Unsupported reciperolodex.idx format: magic={magic!r} version={version}")
        if index < 0 or index >= record_count:
            raise IndexError(f"Record index {index} out of range (0..{record_count - 1})")

        idx_fp.seek(IDX_HEADER_STRUCT.size + index * IDX_ENTRY_STRUCT.size)
        entry_raw = idx_fp.read(IDX_ENTRY_STRUCT.size)
        offset, length, _, _, _, _ = IDX_ENTRY_STRUCT.unpack(entry_raw)

    with dat_path.open("rb") as dat_fp:
        dat_fp.seek(offset)
        payload = dat_fp.read(length)
        if len(payload) != length:
            raise ValueError(f"Truncated record {index} in reciperolodex.dat")

    return json.loads(payload.decode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export RecipeRolodex recipes for microSD streaming.")
    parser.add_argument("--out", required=True, help="Output directory for reciperolodex.idx, reciperolodex.dat, and parity JSON.")
    parser.add_argument("--source", default=None, help="Optional path to APPS-GUID-RecipeRolodex-v*.html.")
    args = parser.parse_args(argv)
    summary = export_reciperolodex(args.out, args.source)
    print(
        "reciperolodex export: OK (%d records across %d recipes; max record %d bytes)"
        % (summary["count"], summary["recipes"], summary["maxRecordBytes"])
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
