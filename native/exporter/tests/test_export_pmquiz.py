"""Parity and binary-index tests for the ProjectPopQuiz microSD exporter."""
import json
import pathlib
import re
import struct
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
APPS_DIR = REPO_ROOT / "sources" / "apps"


def _load_web_source_banks():
    """Parse the canonical embedded question banks directly from the web HTML source."""
    matches = sorted(APPS_DIR.glob("APPS-WORK-ProjectPopQuiz-v*.html"))
    if not matches:
        raise FileNotFoundError("ProjectPopQuiz source HTML not found in sources/apps/")
    html = matches[-1].read_text(encoding="utf-8")
    m = re.search(
        r'<script\s+id="pmq-banks"\s+type="application/json">(.*?)</script>',
        html,
        re.S,
    )
    if not m:
        raise ValueError("Missing <script id='pmq-banks'> block in ProjectPopQuiz source")
    content = json.loads(m.group(1))
    bank_urls = re.findall(r'url:\s*"(QuestionBanks/[^"]+\.json)"', html)
    return matches[-1], content, bank_urls


def _js_pmq_hash(text: str) -> str:
    """Reference 32-bit FNV-1a hash over UTF-16 code units matching web pmqHash()."""
    raw = text.encode("utf-16-le")
    h = 0x811C9DC5
    for i in range(0, len(raw), 2):
        code_unit = raw[i] | (raw[i + 1] << 8)
        h ^= code_unit
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


class TestExportPmquiz(unittest.TestCase):
    def test_export_pmquiz_creates_index_data_and_parity_vectors(self):
        from native.exporter.export_pmquiz import (
            IDX_ENTRY_STRUCT,
            IDX_HEADER_STRUCT,
            IDX_MAGIC,
            export_pmquiz,
            read_indexed_record,
        )

        _, web_content, web_bank_urls = _load_web_source_banks()
        expected_questions = []
        for dom_idx, bank_url in enumerate(web_bank_urls, start=1):
            bank = json.loads(web_content["banks"][bank_url])
            for q in bank["questions"]:
                expected_questions.append((dom_idx, bank_url, q))

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            result = export_pmquiz(out_dir)

            self.assertGreater(result["count"], 0)
            self.assertEqual(result["count"], len(expected_questions))

            idx_path = out_dir / "pmquiz.idx"
            dat_path = out_dir / "pmquiz.dat"
            parity_path = out_dir / "pmquiz_parity.json"
            self.assertTrue(idx_path.is_file())
            self.assertTrue(dat_path.is_file())
            self.assertTrue(parity_path.is_file())

            idx_bytes = idx_path.read_bytes()
            dat_size = dat_path.stat().st_size

            # Header validation
            magic, version, flags, record_count, data_version = IDX_HEADER_STRUCT.unpack_from(idx_bytes, 0)
            self.assertEqual(magic, IDX_MAGIC)
            self.assertEqual(version, 1)
            self.assertEqual(flags, 0)
            self.assertEqual(record_count, len(expected_questions))
            self.assertEqual(data_version, int(web_content["dataVersion"]))
            self.assertEqual(
                len(idx_bytes),
                IDX_HEADER_STRUCT.size + record_count * IDX_ENTRY_STRUCT.size,
            )

            # Offset validation across every single index entry
            expected_offset = 0
            for i, (dom_idx, _, q) in enumerate(expected_questions):
                offset, length, qid_hash, domain, correct_answer, time_sec = IDX_ENTRY_STRUCT.unpack_from(
                    idx_bytes,
                    IDX_HEADER_STRUCT.size + i * IDX_ENTRY_STRUCT.size,
                )
                self.assertEqual(offset, expected_offset)
                self.assertGreater(length, 0)
                self.assertLessEqual(offset + length, dat_size)
                # Bounded single-record read must stay well under the 32 KiB working memory target (ND-04)
                self.assertLess(length, 16384)
                self.assertEqual(domain, dom_idx)
                self.assertEqual(qid_hash, int(_js_pmq_hash(q["questionText"]), 16))
                self.assertEqual(correct_answer, int(q["correctAnswer"]))
                self.assertEqual(time_sec, int(q.get("time", 60)))
                expected_offset += length

            self.assertEqual(expected_offset, dat_size)

            # Verify O(1) seek reads match the canonical web question bank verbatim
            sample_indices = sorted({0, 1, len(expected_questions) // 2, len(expected_questions) - 1})
            for i in sample_indices:
                dom_idx, bank_url, web_q = expected_questions[i]
                rec = read_indexed_record(out_dir, i)
                self.assertEqual(rec["qid"], f"{dom_idx}:{_js_pmq_hash(web_q['questionText'])}")
                self.assertEqual(rec["domain"], dom_idx)
                self.assertEqual(rec["bank"], bank_url)
                self.assertEqual(rec["questionText"], web_q["questionText"])
                self.assertEqual(rec["choices"], web_q["choices"])
                self.assertEqual(rec["correctAnswer"], web_q["correctAnswer"])
                self.assertEqual(rec["explanation"], web_q["explanation"])
                self.assertEqual(rec["time"], int(web_q.get("time", 60)))

            # Verify parity JSON vectors match web content and scoring/FSRS semantics
            parity = json.loads(parity_path.read_text(encoding="utf-8"))
            self.assertEqual(parity["schemaVersion"], 1)
            self.assertEqual(parity["count"], len(expected_questions))
            self.assertEqual(len(parity["domains"]), 8)
            self.assertEqual(sum(d["count"] for d in parity["domains"]), len(expected_questions))
            self.assertEqual(len(parity["questionKeys"]), len(expected_questions))
            self.assertGreaterEqual(len(parity["vectors"]), 8)
            self.assertGreaterEqual(len(parity["scoringVectors"]), 3)
            self.assertGreaterEqual(len(parity["fsrsVectors"]), 2)

            for i, key_row in enumerate(parity["questionKeys"]):
                dom_idx, _, web_q = expected_questions[i]
                self.assertEqual(key_row["index"], i)
                self.assertEqual(key_row["qid"], f"{dom_idx}:{_js_pmq_hash(web_q['questionText'])}")
                self.assertEqual(key_row["domain"], dom_idx)
                self.assertEqual(key_row["correctAnswer"], web_q["correctAnswer"])
                self.assertEqual(key_row["choiceCount"], len(web_q["choices"]))

            for vec in parity["vectors"]:
                rec = read_indexed_record(out_dir, vec["index"])
                self.assertEqual(vec["qid"], rec["qid"])
                self.assertEqual(vec["questionText"], rec["questionText"])
                self.assertEqual(vec["choices"], rec["choices"])
                self.assertEqual(vec["correctAnswer"], rec["correctAnswer"])

    def test_pmq_hash_handles_unicode_consistently(self):
        from native.exporter.export_pmquiz import pmq_hash, pmq_qid

        samples = [
            "Which document authorizes a project?",
            "Stakeholder engagement — café & résumé",
            "",
        ]
        for s in samples:
            self.assertEqual(pmq_hash(s), _js_pmq_hash(s))
        self.assertEqual(pmq_qid(1, samples[0]), f"1:{_js_pmq_hash(samples[0])}")

    def test_fsrs_replay_parity(self):
        from native.exporter.export_pmquiz import fsrs_replay

        day_ms = 86_400_000
        t0 = 1_700_000_000_000
        events = [
            {"q": "1:deadbeef", "d": 1, "t": t0, "r": 3},
            {"q": "1:deadbeef", "d": 1, "t": t0 + 3 * day_ms, "r": 3},
            {"q": "2:cafebabe", "d": 2, "t": t0, "r": 1},
        ]
        cards = fsrs_replay(events)
        self.assertIn("1:deadbeef", cards)
        self.assertIn("2:cafebabe", cards)
        self.assertEqual(cards["1:deadbeef"]["reps"], 2)
        self.assertEqual(cards["1:deadbeef"]["lapses"], 0)
        self.assertGreater(cards["1:deadbeef"]["intervalDays"], 3)
        self.assertEqual(cards["2:cafebabe"]["reps"], 1)
        self.assertEqual(cards["2:cafebabe"]["lapses"], 1)
        self.assertEqual(cards["2:cafebabe"]["intervalDays"], 1)

    def test_out_of_range_index_raises(self):
        from native.exporter.export_pmquiz import export_pmquiz, read_indexed_record

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            result = export_pmquiz(out_dir)
            with self.assertRaises(IndexError):
                read_indexed_record(out_dir, -1)
            with self.assertRaises(IndexError):
                read_indexed_record(out_dir, result["count"])


if __name__ == "__main__":
    unittest.main()
