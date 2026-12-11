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

    def test_auto_trim_finds_content_inside_uniform_border(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const w = 4, h = 4; const px = new Uint8Array(w * h * 4).fill(255);"
            "for (const [x, y] of [[1,1],[2,1],[1,2],[2,2]]) { const i = (y*w+x)*4; px[i]=10; px[i+1]=20; px[i+2]=30; }"
            "const box = m.autoTrimBox(px, w, h, 8);"
            "const flat = m.autoTrimBox(new Uint8Array(w*h*4).fill(200), w, h, 8);"
            "const near = m.autoTrimBox(px.map((v,i)=> (i%4===3)?255: (v===255?250:v)), w, h, 8);"
            "console.log(JSON.stringify({box, flat, near}));"
        )
        self.assertEqual(res["box"], {"x": 1, "y": 1, "w": 2, "h": 2})
        self.assertEqual(res["flat"], {"x": 0, "y": 0, "w": 4, "h": 4})
        # Off-white border within tolerance is still background.
        self.assertEqual(res["near"], {"x": 1, "y": 1, "w": 2, "h": 2})

    def test_auto_trim_treats_transparent_border_as_background(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const w = 3, h = 3; const px = new Uint8Array(w*h*4);"
            "const i = (1*w+1)*4; px[i]=0; px[i+1]=0; px[i+2]=0; px[i+3]=255;"
            "console.log(JSON.stringify(m.autoTrimBox(px, w, h, 0)));"
        )
        self.assertEqual(res, {"x": 1, "y": 1, "w": 1, "h": 1})

    def test_clamp_crop_keeps_rectangle_inside_image(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "console.log(JSON.stringify({a: m.clampCrop({x: -5, y: 2, w: 100, h: 0}, 10, 10), b: m.clampCrop({x: 9, y: 9, w: 5, h: 5}, 10, 10)}));"
        )
        self.assertEqual(res["a"], {"x": 0, "y": 2, "w": 10, "h": 8})
        self.assertEqual(res["b"], {"x": 9, "y": 9, "w": 1, "h": 1})

    def test_stripped_jpeg_has_no_metadata_segment(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const jpg = new Uint8Array([0xff,0xd8, 0xff,0xe1,0x00,0x06,0x45,0x78,0x69,0x66, 0xff,0xda,0x00,0x02, 0xff,0xd9]);"
            "console.log(JSON.stringify({before: m.jpegHasMetadata(jpg), after: m.jpegHasMetadata(m.stripJpegExif(jpg))}));"
        )
        self.assertTrue(res["before"])
        self.assertFalse(res["after"])

    def test_parse_page_ranges_valid_and_invalid(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const ok = m.parsePageRanges('1-2, 4, 2', 5);"
            "let oob = false; try { m.parsePageRanges('1-9', 5); } catch { oob = true; }"
            "let bad = false; try { m.parsePageRanges('abc', 5); } catch { bad = true; }"
            "console.log(JSON.stringify({ok, oob, bad}));"
        )
        self.assertEqual(res["ok"], [0, 1, 3])
        self.assertTrue(res["oob"])
        self.assertTrue(res["bad"])

    def test_extract_pdf_text_operators(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const pdf = '%PDF-1.4\\n1 0 obj<<>>stream\\nBT /F1 12 Tf (Hello TrimTuck) Tj [(Batch ) -10 (B)] TJ ET\\nendstream\\nendobj\\n';"
            "console.log(JSON.stringify({text: m.extractPdfTextOperators(pdf)}));"
        )
        self.assertEqual(res["text"], "Hello TrimTuck Batch B")

    def test_parse_diagram_dsl_builds_nodes_and_edges(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const g = m.parseDiagramDsl('A[Intake] -> B{Verify} -> C(Export)\\nB -> A : retry');"
            "console.log(JSON.stringify(g));"
        )
        self.assertEqual([n["id"] for n in res["nodes"]], ["A", "B", "C"])
        self.assertEqual([n["shape"] for n in res["nodes"]], ["box", "diamond", "round"])
        self.assertEqual(len(res["edges"]), 3)
        self.assertEqual(res["edges"][2]["label"], "retry")

    def test_ocr_measurement_and_budget_cap(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "console.log(JSON.stringify({meas: m.OCR_MEASUREMENT, ok: m.checkOcrFileBudget(1024), over: m.checkOcrFileBudget(30*1024*1024)}));"
        )
        self.assertTrue(res["meas"]["deferred"])
        self.assertEqual(res["meas"]["capBytes"], 25 * 1024 * 1024)
        self.assertTrue(res["ok"]["ok"])
        self.assertFalse(res["over"]["ok"])


if __name__ == "__main__":
    unittest.main()
