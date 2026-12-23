"""Canonical ProjectPopQuiz content exporter for ESP32-C3 X3/X4 microSD streaming.

Parses the embedded question bank in ``sources/apps/APPS-WORK-ProjectPopQuiz-v*.html``
and emits:
  - ``pmquiz.idx``: fixed-offset binary index (16-byte header + N x 16-byte entries)
    for O(1) microSD seeks without loading the bank into RAM (ND-04).
  - ``pmquiz.dat``: compact UTF-8 JSONL question records addressed by ``pmquiz.idx``.
  - ``pmquiz_parity.json``: canonical question IDs, answer keys, text sample vectors,
    scoring vectors, and FSRS-5 scheduling parity vectors matching the web app.

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import struct
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_APPS_DIR = REPO_ROOT / "sources" / "apps"
DEFAULT_QUESTION_TIME = 60

PMQ_DOMAINS = (
    "Stakeholder",
    "Team",
    "Development approach and life cycle",
    "Planning",
    "Project work",
    "Delivery",
    "Measurement",
    "Uncertainty",
)

# Binary index layout (little-endian):
# Header (16 bytes): magic(4s) version(H) flags(H) record_count(I) data_version(I)
# Entry  (16 bytes): offset(I) length(I) qid_hash(I) domain(B) correct_answer(B) time_sec(H)
IDX_MAGIC = b"PMQX"
IDX_VERSION = 1
IDX_HEADER_STRUCT = struct.Struct("<4sHHII")
IDX_ENTRY_STRUCT = struct.Struct("<IIIBBH")

# FSRS-5 default parameters identical to PMQ_FSRS in ProjectPopQuiz
FSRS_W = (
    0.40255, 1.18385, 3.173, 15.69105, 7.1949, 0.5345, 1.4604, 0.0046,
    1.54575, 0.1192, 1.01925, 1.9395, 0.11, 0.29605, 2.2698, 0.2315,
    2.9898, 0.51655, 0.6621,
)
FSRS_DECAY = -0.5
FSRS_FACTOR = 19.0 / 81.0
FSRS_RETENTION = 0.9
FSRS_DAY_MS = 86_400_000


def find_pmquiz_source(apps_dir: pathlib.Path | None = None) -> pathlib.Path:
    """Locate the canonical ProjectPopQuiz HTML source file."""
    search_dir = pathlib.Path(apps_dir) if apps_dir is not None else DEFAULT_APPS_DIR
    matches = sorted(search_dir.glob("APPS-WORK-ProjectPopQuiz-v*.html"))
    if not matches:
        raise FileNotFoundError(f"No ProjectPopQuiz source found in {search_dir}")
    return matches[-1]


def pmq_hash(text: str) -> str:
    """32-bit FNV-1a over UTF-16 code units, matching web ``pmqHash()``."""
    raw = str(text).encode("utf-16-le")
    h = 0x811C9DC5
    for i in range(0, len(raw), 2):
        code_unit = raw[i] | (raw[i + 1] << 8)
        h ^= code_unit
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def pmq_qid(domain: int, question_text: str) -> str:
    """Canonical question ID ``<domain>:<fnv1a32>``, matching web ``pmqQid()``."""
    return f"{domain}:{pmq_hash(question_text)}"


def _js_round(value: float) -> int:
    """Match JavaScript ``Math.round`` for non-negative values."""
    return int(math.floor(value + 0.5))


def _fsrs_clamp_d(d: float) -> float:
    return min(10.0, max(1.0, d))


def _fsrs_d0(g: int) -> float:
    return FSRS_W[4] - math.exp(FSRS_W[5] * (g - 1)) + 1.0


def _fsrs_retrievability(elapsed_days: float, stability: float) -> float:
    return math.pow(1.0 + FSRS_FACTOR * elapsed_days / stability, FSRS_DECAY)


def _fsrs_interval_days(stability: float) -> int:
    raw = stability / FSRS_FACTOR * (math.pow(FSRS_RETENTION, 1.0 / FSRS_DECAY) - 1.0)
    return min(36500, max(1, _js_round(raw)))


def fsrs_replay(events: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Replay rated review events using the exact ProjectPopQuiz FSRS-5 algorithm."""
    rated = [
        (e, idx)
        for idx, e in enumerate(events or [])
        if isinstance(e, dict) and isinstance(e.get("r"), int) and 1 <= e["r"] <= 4
    ]
    rated.sort(key=lambda item: (item[0]["t"], item[0]["q"], item[0]["r"], item[1]))

    cards: dict[str, dict[str, Any]] = {}
    for ev, _ in rated:
        q = ev["q"]
        g = ev["r"]
        t = ev["t"]
        prev = cards.get(q)
        if prev is None:
            s = FSRS_W[g - 1]
            d = _fsrs_clamp_d(_fsrs_d0(g))
            reps = 1
            lapses = 1 if g == 1 else 0
        else:
            el = max(0.0, (t - prev["last"]) / FSRS_DAY_MS)
            r = _fsrs_retrievability(el, prev["s"])
            dp = prev["d"] + (-FSRS_W[6] * (g - 3)) * (10.0 - prev["d"]) / 9.0
            d = _fsrs_clamp_d(FSRS_W[7] * _fsrs_d0(4) + (1.0 - FSRS_W[7]) * dp)
            if el < 1.0:
                sn = prev["s"] * math.exp(FSRS_W[17] * (g - 3 + FSRS_W[18]))
            elif g == 1:
                sn = (
                    FSRS_W[11]
                    * math.pow(prev["d"], -FSRS_W[12])
                    * (math.pow(prev["s"] + 1.0, FSRS_W[13]) - 1.0)
                    * math.exp(FSRS_W[14] * (1.0 - r))
                )
            else:
                hard_mult = FSRS_W[15] if g == 2 else 1.0
                easy_mult = FSRS_W[16] if g == 4 else 1.0
                sn = prev["s"] * (
                    math.exp(FSRS_W[8])
                    * (11.0 - prev["d"])
                    * math.pow(prev["s"], -FSRS_W[9])
                    * (math.exp(FSRS_W[10] * (1.0 - r)) - 1.0)
                    * hard_mult
                    * easy_mult
                    + 1.0
                )
            s = max(0.01, sn)
            reps = prev["reps"] + 1
            lapses = prev["lapses"] + (1 if g == 1 else 0)

        ivl = _fsrs_interval_days(s)
        cards[q] = {
            "q": q,
            "s": round(s, 6),
            "d": round(d, 6),
            "last": t,
            "reps": reps,
            "lapses": lapses,
            "intervalDays": ivl,
            "due": t + ivl * FSRS_DAY_MS,
        }
    return cards


def parse_pmquiz_source(source_path: pathlib.Path | None = None) -> dict[str, Any]:
    """Extract metadata, ordered banks, and validated questions from the web HTML."""
    src = pathlib.Path(source_path) if source_path is not None else find_pmquiz_source()
    html = src.read_text(encoding="utf-8")

    banks_match = re.search(
        r'<script\s+id="pmq-banks"\s+type="application/json">(.*?)</script>',
        html,
        re.S,
    )
    if not banks_match:
        raise ValueError(f"Missing embedded pmq-banks JSON block in {src.name}")

    content = json.loads(banks_match.group(1))
    embedded_banks = content.get("banks")
    if not isinstance(embedded_banks, dict) or not embedded_banks:
        raise ValueError(f"Embedded pmq-banks block has no banks in {src.name}")

    bank_urls = re.findall(r'url:\s*"(QuestionBanks/[^"]+\.json)"', html)
    if not bank_urls:
        bank_urls = sorted(embedded_banks.keys())

    domains_meta = []
    records = []
    for dom_idx, bank_url in enumerate(bank_urls, start=1):
        if bank_url not in embedded_banks:
            raise KeyError(f"Configured bank {bank_url} missing from embedded banks")
        raw_bank = embedded_banks[bank_url]
        bank_obj = json.loads(raw_bank) if isinstance(raw_bank, str) else raw_bank
        questions = bank_obj.get("questions")
        if not isinstance(questions, list) or not questions:
            raise ValueError(f"Bank {bank_url} has no questions")

        dom_name = PMQ_DOMAINS[dom_idx - 1] if dom_idx <= len(PMQ_DOMAINS) else f"Domain {dom_idx}"
        start_index = len(records)
        for q in questions:
            q_text = q.get("questionText")
            choices = q.get("choices")
            correct = q.get("correctAnswer")
            explanation = q.get("explanation")
            time_sec = int(q.get("time", DEFAULT_QUESTION_TIME))

            if not isinstance(q_text, str) or not q_text.strip():
                raise ValueError(f"Invalid questionText in {bank_url}")
            if not isinstance(choices, list) or len(choices) < 2:
                raise ValueError(f"Invalid choices in {bank_url}")
            if not isinstance(correct, int) or not (0 <= correct < len(choices)):
                raise ValueError(f"Invalid correctAnswer in {bank_url}")
            if not isinstance(explanation, str) or not explanation.strip():
                raise ValueError(f"Invalid explanation in {bank_url}")

            h_hex = pmq_hash(q_text)
            rec: dict[str, Any] = {
                "qid": f"{dom_idx}:{h_hex}",
                "domain": dom_idx,
                "bank": bank_url,
                "questionText": q_text,
                "choices": choices,
                "correctAnswer": correct,
                "explanation": explanation,
                "time": time_sec,
            }
            if isinstance(q.get("optionExplanations"), list):
                rec["optionExplanations"] = q["optionExplanations"]
            records.append((h_hex, rec))

        domains_meta.append(
            {
                "domain": dom_idx,
                "name": dom_name,
                "bankUrl": bank_url,
                "topic": bank_obj.get("topic", ""),
                "startIndex": start_index,
                "count": len(questions),
            }
        )

    return {
        "sourceFile": src.name,
        "dataVersion": int(content.get("dataVersion", 1)),
        "date": str(content.get("date", "")),
        "domains": domains_meta,
        "records": records,
    }


def _build_scoring_vectors(records: list[tuple[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    """Deterministic scoring test vectors matching web exam/study marking rules."""
    first = records[0][1]
    wrong_choice = (first["correctAnswer"] + 1) % len(first["choices"])
    return [
        {
            "case": "correct_choice",
            "qid": first["qid"],
            "selectedChoice": first["correctAnswer"],
            "timedOut": False,
            "skipped": False,
            "expectedOk": 1,
            "expectedDefaultRatingIfScheduled": 3,
        },
        {
            "case": "incorrect_choice",
            "qid": first["qid"],
            "selectedChoice": wrong_choice,
            "timedOut": False,
            "skipped": False,
            "expectedOk": 0,
            "expectedDefaultRating": 1,
        },
        {
            "case": "timeout_counts_wrong",
            "qid": first["qid"],
            "selectedChoice": None,
            "timedOut": True,
            "skipped": False,
            "expectedOk": 0,
            "expectedDefaultRating": 1,
        },
        {
            "case": "skipped_counts_wrong",
            "qid": first["qid"],
            "selectedChoice": None,
            "timedOut": False,
            "skipped": True,
            "expectedOk": 0,
            "expectedDefaultRating": 1,
        },
    ]


def _build_fsrs_vectors(records: list[tuple[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    """Deterministic FSRS-5 replay vectors matching web PMQ_FSRS."""
    q0 = records[0][1]
    q1 = records[-1][1]
    t0 = 1_700_000_000_000
    sequences = [
        {
            "case": "good_then_good_day3",
            "events": [
                {"q": q0["qid"], "d": q0["domain"], "t": t0, "r": 3},
                {"q": q0["qid"], "d": q0["domain"], "t": t0 + 3 * FSRS_DAY_MS, "r": 3},
            ],
        },
        {
            "case": "again_then_hard_day1",
            "events": [
                {"q": q1["qid"], "d": q1["domain"], "t": t0, "r": 1},
                {"q": q1["qid"], "d": q1["domain"], "t": t0 + FSRS_DAY_MS, "r": 2},
            ],
        },
    ]
    out = []
    for seq in sequences:
        out.append(
            {
                "case": seq["case"],
                "events": seq["events"],
                "expectedCards": fsrs_replay(seq["events"]),
            }
        )
    return out


def export_pmquiz(
    out_dir: pathlib.Path | str,
    source_path: pathlib.Path | str | None = None,
) -> dict[str, Any]:
    """Export ProjectPopQuiz into microSD-streamable ``pmquiz.idx``, ``pmquiz.dat``,
    and ``pmquiz_parity.json`` parity vectors.
    """
    target = pathlib.Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    parsed = parse_pmquiz_source(pathlib.Path(source_path) if source_path is not None else None)
    records = parsed["records"]
    count = len(records)

    idx_path = target / "pmquiz.idx"
    dat_path = target / "pmquiz.dat"
    parity_path = target / "pmquiz_parity.json"

    idx_entries = bytearray()
    offset = 0
    max_record_bytes = 0
    question_keys = []

    with dat_path.open("wb") as dat_fp:
        for i, (h_hex, rec) in enumerate(records):
            line = (json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
            length = len(line)
            dat_fp.write(line)

            idx_entries.extend(
                IDX_ENTRY_STRUCT.pack(
                    offset,
                    length,
                    int(h_hex, 16),
                    rec["domain"],
                    rec["correctAnswer"],
                    rec["time"],
                )
            )
            question_keys.append(
                {
                    "index": i,
                    "qid": rec["qid"],
                    "domain": rec["domain"],
                    "correctAnswer": rec["correctAnswer"],
                    "choiceCount": len(rec["choices"]),
                    "time": rec["time"],
                }
            )
            if length > max_record_bytes:
                max_record_bytes = length
            offset += length

    header = IDX_HEADER_STRUCT.pack(IDX_MAGIC, IDX_VERSION, 0, count, parsed["dataVersion"])
    idx_path.write_bytes(header + bytes(idx_entries))

    # Sample full-text parity vectors: first, middle, and last question from each domain
    vectors = []
    seen_indices: set[int] = set()
    for dom in parsed["domains"]:
        s = dom["startIndex"]
        c = dom["count"]
        for idx in (s, s + c // 2, s + c - 1):
            if idx not in seen_indices:
                seen_indices.add(idx)
                _, rec = records[idx]
                vectors.append({"index": idx, **rec})

    parity_payload = {
        "schemaVersion": 1,
        "sourceFile": parsed["sourceFile"],
        "dataVersion": parsed["dataVersion"],
        "date": parsed["date"],
        "count": count,
        "maxRecordBytes": max_record_bytes,
        "domains": parsed["domains"],
        "questionKeys": question_keys,
        "vectors": vectors,
        "scoringVectors": _build_scoring_vectors(records),
        "fsrsVectors": _build_fsrs_vectors(records),
    }
    parity_path.write_text(
        json.dumps(parity_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "count": count,
        "dataVersion": parsed["dataVersion"],
        "domains": len(parsed["domains"]),
        "maxRecordBytes": max_record_bytes,
        "idxPath": str(idx_path),
        "datPath": str(dat_path),
        "parityPath": str(parity_path),
    }


def read_indexed_record(out_dir: pathlib.Path | str, index: int) -> dict[str, Any]:
    """Perform an O(1) seek read of a single question record from ``pmquiz.idx`` + ``pmquiz.dat``."""
    base = pathlib.Path(out_dir)
    idx_path = base / "pmquiz.idx"
    dat_path = base / "pmquiz.dat"

    with idx_path.open("rb") as idx_fp:
        header_raw = idx_fp.read(IDX_HEADER_STRUCT.size)
        if len(header_raw) != IDX_HEADER_STRUCT.size:
            raise ValueError("Truncated pmquiz.idx header")
        magic, version, _, record_count, _ = IDX_HEADER_STRUCT.unpack(header_raw)
        if magic != IDX_MAGIC or version != IDX_VERSION:
            raise ValueError(f"Unsupported pmquiz.idx format: magic={magic!r} version={version}")
        if index < 0 or index >= record_count:
            raise IndexError(f"Record index {index} out of range (0..{record_count - 1})")

        idx_fp.seek(IDX_HEADER_STRUCT.size + index * IDX_ENTRY_STRUCT.size)
        entry_raw = idx_fp.read(IDX_ENTRY_STRUCT.size)
        offset, length, _, _, _, _ = IDX_ENTRY_STRUCT.unpack(entry_raw)

    with dat_path.open("rb") as dat_fp:
        dat_fp.seek(offset)
        payload = dat_fp.read(length)
        if len(payload) != length:
            raise ValueError(f"Truncated record {index} in pmquiz.dat")

    return json.loads(payload.decode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export ProjectPopQuiz question bank for microSD streaming.")
    parser.add_argument("--out", required=True, help="Output directory for pmquiz.idx, pmquiz.dat, and parity JSON.")
    parser.add_argument("--source", default=None, help="Optional path to APPS-WORK-ProjectPopQuiz-v*.html.")
    args = parser.parse_args(argv)
    summary = export_pmquiz(args.out, args.source)
    print(
        "pmquiz export: OK (%d questions across %d domains; max record %d bytes)"
        % (summary["count"], summary["domains"], summary["maxRecordBytes"])
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
