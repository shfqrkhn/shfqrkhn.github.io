import sys, pathlib, struct, zlib, base64, json, tempfile, os
from playwright.sync_api import sync_playwright

page_path = pathlib.Path(__file__).resolve().parents[3] / "site/tools/trimtuck-tools/index.html"
url = page_path.as_uri()
tmp = tempfile.gettempdir()
checks = []
errors = []

import time
def wait_until(pg, js, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        if pg.evaluate(js):
            return True
        time.sleep(0.1)
    raise TimeoutError(js)

def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ((" | " + str(detail)) if detail and not cond else ""))

def png(w, h, box):
    # RGB white canvas with a blue block at box=(x,y,bw,bh)
    rows = []
    x0, y0, bw, bh = box
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            inside = x0 <= x < x0 + bw and y0 <= y < y0 + bh
            row += bytes((10, 40, 200) if inside else (255, 255, 255))
        rows.append(bytes(row))
    raw = b"".join(rows)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

def jpeg_has_app1(data):
    if data[:2] != b"\xff\xd8":
        return False
    i = 2
    while i + 3 < len(data) and data[i] == 0xff:
        m = data[i + 1]
        if m in (0xda, 0xd9):
            return False
        if m == 0xe1 or m == 0xfe:
            return True
        i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return False

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(url)
    pg.wait_for_selector("#files")

    # Build inputs: PNG with a border of white around a blue block; JPEG from the browser with an APP1 segment added.
    png_path = os.path.join(tmp, "trim_test.png")
    open(png_path, "wb").write(png(40, 30, (12, 9, 10, 8)))
    b64 = pg.evaluate("""() => { const c = document.createElement('canvas'); c.width = 40; c.height = 30;
        const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0,0,40,30); x.fillStyle = '#c03'; x.fillRect(5,5,20,15);
        return c.toDataURL('image/jpeg', 0.9).split(',')[1]; }""")
    jpg = base64.b64decode(b64)
    exif = b"\xff\xe1" + struct.pack(">H", 2 + 6 + 4) + b"Exif\x00\x00" + b"\x00\x00\x00\x00"
    jpg_exif = jpg[:2] + exif + jpg[2:]
    jpg_path = os.path.join(tmp, "trim_test_exif.jpg")
    open(jpg_path, "wb").write(jpg_exif)
    check("test JPEG carries an APP1 segment before stripping", jpeg_has_app1(jpg_exif))

    pg.set_input_files("#files", [png_path, jpg_path])
    wait_until(pg, "document.getElementById('count').textContent.indexOf('2 of 30') >= 0", 20000)
    check("two images listed", pg.locator("#items li").count() == 2)

    # Auto trim + PNG output
    pg.check("#autoTrim")
    pg.click("#make")
    wait_until(pg, "document.querySelectorAll('#results li').length >= 2", 30000)
    texts = pg.locator("#results li").all_inner_texts()
    check("two trimmed results", len(texts) == 2, texts)
    check("trimmed size is the blue block (10 by 8 px)", any("10 by 8 px" in t for t in texts), texts)
    import re as _re
    check("result carries a 64-hex SHA-256", all(_re.search(r"SHA-256 [0-9a-f]{64}", t) for t in texts), texts)
    check("results offer a save link", pg.locator("#results a").count() == 2)

    # Camera data removal, JPEG only, no re-encode
    pg.click("#clear")
    pg.click("#stripOnly")
    wait_until(pg, "document.querySelectorAll('#results li').length >= 1", 30000)
    with pg.expect_download() as dl2:
        pg.locator("#results a").first.click()
    stripped_bytes = open(dl2.value.path(), 'rb').read()
    stripped_has_app1 = jpeg_has_app1(stripped_bytes)
    check("camera data removed from JPEG", stripped_has_app1 is False, stripped_has_app1)
    check("only the JPEG was processed", pg.locator("#results li").count() == 1)

    # Manifest download lists the saved files
    pg.click("#clear")
    pg.click("#make")
    wait_until(pg, "document.querySelectorAll('#results li').length >= 2", 30000)
    with pg.expect_download() as dl:
        pg.click("#manifest")
    path = dl.value.path()
    manifest = json.load(open(path, encoding="utf-8"))
    check("manifest lists two files with SHA-256", manifest.get("schema") == "omnevum-trimtuck-batch.v1" and len(manifest["files"]) == 2 and all(len(f["sha256"]) == 64 for f in manifest["files"]), manifest)

    # Filter narrows results
    pg.fill("#filter", "zzz-no-match")
    check("filter hides results", pg.locator("#results li").count() == 0)
    pg.fill("#filter", "")

    # Margins that remove the whole image are reported per file, not crashing the batch
    pg.click("#clear")
    pg.fill("#mTop", "40")
    pg.fill("#mBottom", "40")
    pg.click("#make")
    wait_until(pg, "document.querySelectorAll('#results li').length >= 2", 30000)
    shown = pg.locator("#results li").all_inner_texts()
    check("margins that remove the image are reported", all("could not be processed" in t for t in shown), shown)

    # Batch B: PDF merge, split, and text extraction (via vendored pdf-lib)
    def make_pdf_bytes(label):
        stream = f"BT /F1 12 Tf 40 700 Td ({label}) Tj ET".encode("latin1")
        objs = [
            b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n",
            b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n",
            b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>endobj\n",
            b"4 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n",
            b"5 0 obj<< /Length " + str(len(stream)).encode() + b" >>stream\n" + stream + b"\nendstream\nendobj\n",
        ]
        out = bytearray(b"%PDF-1.4\n")
        offs = [0]
        for o in objs:
            offs.append(len(out))
            out.extend(o)
        xref = len(out)
        out.extend(f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode())
        for off in offs[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode())
        out.extend(f"trailer<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
        return bytes(out)

    pdf1 = os.path.join(tmp, "trim_a.pdf")
    pdf2 = os.path.join(tmp, "trim_b.pdf")
    open(pdf1, "wb").write(make_pdf_bytes("Alpha Page"))
    open(pdf2, "wb").write(make_pdf_bytes("Beta Page"))
    pg.click("#clear")
    pg.click("#tab-pdf")
    pg.set_input_files("#pdfFiles", [pdf1, pdf2])
    wait_until(pg, "document.querySelectorAll('#pdfList li').length === 2", 10000)
    pg.click("#pdfMerge")
    wait_until(pg, "document.querySelectorAll('#results li').length >= 1", 15000)
    with pg.expect_download() as dl_pdf:
        pg.locator("#results a").first.click()
    merged_bytes = open(dl_pdf.value.path(), "rb").read()
    check("merged PDF starts with %PDF-", merged_bytes.startswith(b"%PDF-"), merged_bytes[:16])
    pg.fill("#pdfRange", "1")
    pg.click("#pdfSplit")
    wait_until(pg, "document.querySelectorAll('#results li').length >= 2", 15000)
    check("PDF split adds a result with SHA-256", any("trim_a-pages.pdf" in t and _re.search(r"SHA-256 [0-9a-f]{64}", t) for t in pg.locator("#results li").all_inner_texts()))
    pg.click("#pdfExtractText")
    wait_until(pg, "document.getElementById('pdfTextOut').value.indexOf('Alpha Page') >= 0", 15000)
    check("PDF text extraction finds Alpha Page", "Alpha Page" in pg.input_value("#pdfTextOut"))

    # Batch D: Sketch diagrams (via vendored Rough.js)
    pg.click("#tab-diagram")
    wait_until(pg, "document.querySelectorAll('#diagSvg path').length > 0", 10000)
    check("Rough.js renders sketch SVG paths", pg.locator("#diagSvg path").count() > 0)
    before_res = pg.locator("#results li").count()
    pg.click("#diagSaveSvg")
    wait_until(pg, f"document.querySelectorAll('#results li').length > {before_res}", 10000)
    check("diagram SVG export added with SHA-256", any("trimtuck-diagram.svg" in t and _re.search(r"SHA-256 [0-9a-f]{64}", t) for t in pg.locator("#results li").all_inner_texts()))

    # Batch E: OCR measured deferral & 25 MiB cap probe
    pg.click("#tab-ocr")
    check("OCR tab reports measured deferral", "tesseract.js" in pg.locator("#ocrReport").inner_text() and "Deferred" in pg.locator("#ocrReport").inner_text())
    pg.set_input_files("#ocrProbe", png_path)
    wait_until(pg, "document.getElementById('ocrBudgetMsg').textContent.indexOf('25 MiB') >= 0", 10000)
    check("OCR budget probe checks 25 MiB cap", "within the 25 MiB OCR file cap" in pg.locator("#ocrBudgetMsg").inner_text())

    # Mobile overflow
    overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("no horizontal overflow at 390px", overflow <= 0, overflow)
    browser.close()

print("errors:", errors)
check("no console or page errors", not errors, errors)
failed = [n for n, ok in checks if not ok]
print("total", len(checks), "failed", len(failed))
sys.exit(1 if failed else 0)
