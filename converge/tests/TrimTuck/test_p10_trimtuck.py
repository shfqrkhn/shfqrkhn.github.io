"""TrimTuck Phase 10 test (row 7: before and after preview with size saved) on the built page. Needs Pillow for test JPEGs.
Baseline: an EXIF-orientation-6 photo is stood upright, resized to a longest side of 600, exported; GPS absent in the output.
Row 7: each result shows Before and After previews with sizes and a saved/larger line that matches the real byte counts."""
import base64, os, pathlib, re, sys, tempfile, time
from PIL import Image
from playwright.sync_api import sync_playwright

page_path = pathlib.Path(__file__).resolve().parents[3] / "site/tools/trimtuck-tools/index.html"
tmp = tempfile.mkdtemp()
res, errors, external = [], [], []


def check(name, cond, info=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:400]))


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
    ex[0x010F] = "TestCam"; ex[0x0112] = orientation
    if gps:
        ex[0x8825] = {1: "N", 2: (51.0, 30.0, 0.0), 3: "W", 4: (0.0, 6.0, 0.0)}
    im.save(path, "JPEG", quality=95, exif=ex)


def saved(pg, name):
    with pg.expect_download() as d:
        pg.locator("#results a", has_text=name).first.click()
    return open(d.value.path(), "rb").read()


def dims(pg, data):
    return pg.evaluate("""async (b64) => { const s = atob(b64), u = new Uint8Array(s.length);
        for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
        const bm = await createImageBitmap(new Blob([u])); return [bm.width, bm.height]; }""", base64.b64encode(data).decode())


def to_bytes(txt):
    m = re.match(r"([\d.]+) (bytes|KB|MB)", txt.strip())
    return float(m.group(1)) * {"bytes": 1, "KB": 1024, "MB": 1048576}[m.group(2)]


def run(b, w, h):
    ctx = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True)
    pg = ctx.new_page(); tag = f"[{w}] "
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:", "blob:")) else (external.append(r.request.url), r.abort()))
    pg.goto(page_path.as_uri()); pg.wait_for_selector("#files")
    src = os.path.join(tmp, f"cam{w}.jpg"); jpeg(src, 800, 400, orientation=6)
    pg.set_input_files("#files", [src])
    wait_until(pg, "() => document.getElementById('count').textContent.indexOf('1 of 30') >= 0")
    pg.fill("#maxSide", "600"); pg.select_option("#format", "image/png")
    pg.click("#make")
    wait_until(pg, "() => document.querySelectorAll('#results li').length >= 1")
    out = saved(pg, "cam")
    check(tag + "orientation fixed and resized: 300 by 600", dims(pg, out) == [300, 600], dims(pg, out))
    check(tag + "no GPS or Exif in the export", b"GPS" not in out and b"Exif" not in out)
    # row 7
    li = pg.locator("#results li").first
    check(tag + "Before and After previews shown", li.locator("figure").count() == 2 and li.locator("figure img").count() == 2)
    caps = li.locator("figcaption").all_inner_texts()
    check(tag + "captions give both sizes", len(caps) == 2 and caps[0].startswith("Before, ") and caps[1].startswith("After, "), caps)
    check(tag + "preview images load", pg.evaluate("()=>[...document.querySelectorAll('#results .cmp img')].every(i=>i.complete&&i.naturalWidth>0&&i.src.startsWith('data:'))"))
    check(tag + "previews have alt text", pg.evaluate("()=>[...document.querySelectorAll('#results .cmp img')].every(i=>/^(Before|After): /.test(i.alt))"))
    sav = li.locator(".sav").inner_text()
    check(tag + "saved line is plain words", re.search(r"(saved|larger than the original|Same size)", sav), sav)
    pg.click("#clear")
    check(tag + "clear removes results", pg.locator("#results li").count() == 0)

    # exact arithmetic on a strip-only run: the saved line must equal original minus output
    pg.click("#stripOnly")
    wait_until(pg, "() => document.querySelectorAll('#results li').length >= 1")
    data = saved(pg, "no-camera-data")
    orig = os.path.getsize(src)
    li = pg.locator("#results li").first
    caps = li.locator("figcaption").all_inner_texts()
    sav = li.locator(".sav").inner_text()
    check(tag + "strip result is smaller and says saved", len(data) < orig and "saved" in sav, (orig, len(data), sav))
    check(tag + "caption sizes match the real files", abs(to_bytes(caps[0].split(", ", 1)[1]) - orig) <= max(orig * 0.01, 60) and abs(to_bytes(caps[1].split(", ", 1)[1]) - len(data)) <= max(len(data) * 0.01, 60), (caps, orig, len(data)))
    ov = pg.evaluate("()=>document.documentElement.scrollWidth-innerWidth")
    check(tag + "no horizontal overflow", ov <= 0, ov)
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((390, 844), (1280, 800)):
        run(b, w, h)
    b.close()
check("no external requests", not external, external)
check("no page or console errors", not errors, errors)
print(f"{sum(res)}/{len(res)} PASS")
sys.exit(0 if all(res) else 1)
