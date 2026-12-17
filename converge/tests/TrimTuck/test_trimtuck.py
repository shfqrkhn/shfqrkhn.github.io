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

    def test_sha256_accepts_array_buffer_and_views(self):
        """The page hashes blob.arrayBuffer() results with the engine's sha256Hex."""
        expected = hashlib.sha256(b"abc").hexdigest()
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const u = new Uint8Array([0x78,0x61,0x62,0x63,0x79]);"
            "Promise.all([m.sha256Hex(u.slice(1,4).buffer), m.sha256Hex(u.subarray(1,4)), m.sha256Hex(new DataView(u.buffer,1,3))])"
            ".then(r => console.log(JSON.stringify(r)));"
        )
        self.assertEqual(res, [expected] * 3)

    def test_pdflite_escapes_streams_and_order(self):
        """ENGN-PdfLite.js is the one PDF text reader for IntelInsight and TrimTuck pages."""
        res = _run_node(
            "const P = require('./sources/engine/ENGN-PdfLite.js'), zlib = require('zlib');"
            "const lit = P.decodeLiteral('a\\\\bb\\\\fc\\\\101\\\\(x\\\\)');"
            "const z = zlib.deflateSync(Buffer.from('BT (Deflated words) Tj ET','latin1'));"
            "const head = Buffer.from('%PDF-1.4\\nBT (Plain) Tj ET\\n1 0 obj<<>>stream\\n','latin1'), tail = Buffer.from('\\nendstream\\n2 0 obj<<>>stream\\nBT (Plain) Tj ET\\nendstream','latin1');"
            "const buf = Buffer.concat([head, z, tail]); const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length);"
            "P.extractText(ab).then(t => console.log(JSON.stringify({lit, t})));"
        )
        self.assertEqual(res["lit"], "a\bb\fcA(x)")
        self.assertEqual(res["t"], "Plain Plain\nDeflated words")  # raw scan reads every unpacked BT block; a stream that will not inflate adds nothing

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

    def test_parse_page_order_keeps_order_and_repeats(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-TrimTuck-Tools.js');"
            "const a = m.parsePageOrder('3, 1-2', 4), b = m.parsePageOrder('4-2, 4', 4);"
            "let oob = false; try { m.parsePageOrder('0, 2', 4); } catch { oob = true; }"
            "let empty = false; try { m.parsePageOrder(' , ', 4); } catch { empty = true; }"
            "console.log(JSON.stringify({a, b, oob, empty}));"
        )
        self.assertEqual(res["a"], [2, 0, 1])
        self.assertEqual(res["b"], [3, 2, 1, 3])
        self.assertTrue(res["oob"])
        self.assertTrue(res["empty"])

    def test_zip_store_reads_back_with_python_zipfile(self):
        import base64, io as _io, zipfile, zlib
        res = _run_node(
            "const Z = require('./sources/engine/ENGN-ZipStore.js');"
            "const bin = new Uint8Array(300); for (let i = 0; i < 300; i++) bin[i] = (i * 7) & 255;"
            "const z = Z.zipStore([{name: 'a.png', data: bin}, {name: 'a.png', data: 'second'}, {name: '../caf\u00e9.txt', data: 'h\u00e9llo'}], new Date(2026, 11, 16, 10, 30, 0));"
            "console.log(JSON.stringify({zip: Buffer.from(z).toString('base64'), crc: Z.crc32(new TextEncoder().encode('123456789'))}));"
        )
        self.assertEqual(res["crc"], zlib.crc32(b"123456789"))
        zf = zipfile.ZipFile(_io.BytesIO(base64.b64decode(res["zip"])))
        self.assertIsNone(zf.testzip())
        self.assertEqual(zf.namelist(), ["a.png", "a (2).png", "_caf\u00e9.txt"])
        self.assertEqual(zf.read("a.png"), bytes((i * 7) & 255 for i in range(300)))
        self.assertEqual(zf.read("a (2).png"), b"second")
        self.assertEqual(zf.read("_caf\u00e9.txt").decode("utf-8"), "h\u00e9llo")
        self.assertEqual(zf.getinfo("a.png").date_time, (2026, 12, 16, 10, 30, 0))
        self.assertTrue(all(i.compress_type == zipfile.ZIP_STORED for i in zf.infolist()))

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
