"""TrimTuck 1.2.0 (Phase 9): camera data view (exifr lite), turn and mirror, EXIF orientation, and one PDF from images.
Runs against the built page (python builder/build.py first). Needs Pillow to make test JPEGs. Screenshot goes to the temp folder."""
import base64
import io, io, os, pathlib, struct, sys, tempfile, time, zlib
from PIL import Image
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


def jpeg(path, w, h, orientation=1, gps=True):
    im = Image.new("RGB", (w, h))
    for x in range(w):
        for y in range(h):
            im.putpixel((x, y), (255, 0, 0) if x < w // 2 else (0, 0, 255))
    ex = Image.Exif()
    ex[0x010F] = "TestCam"      # Make
    ex[0x0110] = "Model Z"      # Model
    ex[0x0112] = orientation    # Orientation
    if gps:
        ex[0x8825] = {1: "N", 2: (51.0, 30.0, 0.0), 3: "W", 4: (0.0, 6.0, 0.0)}
    im.save(path, "JPEG", quality=95, exif=ex)


def png(w, h):
    rows = []
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            row += bytes((255, 0, 0) if x < w // 2 else (0, 0, 255))
        rows.append(bytes(row))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))


def saved(pg, name):
    with pg.expect_download() as d:
        pg.locator("#results a", has_text=name).first.click()
    return open(d.value.path(), "rb").read()


def pixel(pg, data, x, y):
    return pg.evaluate("""async ([b64, x, y]) => { const s = atob(b64), u = new Uint8Array(s.length);
        for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
        const bm = await createImageBitmap(new Blob([u])); const c = document.createElement('canvas');
        c.width = bm.width; c.height = bm.height; const g = c.getContext('2d'); g.drawImage(bm, 0, 0);
        return [bm.width, bm.height, Array.from(g.getImageData(x, y, 1, 1).data.slice(0, 3))]; }""", [base64.b64encode(data).decode(), x, y])


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(page_path.as_uri())
    pg.wait_for_selector("#files")
    check("exifr loads under the page CSP", pg.evaluate("() => !!(window.exifr && window.exifr.parse)"))

    a = os.path.join(tmp, "tt_cam.jpg"); jpeg(a, 40, 20)
    b = os.path.join(tmp, "tt_rot6.jpg"); jpeg(b, 40, 20, orientation=6, gps=False)
    c = os.path.join(tmp, "tt_plain.png"); open(c, "wb").write(png(40, 20))
    pg.set_input_files("#files", [a, b, c])
    wait_until(pg, "() => document.getElementById('count').textContent.indexOf('3 of 30') >= 0")
    items = pg.locator("#items li").all_inner_texts()
    rot = [t for t in items if "tt_rot6.jpg" in t]
    check("an EXIF orientation 6 photo is stood upright (20 by 40)", rot and "20 by 40 px" in rot[0], items)

    cam = pg.locator("#items li", has_text="tt_cam.jpg").locator("details.meta")
    cam.locator("summary").click()
    end = time.time() + 20
    while "Reading" in cam.locator("p").inner_text() and time.time() < end:
        time.sleep(0.1)
    txt = cam.locator("p").inner_text()
    check("camera data shows maker and model", "Camera maker: TestCam" in txt and "Camera model: Model Z" in txt, txt)
    check("camera data shows the GPS location", "GPS location: 51.50000, -0.10000" in txt, txt)
    plain = pg.locator("#items li", has_text="tt_plain.png").locator("details.meta")
    plain.locator("summary").click()
    end = time.time() + 20
    while "Reading" in plain.locator("p").inner_text() and time.time() < end:
        time.sleep(0.1)
    check("a PNG with no camera data says so", "No camera data" in plain.locator("p").inner_text(), plain.locator("p").inner_text())
    pg.locator("#panel-images").screenshot(path=os.path.join(tmp, "trimtuck-camera-data.png"))

    pg.click("#stripOnly")
    wait_until(pg, "() => document.querySelectorAll('#results li').length >= 2")
    kept = saved(pg, "tt_rot6-no-camera-data.jpg")
    shown = Image.open(io.BytesIO(kept))
    check("strip-only keeps a rotated photo upright, with no other camera data",
          dict(shown.getexif()) == {0x0112: 6}, dict(shown.getexif()))
    pg.click("#clear")

    # Turn 90 right and mirror, on the PNG only (filter does not limit processing, so remove the JPEGs)
    for name in ("tt_cam.jpg", "tt_rot6.jpg"):
        pg.locator("#items li", has_text=name).get_by_role("button", name="Remove " + name).click()
    pg.select_option("#turn", "90")
    pg.click("#make")
    wait_until(pg, "() => document.querySelectorAll('#results li').length >= 1")
    w, h, px = pixel(pg, saved(pg, "tt_plain-trimmed.png"), 0, 0)
    check("turn 90 right makes 20 by 40", (w, h) == (20, 40), (w, h))
    check("turn 90 right puts the red left half on top", px[0] > 200 and px[2] < 50, px)
    pg.click("#clear")
    pg.select_option("#turn", "0")
    pg.check("#mirror")
    pg.click("#make")
    wait_until(pg, "() => document.querySelectorAll('#results li').length >= 1")
    w, h, px = pixel(pg, saved(pg, "tt_plain-trimmed.png"), 0, 0)
    check("mirror keeps the size", (w, h) == (40, 20), (w, h))
    check("mirror puts blue on the left", px[2] > 200 and px[0] < 50, px)
    pg.uncheck("#mirror")
    pg.click("#clear")

    # One PDF from two images (the PNG plus the camera JPEG again); WebP output falls back to JPEG inside the PDF
    pg.set_input_files("#files", [a])
    wait_until(pg, "() => document.getElementById('count').textContent.indexOf('2 of 30') >= 0")
    pg.select_option("#format", "image/webp")
    pg.click("#toPdf")
    wait_until(pg, "() => document.querySelectorAll('#results li').length >= 1")
    check("PDF status counts the pages", "Made a PDF of 2 page(s)." in pg.locator("#status").inner_text(), pg.locator("#status").inner_text())
    data = saved(pg, "trimtuck-images.pdf")
    sizes = pg.evaluate("""async (b64) => { const s = atob(b64), u = new Uint8Array(s.length);
        for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
        const d = await PDFLib.PDFDocument.load(u); return d.getPages().map(p => [p.getWidth(), p.getHeight()]); }""", base64.b64encode(data).decode())
    check("PDF pages match the images at 96 dpi", sizes == [[30, 15], [30, 15]], sizes)
    check("the PDF holds no camera data", b"TestCam" not in data)
    check("buttons are enabled again", pg.evaluate("() => !document.getElementById('toPdf').disabled && !document.getElementById('make').disabled"))
    overflow = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("no horizontal overflow at 390px", overflow <= 0, overflow)
    browser.close()

print("errors:", errors)
check("no console or page errors", not errors, errors)
failed = [n for n, ok in checks if not ok]
print("total", len(checks), "failed", len(failed))
sys.exit(1 if failed else 0)
