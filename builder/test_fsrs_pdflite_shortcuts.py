"""Task 15: the two real duplicates and the manifest shortcuts. Synthetic data only.

FSRS: ENGN-FSRS-5.js and the reader's own step in ENGN-KD-App-1.6.0.js agree on a first review and disagree after a lapse.
A converter that keeps due dates also drops stability and difficulty, so the two stay apart and the reason is recorded.
PdfLite: one stream scanner (ENGN-PdfLite.js); the two cores delegate to it.
Manifest: shortcuts open Tasks, Workout, Recipes and Radio, each a built page.
"""
import base64
import json
import os
import re
import shutil
import subprocess
import unittest
import zlib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENG = ROOT / "sources" / "engine"
SITE = ROOT / "site"
NODE = shutil.which("node")


def node(script):
    if not NODE:
        raise unittest.SkipTest("Node.js is not installed")
    p = subprocess.run([NODE, "-e", script], capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), timeout=60)
    if p.returncode:
        raise AssertionError("node failed: " + p.stderr.strip()[:800])
    return json.loads(p.stdout)


KD_HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync('sources/engine/ENGN-KD-App-1.6.0.js', 'utf8').split('\n');
const pick = n => src.find(l => l.startsWith('function ' + n + '('));
const code = ['p2','fmt','addDays','kdInterval','kdRecall','kdFsrsStep'].map(pick).join('\n') +
  '\nglobalThis.kd = { step: kdFsrsStep };';
const sb = { S: { target: 90 } }; sb.globalThis = sb;
vm.runInNewContext(code, sb);
const F = require('./sources/engine/ENGN-FSRS-5.js');
const DAY = 86400000, t0 = Date.UTC(2026, 0, 1);
const iso = ms => new Date(ms).toISOString().slice(0, 10);
function run(history) {
  let kd = null, fs5 = null; const rows = [];
  history.forEach(([day, g]) => {
    const ms = t0 + day * DAY;
    kd = sb.kd.step(kd, g === 1 ? 'review' : 'got', iso(ms), g);
    fs5 = F.scheduleCard(fs5, g, ms);
    rows.push({ day, g, kdS: kd.s, kdDue: kd.d, fsS: +fs5.s.toFixed(2), fsDue: iso(fs5.due) });
  });
  return { rows, kd, fs5 };
}
"""


class Fsrs(unittest.TestCase):
    def test_first_reviews_agree_and_a_lapse_splits_them(self):
        out = node(KD_HARNESS + "const r = run([[0,3],[3,3],[10,3],[40,1],[41,3]]); process.stdout.write(JSON.stringify(r.rows));")
        before = out[:3]
        for row in before:  # the shared curve: same stability and same due day before any lapse
            self.assertAlmostEqual(row["kdS"], row["fsS"], delta=0.05, msg=row)
            self.assertLessEqual(abs((date.fromisoformat(row["kdDue"]) - date.fromisoformat(row["fsDue"])).days), 1, row)
        lapse = out[3]
        self.assertEqual(lapse["g"], 1)
        # After the lapse the two differ; this is the recorded divergence, not a target.
        self.assertNotAlmostEqual(lapse["kdS"], lapse["fsS"], delta=0.05, msg=lapse)
        self.assertEqual(lapse["kdDue"], "2026-02-10", "the reader asks again the same day")
        self.assertEqual(lapse["fsDue"], "2026-02-13", "FSRS-5 waits its relearning interval")

    def test_converter_keeps_due_but_loses_stability_so_both_stay(self):
        out = node(KD_HARNESS + r"""
        const r = run([[0,3],[3,3],[10,3]]);
        const k = r.kd;  // reader state: b (box), d (due day), s, diff, last (day), reps, lapses
        const c = F.migrateLadderState({ b: k.b, d: k.d, s: k.s, diff: k.diff, last: k.last, reps: k.reps, lapses: k.lapses }, t0);
        process.stdout.write(JSON.stringify({ kd: k, due: iso(c.due), s: c.s, d: c.d }));
        """)
        self.assertEqual(out["due"], out["kd"]["d"], "the due day must survive conversion")
        self.assertNotAlmostEqual(out["s"], out["kd"]["s"], delta=0.5, msg="stability is replaced by a ladder step")
        self.assertNotAlmostEqual(out["d"], out["kd"]["diff"], delta=0.05, msg="difficulty is not carried over")

    def test_decision_is_recorded(self):
        log = (ROOT / "docs" / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(log, r"(?m)^- 2026-12-22: .*FSRS.*KD-App.*kept apart", "record why the two FSRS paths stay")


def pdf(text, compress):
    body = ("BT /F1 12 Tf 72 700 Td (%s) Tj ET" % text).encode("latin-1")
    data = zlib.compress(body) if compress else body
    return b"%PDF-1.4\n1 0 obj\n<< /Length " + str(len(data)).encode() + b" >>\nstream\n" + data + b"\nendstream\nendobj\n%%EOF"


class PdfLite(unittest.TestCase):
    def test_one_synchronous_scanner_lives_in_pdflite(self):
        for compress in (False, True):
            raw = pdf("Alpha beta", compress)
            out = node("const m = require('./sources/engine/ENGN-PdfLite.js');"
                       "process.stdout.write(JSON.stringify(m.extractTextSync(Buffer.from('%s','base64'))));" % base64.b64encode(raw).decode())
            self.assertEqual(out, "Alpha beta")

    def test_cores_delegate_and_hold_no_stream_scanner(self):
        for name, fn in (("ENGN-IntelInsight-Core.js", "extractPdfTextInert"), ("ENGN-TrimTuck-Tools.js", "extractPdfTextOperators")):
            text = (ENG / name).read_text(encoding="utf-8")
            self.assertNotIn("inflateSync", text, name + " still holds its own inflate loop")
            self.assertNotRegex(text, r"stream\\r\?\\n", name + " still holds its own stream scanner")
            raw = base64.b64encode(pdf("Gamma delta", True)).decode()
            out = node("const m = require('./sources/engine/%s');"
                       "process.stdout.write(JSON.stringify(m.%s(Buffer.from('%s','base64'))));" % (name, fn, raw))
            self.assertEqual(out, "Gamma delta", name)


class ManifestShortcuts(unittest.TestCase):
    WANT = [("Tasks", "tickletodo-tasks"), ("Workout", "flexxfiles-workout-log"), ("Recipes", "cook"), ("Radio", "mellowmuffle-radio")]  # cook is the Library mode

    def test_shortcuts_open_the_four_apps(self):
        mf = json.loads((SITE / "manifest.webmanifest").read_text(encoding="utf-8"))
        got = [(s["name"], s["url"]) for s in mf["shortcuts"]]
        self.assertEqual([n for n, _ in got], [n for n, _ in self.WANT])
        for (name, slug), (_, url) in zip(self.WANT, got):
            self.assertRegex(url, r"^\./[a-z]+/%s/$" % re.escape(slug), name)
            self.assertTrue((SITE / url[2:] / "index.html").is_file(), url + " is not a built page")
        for s in mf["shortcuts"]:
            self.assertEqual(s["short_name"], s["name"])
            self.assertTrue(all((SITE / i["src"][2:]).is_file() for i in s["icons"]))


if __name__ == "__main__":
    unittest.main()
