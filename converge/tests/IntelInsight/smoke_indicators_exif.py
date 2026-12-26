"""IntelInsight 1.2.0 smoke (Playwright, chromium), on the built page served over http.
1. Find indicators: grouped, defanged results; Defang and Refang text.
2. Read photo metadata (exifr lite): camera, time with offset, GPS; Add photo place to map; a photo without EXIF says so.
Fixtures: fixtures/exif-gps.jpg and exif-none.jpg (16x16 and 8x8 JPEGs made with Pillow; GPS 48.858222, 2.2945, altitude 35.5 m)."""
import functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / "site"
PAGE = "tools/trimtuck-tools/intelinsight/index.html"


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:400]))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{PAGE}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_context(viewport={"width": 390, "height": 844}).new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.goto(url); pg.wait_for_selector("#iocIn")
            ok("exifr inlined", pg.evaluate("()=>typeof window.exifr==='object' && typeof exifr.parse==='function'"))
            pg.fill("#iocIn", "C2 at hxxp://bad[.]example[.]net/p and 192.168.1.20, mail ops@corp.example.org, CVE-2021-44228, report.pdf")
            pg.click("#iocGo")
            out = pg.inner_text("#iocOut")
            ok("urls defanged", "Web addresses (1)\n  hxxp[://]bad[.]example[.]net/p" in out, out)
            ok("domains, ipv4, email, cve grouped", all(x in out for x in ["Domains (1)", "bad[.]example[.]net", "IPv4 addresses (1)", "192[.]168[.]1[.]20", "ops[@]corp[.]example[.]org", "CVE-2021-44228"]), out)
            ok("file name not a domain", "report" not in out, out)
            pg.click("#iocDefang")
            d = pg.inner_text("#iocOut")
            ok("defang text", d.startswith("C2 at hxxp[://]bad[.]example[.]net/p and 192[.]168[.]1[.]20") and "report.pdf" in d, d)
            pg.fill("#iocIn", d); pg.click("#iocRefang")
            ok("refang text", pg.inner_text("#iocOut").startswith("C2 at http://bad.example.net/p and 192.168.1.20"), pg.inner_text("#iocOut"))
            pg.fill("#iocIn", "nothing here"); pg.click("#iocGo")
            ok("none found", pg.inner_text("#iocOut") == "No indicators found.")

            pg.set_input_files("#exifIn", str(HERE / "fixtures" / "exif-gps.jpg"))
            pg.wait_for_function("()=>document.getElementById('exifOut').textContent.indexOf('Tags read')>=0", timeout=10000)
            e = pg.inner_text("#exifOut")
            ok("camera and software", "Camera: TestCam Model 7" in e and "Software: EditorX 2" in e, e)
            ok("time as recorded with offset", "Taken (as recorded): 2024:05:06 07:08:09 +02:00" in e, e)
            ok("gps with altitude", "GPS: 48.858222, 2.294500 (altitude 35.5 m)" in e, e)
            ok("add place enabled", not pg.is_disabled("#exifPlace"))
            before = pg.evaluate("()=>JSON.parse(localStorage.getItem('omn.tools.intelinsight-workbench.v1')||'{}')?.case?.places?.length||0")
            pg.click("#exifPlace")
            places = pg.evaluate("()=>JSON.parse(localStorage.getItem('omn.tools.intelinsight-workbench.v1')).case.places")
            ok("photo place saved", len(places) == before + 1 and places[-1]["label"] == "Photo: exif-gps.jpg" and abs(places[-1]["lat"] - 48.858222) < 1e-6, places)
            pg.set_input_files("#exifIn", str(HERE / "fixtures" / "exif-none.jpg"))
            pg.wait_for_function("()=>document.getElementById('exifOut').textContent.indexOf('exif-none.jpg')>=0", timeout=10000)
            ok("no exif said plainly", "No EXIF metadata found." in pg.inner_text("#exifOut") and pg.is_disabled("#exifPlace"), pg.inner_text("#exifOut"))
            ok("no page or console errors", not errs, errs)
            b.close()
    finally:
        httpd.shutdown()
    print(f"{sum(res)}/{len(res)} PASS")
    return 0 if all(res) else 1


if __name__ == "__main__":
    raise SystemExit(main())
