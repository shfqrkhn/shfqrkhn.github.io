"""Export BalanceBuddy / TrialTrek Accounting Reader into microSD-streamable indexed format.

Produces:
  - balancebuddy.idx  (16-byte header 'BBDX' + 16-byte fixed offset entries per chapter)
  - balancebuddy.dat  (compact UTF-8 JSONL chapter records, bounded for <32 KiB RAM devices)
  - balancebuddy_parity.json (chapter IDs, titles, question counts, and SHA-256 digests)
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import struct
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MAGIC = b"BBDX"
VERSION = 1


class _KdBaseExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._in_base = False
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "template" and dict(attrs).get("data-kd") == "base":
            self._in_base = True

    def handle_endtag(self, tag: str) -> None:
        if self._in_base and tag.lower() == "template":
            self._in_base = False

    def handle_data(self, data: str) -> None:
        if self._in_base:
            self._chunks.append(data)

    def payload(self) -> str:
        return "".join(self._chunks).strip()


def find_source_html(repo_root: Path = REPO_ROOT) -> Path:
    patterns = [
        str(repo_root / "sources" / "apps" / "APPS-EDUC-BalanceBuddy-v*.html"),
        str(repo_root / "sources" / "apps" / "APPS-EDUC-TrialTrek-v*.html"),
    ]
    for pat in patterns:
        matches = sorted(glob.glob(pat))
        if matches:
            return Path(matches[-1])
    raise FileNotFoundError("BalanceBuddy/TrialTrek source HTML not found under sources/apps/")


def parse_chapters(html_text: str) -> list[dict]:
    ext = _KdBaseExtractor()
    ext.feed(html_text)
    raw = ext.payload()
    if not raw:
        raise ValueError("KD base template not found in BalanceBuddy source HTML")
    data = json.loads(raw)
    chapters = []
    for lv in data.get("levels") or []:
        lv_id = str(lv.get("id") or "")
        lv_name = str(lv.get("name") or "")
        for ch in lv.get("chapters") or []:
            chapters.append((lv_id, lv_name, ch))
    records = []
    for idx, (lv_id, lv_name, ch) in enumerate(chapters):
        cid = str(ch.get("id") or f"ch-{idx + 1}")
        title = str(ch.get("title") or "").strip()
        summary = str(ch.get("summary") or ch.get("oneLine") or ch.get("take") or "").strip()
        qs = ch.get("questions") or ch.get("quiz") or ch.get("check") or []
        records.append({
            "index": idx,
            "level_id": lv_id,
            "level_name": lv_name,
            "id": cid,
            "title": title,
            "summary": summary,
            "question_count": len(qs) if isinstance(qs, list) else 0,
        })
    return records


def export_balancebuddy(out_dir: Path, repo_root: Path = REPO_ROOT) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    src = find_source_html(repo_root)
    html_text = src.read_text(encoding="utf-8")
    records = parse_chapters(html_text)

    dat_path = out_dir / "balancebuddy.dat"
    idx_path = out_dir / "balancebuddy.idx"
    parity_path = out_dir / "balancebuddy_parity.json"

    offsets = []
    max_rec_bytes = 0
    with dat_path.open("wb") as df:
        for rec in records:
            line = (json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
            off = df.tell()
            df.write(line)
            offsets.append((off, len(line)))
            if len(line) > max_rec_bytes:
                max_rec_bytes = len(line)

    with idx_path.open("wb") as ixf:
        ixf.write(struct.pack("<4sIII", MAGIC, VERSION, len(records), max_rec_bytes))
        for off, length in offsets:
            ixf.write(struct.pack("<QQ", off, length))

    parity = {
        "source": src.name,
        "count": len(records),
        "max_record_bytes": max_rec_bytes,
        "dat_sha256": hashlib.sha256(dat_path.read_bytes()).hexdigest(),
        "chapter_ids": [r["id"] for r in records],
    }
    parity_path.write_text(json.dumps(parity, indent=2) + "\n", encoding="utf-8")
    return parity


def read_record_at(out_dir: Path, index: int) -> dict:
    out_dir = Path(out_dir)
    idx_bytes = (out_dir / "balancebuddy.idx").read_bytes()
    magic, version, count, _max_b = struct.unpack_from("<4sIII", idx_bytes, 0)
    if magic != MAGIC or version != VERSION:
        raise ValueError("Invalid balancebuddy.idx header")
    if index < 0 or index >= count:
        raise IndexError(f"Index {index} out of range (0..{count - 1})")
    off, length = struct.unpack_from("<QQ", idx_bytes, 16 + index * 16)
    with (out_dir / "balancebuddy.dat").open("rb") as df:
        df.seek(off)
        raw = df.read(length)
    return json.loads(raw.decode("utf-8"))


if __name__ == "__main__":
    import sys
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "native" / "out" / "balancebuddy"
    info = export_balancebuddy(target)
    print(json.dumps(info, indent=2))
