"""Canonical TickleTodo content exporter for ESP32-C3 X3/X4 microSD streaming.

Parses the bundled checklist templates in ``sources/apps/APPS-LIFE-TickleTodo-v*.html``
and emits:
  - ``tickletodo.idx``: fixed-offset binary index (16-byte header + N x 16-byte entries)
    for O(1) microSD seeks without loading the checklists into RAM (ND-04).
  - ``tickletodo.dat``: compact UTF-8 JSONL task records addressed by ``tickletodo.idx``.
  - ``tickletodo_parity.json``: canonical task keys, template boundaries, SHA-256 digests,
    text sample vectors, quick-add vectors, repeat-date vectors, and focus-timer vectors
    matching the web app.

Standard library only.
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import hashlib
import json
import math
import pathlib
import re
import struct
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_APPS_DIR = REPO_ROOT / "sources" / "apps"
FOCUS_DEFAULT_MIN = 25

STATUSES = ("pending", "completed", "not_applicable", "failed")
PRIOS = ("low", "medium", "high")
PRIO_CODE = {"low": 0, "medium": 1, "high": 2}
PURPOSES = ("standard", "pause_point", "verification_step", "information_only")
DAYNAMES = ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")

# Entry flag bitmask
FLAG_CRITICAL = 1 << 0
FLAG_PAUSE_POINT = 1 << 1
FLAG_HAS_SUBITEMS = 1 << 2
FLAG_IS_SUBITEM = 1 << 3

# Binary index layout (little-endian), matching export_pmquiz.py:
# Header (16 bytes): magic(4s) version(H) flags(H) record_count(I) data_version(I)
# Entry  (16 bytes): offset(I) length(I) tid_hash(I) template_idx(B) priority_code(B) entry_flags(H)
IDX_MAGIC = b"TTDX"
IDX_VERSION = 1
IDX_HEADER_STRUCT = struct.Struct("<4sHHII")
IDX_ENTRY_STRUCT = struct.Struct("<IIIBBH")


def find_tickletodo_source(apps_dir: pathlib.Path | None = None) -> pathlib.Path:
    """Locate the canonical TickleTodo HTML source file."""
    search_dir = pathlib.Path(apps_dir) if apps_dir is not None else DEFAULT_APPS_DIR
    matches = sorted(search_dir.glob("APPS-LIFE-TickleTodo-v*.html"))
    if not matches:
        raise FileNotFoundError(f"No TickleTodo source found in {search_dir}")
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


def _parse_iso(s: str) -> dt.date | None:
    if not isinstance(s, str):
        return None
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _add_months(base: dt.date, months: int, day: int | None = None) -> dt.date:
    total_months = (base.year * 12 + (base.month - 1)) + months
    year, month_zero = divmod(total_months, 12)
    month = month_zero + 1
    last_day = calendar.monthrange(year, month)[1]
    target_day = min(day if day else base.day, last_day)
    return dt.date(year, month, target_day)


def next_due(due: str, repeat: str, today: str, day: int | None = None) -> str:
    """Compute next due date for a repeating task, matching web ``nextDue()``."""
    t = _parse_iso(today)
    if t is None:
        raise ValueError(f"Invalid today ISO date: {today!r}")
    base = _parse_iso(due) or t

    def step(n: int) -> dt.date:
        if repeat == "daily":
            return base + dt.timedelta(days=n)
        if repeat == "weekly":
            return base + dt.timedelta(days=7 * n)
        return _add_months(base, n, day)

    n = 1
    nxt = step(n)
    while nxt <= t and n < 60000:
        n += 1
        nxt = step(n)
    if nxt <= t:
        if repeat == "daily":
            nxt = t + dt.timedelta(days=1)
        elif repeat == "weekly":
            nxt = t + dt.timedelta(days=7)
        else:
            nxt = _add_months(t, 1, day)
    return nxt.isoformat()


def parse_quick_add(raw: str, today: str) -> dict[str, Any]:
    """Parse a single-line quick-add task string, matching web ``parseQuickAdd()``."""
    out: dict[str, Any] = {
        "text": "",
        "tags": [],
        "priority": "medium",
        "dueDate": "",
        "section": "",
        "repeat": "",
    }
    s = " " + str(raw).strip() + " "

    def _rep_sub(match: re.Match[str]) -> str:
        unit = match.group(1).lower()
        out["repeat"] = {"day": "daily", "week": "weekly", "month": "monthly"}[unit]
        return " "

    s = re.sub(r"\severy\s+(day|week|month)(?=\s)", _rep_sub, s, count=1, flags=re.IGNORECASE)
    t = _parse_iso(today)
    if t is None:
        raise ValueError(f"Invalid today ISO date: {today!r}")
    # JS getDay(): Sunday=0..Saturday=6; Python weekday(): Monday=0..Sunday=6
    js_day = (t.weekday() + 1) % 7
    keep: list[str] = []

    for tok in [p for p in s.strip().split() if p]:
        low = tok.lower()
        m_tag = re.fullmatch(r"#([\w-]+)", tok)
        if m_tag:
            if m_tag.group(1) not in out["tags"]:
                out["tags"].append(m_tag.group(1))
            continue
        if low in ("!high", "!low", "!medium"):
            out["priority"] = low[1:]
            continue
        m_sec = re.fullmatch(r"@(\S+)", tok)
        if m_sec:
            out["section"] = m_sec.group(1).replace("_", " ")
            continue
        if not out["dueDate"]:
            if low == "today":
                out["dueDate"] = t.isoformat()
                continue
            if low in ("tomorrow", "tmrw"):
                out["dueDate"] = (t + dt.timedelta(days=1)).isoformat()
                continue
            if low in DAYNAMES:
                di = DAYNAMES.index(low)
                delta = ((di - js_day + 7) % 7) or 7
                out["dueDate"] = (t + dt.timedelta(days=delta)).isoformat()
                continue
            m_rel = re.fullmatch(r"\+(\d{1,3})([dw])", low)
            if m_rel:
                mult = 7 if m_rel.group(2) == "w" else 1
                out["dueDate"] = (t + dt.timedelta(days=int(m_rel.group(1)) * mult)).isoformat()
                continue
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", tok) and _parse_iso(tok) is not None:
                out["dueDate"] = tok
                continue
        keep.append(tok)

    out["text"] = " ".join(keep)
    return out


def fmt_focus(sec: int | float) -> str:
    """Format accumulated focus seconds, matching web ``fmtFocus()``."""
    if not (sec > 0):
        return ""
    m = int(math.floor(sec / 60.0 + 0.5))
    if m < 1:
        return "under 1 min"
    if m >= 60:
        return f"{m // 60} h {m % 60} min"
    return f"{m} min"


def fmt_clock(ms: int | float) -> str:
    """Format countdown timer milliseconds, matching web ``fmtClock()``."""
    s = max(0, int(math.ceil(ms / 1000.0)))
    h = s // 3600
    m = (s % 3600) // 60
    r = s % 60
    return f"{h}:{m:02d}:{r:02d}" if h else f"{m}:{r:02d}"


def _walk_items(
    items: list[dict[str, Any]],
    tpl_idx: int,
    tpl_id: str,
    tpl_name: str,
    checklist_name: str,
    parent_id: str | None = None,
    parent_section: str = "",
    depth: int = 0,
) -> list[tuple[str, int, int, int, dict[str, Any]]]:
    out: list[tuple[str, int, int, int, dict[str, Any]]] = []
    for item in items:
        item_id = str(item.get("id") or "").strip()
        text = str(item.get("text") or "").strip()
        if not item_id or not text:
            raise ValueError(f"Invalid task item in template {tpl_id}: missing id or text")

        status = item.get("status", "pending")
        if status not in STATUSES:
            status = "pending"
        priority = item.get("priority", "medium")
        if priority not in PRIOS:
            priority = "medium"
        purpose = item.get("purpose", "standard")
        if purpose not in PURPOSES:
            purpose = "standard"

        section = str(item.get("section") or "").strip() or parent_section
        tags = [str(t).strip() for t in (item.get("tags") or []) if str(t).strip()]
        is_critical = bool(item.get("isCritical", False))
        is_pause = bool(item.get("isPausePoint", False))
        due_date = str(item.get("dueDate") or "").strip()
        notes = str(item.get("notes") or "").strip()
        sub_items = item.get("subItems") if isinstance(item.get("subItems"), list) else []

        tid = f"{tpl_id}:{item_id}"
        h_hex = fnv1a_32(tid)
        flags = (
            (FLAG_CRITICAL if is_critical else 0)
            | (FLAG_PAUSE_POINT if is_pause else 0)
            | (FLAG_HAS_SUBITEMS if sub_items else 0)
            | (FLAG_IS_SUBITEM if depth > 0 else 0)
        )
        rec: dict[str, Any] = {
            "tid": tid,
            "templateId": tpl_id,
            "templateName": tpl_name,
            "checklistName": checklist_name,
            "id": item_id,
            "parentId": parent_id,
            "depth": depth,
            "text": text,
            "status": status,
            "priority": priority,
            "section": section,
            "tags": tags,
            "isCritical": is_critical,
            "isPausePoint": is_pause,
            "purpose": purpose,
            "dueDate": due_date,
            "notes": notes,
            "subItemCount": len(sub_items),
        }
        out.append((h_hex, tpl_idx, PRIO_CODE[priority], flags, rec))

        if sub_items:
            out.extend(
                _walk_items(
                    sub_items,
                    tpl_idx=tpl_idx,
                    tpl_id=tpl_id,
                    tpl_name=tpl_name,
                    checklist_name=checklist_name,
                    parent_id=item_id,
                    parent_section=section,
                    depth=depth + 1,
                )
            )
    return out


def parse_tickletodo_source(source_path: pathlib.Path | None = None) -> dict[str, Any]:
    """Extract metadata, ordered templates, and validated tasks from the web HTML."""
    src = pathlib.Path(source_path) if source_path is not None else find_tickletodo_source()
    html = src.read_text(encoding="utf-8")

    match = re.search(
        r'<script\s+id="dd-bundled-checklists"\s+type="application/json">(.*?)</script>',
        html,
        re.S,
    )
    if not match:
        raise ValueError(f"Missing embedded dd-bundled-checklists JSON block in {src.name}")

    content = json.loads(match.group(1))
    templates_list = content.get("templates")
    if not isinstance(templates_list, list) or not templates_list:
        raise ValueError(f"Embedded dd-bundled-checklists has no templates in {src.name}")

    templates_meta: list[dict[str, Any]] = []
    records: list[tuple[str, int, int, int, dict[str, Any]]] = []

    for tpl_idx, tpl_entry in enumerate(templates_list, start=1):
        tpl_id = str(tpl_entry.get("id") or "").strip()
        tpl_name = str(tpl_entry.get("name") or "").strip()
        if not tpl_id or tpl_id not in content:
            raise KeyError(f"Template {tpl_id!r} missing from embedded checklists")
        tpl_obj = content[tpl_id]
        items = tpl_obj.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError(f"Template {tpl_id!r} has no items")

        checklist_name = str(tpl_obj.get("checklistName") or tpl_name).strip()
        start_index = len(records)
        walked = _walk_items(
            items,
            tpl_idx=tpl_idx,
            tpl_id=tpl_id,
            tpl_name=tpl_name,
            checklist_name=checklist_name,
        )
        records.extend(walked)
        sub_count = sum(1 for _, _, _, _, r in walked if r["depth"] > 0)

        templates_meta.append(
            {
                "templateIndex": tpl_idx,
                "id": tpl_id,
                "name": tpl_name,
                "checklistName": checklist_name,
                "startIndex": start_index,
                "count": len(walked),
                "topLevelCount": len(items),
                "subItemCount": sub_count,
            }
        )

    return {
        "sourceFile": src.name,
        "dataVersion": int(content.get("dataVersion", 1)),
        "date": str(content.get("date", "")),
        "templates": templates_meta,
        "records": records,
    }


def _build_quick_add_vectors() -> list[dict[str, Any]]:
    today = "2026-10-31"
    samples = [
        ("full_syntax", "Pay rent !high @Home #bills #monthly every month 2026-11-01"),
        ("relative_days", "Call dentist +3d !low #health"),
        ("weekday_and_drawer", "Prep slides monday @Work_Review every week"),
        ("tomorrow_shorthand", "Buy milk tmrw #groceries"),
    ]
    return [
        {
            "case": case,
            "input": raw,
            "today": today,
            "expected": parse_quick_add(raw, today),
        }
        for case, raw in samples
    ]


def _build_repeat_vectors() -> list[dict[str, Any]]:
    cases = [
        ("daily_advance", "2026-10-30", "daily", "2026-10-31", None),
        ("weekly_catchup", "2026-10-10", "weekly", "2026-10-31", None),
        ("monthly_31_to_feb", "2026-01-31", "monthly", "2026-01-31", 31),
        ("monthly_feb_back_to_31", "2026-02-28", "monthly", "2026-02-28", 31),
    ]
    return [
        {
            "case": case,
            "due": due,
            "repeat": rep,
            "today": today,
            "day": day,
            "expectedNextDue": next_due(due, rep, today, day),
        }
        for case, due, rep, today, day in cases
    ]


def _build_focus_timer_vectors() -> list[dict[str, Any]]:
    clock_cases = [
        ("default_25m", FOCUS_DEFAULT_MIN * 60 * 1000),
        ("subsecond_ceil", 1500),
        ("zero_done", 0),
        ("over_one_hour", 3665000),
    ]
    focus_cases = [
        ("zero", 0),
        ("under_min", 20),
        ("standard_25m", 1500),
        ("ninety_min", 5400),
    ]
    return [
        {
            "kind": "clock",
            "case": case,
            "ms": ms,
            "expected": fmt_clock(ms),
        }
        for case, ms in clock_cases
    ] + [
        {
            "kind": "focusSummary",
            "case": case,
            "seconds": sec,
            "expected": fmt_focus(sec),
        }
        for case, sec in focus_cases
    ]


def export_tickletodo(
    out_dir: pathlib.Path | str,
    source_path: pathlib.Path | str | None = None,
) -> dict[str, Any]:
    """Export TickleTodo checklists into microSD-streamable ``tickletodo.idx``,
    ``tickletodo.dat``, and ``tickletodo_parity.json`` parity vectors.
    """
    target = pathlib.Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    parsed = parse_tickletodo_source(pathlib.Path(source_path) if source_path is not None else None)
    records = parsed["records"]
    count = len(records)

    idx_path = target / "tickletodo.idx"
    dat_path = target / "tickletodo.dat"
    parity_path = target / "tickletodo_parity.json"

    idx_entries = bytearray()
    offset = 0
    max_record_bytes = 0
    task_keys = []

    with dat_path.open("wb") as dat_fp:
        for i, (h_hex, tpl_idx, prio_code, entry_flags, rec) in enumerate(records):
            line = (json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
            length = len(line)
            dat_fp.write(line)

            idx_entries.extend(
                IDX_ENTRY_STRUCT.pack(
                    offset,
                    length,
                    int(h_hex, 16),
                    tpl_idx,
                    prio_code,
                    entry_flags,
                )
            )
            task_keys.append(
                {
                    "index": i,
                    "tid": rec["tid"],
                    "templateId": rec["templateId"],
                    "id": rec["id"],
                    "parentId": rec["parentId"],
                    "depth": rec["depth"],
                    "priority": rec["priority"],
                    "status": rec["status"],
                    "isCritical": rec["isCritical"],
                }
            )
            if length > max_record_bytes:
                max_record_bytes = length
            offset += length

    header = IDX_HEADER_STRUCT.pack(IDX_MAGIC, IDX_VERSION, 0, count, parsed["dataVersion"])
    idx_bytes = header + bytes(idx_entries)
    idx_path.write_bytes(idx_bytes)

    dat_sha256 = hashlib.sha256(dat_path.read_bytes()).hexdigest()
    idx_sha256 = hashlib.sha256(idx_bytes).hexdigest()

    # Sample full-text parity vectors: first, middle, and last task from each template
    vectors = []
    seen_indices: set[int] = set()
    for tpl in parsed["templates"]:
        s = tpl["startIndex"]
        c = tpl["count"]
        for idx in (s, s + c // 2, s + c - 1):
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
        "focusDefaultMin": FOCUS_DEFAULT_MIN,
        "templates": parsed["templates"],
        "taskKeys": task_keys,
        "vectors": vectors,
        "quickAddVectors": _build_quick_add_vectors(),
        "repeatVectors": _build_repeat_vectors(),
        "focusTimerVectors": _build_focus_timer_vectors(),
    }
    parity_path.write_text(
        json.dumps(parity_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "count": count,
        "dataVersion": parsed["dataVersion"],
        "templates": len(parsed["templates"]),
        "maxRecordBytes": max_record_bytes,
        "idxSha256": idx_sha256,
        "datSha256": dat_sha256,
        "idxPath": str(idx_path),
        "datPath": str(dat_path),
        "parityPath": str(parity_path),
    }


def read_indexed_record(out_dir: pathlib.Path | str, index: int) -> dict[str, Any]:
    """Perform an O(1) seek read of a single task record from ``tickletodo.idx`` + ``tickletodo.dat``."""
    base = pathlib.Path(out_dir)
    idx_path = base / "tickletodo.idx"
    dat_path = base / "tickletodo.dat"

    with idx_path.open("rb") as idx_fp:
        header_raw = idx_fp.read(IDX_HEADER_STRUCT.size)
        if len(header_raw) != IDX_HEADER_STRUCT.size:
            raise ValueError("Truncated tickletodo.idx header")
        magic, version, _, record_count, _ = IDX_HEADER_STRUCT.unpack(header_raw)
        if magic != IDX_MAGIC or version != IDX_VERSION:
            raise ValueError(f"Unsupported tickletodo.idx format: magic={magic!r} version={version}")
        if index < 0 or index >= record_count:
            raise IndexError(f"Record index {index} out of range (0..{record_count - 1})")

        idx_fp.seek(IDX_HEADER_STRUCT.size + index * IDX_ENTRY_STRUCT.size)
        entry_raw = idx_fp.read(IDX_ENTRY_STRUCT.size)
        offset, length, _, _, _, _ = IDX_ENTRY_STRUCT.unpack(entry_raw)

    with dat_path.open("rb") as dat_fp:
        dat_fp.seek(offset)
        payload = dat_fp.read(length)
        if len(payload) != length:
            raise ValueError(f"Truncated record {index} in tickletodo.dat")

    return json.loads(payload.decode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export TickleTodo checklists for microSD streaming.")
    parser.add_argument("--out", required=True, help="Output directory for tickletodo.idx, tickletodo.dat, and parity JSON.")
    parser.add_argument("--source", default=None, help="Optional path to APPS-LIFE-TickleTodo-v*.html.")
    args = parser.parse_args(argv)
    summary = export_tickletodo(args.out, args.source)
    print(
        "tickletodo export: OK (%d tasks across %d templates; max record %d bytes)"
        % (summary["count"], summary["templates"], summary["maxRecordBytes"])
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
