"""IntelInsight 1.2.0 smoke (Phase 9), on the built page served over http.
1. Hash text and a file: SHA-256, SHA-1, SHA-384, SHA-512 (published "abc" vectors).
2. PDF document information beside the inert text (pdf-lib-free fixture made here).
3. Places saved as GeoJSON, KML and CSV, each parsed back by Python."""
import csv, functools, http.server, io, json, os, socketserver, tempfile, threading
import xml.etree.ElementTree as ET
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / "site"
PAGE = "tools/trimtuck-tools/intelinsight/index.html"
PDF = (b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
       b"3 0 obj << /Type /Page /Parent 2 0 R /Contents 4 0 R >> endobj\n4 0 obj << /Length 30 >> stream\nBT (Hello report) Tj ET\nendstream endobj\n"
       b"5 0 obj << /Title (Field \\(notes\\)) /Author (Ana) /Producer (TestPDF 1) /CreationDate (D:20240506070809Z) >> endobj\n"
       b"trailer << /Root 1 0 R /Info 5 0 R >>\n%%EOF\n")


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:400]))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{PAGE}"
    tmp = tempfile.mkdtemp()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True).new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(url); pg.wait_for_selector("#hashIn")
            pg.fill("#hashIn", "abc"); pg.click("#hashGo")
            pg.wait_for_function("()=>document.getElementById('hashOut').textContent.indexOf('SHA-512')>=0", timeout=10000)
            h = pg.inner_text("#hashOut")
            ok("text digests: all four, published vectors", "SHA-1: a9993e364706816aba3e25717850c26c9cd0d89d" in h
               and "SHA-256: ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad" in h
               and "SHA-384: cb00753f45a35e8b" in h and "SHA-512: ddaf35a193617aba" in h and "Length: 3 bytes" in h, h)
            fp = os.path.join(tmp, "abc.txt"); open(fp, "wb").write(b"abc")
            pg.set_input_files("#hashFile", fp)
            pg.wait_for_function("()=>document.getElementById('fileOut').textContent.indexOf('SHA-512')>=0", timeout=10000)
            ok("file digests: all four", "SHA-1: a9993e36" in pg.inner_text("#fileOut") and not pg.is_disabled("#fileAdd"), pg.inner_text("#fileOut"))

            pp = os.path.join(tmp, "notes.pdf"); open(pp, "wb").write(PDF)
            pg.set_input_files("#pdfIn", pp)
            pg.wait_for_function("()=>document.getElementById('pdfOut').textContent.indexOf('Document information')>=0", timeout=10000)
            t = pg.inner_text("#pdfOut")
            ok("pdf info: title, author, producer, date, page", all(x in t for x in ["Title: Field (notes)", "Author: Ana", "PDF producer: TestPDF 1", "Created: 2024-05-06 07:08:09 UTC", "PDF 1.4, about 1 page(s)"]), t)
            ok("pdf text still extracted", "Hello report" in t, t)

            pg.click("#tabAnalysis")
            pg.click("#mapGeo")
            ok("empty places refused in words", pg.inner_text("#status") == "Add a place first.", pg.inner_text("#status"))
            for label, lat, lon in (("=HQ, \"main\"", "48.8582", "2.2945"), ("Port <B&C>", "-33.86", "151.2")):
                pg.fill("#mapLabel", label); pg.fill("#mapLat", lat); pg.fill("#mapLon", lon); pg.click("#mapAdd")
            def save(btn):
                with pg.expect_download() as d:
                    pg.click(btn)
                return d.value.suggested_filename, open(d.value.path(), "rb").read().decode("utf-8")
            n, g = save("#mapGeo")
            gj = json.loads(g)
            ok("GeoJSON: lon, lat order and names", n.endswith(".geojson") and gj["type"] == "FeatureCollection"
               and gj["features"][0]["geometry"]["coordinates"] == [2.2945, 48.8582] and gj["features"][1]["properties"]["name"] == "Port <B&C>", g[:300])
            n, k = save("#mapKml")
            root = ET.fromstring(k.encode("utf-8")); ns = {"k": "http://www.opengis.net/kml/2.2"}
            ok("KML parses with escaped names", n.endswith(".kml") and [x.text for x in root.findall(".//k:Placemark/k:name", ns)] == ["=HQ, \"main\"", "Port <B&C>"], k[:300])
            n, c = save("#mapCsv")
            rows = list(csv.reader(io.StringIO(c)))
            ok("CSV parses; formula cell guarded", n.endswith(".csv") and rows[1] == ["'=HQ, \"main\"", "48.8582", "2.2945"] and rows[2][0] == "Port <B&C>", rows)
            ok("status counts places", "Saved 2 place(s) as CSV." in pg.inner_text("#status"), pg.inner_text("#status"))
            ov = pg.evaluate("()=>document.documentElement.scrollWidth-document.documentElement.clientWidth")
            ok("no overflow at 390px", ov <= 0, ov)
            ok("no page or console errors", not errs, errs)
            b.close()
    finally:
        httpd.shutdown()
    print(f"{sum(res)}/{len(res)} PASS")
    return 0 if all(res) else 1


if __name__ == "__main__":
    raise SystemExit(main())
