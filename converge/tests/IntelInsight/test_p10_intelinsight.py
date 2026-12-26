"""IntelInsight Phase 10 test (row 6: References list by category) on the built page served over http.
Baseline: geotagged image -> one place; image without coordinates says so; detected web addresses cause no requests.
Row 6: category filter, no repeated addresses, links are only shown (no fetch), keyboard use, 390 and 1280 px, cancel leaves saved state."""
import functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / "site"
PAGE = "tools/trimtuck-tools/intelinsight/index.html"
KEY = "omn.tools.intelinsight-workbench.v1"
res = []


def check(name, cond, info=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:400]))


def main():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    url = f"{base}/{PAGE}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for w, h in ((390, 844), (1280, 800)):
                ctx = b.new_context(viewport={"width": w, "height": h}); pg = ctx.new_page()
                errs, ext = [], []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                pg.on("request", lambda r: ext.append(r.url) if not r.url.startswith((base, "data:", "blob:")) else None)
                pg.goto(url); pg.wait_for_selector("#exifIn")
                tag = f"[{w}] "
                # baseline
                pg.set_input_files("#exifIn", str(HERE / "fixtures" / "exif-gps.jpg"))
                pg.wait_for_function("()=>document.getElementById('exifOut').textContent.indexOf('Tags read')>=0", timeout=10000)
                check(tag + "geotagged image enables add place", not pg.is_disabled("#exifPlace"))
                pg.set_input_files("#exifIn", str(HERE / "fixtures" / "exif-none.jpg"))
                pg.wait_for_function("()=>document.getElementById('exifOut').textContent.indexOf('exif-none.jpg')>=0", timeout=10000)
                check(tag + "image without coordinates says so", "No EXIF metadata found." in pg.inner_text("#exifOut") and pg.is_disabled("#exifPlace"))
                pg.fill("#iocIn", "C2 at hxxp://bad[.]example[.]net/p"); pg.click("#iocGo")
                check(tag + "detected address never requested", not ext, ext)
                # row 6
                pg.click("#tabAcademy")
                check(tag + "References heading present", "References to read" in pg.inner_text("#academy"))
                opts = pg.evaluate("()=>[...document.querySelectorAll('#refCat option')].map(o=>o.value)")
                check(tag + "category list starts with All and has several", opts[0] == "All" and len(opts) >= 4, opts)
                allhrefs = pg.evaluate("()=>[...document.querySelectorAll('#refList a')].map(a=>a.href)")
                n_all = pg.evaluate("()=>document.querySelectorAll('#refList li').length")
                canon = [x.lower().replace("https://www.", "https://").rstrip("/") for x in allhrefs]
                check(tag + "all view has no repeated address", len(canon) == len(set(canon)) and len(allhrefs) >= 8, canon)
                check(tag + "links open safely", pg.evaluate("()=>[...document.querySelectorAll('#refList a')].every(a=>a.target==='_blank'&&/noopener/.test(a.rel))"))
                pg.select_option("#refCat", "Images and places")
                items = pg.evaluate("()=>[...document.querySelectorAll('#refList li')].map(l=>l.textContent)")
                check(tag + "filter narrows the list", 0 < len(items) < n_all and any("ExifTool" in t for t in items) and not any("Wayback" in t for t in items), items)
                check(tag + "status says how many", f"Showing {len(items)} reference(s)." in pg.inner_text("#status"), pg.inner_text("#status"))
                # keyboard: focus the select and move with arrow keys
                pg.focus("#refCat"); pg.keyboard.press("ArrowDown")
                check(tag + "keyboard changes category", pg.input_value("#refCat") != "Images and places", pg.input_value("#refCat"))
                check(tag + "select is 44px tall", pg.evaluate("()=>document.getElementById('refCat').getBoundingClientRect().height>=44"))
                # saved state not touched by browsing references
                before = pg.evaluate(f"()=>localStorage.getItem('{KEY}')")
                pg.select_option("#refCat", "All")
                check(tag + "browsing leaves saved state unchanged", pg.evaluate(f"()=>localStorage.getItem('{KEY}')") == before)
                check(tag + "all view restores full list", pg.evaluate("()=>document.querySelectorAll('#refList li').length") == n_all)
                # reload keeps working offline of the network
                pg.reload(); pg.wait_for_selector("#refCat")
                check(tag + "reload renders references", pg.evaluate("()=>document.querySelectorAll('#refList li').length") >= 8)
                pg.click("#tabAcademy")
                ov = pg.evaluate("()=>document.documentElement.scrollWidth-innerWidth")
                check(tag + "no horizontal overflow", ov <= 0, ov)
                check(tag + "no external requests", not ext, ext)
                check(tag + "no page or console errors", not errs, errs)
                ctx.close()
            b.close()
    finally:
        httpd.shutdown()
    print(f"{sum(res)}/{len(res)} PASS")
    return 0 if all(res) else 1


if __name__ == "__main__":
    raise SystemExit(main())
