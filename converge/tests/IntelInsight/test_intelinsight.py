import json
import os
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def _run_node(code):
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, cwd=REPO)
    if r.returncode != 0:
        raise AssertionError(f"node failed ({r.returncode}): {r.stderr}")
    return json.loads(r.stdout.strip())


class TestIntelInsightCore(unittest.TestCase):
    def test_custody_chain_verifies_and_detects_tampering(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "(async () => {"
            "  let c = await m.appendCustody([], 'add_evidence', 'sha256:abc', '2026-12-10T00:00:00Z');"
            "  c = await m.appendCustody(c, 'add_note', 'sha256:def', '2026-12-10T00:01:00Z');"
            "  const valid = await m.verifyCustodyChain(c);"
            "  c[0].digest = 'sha256:tampered';"
            "  const tampered = await m.verifyCustodyChain(c);"
            "  console.log(JSON.stringify({valid, tampered}));"
            "})();"
        )
        self.assertTrue(res["valid"])
        self.assertFalse(res["tampered"])

    def test_purpose_log_required_for_person_steps(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "let blocked = false;"
            "try { m.requirePurposeLog({involvesPerson: true, purpose: 'short'}); } catch (e) { blocked = true; }"
            "const ok = m.requirePurposeLog({involvesPerson: true, purpose: 'Verify public corporate officer filing'});"
            "console.log(JSON.stringify({blocked, ok: ok.ok}));"
        )
        self.assertTrue(res["blocked"])
        self.assertTrue(res["ok"])

    def test_byte_digest_matches_known_vector(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "(async () => {"
            "  const abc = await m.sha256HexBytes(new Uint8Array([97, 98, 99]));"
            "  const text = await m.sha256Hex('abc');"
            "  console.log(JSON.stringify({abc, same: abc === text}));"
            "})();"
        )
        self.assertEqual(res["abc"], "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertTrue(res["same"])

    def test_case_package_validation_accepts_good_and_rejects_bad(self):
        good = {
            "format": "intelinsight-case", "version": 1,
            "case": {"title": "Test", "question": "Q", "records": [
                {"id": "r1", "kind": "note", "label": "n", "source": "", "text": "hi", "digest": ""},
                {"id": "r2", "kind": "file", "label": "f", "source": "", "text": "", "digest": "a" * 64, "size": 3},
            ], "observations": [{"text": "o"}], "purposes": [{"purpose": "Verify public filing record"}]},
            "custody": [],
        }
        bad_digest = json.loads(json.dumps(good))
        bad_digest["case"]["records"][1]["digest"] = "not-a-digest"
        bad_kind = json.loads(json.dumps(good))
        bad_kind["case"]["records"][0]["kind"] = "script"
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const good = " + json.dumps(good) + ";"
            "const bd = " + json.dumps(bad_digest) + ";"
            "const bk = " + json.dumps(bad_kind) + ";"
            "const huge = JSON.parse(JSON.stringify(good)); huge.case.records[0].text = 'x'.repeat(20001);"
            "console.log(JSON.stringify({"
            "  good: m.validateCasePackage(good).ok,"
            "  badDigest: m.validateCasePackage(bd).ok,"
            "  badKind: m.validateCasePackage(bk).ok,"
            "  huge: m.validateCasePackage(huge).ok,"
            "  wrongFormat: m.validateCasePackage({format: 'other', version: 1, case: good.case}).ok,"
            "  notObject: m.validateCasePackage([]).ok"
            "}));"
        )
        self.assertTrue(res["good"])
        self.assertFalse(res["badDigest"])
        self.assertFalse(res["badKind"])
        self.assertFalse(res["huge"])
        self.assertFalse(res["wrongFormat"])
        self.assertFalse(res["notObject"])


if __name__ == "__main__":
    unittest.main()
