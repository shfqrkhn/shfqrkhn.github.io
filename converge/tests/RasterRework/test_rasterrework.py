"""RasterRework Tools harness (Playwright, chromium, headless).

Run:  python test_rasterrework.py [--url URL] [--src PATH] [--port 8841] [--strip-csp]
  --url        test an already served or built page
  default      copy sources/apps/APPS-TOOL-RasterRework-v*.html and serve it with its Content-Security-Policy intact,
               so a blocked script, style, image or camera call fails the run. --strip-csp removes the policy in the copy.
Exit code 0 when every check passes. Fixtures are generated here; no personal data is used.
"""
import sys, os, glob, time, base64, struct, argparse, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--url")
ap.add_argument("--src")
ap.add_argument("--port", type=int, default=8841)
ap.add_argument("--strip-csp", action="store_true")
args = ap.parse_args()

srv = None
if args.url:
    URL = args.url
else:
    from serve_page import prepare
    src = args.src or sorted(glob.glob(os.path.join(ROOT, "sources", "apps", "APPS-TOOL-RasterRework-v*.html")))[-1]
    srv, URL = prepare(src, args.port, strip=args.strip_csp)

TMP = tempfile.mkdtemp(prefix="rr_")
RESULTS = []
PRIVATE_LAT = struct.pack("<6I", 12345, 1, 6789, 1, 4321, 1)
PRIVATE_LON = struct.pack("<6I", 54321, 1, 9876, 1, 1234, 1)


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (("  [" + str(detail)[:300] + "]") if (detail and not cond) else ""))


def entry(tag, typ, count, value):
    return struct.pack("<HHI", tag, typ, count) + value.ljust(4, b"\0")


def jpeg_with_xmp_ext_gps(base):
    """GPS only in an Extended XMP APP1 segment (not the classic Exif GPS IFD)."""
    xml = b'<rdf:RDF xmlns:exif="http://ns.adobe.com/exif/1.0/"><exif:GPSLatitude>45,30N</exif:GPSLatitude></rdf:RDF>'
    payload = b"http://ns.adobe.com/xmp/extension/\0" + (b"\xab" * 16) + struct.pack(">II", len(xml), 0) + xml
    seg = b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload
    return base[:2] + seg + base[2:]


def jpeg_with_gps(base):
    """Insert an Exif segment holding a Make tag and a GPS block (latitude and longitude) right after the SOI marker."""
    ifd0_len = 2 + 2 * 12 + 4
    gps_at = 8 + ifd0_len
    gps_len = 2 + 4 * 12 + 4
    data_at = gps_at + gps_len
    tiff = b"II*\x00" + struct.pack("<I", 8)
    tiff += struct.pack("<H", 2) + entry(0x010F, 2, 4, b"Tst\0") + entry(0x8825, 4, 1, struct.pack("<I", gps_at)) + struct.pack("<I", 0)
    tiff += struct.pack("<H", 4) + entry(1, 2, 2, b"N\0") + entry(2, 5, 3, struct.pack("<I", data_at)) + entry(3, 2, 2, b"W\0") + entry(4, 5, 3, struct.pack("<I", data_at + 24)) + struct.pack("<I", 0)
    tiff += PRIVATE_LAT + PRIVATE_LON
    body = b"Exif\0\0" + tiff
    return base[:2] + b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body + base[2:]


def exif_tags(jpeg):
    """IFD0 tag numbers of the first Exif segment, or None."""
    pos = 2
    while pos + 4 <= len(jpeg) and jpeg[pos] == 0xFF and jpeg[pos + 1] not in (0xDA, 0xD9):
        ln = struct.unpack(">H", jpeg[pos + 2:pos + 4])[0]
        if jpeg[pos + 1] == 0xE1 and jpeg[pos + 4:pos + 10] == b"Exif\0\0":
            t = pos + 10
            ifd = t + struct.unpack("<I", jpeg[t + 4:t + 8])[0]
            n = struct.unpack("<H", jpeg[ifd:ifd + 2])[0]
            return [struct.unpack("<H", jpeg[ifd + 2 + 12 * i:ifd + 4 + 12 * i])[0] for i in range(n)]
        pos += 2 + ln
    return None


def until(pg, fn, timeout=10):
    """Poll a page function until it is truthy. wait_for_function evaluates a string, which the page policy forbids."""
    end = time.time() + timeout
    while time.time() < end:
        if pg.evaluate(fn):
            return True
        time.sleep(0.05)
    raise AssertionError("timed out waiting for " + fn)


def write(name, data):
    p = os.path.join(TMP, name)
    open(p, "wb").write(data)
    return p


def data_url_bytes(url):
    return base64.b64decode(url.split(",", 1)[1])


PDF_JS = """async(spec)=>{const d=await PDFLib.PDFDocument.create();for(const [w,h] of spec)d.addPage([w,h]);return Array.from(await d.save())}"""
READ_JS = """async(a)=>{const d=await PDFLib.PDFDocument.load(new Uint8Array(a));return d.getPages().map(p=>[Math.round(p.getWidth()),Math.round(p.getHeight()),p.getRotation().angle])}"""
JPEG_JS = """async()=>{const c=document.createElement('canvas');c.width=48;c.height=32;const x=c.getContext('2d');x.fillStyle='#c33';x.fillRect(0,0,48,32);x.fillStyle='#39c';x.fillRect(8,8,24,16);
const b=await new Promise(r=>c.toBlob(r,'image/jpeg',.9));return Array.from(new Uint8Array(await b.arrayBuffer()))}"""
DIM_JS = """async(a)=>{const b=await createImageBitmap(new Blob([new Uint8Array(a)]));return [b.width,b.height]}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        ctx = br.new_context(accept_downloads=True, permissions=["camera"])
        pg = ctx.new_page()
        problems = []
        pg.on("console", lambda m: problems.append(m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: problems.append(str(e)))
        pg.goto(URL)
        pg.wait_for_selector("#t-qr")

        check("page loads with three tabs", pg.locator("[role=tab]").count() == 3 and pg.title() == "RasterRework Tools", pg.title())
        check("libraries are present", pg.evaluate("typeof qrcode==='function'&&typeof jsQR==='function'&&typeof PDFLib==='object'"))

        # QR make
        pg.fill("#qr-text", "hello omnevum")
        until(pg, "() => document.getElementById('qr-img').src.startsWith('data:image/png;base64,')")
        src = pg.get_attribute("#qr-img", "src")
        png = data_url_bytes(src)
        check("QR tab makes a PNG data URL for text", png[:8] == b"\x89PNG\r\n\x1a\n" and not pg.is_hidden("#qr-img") and pg.is_enabled("#qr-png"), src[:40])
        qr_png = write("qr.png", png)
        with pg.expect_download() as dl:
            pg.click("#qr-png")
        check("QR PNG download works", dl.value.suggested_filename == "qr-code.png" and open(dl.value.path(), "rb").read(8) == b"\x89PNG\r\n\x1a\n")
        with pg.expect_download() as dl:
            pg.click("#qr-svg")
        svg = open(dl.value.path(), encoding="utf-8").read()
        check("QR SVG download works", svg.startswith("<svg") and "<path" in svg)

        # QR read: the page reads its own code back (jsQR in headless Chromium)
        pg.set_input_files("#scan-file", qr_png)
        until(pg, "() => !document.getElementById('scan-out').hidden")
        check("QR read decodes an uploaded image", pg.inner_text("#scan-out") == "hello omnevum", pg.inner_text("#scan-out"))

        # Wi-Fi payload
        pg.select_option("#qr-kind", "wifi")
        pg.fill("#qr-ssid", "My;Net")
        pg.fill("#qr-pass", "p:ss")
        pg.check("#qr-hid")
        until(pg, "() => !document.getElementById('qr-img').hidden")
        wifi_png = write("wifi.png", data_url_bytes(pg.get_attribute("#qr-img", "src")))
        pg.set_input_files("#scan-file", wifi_png)
        until(pg, "() => document.getElementById('scan-out').textContent.startsWith('WIFI:')")
        check("Wi-Fi payload is escaped and survives a read back", pg.inner_text("#scan-out") == "WIFI:T:WPA;S:My\\;Net;P:p\\:ss;H:true;;", pg.inner_text("#scan-out"))
        pg.select_option("#qr-kind", "text")

        # camera with the policy intact
        pg.click("#cam-go")
        until(pg, "() => document.getElementById('cam').videoWidth>0", 15)
        check("camera starts", not pg.is_hidden("#cam") and not pg.is_hidden("#cam-stop"))
        pg.click("#cam-stop")
        check("camera stops", pg.is_hidden("#cam") and not pg.is_hidden("#cam-go"))

        # PDF: merge, rotate, reorder, pick
        pg.click("#t-pdf")
        a = write("a.pdf", bytes(pg.evaluate(PDF_JS, [[200, 200], [200, 200]])))
        b = write("b.pdf", bytes(pg.evaluate(PDF_JS, [[300, 100]])))
        pg.set_input_files("#pdf-add", [a, b])
        until(pg, "() => document.querySelectorAll('#pdf-list li').length===3")
        check("PDF tab lists the pages of two files", pg.locator("#pdf-list li").count() == 3)
        pg.click("#pdf-list button[data-act=right][data-k='0']")
        pg.click("#pdf-list button[data-act=up][data-k='2']")
        with pg.expect_download() as dl:
            pg.click("#pdf-save")
        out = open(dl.value.path(), "rb").read()
        info = pg.evaluate(READ_JS, list(out))
        check("PDF tab merges, rotates and reorders", dl.value.suggested_filename == "merged.pdf" and info == [[200, 200, 90], [300, 100, 0], [200, 200, 0]], info)
        pg.fill("#pdf-range", "1,3")
        pg.click("#pdf-pick")
        with pg.expect_download() as dl:
            pg.click("#pdf-save-sel")
        info = pg.evaluate(READ_JS, list(open(dl.value.path(), "rb").read()))
        check("PDF tab saves the picked pages only", info == [[200, 200, 90], [200, 200, 0]], info)
        pg.click("#pdf-list button[data-act=del][data-k='0']")
        check("PDF tab removes a page", pg.locator("#pdf-list li").count() == 2)

        # photos to PDF
        pg.click("#pdf-clear")
        base = bytes(pg.evaluate(JPEG_JS))
        photo = write("photo.jpg", jpeg_with_gps(base))
        pg.set_input_files("#pdf-photos", photo)
        until(pg, "() => document.querySelectorAll('#pdf-list li').length===1")
        with pg.expect_download() as dl:
            pg.click("#pdf-save")
        data = open(dl.value.path(), "rb").read()
        info = pg.evaluate(READ_JS, list(data))
        check("photos become PDF pages at the photo size", info == [[48, 32, 0]], info)
        check("photo location is not carried into the PDF", PRIVATE_LAT not in data and b"Exif" not in data)

        # Image: remove location only
        pg.click("#t-img")
        check("fixture holds a location before the test", exif_tags(jpeg_with_gps(base)) == [0x010F, 0x8825])
        pg.set_input_files("#im-file", write("gps.jpg", jpeg_with_gps(base)))
        until(pg, "() => !document.getElementById('im-save').disabled")
        with pg.expect_download() as dl:
            pg.click("#im-save")
        out = open(dl.value.path(), "rb").read()
        check("image tab removes GPS and keeps other tags", exif_tags(out) == [0x010F], exif_tags(out))
        check("no coordinate bytes remain", PRIVATE_LAT not in out and PRIVATE_LON not in out)
        check("image data is untouched and still decodes", out.endswith(base[2:]) and pg.evaluate(DIM_JS, list(out)) == [48, 32], len(out))
        check("image tab says the location was removed", "Location removed" in pg.inner_text("#im-msg"), pg.inner_text("#im-msg"))
        pg.set_input_files("#im-file", write("plain.jpg", base))
        until(pg, "() => document.getElementById('im-msg').textContent.startsWith('No location')")
        check("image tab reports a file with no location", "No location found" in pg.inner_text("#im-msg"), pg.inner_text("#im-msg"))
        ext = jpeg_with_xmp_ext_gps(base)
        check("extended XMP fixture still names GPS before strip", b"GPSLatitude" in ext)
        pg.set_input_files("#im-file", write("xmp-gps.jpg", ext))
        until(pg, "() => document.getElementById('im-msg').textContent.startsWith('Location removed')")
        with pg.expect_download() as dl:
            pg.click("#im-save")
        xout = open(dl.value.path(), "rb").read()
        check("image tab strips GPS from extended XMP", b"GPSLatitude" not in xout and b"45,30" not in xout, b"GPSLatitude" in ext)

        # Image: resize, convert, compress
        pg.select_option("#im-mode", "re")
        pg.fill("#im-max", "24")
        pg.select_option("#im-fmt", "png")
        until(pg, "() => document.getElementById('im-msg').textContent.includes('24 x 16')", 10)
        with pg.expect_download() as dl:
            pg.click("#im-save")
        out = open(dl.value.path(), "rb").read()
        check("image tab resizes and converts to PNG", out[:8] == b"\x89PNG\r\n\x1a\n" and pg.evaluate(DIM_JS, list(out)) == [24, 16] and dl.value.suggested_filename.endswith(".png"), dl.value.suggested_filename)

        pg.select_option("#im-fmt", "jpeg")
        pg.fill("#im-max", "")
        pg.set_input_files("#im-file", write("gps2.jpg", jpeg_with_gps(base)))
        until(pg, "() => document.getElementById('im-msg').textContent.includes('48 x 32')", 10)
        with pg.expect_download() as dl:
            pg.click("#im-save")
        out = open(dl.value.path(), "rb").read()
        check("re-saving a JPEG drops the location", out[:2] == b"\xff\xd8" and PRIVATE_LAT not in out and exif_tags(out) is None, exif_tags(out))

        check("no console errors or blocked requests", not problems, problems)
        br.close()


try:
    main()
finally:
    if srv:
        srv.shutdown()

bad = [r for r in RESULTS if not r[1]]
print("\n%d checks, %d failed" % (len(RESULTS), len(bad)))
sys.exit(1 if bad else 0)
