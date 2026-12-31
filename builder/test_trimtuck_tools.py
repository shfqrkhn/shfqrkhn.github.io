"""TrimTuck's cover boxes and secret splitting, on the source page expanded as the build does. Synthetic data."""
import base64
import functools
import hashlib
import io
import itertools
import shutil
import struct
import sys
import tempfile
import threading
import unittest
import zlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the libraries are inlined by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-TOOL-TrimTuck-v1.2.0.html"
HIDDEN = b"PRIVATE-COMMENT-9137"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def noise_png(width=160, height=120):
    """An RGB PNG of repeatable noise (no pixel is solid black) with a text chunk standing in for metadata."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    seed, rows = b"cover", []
    for y in range(height):
        row = b""
        while len(row) < width * 3:
            seed = hashlib.sha256(seed).digest()
            row += bytes(40 + b % 200 for b in seed)
        rows.append(b"\0" + row[:width * 3])
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"tEXt", b"Comment\0" + HIDDEN) + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))


def gf_mul(a, b):
    """GF(256) with the AES polynomial, written independently of the page, to check its shares."""
    out = 0
    while b:
        if b & 1:
            out ^= a
        a = (a << 1) ^ (0x11B if a & 0x80 else 0)
        b >>= 1
    return out


def gf_inv(a):
    return next(x for x in range(1, 256) if gf_mul(a, x) == 1)


def at_zero(points):
    total = 0
    for x, y in points:
        term = y
        for other, _ in points:
            if other != x:
                term = gf_mul(term, gf_mul(other, gf_inv(other ^ x)))
        total ^= term
    return total


class TrimTuckTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, folder)
        (Path(folder) / "index.html").write_bytes(expand_source(SOURCE).encode("utf-8"))
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        context = self.browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.page.set_default_timeout(10000)
        self.problems = []
        self.page.on("console", lambda m: m.type in ("error", "warning") and self.problems.append(m.text))
        self.page.on("pageerror", lambda e: self.problems.append(str(e)))
        self.page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                     or self.problems.append("network " + r.url))
        self.page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.problems, [])

    # Blot Badger: cover boxes

    def load(self):
        self.source = noise_png()
        self.page.set_input_files("#badgerFile", {"name": "chat.png", "mimeType": "image/png", "buffer": self.source})
        expect(self.page.locator("#badgerWork")).to_be_visible()

    def saved(self):
        self.page.click("#badgerSave")
        link = self.page.locator("#results a[download]").last
        expect(link).to_be_visible()
        with self.page.expect_download() as got:
            link.click()
        return got.value.suggested_filename, Path(got.value.path()).read_bytes()

    def pixels(self, data, kind="image/png"):
        """[r, g, b] rows of a picture, decoded by the browser."""
        flat, width = self.page.evaluate("""async url => { const img = new Image(); img.src = url; await img.decode();
            const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
            const g = c.getContext('2d'); g.drawImage(img, 0, 0);
            return [Array.from(g.getImageData(0, 0, c.width, c.height).data), c.width]; }""",
                                         "data:%s;base64,%s" % (kind, base64.b64encode(data).decode()))
        return [[tuple(flat[i:i + 3]) for i in range(y, y + width * 4, 4)] for y in range(0, len(flat), width * 4)]

    def box(self, x, y, w, h):
        """Drag a box on the shown picture, in picture pixels."""
        canvas = self.page.locator("#badgerCanvas")
        canvas.scroll_into_view_if_needed()
        at = canvas.evaluate("c => { const r = c.getBoundingClientRect(); return [r.left + c.clientLeft, r.top + c.clientTop, c.clientWidth / c.width]; }")
        self.page.mouse.move(at[0] + x * at[2], at[1] + y * at[2])
        self.page.mouse.down()
        self.page.mouse.move(at[0] + (x + w) * at[2], at[1] + (y + h) * at[2], steps=4)
        self.page.mouse.up()

    def inside(self, rows, x, y, w, h):
        return [rows[j][i] for j in range(y, y + h) for i in range(x, x + w)]

    def form_pdf(self):
        return base64.b64decode(self.page.evaluate("""async () => {
            const doc = await PDFLib.PDFDocument.create(), page = doc.addPage([400, 400]), form = doc.getForm();
            const at = y => ({ x: 20, y: y, width: 200, height: 24 });
            form.createTextField('name').addToPage(page, at(340));
            form.createCheckBox('agree').addToPage(page, at(300));
            const d = form.createDropdown('colour'); d.addOptions(['Red', 'Blue']); d.addToPage(page, at(260));
            return await doc.saveAsBase64(); }"""))

    def read_form(self, data):
        return self.page.evaluate("""async b => { const form = (await PDFLib.PDFDocument.load(b)).getForm();
            if (!form.getFields().length) return [];
            return [form.getTextField('name').getText(), form.getCheckBox('agree').isChecked(), form.getDropdown('colour').getSelected()]; }""",
                                  base64.b64encode(data).decode())

    def test_resume_restores_scroll_after_reload(self):
        self.page.set_viewport_size({"width": 390, "height": 400})
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.trimtuck.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        restored = self.page.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=60)

    def test_fill_a_pdf_form(self):
        self.page.click("#tab-pdf")
        self.page.set_input_files("#pdfFiles", {"name": "f.pdf", "mimeType": "application/pdf", "buffer": self.form_pdf()})
        self.page.click("#formShow")
        self.page.get_by_label("name", exact=True).fill("A Writer")
        self.page.get_by_label("agree", exact=True).check()
        self.page.get_by_label("colour", exact=True).select_option("Blue")
        self.page.click("#formSave")
        expect(self.page.locator("#results a[download]")).to_have_count(1)
        with self.page.expect_download() as got:
            self.page.locator("#results a[download]").click()
        self.assertEqual(got.value.suggested_filename, "f-filled.pdf")
        self.assertEqual(self.read_form(Path(got.value.path()).read_bytes()), ["A Writer", True, ["Blue"]])
        self.page.check("#formFlat")
        self.page.click("#formSave")
        expect(self.page.locator("#results a[download]")).to_have_count(2)
        with self.page.expect_download() as got:
            self.page.locator("#results a[download]").last.click()
        self.assertEqual(self.read_form(Path(got.value.path()).read_bytes()), [])
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)

    def test_locking_answers_leaves_signature_fields_alone(self):
        signed = base64.b64decode(self.page.evaluate("""async () => {
            const L = PDFLib, doc = await L.PDFDocument.create(), page = doc.addPage([400, 400]);
            doc.getForm().createTextField('name').addToPage(page, { x: 20, y: 340, width: 200, height: 24 });
            const sig = doc.context.register(doc.context.obj({ Type: 'Annot', Subtype: 'Widget', FT: 'Sig',
                Rect: [20, 40, 220, 80], T: L.PDFString.of('sign'), P: page.ref, F: 4 }));
            page.node.addAnnot(sig); doc.getForm().acroForm.addField(sig);
            return await doc.saveAsBase64(); }"""))
        self.page.click("#tab-pdf")
        self.page.set_input_files("#pdfFiles", {"name": "s.pdf", "mimeType": "application/pdf", "buffer": signed})
        self.page.click("#formShow")
        self.page.get_by_label("name", exact=True).fill("A Writer")
        self.page.check("#formFlat")
        self.page.click("#formSave")
        expect(self.page.locator("#results a[download]")).to_have_count(1)
        with self.page.expect_download() as got:
            self.page.locator("#results a[download]").click()
        kept = self.page.evaluate("""async b => (await PDFLib.PDFDocument.load(b)).getForm().getFields()
            .map(f => [f.constructor === PDFLib.PDFSignature, f.getName()])""",
                                  base64.b64encode(Path(got.value.path()).read_bytes()).decode())
        self.assertEqual(kept, [[True, "sign"]])

    def test_pdf_without_a_form_says_so(self):
        plain = base64.b64decode(self.page.evaluate(
            "async () => { const d = await PDFLib.PDFDocument.create(); d.addPage(); return await d.saveAsBase64(); }"))
        self.page.click("#tab-pdf")
        self.page.set_input_files("#pdfFiles", {"name": "p.pdf", "mimeType": "application/pdf", "buffer": plain})
        self.page.click("#formShow")
        expect(self.page.locator("#status")).to_contain_text("No fill-in fields")
        self.assertFalse(self.page.locator("#formSave").is_visible())

    def test_solid_box_removes_pixels_and_metadata(self):
        self.load()
        before = self.pixels(self.source)
        self.box(20, 30, 60, 40)
        expect(self.page.locator("#badgerMsg")).to_contain_text("1 box")
        name, data = self.saved()
        self.assertEqual(name, "chat-covered.png")
        self.assertNotIn(HIDDEN, data)
        self.assertNotIn(b"tEXt", data)
        after = self.pixels(data)
        self.assertEqual((len(after), len(after[0])), (120, 160))
        self.assertEqual(set(self.inside(after, 22, 32, 56, 36)), {(0, 0, 0)})
        self.assertEqual(self.inside(after, 100, 80, 50, 30), self.inside(before, 100, 80, 50, 30))

    def test_pixelate_and_blur_keep_no_original_pixels(self):
        for style in ("pixel", "blur"):
            with self.subTest(style):
                self.page.reload()
                self.load()
                before = self.pixels(self.source)
                self.page.select_option("#badgerStyle", style)
                self.box(16, 16, 96, 72)
                after = self.pixels(self.saved()[1])
                old, new = self.inside(before, 20, 20, 88, 64), self.inside(after, 20, 20, 88, 64)
                self.assertLess(sum(a == b for a, b in zip(old, new)), len(old) // 100)
                # smoothed: neighbours differ far less than in the noise
                rough = lambda p: sum(abs(p[i][0] - p[i + 1][0]) for i in range(len(p) - 1) if (i + 1) % 88) / len(p)
                self.assertLess(rough(new), rough(old) / 5)

    def test_choosing_a_style_leaves_drawn_boxes_alone(self):
        self.load()
        self.box(10, 10, 60, 40)  # solid
        self.page.select_option("#badgerStyle", "blur")
        self.box(80, 60, 60, 40)
        self.page.click("#badgerNext")
        expect(self.page.locator("#badgerMsg")).to_contain_text("Box 1 of 2 chosen (solid black)")
        self.page.select_option("#badgerStyle", "pixel")
        rows = self.pixels(self.saved()[1])
        self.assertEqual(set(self.inside(rows, 12, 12, 56, 36)), {(0, 0, 0)})

    def test_keyboard_add_move_remove_and_jpeg(self):
        self.load()
        self.page.focus("#badgerAdd")
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#badgerMsg")).to_contain_text("1 box")
        self.page.focus("#badgerCanvas")
        for key, times in (("Shift+ArrowLeft", 2), ("ArrowLeft", 40), ("ArrowUp", 40), ("Shift+ArrowDown", 1)):
            for _ in range(times):
                self.page.keyboard.press(key)
        self.page.select_option("#badgerType", "image/jpeg")
        name, data = self.saved()
        self.assertEqual(name, "chat-covered.jpg")
        self.assertNotIn(b"Exif", data)
        after = self.pixels(data, "image/jpeg")
        self.assertLess(max(sum(p) for p in self.inside(after, 2, 2, 20, 10)), 30)  # moved into the corner
        self.page.click("#badgerRemove")
        expect(self.page.locator("#badgerMsg")).to_contain_text("0 boxes")
        self.page.click("#badgerSave")
        expect(self.page.locator("#badgerMsg")).to_contain_text("Draw at least one box")

    def test_blot_badger_says_what_it_does_and_refuses_non_pictures(self):
        text = self.page.inner_text("#badger")
        for part in ("Blot Badger", "Solid", "can sometimes be undone", "Nothing is detected for you"):
            self.assertIn(part, text)
        self.page.set_input_files("#badgerFile", {"name": "a.png", "mimeType": "image/png", "buffer": b"words"})
        expect(self.page.locator("#badgerMsg")).to_contain_text("could not be opened")
        self.assertFalse(self.page.locator("#badgerWork").is_visible())

    # Shard Shepherd: Shamir sharing

    def run_js(self, body, arg=None):
        return self.page.evaluate("async a => { const C = window.OmnevumTrimTuck; %s }" % body, arg)

    def split(self, secret, k, n):
        return self.run_js("return C.splitSecret(a[0], a[1], a[2]);", [secret, k, n])

    def combine(self, shares):
        return self.run_js("try { return [await C.combineShares(a), null]; } catch (e) { return [null, e.message]; }", shares)

    def test_any_k_shares_rebuild(self):
        secret = "correct horse, caf\u00e9 \U0001F511"
        shares = self.split(secret, 3, 5)
        self.assertEqual(len(shares), 5)
        for group in itertools.combinations(shares, 3):
            self.assertEqual(self.combine(list(group))[0], secret)
        self.assertEqual(self.combine(list(reversed(shares)))[0], secret)
        self.assertNotIn(secret, " ".join(shares))
        self.assertNotEqual(self.split(secret, 3, 5), shares)  # fresh randomness every time
        for k, n in ((2, 2), (16, 16)):
            self.assertEqual(self.combine(self.split("x", k, n))[0], "x")

    def test_shares_are_shamir_over_gf256(self):
        """Rebuilt here with separate arithmetic: the constant term is the secret then 4 bytes of its SHA-256."""
        secret = b"abc secret"
        shares = self.split(secret.decode(), 3, 4)
        parts = [s.split("-") for s in shares[1:]]
        data = [(int(p[2]), bytes.fromhex(p[4])) for p in parts]
        rebuilt = bytes(at_zero([(x, ys[i]) for x, ys in data]) for i in range(len(data[0][1])))
        self.assertEqual(rebuilt, secret + hashlib.sha256(secret).digest()[:4])

    def test_bad_shares_are_refused(self):
        one, two = self.split("alpha", 3, 5), self.split("bravo", 3, 5)
        self.assertIn("needs 3", self.combine(one[:2])[1])
        self.assertIn("different", self.combine(one[:2] + two[2:3])[1])
        self.assertIn("same share", self.combine([one[0], one[0], one[1]])[1])
        typo = one[0][:-6] + ("0" if one[0][-6] != "0" else "1") + one[0][-5:]
        self.assertIn("typed wrong", self.combine([typo, one[1], one[2]])[1])
        self.assertIn("not a share", self.combine(["hello", one[1], one[2]])[1])
        for secret, k, n in (("", 2, 3), ("x", 1, 3), ("x", 4, 3), ("x", 2, 17), ("x" * 1025, 2, 3), ("x", 2.5, 3)):
            with self.subTest((len(secret), k, n)):
                self.assertTrue(self.run_js("try { await C.splitSecret(a[0], a[1], a[2]); return false; } "
                                            "catch (e) { return true; }", [secret, k, n]))

    def test_shard_shepherd_page(self):
        self.page.click("#tab-lock")
        text = self.page.inner_text("#shepherd")
        for part in ("Shard Shepherd", "Fewer than K", "reveal nothing", "gone for good"):
            self.assertIn(part, text)
        self.page.fill("#shardSecret", "the blue door")
        self.page.fill("#shardN", "4")
        self.page.fill("#shardK", "2")
        self.page.press("#shardSplit", "Enter")
        expect(self.page.locator("#shardShares")).to_have_value(__import__("re").compile("TT1-"))
        lines = self.page.input_value("#shardShares").strip().split("\n")
        self.assertEqual(len(lines), 4)
        self.page.fill("#shardIn", "  %s  \n\n%s\n" % (lines[3], lines[1]))
        self.page.click("#shardJoin")
        expect(self.page.locator("#shardOut")).to_have_value("the blue door")
        self.page.fill("#shardIn", lines[0])
        self.page.click("#shardJoin")
        expect(self.page.locator("#shardJoinMsg")).to_contain_text("needs 2")
        self.assertEqual(self.page.input_value("#shardOut"), "")
        self.page.click("#shardClear")
        for field in ("#shardSecret", "#shardShares", "#shardIn", "#shardOut"):
            self.assertEqual(self.page.input_value(field), "")
        self.assertEqual(self.page.evaluate("Object.keys(localStorage).filter(k => /shard|secret/i.test(k))"), [])

    def test_new_parts_fit_a_phone(self):
        self.load()
        self.box(10, 10, 40, 40)
        for tab, section in (("#tab-images", "#badger"), ("#tab-lock", "#shepherd")):
            self.page.click(tab)
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
            small = self.page.evaluate("""s => [...document.querySelectorAll(s + ' button, ' + s + ' input, ' + s + ' select, ' + s + ' textarea')]
              .filter(e => e.offsetParent && e.type !== 'file').filter(e => e.getBoundingClientRect().height < 44).map(e => e.outerHTML)""", section)
            self.assertEqual(small, [])
            bare = self.page.evaluate("""s => [...document.querySelectorAll(s + ' input, ' + s + ' select, ' + s + ' textarea')]
              .filter(e => !e.labels.length).map(e => e.id)""", section)
            self.assertEqual(bare, [])


class IntelInsightResume(unittest.TestCase):
    """Browser checks for IntelInsight, TrimTuck's evidence workbench."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, folder)
        source = Path(__file__).resolve().parents[1] / "sources/apps/APPS-TOOL-IntelInsight-v1.2.0.html"
        (Path(folder) / "index.html").write_bytes(expand_source(source).encode("utf-8"))
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def test_resume_restores_scroll_after_reload(self):
        ctx = self.browser.new_context(viewport={"width": 390, "height": 400})
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        page.set_default_timeout(10000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(self.url)
        page.evaluate("()=>window.scrollTo(0, 1000000000)")
        page.wait_for_timeout(450)
        before = page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.intelinsight.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        page.reload()
        page.wait_for_timeout(400)
        restored = page.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=60)
        self.assertEqual(errors, [])

    def test_map_requires_both_coordinates_but_accepts_zero(self):
        ctx = self.browser.new_context()
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        page.goto(self.url + "#analysis")
        page.locator("#mapLabel").fill("Test place")
        page.locator("#mapLat").fill("0")
        page.locator("#mapAdd").click()
        self.assertEqual(page.locator("#mapTable tbody tr").count(), 0)
        self.assertIn("Enter a place label", page.locator("#status").inner_text())
        page.locator("#mapLon").fill("0")
        page.locator("#mapAdd").click()
        self.assertEqual(page.locator("#mapTable tbody tr").count(), 1)
        self.assertIn("0, 0", page.locator("#mapTable tbody").inner_text())


if __name__ == "__main__":
    unittest.main()
