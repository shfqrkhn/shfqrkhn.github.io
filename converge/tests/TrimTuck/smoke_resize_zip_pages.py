"""TrimTuck 1.2.0: resize with pica, PDF page reorder/delete and rotate with pdf-lib, and Save all as ZIP (ENGN-ZipStore).
Runs against the built page (python builder/build.py first). Screenshots go to the temp folder."""
import base64, hashlib, io, json, os, pathlib, struct, sys, tempfile, time, zipfile, zlib
from playwright.sync_api import sync_playwright

page_path = pathlib.Path(__file__).resolve().parents[3] / "site/tools/trimtuck-tools/index.html"
tmp = tempfile.gettempdir()
checks, errors = [], []


def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ((" | " + str(detail)) if detail and not cond else ""))


def wait_until(pg, js, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        if pg.evaluate(js):
            return True
        time.sleep(0.1)
    raise TimeoutError(js)


def png(w, h):
    rows = []
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            row += bytes((x * 255 // w, y * 255 // h, 128))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def results_text(pg):
    return pg.locator("#results li").all_inner_texts()


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(page_path.as_uri())
    pg.wait_for_selector("#files")
    check("pica and the ZIP engine load under the page CSP", pg.evaluate("() => typeof window.pica === 'function' && !!window.OmnevumZipStore"))

    # Resize: 400 x 200 down to a longest side of 100
    src = os.path.join(tmp, "trimtuck_resize_400x200.png")
    open(src, "wb").write(png(400, 200))
    pg.set_input_files("#files", src)
    wait_until(pg, "() => document.getElementById('count').textContent.indexOf('1 of 30') >= 0")
    pg.fill("#maxSide", "100")
    pg.click("#make")
    wait_until(pg, "() => document.querySelectorAll('#results li').length >= 1")
    t = results_text(pg)
    check("resize makes 100 by 50 px", any("100 by 50 px" in x for x in t), t)
    check("resized file name carries the new size", any("-100x50.png" in x for x in t), t)
    with pg.expect_download() as dl:
        pg.locator("#results a").first.click()
    data = open(dl.value.path(), "rb").read()
    w, h = struct.unpack(">II", data[16:24])
    check("saved PNG really is 100 x 50", (w, h) == (100, 50), (w, h))
    pg.fill("#maxSide", "1000")
    pg.click("#make")
    wait_until(pg, "() => document.querySelectorAll('#results li').length >= 2")
    t = results_text(pg)
    check("a limit above the size never enlarges", any("400 by 200 px" in x and "-trimmed.png" in x for x in t), t)

    # PDF page tools on a 3-page PDF whose pages have widths 100, 200, 300
    pg.click("#tab-pdf")
    b64 = pg.evaluate("""async () => { const d = await PDFLib.PDFDocument.create();
        for (const w of [100, 200, 300]) d.addPage([w, 400]);
        const b = await d.save(); let s = ''; for (const c of b) s += String.fromCharCode(c); return btoa(s); }""")
    pg.set_input_files("#pdfFiles", files=[{"name": "three.pdf", "mimeType": "application/pdf", "buffer": base64.b64decode(b64)}])
    wait_until(pg, "() => document.getElementById('pdfCount').textContent.indexOf('1 PDF') >= 0")

    def saved_pdf(name):
        link = pg.locator("#results a", has_text=name)
        with pg.expect_download() as d:
            link.first.click()
        return open(d.value.path(), "rb").read()

    def pdf_pages(data):
        return pg.evaluate("""async (b64) => { const s = atob(b64), u = new Uint8Array(s.length);
            for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
            const d = await PDFLib.PDFDocument.load(u);
            return d.getPages().map(p => [Math.round(p.getWidth()), p.getRotation().angle]); }""", base64.b64encode(data).decode())

    n = pg.locator("#results li").count()
    pg.fill("#pdfOrder", "3, 1")
    pg.click("#pdfReorder")
    wait_until(pg, f"() => document.querySelectorAll('#results li').length > {n}")
    check("reorder status names the left-out page", "1 page(s) left out" in pg.locator("#status").inner_text(), pg.locator("#status").inner_text())
    check("reordered PDF has pages 3 then 1 (page 2 deleted)", pdf_pages(saved_pdf("three-reordered.pdf")) == [[300, 0], [100, 0]])

    n = pg.locator("#results li").count()
    pg.fill("#pdfRotRange", "1, 3")
    pg.select_option("#pdfRotAngle", "90")
    pg.click("#pdfRotate")
    wait_until(pg, f"() => document.querySelectorAll('#results li').length > {n}")
    check("rotate turns pages 1 and 3 only", pdf_pages(saved_pdf("three-rotated.pdf")) == [[100, 90], [200, 0], [300, 90]])

    n = pg.locator("#results li").count()
    pg.fill("#pdfOrder", "1, 9")
    pg.click("#pdfReorder")
    wait_until(pg, "() => /Reorder failed/.test(document.getElementById('status').textContent)")
    check("a page past the end is refused in words", "out of bounds (1-3)" in pg.locator("#status").inner_text(), pg.locator("#status").inner_text())
    check("a refused order adds no result", pg.locator("#results li").count() == n)

    pg.set_viewport_size({"width": 390, "height": 1400})
    pg.locator("#panel-pdf").screenshot(path=os.path.join(tmp, "trimtuck-page-tools.png"))

    # Save all as ZIP: every result plus a manifest whose checksums match the stored bytes
    with pg.expect_download() as dz:
        pg.click("#saveZip")
    check("ZIP has a dated name", dz.value.suggested_filename.startswith("trimtuck-results-") and dz.value.suggested_filename.endswith(".zip"), dz.value.suggested_filename)
    zf = zipfile.ZipFile(io.BytesIO(open(dz.value.path(), "rb").read()))
    names = zf.namelist()
    check("ZIP passes its CRC test", zf.testzip() is None)
    check("ZIP holds 4 results and the manifest", len(names) == 5 and names[-1] == "trimtuck-manifest.json", names)
    man = json.loads(zf.read("trimtuck-manifest.json"))
    ok = [f["filename"] in names and hashlib.sha256(zf.read(f["filename"])).hexdigest() == f["sha256"] for f in man["files"]]
    check("manifest checksums match every stored file", len(ok) == 4 and all(ok), man)

    overflow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("no horizontal overflow at 390px", overflow <= 0, overflow)
    browser.close()

print("errors:", errors)
check("no console or page errors", not errors, errors)
failed = [n for n, ok in checks if not ok]
print("total", len(checks), "failed", len(failed))
sys.exit(1 if failed else 0)
