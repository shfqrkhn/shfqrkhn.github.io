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


if __name__ == "__main__":
    unittest.main()
