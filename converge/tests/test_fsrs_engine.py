"""Unit tests for the shared FSRS-5 scheduler and ladder migration engine."""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ENGINE = REPO / "sources" / "engine" / "ENGN-FSRS-5.js"
NODE = shutil.which("node")


def run_node(expr):
    if not ENGINE.is_file():
        raise FileNotFoundError(str(ENGINE))
    if not NODE:
        raise unittest.SkipTest("Node.js is not installed")
    harness = (
        "const fs = require('fs');\n"
        "const vm = require('vm');\n"
        "const sandbox = { window: {}, globalThis: {} };\n"
        "sandbox.window = sandbox;\n"
        "sandbox.globalThis = sandbox;\n"
        "const code = fs.readFileSync(process.argv[1], 'utf8');\n"
        "vm.runInNewContext(code, sandbox, { filename: 'ENGN-FSRS-5.js' });\n"
        "const FSRS = sandbox.OmnevumFSRS;\n"
        "const out = (" + expr + ");\n"
        "process.stdout.write(JSON.stringify(out));\n"
    )
    proc = subprocess.run(
        [NODE, "-e", harness, str(ENGINE)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(
            "Node harness failed (rc=%d): %s" % (proc.returncode, proc.stderr.strip())
        )
    return json.loads(proc.stdout)


class FsrsEngineTests(unittest.TestCase):
    def test_engine_file_exists_and_exposes_api(self):
        self.assertTrue(ENGINE.is_file(), "missing sources/engine/ENGN-FSRS-5.js")
        api = run_node(
            "{ hasSchedule: typeof FSRS.scheduleCard === 'function', "
            "hasMigrate: typeof FSRS.migrateLadderState === 'function', "
            "hasReplay: typeof FSRS.replay === 'function', "
            "hasDueList: typeof FSRS.dueList === 'function', "
            "wLen: FSRS.W.length }"
        )
        self.assertTrue(api["hasSchedule"])
        self.assertTrue(api["hasMigrate"])
        self.assertTrue(api["hasReplay"])
        self.assertTrue(api["hasDueList"])
        self.assertEqual(api["wLen"], 19)

    def test_schedule_new_card_ratings_monotonic(self):
        now = 1765324800000
        res = run_node(
            "[1, 2, 3, 4].map(r => FSRS.scheduleCard(null, r, %d))" % now
        )
        # Initial stability must match W[0..3] and increase monotonically with rating
        stabilities = [c["s"] for c in res]
        self.assertEqual(stabilities, sorted(stabilities))
        self.assertLess(stabilities[0], stabilities[1])
        self.assertLess(stabilities[1], stabilities[2])
        self.assertLess(stabilities[2], stabilities[3])
        # Again records a lapse; Good/Easy do not
        self.assertEqual(res[0]["lapses"], 1)
        self.assertEqual(res[2]["lapses"], 0)
        self.assertEqual(res[2]["reps"], 1)
        self.assertEqual(res[2]["last"], now)
        self.assertGreater(res[2]["due"], now)

    def test_schedule_review_success_and_lapse(self):
        day = 86400000
        t0 = 1765324800000
        out = run_node(
            """(() => {
                const c1 = FSRS.scheduleCard(null, 3, %d);
                const c2 = FSRS.scheduleCard(c1, 3, c1.due);
                const c3 = FSRS.scheduleCard(c2, 1, c2.due);
                const sameDay = FSRS.scheduleCard(c1, 3, %d + 3600000);
                return { c1, c2, c3, sameDay };
            })()"""
            % (t0, t0)
        )
        self.assertEqual(out["c2"]["reps"], 2)
        self.assertEqual(out["c2"]["lapses"], 0)
        self.assertGreater(out["c2"]["s"], out["c1"]["s"])
        self.assertGreater(out["c2"]["due"], out["c1"]["due"] + day)
        # Lapse increases lapses and lowers stability
        self.assertEqual(out["c3"]["reps"], 3)
        self.assertEqual(out["c3"]["lapses"], 1)
        self.assertLess(out["c3"]["s"], out["c2"]["s"])
        # Same-day review uses FSRS-5 short-term stability branch
        self.assertEqual(out["sameDay"]["reps"], 2)
        self.assertGreater(out["sameDay"]["s"], 0.01)

    def test_invalid_rating_rejected(self):
        out = run_node(
            """(() => {
                const bad = [0, 5, 2.5, 'good', null];
                return bad.map(r => {
                    try { FSRS.scheduleCard(null, r, 1765324800000); return false; }
                    catch (e) { return !!(e && e.name === 'RangeError'); }
                });
            })()"""
        )
        self.assertTrue(all(out))

    def test_fsrs_ladder_migration_preserves_due_and_reps(self):
        due = 1765324800000
        card = run_node(
            "FSRS.migrateLadderState({ box: 3, reps: 5, due: %d })" % due
        )
        self.assertEqual(card["reps"], 5)
        self.assertEqual(card["due"], due)
        self.assertEqual(card["lapses"], 0)
        self.assertEqual(card["legacyBox"], 3)
        self.assertEqual(card["migratedFrom"], "ladder")
        # Box 3 maps to 7-day ladder interval and round-trips through FSRS interval()
        self.assertEqual(card["intervalDays"], 7)
        self.assertEqual(card["last"], due - 7 * 86400000)
        self.assertGreaterEqual(card["d"], 1.0)
        self.assertLessEqual(card["d"], 10.0)
        # Migrated card can be scheduled forward cleanly
        nxt = run_node(
            "(() => { const m = FSRS.migrateLadderState({ box: 3, reps: 5, due: %d }); "
            "return FSRS.scheduleCard(m, 3, m.due); })()" % due
        )
        self.assertEqual(nxt["reps"], 6)
        self.assertGreater(nxt["s"], card["s"])
        self.assertGreater(nxt["due"], due)

    def test_kd_app_ladder_shape_and_idempotence(self):
        out = run_node(
            """(() => {
                const kd = FSRS.migrateLadderState({ id: 'q-42', b: 4, d: '2026-12-20' });
                const again = FSRS.migrateLadderState(kd);
                const review = FSRS.migrateLadderState({ b: 1, d: '2026-12-10', status: 'review' });
                return { kd, again, review };
            })()"""
        )
        kd = out["kd"]
        self.assertEqual(kd["id"], "q-42")
        self.assertEqual(kd["legacyBox"], 4)
        self.assertEqual(kd["intervalDays"], 21)
        self.assertEqual(kd["reps"], 4)
        self.assertEqual(kd["due"], 1797724800000)  # 2026-12-20T00:00:00Z
        self.assertEqual(out["again"]["due"], kd["due"])
        self.assertEqual(out["again"]["s"], kd["s"])
        self.assertEqual(out["again"]["reps"], kd["reps"])
        self.assertEqual(out["review"]["lapses"], 1)

    def test_replay_and_due_list_match_deterministic_log(self):
        t0 = 1765324800000
        day = 86400000
        out = run_node(
            """(() => {
                const events = [
                    { q: '1:abcd1234', t: %d, r: 3 },
                    { q: '2:ef019999', t: %d, r: 1 },
                    { q: '1:abcd1234', t: %d, r: 3 }
                ];
                const map = FSRS.replay(events);
                const dueEarly = FSRS.dueList(events, %d);
                const dueLate = FSRS.dueList(events, %d);
                return {
                    count: map.size,
                    q1Reps: map.get('1:abcd1234').reps,
                    q2Lapses: map.get('2:ef019999').lapses,
                    earlyIds: dueEarly.map(c => c.q),
                    lateIds: dueLate.map(c => c.q)
                };
            })()"""
            % (t0, t0 + 1000, t0 + 3 * day, t0 + 2 * day, t0 + 60 * day)
        )
        self.assertEqual(out["count"], 2)
        self.assertEqual(out["q1Reps"], 2)
        self.assertEqual(out["q2Lapses"], 1)
        self.assertEqual(out["earlyIds"], ["2:ef019999"])
        self.assertEqual(set(out["lateIds"]), {"1:abcd1234", "2:ef019999"})


if __name__ == "__main__":
    unittest.main()
