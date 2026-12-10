import hashlib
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


class TestTrimTuckTools(unittest.TestCase):
    def test_export_manifest_sha256_matches_python(self):
        expected = hashlib.sha256(b"sample-bytes").hexdigest()
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "m.buildExportManifest('sample-bytes', 'evidence 1.pdf').then(r => console.log(JSON.stringify(r)));"
        )
        self.assertEqual(res["sha256"], expected)
        self.assertEqual(len(res["sha256"]), 64)
        self.assertEqual(res["bytes"], 12)
        self.assertEqual(res["filename"], "evidence_1.pdf")

    def test_strip_jpeg_exif_removes_app1_segment(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const jpg = new Uint8Array([0xff,0xd8, 0xff,0xe1,0x00,0x06,0x45,0x78,0x69,0x66, 0xff,0xda,0x00,0x02, 0xff,0xd9]);"
            "const out = m.stripJpegExif(jpg);"
            "console.log(JSON.stringify({inLen: jpg.length, outLen: out.length, hasApp1: out.includes(0xe1)}));"
        )
        self.assertEqual(res["inLen"], 16)
        self.assertEqual(res["outLen"], 8)
        self.assertFalse(res["hasApp1"])


if __name__ == "__main__":
    unittest.main()
