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

    def test_graph_layout_and_timeline_preserve_raw_dates(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const g = m.layoutGraph([{id:'e1',label:'Acme',type:'Organization',evidenceIds:['r1']},{id:'e2',label:'example.org',type:'Domain'}],[{from:'e1',to:'e2',relation:'owns'}]);"
            "const tl = m.sortTimelineEvents([{rawDate:'circa 2025-06',uncertainty:'approximate',label:'Filing'},{rawDate:'2024-01-15',uncertainty:'exact',label:'Incorporation'}]);"
            "console.log(JSON.stringify({g, tl}));"
        )
        self.assertEqual(len(res["g"]["nodes"]), 2)
        self.assertEqual(len(res["g"]["edges"]), 1)
        self.assertEqual([e["rawDate"] for e in res["tl"]], ["2024-01-15", "circa 2025-06"])
        self.assertEqual(res["tl"][1]["uncertainty"], "approximate")

    def test_map_projection_and_coord_bounds(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const mid = m.projectEquirectangular(0, 0, 640, 320);"
            "let bad = false; try { m.validateCoords(95, 0); } catch { bad = true; }"
            "console.log(JSON.stringify({mid, bad}));"
        )
        self.assertEqual(res["mid"], {"x": 320, "y": 160})
        self.assertTrue(res["bad"])

    def test_indicators_extract_defang_refang(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const t = 'Beacon hxxps://evil[.]example[.]com/a.php?x=1, from 10.0.0.5 and 999.1.1.1; mail john.doe@corp.example.org. "
            "See report.pdf, CVE-2024-3094, md5 D41D8CD98F00B204E9800998ECF8427E. Host www.test.co.uk.';"
            "console.log(JSON.stringify({f: m.extractIndicators(t), d: m.defang(t), r: m.refang(m.defang(t)) === m.refang(t), n: m.extractIndicators('')}));"
        )
        f = res["f"]
        self.assertEqual(f["url"], ["https://evil.example.com/a.php?x=1"])
        self.assertEqual(f["domain"], ["evil.example.com", "www.test.co.uk"])  # not report.pdf, a.php or the email's domain
        self.assertEqual(f["ipv4"], ["10.0.0.5"])  # 999.1.1.1 is not an address
        self.assertEqual(f["email"], ["john.doe@corp.example.org"])
        self.assertEqual(f["md5"], ["d41d8cd98f00b204e9800998ecf8427e"])
        self.assertEqual(f["cve"], ["CVE-2024-3094"])
        self.assertIn("hxxps[://]evil[.]example[.]com/a.php?x=1", res["d"])
        self.assertIn("10[.]0[.]0[.]5", res["d"])
        self.assertIn("john[.]doe[@]corp[.]example[.]org", res["d"])
        self.assertIn("report.pdf", res["d"])
        self.assertTrue(res["r"])
        self.assertTrue(all(v == [] for v in res["n"].values()))

    def test_inert_pdf_text_extraction(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const pdf = '%PDF-1.4\\n1 0 obj<<>>stream\\nBT /F1 12 Tf (Case Evidence 42) Tj ET\\nendstream\\nendobj\\n';"
            "console.log(JSON.stringify({text: m.extractPdfTextInert(pdf)}));"
        )
        self.assertEqual(res["text"], "Case Evidence 42")

    def test_reports_redaction_is_non_destructive_and_inert(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const c = {title:'Op <script>alert(1)</script>',question:'Who owns Acme?',records:[{id:'r1',kind:'note',label:'Memo',source:'Public',text:'Acme met Jane Doe',digest:''}],entities:[{id:'e1',label:'Acme',type:'Organization'}],links:[],events:[{rawDate:'2026-01',uncertainty:'approximate',label:'Meeting'}],places:[{label:'Ottawa',lat:45.42,lon:-75.7}],observations:[{text:'Jane Doe listed'}]};"
            "const md = m.buildMarkdownReport(c, [{seq:1}], ['Jane Doe']);"
            "const html = m.buildInertHtmlReport(c, [{seq:1}], ['Jane Doe']);"
            "console.log(JSON.stringify({md, html, origText: c.records[0].text}));"
        )
        self.assertIn("[REDACTED]", res["md"])
        self.assertNotIn("Jane Doe", res["md"])
        self.assertEqual(res["origText"], "Acme met Jane Doe")
        self.assertIn("default-src 'none'", res["html"])
        self.assertNotIn("<script>alert(1)</script>", res["html"])

    def test_stix_21_subset_export(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const b = m.exportStixBundle({title:'T',records:[{id:'r1',digest:'a'.repeat(64)}],entities:[{id:'e1',label:'Acme',type:'Organization'},{id:'e2',label:'acme.test',type:'Domain'}],links:[{id:'l1',from:'e1',to:'e2',relation:'owns'}]}, '2026-12-11T00:00:00Z');"
            "console.log(JSON.stringify(b));"
        )
        self.assertEqual(res["type"], "bundle")
        types = sorted(o["type"] for o in res["objects"])
        self.assertEqual(types, ["indicator", "indicator", "observed-data", "relationship"])
        self.assertTrue(all(o["spec_version"] == "2.1" for o in res["objects"]))


    def test_all_digests_match_published_vectors(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "m.allDigests(Buffer.from('abc')).then(d => console.log(JSON.stringify(d)));"
        )
        self.assertEqual(res["SHA-1"], "a9993e364706816aba3e25717850c26c9cd0d89d")
        self.assertEqual(res["SHA-256"], "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertTrue(res["SHA-384"].startswith("cb00753f45a35e8b"))
        self.assertTrue(res["SHA-512"].startswith("ddaf35a193617aba"))

    def test_pdf_info_reads_last_values_nested_parens_hex_and_dates(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const pdf = '%PDF-1.4\\n1 0 obj << /Title (Old) >> endobj\\n2 0 obj << /Type /Page >> endobj\\n'"
            " + '3 0 obj << /Type /Pages /Count 1 >> endobj\\n'"
            " + '4 0 obj << /Title (Annual \\\\(draft\\\\) (v2)) /Author <FEFF004A00FC> /CreationDate (D:20230102030405+01\\'00\\') /Encrypt 9 0 R >> endobj';"
            "console.log(JSON.stringify([m.pdfInfo(Buffer.from(pdf, 'latin1')), m.pdfInfo(Buffer.from('hello'))]));"
        )
        r, bad = res
        self.assertEqual(r["version"], "1.4")
        self.assertEqual(r["pages"], 1)
        self.assertTrue(r["encrypted"])
        self.assertEqual(r["info"]["Title"], "Annual (draft) (v2)")
        self.assertEqual(r["info"]["Author"], "J\u00fc")
        self.assertEqual(r["info"]["CreationDate"], "2023-01-02 03:04:05 +01:00")
        self.assertFalse(bad["isPdf"])

    def test_place_exports(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-IntelInsight-Core.js');"
            "const pl = [{label: '=cmd', lat: 1.5, lon: -2}, {label: '<A&B>, \"x\"', lat: -0.5, lon: 3}];"
            "console.log(JSON.stringify({g: m.placesGeoJson(pl), k: m.placesKml(pl, 'T&T'), c: m.placesCsv(pl)}));"
        )
        self.assertEqual(res["g"]["features"][0]["geometry"]["coordinates"], [-2, 1.5])
        import xml.etree.ElementTree as ET
        root = ET.fromstring(res["k"].encode("utf-8"))
        ns = {"k": "http://www.opengis.net/kml/2.2"}
        names = [n.text for n in root.findall(".//k:Placemark/k:name", ns)]
        self.assertEqual(names, ["=cmd", '<A&B>, "x"'])
        self.assertEqual(root.find(".//k:Placemark/k:Point/k:coordinates", ns).text, "-2,1.5")
        import csv, io
        rows = list(csv.reader(io.StringIO(res["c"])))
        self.assertEqual(rows[0], ["name", "latitude", "longitude"])
        self.assertEqual(rows[1], ["'=cmd", "1.5", "-2"])
        self.assertEqual(rows[2], ['<A&B>, "x"', "-0.5", "3"])

if __name__ == "__main__":
    unittest.main()
