"""Unit and parity tests for the 5-app ESP32-C3 P1 native microSD exporters.

Verifies binary ``.idx``/``.dat`` streaming format, ``_parity.json`` fixtures,
O(1) seek round-trip record counts, SHA-256 checksums, CLI interfaces, and
web-to-native domain parity for:
  1. ProjectPopQuiz (``pmquiz``)
  2. BalanceBuddy (``balancebuddy``)
  3. TickleTodo (``tickletodo``)
  4. FlexxFiles (``flexxfiles``)
  5. RecipeRolodex (``reciperolodex``)
"""
from __future__ import annotations

import hashlib
import io
import json
import pathlib
import re
import tempfile
import unittest
from contextlib import redirect_stdout

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
APPS_DIR = REPO_ROOT / "sources" / "apps"
MAX_RECORD_BUDGET_BYTES = 16384  # ND-04: single-record read well under 32 KiB RAM


def _sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fnv1a_32_ref(text: str) -> str:
    raw = str(text).encode("utf-16-le")
    h = 0x811C9DC5
    for i in range(0, len(raw), 2):
        code_unit = raw[i] | (raw[i + 1] << 8)
        h ^= code_unit
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


class TestExportTickleTodo(unittest.TestCase):
    def _load_web_source(self) -> dict:
        matches = sorted(APPS_DIR.glob("APPS-LIFE-TickleTodo-v*.html"))
        self.assertTrue(matches, "TickleTodo source HTML not found")
        html = matches[-1].read_text(encoding="utf-8")
        m = re.search(
            r'<script\s+id="dd-bundled-checklists"\s+type="application/json">(.*?)</script>',
            html,
            re.S,
        )
        self.assertIsNotNone(m)
        return json.loads(m.group(1))

    def test_binary_stream_parity_and_roundtrip(self):
        from native.exporter.export_tickletodo import (
            IDX_ENTRY_STRUCT,
            IDX_HEADER_STRUCT,
            IDX_MAGIC,
            PRIO_CODE,
            export_tickletodo,
            read_indexed_record,
        )

        web = self._load_web_source()
        expected_tids: list[str] = []

        def collect(tpl_id: str, items: list[dict]) -> None:
            for it in items:
                expected_tids.append(f"{tpl_id}:{it['id']}")
                if it.get("subItems"):
                    collect(tpl_id, it["subItems"])

        for tpl in web["templates"]:
            collect(tpl["id"], web[tpl["id"]]["items"])

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            summary = export_tickletodo(out_dir)

            idx_path = out_dir / "tickletodo.idx"
            dat_path = out_dir / "tickletodo.dat"
            parity_path = out_dir / "tickletodo_parity.json"
            self.assertTrue(idx_path.is_file())
            self.assertTrue(dat_path.is_file())
            self.assertTrue(parity_path.is_file())

            self.assertEqual(summary["count"], len(expected_tids))
            self.assertEqual(summary["templates"], len(web["templates"]))
            self.assertLess(summary["maxRecordBytes"], MAX_RECORD_BUDGET_BYTES)

            idx_bytes = idx_path.read_bytes()
            dat_size = dat_path.stat().st_size

            # Header validation
            magic, version, flags, record_count, data_version = IDX_HEADER_STRUCT.unpack_from(idx_bytes, 0)
            self.assertEqual(magic, IDX_MAGIC)
            self.assertEqual(version, 1)
            self.assertEqual(flags, 0)
            self.assertEqual(record_count, len(expected_tids))
            self.assertEqual(data_version, int(web["dataVersion"]))
            self.assertEqual(len(idx_bytes), IDX_HEADER_STRUCT.size + record_count * IDX_ENTRY_STRUCT.size)

            # Entry offset continuity + round-trip read across every record
            expected_offset = 0
            for i, exp_tid in enumerate(expected_tids):
                offset, length, tid_hash, tpl_idx, prio_code, _ = IDX_ENTRY_STRUCT.unpack_from(
                    idx_bytes,
                    IDX_HEADER_STRUCT.size + i * IDX_ENTRY_STRUCT.size,
                )
                self.assertEqual(offset, expected_offset)
                self.assertGreater(length, 0)
                self.assertLess(length, MAX_RECORD_BUDGET_BYTES)
                self.assertEqual(tid_hash, int(_fnv1a_32_ref(exp_tid), 16))
                self.assertGreaterEqual(tpl_idx, 1)
                self.assertLessEqual(tpl_idx, len(web["templates"]))
                self.assertIn(prio_code, PRIO_CODE.values())
                expected_offset += length

                rec = read_indexed_record(out_dir, i)
                self.assertEqual(rec["tid"], exp_tid)
                self.assertTrue(rec["text"])
            self.assertEqual(expected_offset, dat_size)

            # Verify JSONL line count matches record_count
            dat_lines = dat_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(dat_lines), record_count)

            # Parity JSON fixture & SHA-256 checksums
            parity = json.loads(parity_path.read_text(encoding="utf-8"))
            self.assertEqual(parity["schemaVersion"], 1)
            self.assertEqual(parity["count"], record_count)
            self.assertEqual(parity["idxSha256"], _sha256_file(idx_path))
            self.assertEqual(parity["datSha256"], _sha256_file(dat_path))
            self.assertEqual(parity["idxSha256"], summary["idxSha256"])
            self.assertEqual(parity["datSha256"], summary["datSha256"])
            self.assertEqual(len(parity["templates"]), len(web["templates"]))
            self.assertEqual(sum(t["count"] for t in parity["templates"]), record_count)
            self.assertEqual(len(parity["taskKeys"]), record_count)
            self.assertGreaterEqual(len(parity["vectors"]), len(web["templates"]))
            self.assertGreaterEqual(len(parity["quickAddVectors"]), 4)
            self.assertGreaterEqual(len(parity["repeatVectors"]), 4)
            self.assertGreaterEqual(len(parity["focusTimerVectors"]), 6)

            for vec in parity["vectors"]:
                rec = read_indexed_record(out_dir, vec["index"])
                self.assertEqual(vec["tid"], rec["tid"])
                self.assertEqual(vec["text"], rec["text"])

            # Deterministic re-export produces identical checksums
            with tempfile.TemporaryDirectory() as tmp2:
                summary2 = export_tickletodo(tmp2)
                self.assertEqual(summary2["idxSha256"], summary["idxSha256"])
                self.assertEqual(summary2["datSha256"], summary["datSha256"])

    def test_quick_add_repeat_and_focus_timer_parity(self):
        from native.exporter.export_tickletodo import fmt_clock, fmt_focus, next_due, parse_quick_add

        parsed = parse_quick_add("Pay rent !high @Home_Admin #bills every month 2026-11-01", "2026-10-31")
        self.assertEqual(parsed["text"], "Pay rent")
        self.assertEqual(parsed["priority"], "high")
        self.assertEqual(parsed["section"], "Home Admin")
        self.assertEqual(parsed["tags"], ["bills"])
        self.assertEqual(parsed["repeat"], "monthly")
        self.assertEqual(parsed["dueDate"], "2026-11-01")

        # Monthly day clamping preserves 31st across February
        self.assertEqual(next_due("2026-01-31", "monthly", "2026-01-31", 31), "2026-02-28")
        self.assertEqual(next_due("2026-02-28", "monthly", "2026-02-28", 31), "2026-03-31")
        self.assertEqual(next_due("2026-10-30", "daily", "2026-10-31"), "2026-11-01")
        self.assertEqual(next_due("2026-10-10", "weekly", "2026-10-31"), "2026-11-07")

        self.assertEqual(fmt_clock(25 * 60 * 1000), "25:00")
        self.assertEqual(fmt_clock(1500), "0:02")
        self.assertEqual(fmt_clock(3665000), "1:01:05")
        self.assertEqual(fmt_focus(0), "")
        self.assertEqual(fmt_focus(20), "under 1 min")
        self.assertEqual(fmt_focus(1500), "25 min")
        self.assertEqual(fmt_focus(5400), "1 h 30 min")

    def test_cli_and_error_handling(self):
        from native.exporter.export_tickletodo import main, read_indexed_record

        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["--out", tmp])
            self.assertEqual(rc, 0)
            self.assertIn("tickletodo export: OK", buf.getvalue())

            parity = json.loads((pathlib.Path(tmp) / "tickletodo_parity.json").read_text(encoding="utf-8"))
            with self.assertRaises(IndexError):
                read_indexed_record(tmp, -1)
            with self.assertRaises(IndexError):
                read_indexed_record(tmp, parity["count"])

            # Corrupt magic triggers ValueError
            idx_path = pathlib.Path(tmp) / "tickletodo.idx"
            idx_path.write_bytes(b"XXXX" + idx_path.read_bytes()[4:])
            with self.assertRaises(ValueError):
                read_indexed_record(tmp, 0)


class TestExportFlexxFiles(unittest.TestCase):
    def _load_web_source(self) -> dict:
        matches = sorted(APPS_DIR.glob("APPS-LIFE-FlexxFiles-v*.html"))
        self.assertTrue(matches, "FlexxFiles source HTML not found")
        html = matches[-1].read_text(encoding="utf-8")
        m = re.search(
            r'<script\s+type="application/json"\s+id="strength-content">(.*?)</script>',
            html,
            re.S,
        )
        self.assertIsNotNone(m)
        return json.loads(m.group(1))

    def test_binary_stream_parity_and_roundtrip(self):
        from native.exporter.export_flexxfiles import (
            FLAG_HAS_GUIDE,
            FLAG_IS_CORE,
            FLAG_TRACK_PROGRESS,
            IDX_ENTRY_STRUCT,
            IDX_HEADER_STRUCT,
            IDX_MAGIC,
            export_flexxfiles,
            read_indexed_record,
        )

        web = self._load_web_source()
        expected_eids: list[str] = []
        for w_key, w_obj in web["plan"].items():
            for pair in w_obj["pairs"]:
                for ex in pair["ex"]:
                    expected_eids.append(f"{w_key}:{ex['id']}")
            expected_eids.append(f"{w_key}:{w_obj['core']['id']}")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            summary = export_flexxfiles(out_dir)

            idx_path = out_dir / "flexxfiles.idx"
            dat_path = out_dir / "flexxfiles.dat"
            parity_path = out_dir / "flexxfiles_parity.json"
            self.assertTrue(idx_path.is_file())
            self.assertTrue(dat_path.is_file())
            self.assertTrue(parity_path.is_file())

            self.assertEqual(summary["count"], len(expected_eids))
            self.assertEqual(summary["workouts"], 2)
            self.assertLess(summary["maxRecordBytes"], MAX_RECORD_BUDGET_BYTES)

            idx_bytes = idx_path.read_bytes()
            dat_size = dat_path.stat().st_size

            # Header validation
            magic, version, flags, record_count, schema_id = IDX_HEADER_STRUCT.unpack_from(idx_bytes, 0)
            self.assertEqual(magic, IDX_MAGIC)
            self.assertEqual(version, 1)
            self.assertEqual(flags, 0)
            self.assertEqual(record_count, len(expected_eids))
            self.assertEqual(schema_id, 7)
            self.assertEqual(len(idx_bytes), IDX_HEADER_STRUCT.size + record_count * IDX_ENTRY_STRUCT.size)

            # Entry validation and full round-trip
            expected_offset = 0
            for i, exp_eid in enumerate(expected_eids):
                offset, length, eid_hash, w_code, pair_idx, e_flags = IDX_ENTRY_STRUCT.unpack_from(
                    idx_bytes,
                    IDX_HEADER_STRUCT.size + i * IDX_ENTRY_STRUCT.size,
                )
                self.assertEqual(offset, expected_offset)
                self.assertGreater(length, 0)
                self.assertLess(length, MAX_RECORD_BUDGET_BYTES)
                self.assertEqual(eid_hash, int(_fnv1a_32_ref(exp_eid), 16))
                self.assertIn(w_code, (1, 2))
                self.assertIn(pair_idx, (0, 1, 2, 3))
                expected_offset += length

                rec = read_indexed_record(out_dir, i)
                self.assertEqual(rec["eid"], exp_eid)
                # All @id substitute references must be resolved to display names
                for sub in rec["subs"]:
                    self.assertFalse(sub.startswith("@"), f"Unresolved substitute {sub!r} in {exp_eid}")
                self.assertEqual(bool(e_flags & FLAG_IS_CORE), rec["isCore"])
                self.assertEqual(bool(e_flags & FLAG_TRACK_PROGRESS), rec["trackProgress"])
                self.assertEqual(bool(e_flags & FLAG_HAS_GUIDE), rec["guide"] is not None)
                self.assertIsNotNone(rec["guide"])
            self.assertEqual(expected_offset, dat_size)

            # Parity JSON fixture & SHA-256 checksums
            parity = json.loads(parity_path.read_text(encoding="utf-8"))
            self.assertEqual(parity["schemaVersion"], 1)
            self.assertEqual(parity["dataVersion"], web["dataVersion"])
            self.assertEqual(parity["count"], record_count)
            self.assertEqual(parity["idxSha256"], _sha256_file(idx_path))
            self.assertEqual(parity["datSha256"], _sha256_file(dat_path))
            self.assertEqual(len(parity["workouts"]), 2)
            self.assertEqual(sum(w["count"] for w in parity["workouts"]), record_count)
            self.assertEqual(len(parity["exerciseKeys"]), record_count)
            self.assertGreaterEqual(len(parity["plateVectors"]), 6)
            self.assertGreaterEqual(len(parity["warmupVectors"]), 2)
            self.assertGreaterEqual(len(parity["loadConversionVectors"]), 3)

            for vec in parity["vectors"]:
                rec = read_indexed_record(out_dir, vec["index"])
                self.assertEqual(vec["eid"], rec["eid"])
                self.assertEqual(vec["subs"], rec["subs"])

            # Deterministic checksums
            with tempfile.TemporaryDirectory() as tmp2:
                summary2 = export_flexxfiles(tmp2)
                self.assertEqual(summary2["idxSha256"], summary["idxSha256"])
                self.assertEqual(summary2["datSha256"], summary["datSha256"])

    def test_plate_calculator_and_load_math_parity(self):
        from native.exporter.export_flexxfiles import (
            DEFAULT_PLATES_KG,
            DEFAULT_PLATES_LB,
            canonical_load_kg,
            load_mode_for,
            plates_per_side,
            warmup_ramp,
        )

        # Barbell plate calculator exact match against JS window.__platesPerSide
        r_225 = plates_per_side(225, 45, DEFAULT_PLATES_LB)
        self.assertEqual(r_225["perSide"], [45.0, 45.0])
        self.assertEqual(r_225["loaded"], 225.0)
        self.assertEqual(r_225["short"], 0.0)

        r_bar = plates_per_side(45, 45, DEFAULT_PLATES_LB)
        self.assertEqual(r_bar["perSide"], [])
        self.assertEqual(r_bar["loaded"], 45.0)

        r_under = plates_per_side(137, 45, DEFAULT_PLATES_LB)
        self.assertEqual(r_under["perSide"], [45.0])
        self.assertEqual(r_under["loaded"], 135.0)
        self.assertEqual(r_under["short"], 1.0)

        r_kg = plates_per_side(100, 20, DEFAULT_PLATES_KG)
        self.assertEqual(r_kg["perSide"], [25.0, 15.0])
        self.assertEqual(r_kg["loaded"], 100.0)
        self.assertEqual(r_kg["short"], 0.0)

        r_kg_frac = plates_per_side(82.5, 20, DEFAULT_PLATES_KG)
        self.assertEqual(r_kg_frac["perSide"], [25.0, 5.0, 1.25])
        self.assertEqual(r_kg_frac["loaded"], 82.5)

        # Warmup ramp & load conversion
        ramp_lb = warmup_ramp(200, "lb")
        self.assertEqual(ramp_lb, [{"pct": 40, "load": 80.0, "reps": 8}, {"pct": 60, "load": 120.0, "reps": 5}, {"pct": 80, "load": 160.0, "reps": 3}])
        self.assertAlmostEqual(canonical_load_kg(100, "lb"), 45.359237, places=6)
        self.assertEqual(canonical_load_kg(60, "kg"), 60.0)
        self.assertIsNone(canonical_load_kg("", "lb"))

        self.assertEqual(load_mode_for("Assisted Pull-Up"), "assistance")
        self.assertEqual(load_mode_for("DB Bench Press"), "per-hand")
        self.assertEqual(load_mode_for("Plank"), "bodyweight")
        self.assertEqual(load_mode_for("Leg Press"), "total")

    def test_cli_and_error_handling(self):
        from native.exporter.export_flexxfiles import main, read_indexed_record

        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["--out", tmp])
            self.assertEqual(rc, 0)
            self.assertIn("flexxfiles export: OK", buf.getvalue())

            parity = json.loads((pathlib.Path(tmp) / "flexxfiles_parity.json").read_text(encoding="utf-8"))
            with self.assertRaises(IndexError):
                read_indexed_record(tmp, -1)
            with self.assertRaises(IndexError):
                read_indexed_record(tmp, parity["count"])


class TestExportRecipeRolodex(unittest.TestCase):
    def _load_web_source(self) -> list[dict]:
        matches = sorted(APPS_DIR.glob("APPS-GUID-RecipeRolodex-v*.html"))
        self.assertTrue(matches, "RecipeRolodex source HTML not found")
        html = matches[-1].read_text(encoding="utf-8")
        m = re.search(
            r'<script\s+type="application/json"\s+id="recipe-content">(.*?)</script>',
            html,
            re.S,
        )
        self.assertIsNotNone(m)
        return json.loads(m.group(1))

    def test_binary_stream_parity_and_roundtrip(self):
        from native.exporter.export_reciperolodex import (
            IDX_ENTRY_STRUCT,
            IDX_HEADER_STRUCT,
            IDX_MAGIC,
            RECORD_KIND_INGREDIENT,
            RECORD_KIND_RECIPE,
            RECORD_KIND_STEP,
            export_reciperolodex,
            read_indexed_record,
        )

        web_recipes = self._load_web_source()
        expected_rids: list[tuple[str, int]] = []
        expected_timers = 0
        for r in web_recipes:
            expected_rids.append((f"{r['id']}:meta", RECORD_KIND_RECIPE))
            for ing in r["ingredients"]:
                expected_rids.append((f"{r['id']}:ing:{ing['id']}", RECORD_KIND_INGREDIENT))
            for idx, st in enumerate(r["steps"], start=1):
                expected_rids.append((f"{r['id']}:step:{idx}", RECORD_KIND_STEP))
                expected_timers += len(st.get("timers") or [])

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            summary = export_reciperolodex(out_dir)

            idx_path = out_dir / "reciperolodex.idx"
            dat_path = out_dir / "reciperolodex.dat"
            parity_path = out_dir / "reciperolodex_parity.json"
            self.assertTrue(idx_path.is_file())
            self.assertTrue(dat_path.is_file())
            self.assertTrue(parity_path.is_file())

            self.assertEqual(summary["count"], len(expected_rids))
            self.assertEqual(summary["recipes"], len(web_recipes))
            self.assertLess(summary["maxRecordBytes"], MAX_RECORD_BUDGET_BYTES)

            idx_bytes = idx_path.read_bytes()
            dat_size = dat_path.stat().st_size

            # Header validation
            magic, version, flags, record_count, data_version_int = IDX_HEADER_STRUCT.unpack_from(idx_bytes, 0)
            self.assertEqual(magic, IDX_MAGIC)
            self.assertEqual(version, 1)
            self.assertEqual(flags, 0)
            self.assertEqual(record_count, len(expected_rids))
            self.assertEqual(data_version_int, 10100)
            self.assertEqual(len(idx_bytes), IDX_HEADER_STRUCT.size + record_count * IDX_ENTRY_STRUCT.size)

            # Entry offset continuity + round-trip read across every record
            expected_offset = 0
            for i, (exp_rid, exp_kind) in enumerate(expected_rids):
                offset, length, rid_hash, recipe_idx, rec_kind, timer_sec = IDX_ENTRY_STRUCT.unpack_from(
                    idx_bytes,
                    IDX_HEADER_STRUCT.size + i * IDX_ENTRY_STRUCT.size,
                )
                self.assertEqual(offset, expected_offset)
                self.assertGreater(length, 0)
                self.assertLess(length, MAX_RECORD_BUDGET_BYTES)
                self.assertEqual(rid_hash, int(_fnv1a_32_ref(exp_rid), 16))
                self.assertGreaterEqual(recipe_idx, 1)
                self.assertEqual(rec_kind, exp_kind)
                expected_offset += length

                rec = read_indexed_record(out_dir, i)
                self.assertEqual(rec["rid"], exp_rid)
                if exp_kind == RECORD_KIND_STEP and rec["timers"]:
                    self.assertEqual(timer_sec, rec["timers"][0]["sec"])
                else:
                    self.assertEqual(timer_sec, 0)
            self.assertEqual(expected_offset, dat_size)

            # Parity JSON fixture & SHA-256 checksums
            parity = json.loads(parity_path.read_text(encoding="utf-8"))
            self.assertEqual(parity["schemaVersion"], 1)
            self.assertEqual(parity["count"], record_count)
            self.assertEqual(parity["idxSha256"], _sha256_file(idx_path))
            self.assertEqual(parity["datSha256"], _sha256_file(dat_path))
            self.assertEqual(len(parity["recipes"]), len(web_recipes))
            self.assertEqual(sum(r["count"] for r in parity["recipes"]), record_count)
            self.assertEqual(len(parity["recordKeys"]), record_count)
            self.assertEqual(len(parity["timerVectors"]), expected_timers)
            self.assertGreaterEqual(len(parity["scalingVectors"]), 5)

            for vec in parity["vectors"]:
                rec = read_indexed_record(out_dir, vec["index"])
                self.assertEqual(vec["rid"], rec["rid"])

            # Deterministic checksums
            with tempfile.TemporaryDirectory() as tmp2:
                summary2 = export_reciperolodex(tmp2)
                self.assertEqual(summary2["idxSha256"], summary["idxSha256"])
                self.assertEqual(summary2["datSha256"], summary["datSha256"])

    def test_rational_scaling_and_timer_parity(self):
        from native.exporter.export_reciperolodex import amt_to_q, fmt_timer_sec, scale_quantity

        self.assertEqual(amt_to_q("1.5"), "3/2")
        self.assertEqual(amt_to_q("1 1/2"), "3/2")
        self.assertEqual(amt_to_q("2-3"), "2/1-3/1")

        # 1x preserves original string verbatim
        self.assertEqual(scale_quantity("1.5", "teaspoon", "teaspoons", 2), "1.5 teaspoons")
        self.assertEqual(scale_quantity("6", "large egg", "large eggs", 2), "6 large eggs")

        # 0.5x & 4x whole numbers
        self.assertEqual(scale_quantity("6", "large egg", "large eggs", 1), "3 large eggs")
        self.assertEqual(scale_quantity("6", "large egg", "large eggs", 8), "24 large eggs")

        # 0.5x of 1/3 cup triggers < 1/4 cup tablespoons annotation (NBSP in mixed fraction)
        self.assertEqual(
            scale_quantity("1/3", "cup", "cups", 1),
            "1/6 cup (2\u00a02/3 tablespoons)",
        )

        # 0.5x of 1/8 teaspoon rounds to 1/8 teaspoon (never to zero)
        self.assertEqual(scale_quantity("1/8", "teaspoon", "teaspoons", 1), "1/8 teaspoon")

        # Range scaling at 0.5x
        self.assertEqual(
            scale_quantity("2-3", "dash", "dashes", 1),
            "1 to 1\u00a01/2 dashes",
        )

        self.assertEqual(fmt_timer_sec(300), "5:00")
        self.assertEqual(fmt_timer_sec(1800), "30:00")
        self.assertEqual(fmt_timer_sec(3665), "1:01:05")

    def test_cli_and_error_handling(self):
        from native.exporter.export_reciperolodex import main, read_indexed_record

        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["--out", tmp])
            self.assertEqual(rc, 0)
            self.assertIn("reciperolodex export: OK", buf.getvalue())

            parity = json.loads((pathlib.Path(tmp) / "reciperolodex_parity.json").read_text(encoding="utf-8"))
            with self.assertRaises(IndexError):
                read_indexed_record(tmp, -1)
            with self.assertRaises(IndexError):
                read_indexed_record(tmp, parity["count"])


class TestP1PilotFiveApps(unittest.TestCase):
    """Cross-app verification covering all 5 ESP32-C3 P1 native pilot exporters."""

    def test_all_five_p1_exporters_unique_magics_bounded_ram_and_roundtrip(self):
        from native.exporter.export_balancebuddy import export_balancebuddy, read_record_at as read_bb
        from native.exporter.export_flexxfiles import export_flexxfiles, read_indexed_record as read_ff
        from native.exporter.export_pmquiz import export_pmquiz, read_indexed_record as read_pmq
        from native.exporter.export_reciperolodex import export_reciperolodex, read_indexed_record as read_rr
        from native.exporter.export_tickletodo import export_tickletodo, read_indexed_record as read_tt

        specs = [
            ("pmquiz", b"PMQX", export_pmquiz, read_pmq, "maxRecordBytes"),
            ("balancebuddy", b"BBDX", export_balancebuddy, read_bb, "max_record_bytes"),
            ("tickletodo", b"TTDX", export_tickletodo, read_tt, "maxRecordBytes"),
            ("flexxfiles", b"FLXX", export_flexxfiles, read_ff, "maxRecordBytes"),
            ("reciperolodex", b"RCRX", export_reciperolodex, read_rr, "maxRecordBytes"),
        ]

        seen_magics: set[bytes] = set()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for name, expected_magic, exporter_fn, reader_fn, max_key in specs:
                out_dir = root / name
                info = exporter_fn(out_dir)

                idx_path = out_dir / f"{name}.idx"
                dat_path = out_dir / f"{name}.dat"
                parity_path = out_dir / f"{name}_parity.json"
                self.assertTrue(idx_path.is_file(), f"{name}.idx missing")
                self.assertTrue(dat_path.is_file(), f"{name}.dat missing")
                self.assertTrue(parity_path.is_file(), f"{name}_parity.json missing")

                magic = idx_path.read_bytes()[:4]
                self.assertEqual(magic, expected_magic)
                self.assertNotIn(magic, seen_magics)
                seen_magics.add(magic)

                count = info["count"]
                self.assertGreater(count, 0)
                self.assertLess(info[max_key], MAX_RECORD_BUDGET_BYTES)

                # Verify JSONL line count matches header/parity count and first/last O(1) seek succeed
                self.assertEqual(len(dat_path.read_text(encoding="utf-8").splitlines()), count)
                first = reader_fn(out_dir, 0)
                last = reader_fn(out_dir, count - 1)
                self.assertIsInstance(first, dict)
                self.assertIsInstance(last, dict)

                parity = json.loads(parity_path.read_text(encoding="utf-8"))
                self.assertEqual(parity["count"], count)
                if "datSha256" in parity:
                    self.assertEqual(parity["datSha256"], _sha256_file(dat_path))
                if "dat_sha256" in parity:
                    self.assertEqual(parity["dat_sha256"], _sha256_file(dat_path))
                if "idxSha256" in parity:
                    self.assertEqual(parity["idxSha256"], _sha256_file(idx_path))

        self.assertEqual(len(seen_magics), 5)


if __name__ == "__main__":
    unittest.main()
