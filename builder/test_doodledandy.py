"""DoodleDandy source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import shutil
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-GAME-DoodleDandy-v0.1.0.html"
STORE = "omn.games.doodledandy.v1"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class DoodleDandy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        shutil.copy(SOURCE, Path(temp.name) / "index.html")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=temp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(self.ctx.close)
        self.errors = []
        self.accept = True
        self.asked = []
        self.page = self.open()

    def open(self):
        page = self.ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", self.answer)
        page.goto(self.url)
        return page

    def answer(self, dialog):
        self.asked.append(dialog.message)
        dialog.accept() if self.accept else dialog.dismiss()

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name, page=None):
        (page or self.page).get_by_role("button", name=name, exact=True).click()

    def saved(self):
        return json.loads(self.raw())

    def raw(self, suffix=""):
        return self.page.evaluate("k => localStorage.getItem(k)", STORE + suffix)

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def stroke(self, a=(0.2, 0.5), b=(0.8, 0.5), page=None, selector="#sheet"):
        page = page or self.page
        page.locator(selector).scroll_into_view_if_needed()
        box = page.locator(selector).bounding_box()
        page.mouse.move(box["x"] + a[0] * box["width"], box["y"] + a[1] * box["height"])
        page.mouse.down()
        page.mouse.move(box["x"] + b[0] * box["width"], box["y"] + b[1] * box["height"], steps=6)
        page.mouse.up()

    def pixel(self, x, y, selector="#sheet"):
        """RGBA at a fraction of the canvas."""
        return self.page.evaluate("""([s, x, y]) => { const c = document.querySelector(s);
            return [...c.getContext('2d').getImageData(Math.floor(x * c.width), Math.floor(y * c.height), 1, 1).data]; }""",
                                  [selector, x, y])

    def inked(self, x, y):
        return self.pixel(x, y)[3] > 0

    def download(self, locator):
        with self.page.expect_download() as download:
            locator.click()
        return download.value.suggested_filename, Path(download.value.path()).read_bytes()

    def png_size(self, raw):
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
        return int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        script = text.split("<script>")[1].split("</script>")[0]
        style = text.split("<style>")[1].split("</style>")[0]
        for directive, body in (("script-src", script), ("style-src", style)):
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s 'sha256-%s'" % (directive, digest), text)
        self.assertNotIn("innerHTML", script)
        self.assertIsNone(re.search(r"@(?!media|keyframes|supports)[A-Za-z]", text))
        self.assertIsNone(re.search(r"https?://(?!www\.w3\.org/)", text))
        self.assertEqual(self.page.title(), "DoodleDandy")

    def test_drawing_colour_eraser_undo_redo_clear(self):
        self.click("Red")
        self.stroke()
        red = self.pixel(0.5, 0.5)
        self.assertGreater(red[0], 150)
        self.assertLess(red[1], 100)
        self.page.fill("#width", "60")
        self.click("Eraser")
        self.stroke((0.5, 0.3), (0.5, 0.7))
        self.assertFalse(self.inked(0.5, 0.5))
        self.assertTrue(self.inked(0.3, 0.5))
        self.click("Undo")
        self.assertTrue(self.inked(0.5, 0.5))
        self.click("Redo")
        self.assertFalse(self.inked(0.5, 0.5))
        self.accept = False
        self.click("Clear")
        self.assertTrue(self.inked(0.3, 0.5))
        self.accept = True
        self.click("Clear")
        self.assertFalse(self.inked(0.3, 0.5))
        self.assertEqual(len(self.asked), 2)

    def test_pen_and_touch_pointers_draw(self):
        for kind, y in (("touch", 0.3), ("pen", 0.7)):
            self.page.evaluate("""([kind, y]) => { const c = document.getElementById('sheet'), r = c.getBoundingClientRect();
                const fire = (type, x) => c.dispatchEvent(new PointerEvent(type, {pointerId: 7, pointerType: kind, button: 0,
                  buttons: 1, bubbles: true, clientX: r.left + x * r.width, clientY: r.top + y * r.height}));
                fire('pointerdown', 0.2); fire('pointermove', 0.8); fire('pointerup', 0.8); }""", [kind, y])
            self.assertTrue(self.inked(0.5, y), kind)

    def test_drawing_survives_resize_rotation_and_reload(self):
        self.stroke()
        self.page.set_viewport_size({"width": 800, "height": 390})
        self.assertTrue(self.inked(0.5, 0.5))
        box = self.page.locator("#sheet").bounding_box()
        self.assertAlmostEqual(box["width"], box["height"], delta=2)
        self.page.reload()
        self.assertTrue(self.inked(0.5, 0.5))
        self.assertFalse(self.inked(0.5, 0.1))

    def test_save_png(self):
        self.stroke()
        name, raw = self.download(self.page.get_by_role("button", name="Save PNG", exact=True))
        self.assertTrue(name.endswith(".png"))
        self.assertEqual(self.png_size(raw), (1000, 1000))

    def test_mandala_symmetry(self):
        self.click("Mandala")
        self.page.select_option("#ways", "4")
        self.stroke((0.7, 0.45), (0.8, 0.45))
        for point in ((0.75, 0.45), (0.55, 0.75), (0.25, 0.55), (0.45, 0.25)):
            self.assertTrue(self.inked(*point), point)
        self.assertFalse(self.inked(0.25, 0.45))
        values = self.page.eval_on_selector_all("#ways option", "o => o.map(x => +x.value)")
        self.assertEqual(values, list(range(4, 17)))
        self.click("Draw")
        self.assertFalse(self.inked(0.75, 0.45))
        self.page.reload()
        self.click("Mandala")
        self.assertTrue(self.inked(0.45, 0.25))

    def test_pixel_art(self):
        self.click("Pixels")
        self.click("Blue")
        self.stroke((0.03, 0.03), (0.03, 0.03), selector="#grid")
        cells = self.saved()["pixel"]["16"]
        self.assertEqual((len(cells), sum(1 for c in cells if c)), (256, 1))
        self.click("Fill")
        self.click("Red")
        self.stroke((0.5, 0.5), (0.5, 0.5), selector="#grid")
        cells = self.saved()["pixel"]["16"]
        self.assertEqual(len(set(cells[1:])), 1)
        self.assertNotEqual(cells[0], cells[1])
        self.click("Undo")
        self.assertEqual(sum(1 for c in self.saved()["pixel"]["16"] if c), 1)
        self.page.locator("#grid").focus()
        self.click("Pencil")
        self.page.locator("#grid").focus()
        self.page.keyboard.press("ArrowRight")
        self.page.keyboard.press("ArrowDown")
        self.page.keyboard.press("Enter")
        self.assertTrue(self.saved()["pixel"]["16"][8 * 16 + 8 + 17])  # one right, one down from the last tap
        name, raw = self.download(self.page.get_by_role("button", name="Save PNG", exact=True))
        self.assertEqual(self.png_size(raw), (640, 640))
        self.page.select_option("#size", "32")
        self.stroke((0.99, 0.99), (0.99, 0.99), selector="#grid")
        self.assertTrue(self.saved()["pixel"]["32"][1023])
        self.page.reload()
        self.click("Pixels")
        self.assertTrue(self.saved()["pixel"]["16"][0])

    def test_colouring(self):
        self.click("Colouring")
        options = self.page.eval_on_selector_all("#picture option", "o => o.map(x => x.value)")
        self.assertGreaterEqual(len(options), 3)
        for picture in options:
            self.page.select_option("#picture", picture)
            self.assertGreaterEqual(self.page.locator("#pic [role=button]").count(), 5)
        self.page.select_option("#picture", options[0])
        self.click("Green")
        region = self.page.locator("#pic [role=button]").first
        region.click(position={"x": 5, "y": 5})
        colour = region.get_attribute("fill")
        self.assertNotEqual(colour, "#ffffff")
        second = self.page.locator("#pic [role=button]").nth(1)
        second.focus()
        self.page.keyboard.press("Enter")
        self.assertEqual(second.get_attribute("fill"), colour)
        self.assertIn("Green", second.get_attribute("aria-label"))
        self.page.reload()
        self.click("Colouring")
        self.assertEqual(region.get_attribute("fill"), colour)

    def test_paint_mixing(self):
        self.click("Mix")
        self.assertIn("approximation", self.page.locator("#tab-mix").inner_text().lower())
        self.page.select_option("#paint0", "yellow")
        self.page.select_option("#paint1", "blue")
        self.page.fill("#parts0", "1")
        self.page.fill("#parts1", "1")
        self.page.fill("#parts2", "0")
        value = self.page.locator("#result").get_attribute("data-colour")
        r, g, b = (int(value[i:i + 2], 16) for i in (1, 3, 5))
        self.assertTrue(g > r and g > b, value)
        self.click("Draw with this colour")
        self.stroke()
        self.assertEqual(self.saved()["draw"][-1]["c"], value)

    def test_export_restore_delete(self):
        self.stroke()
        name, raw = self.download(self.page.locator("#export"))
        copy = json.loads(raw)
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.assertFalse(self.inked(0.5, 0.5))
        self.accept = False
        self.restore(copy)
        self.page.wait_for_timeout(300)
        self.assertIsNone(self.raw())
        self.assertGreater(len(self.asked), 1)
        self.accept = True
        self.restore(copy)
        self.page.wait_for_function("k => !!localStorage.getItem(k)", arg=STORE)
        self.assertEqual(self.saved(), copy)
        self.assertTrue(self.inked(0.5, 0.5))
        for bad in ("not json", {"app": "other"}, {**copy, "pixel": None},
                    {**copy, "draw": [{"c": "red", "w": 5, "e": False, "n": 1, "p": [1, 1]}]}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def test_unreadable_data_is_kept_and_first_copy_stays(self):
        self.put("{not json")
        self.assertIn("could not be read", self.msg())
        self.stroke()
        self.assertEqual(self.raw(".unread"), "{not json")
        self.put("second bad")
        self.stroke()
        self.assertEqual((self.raw(".unread"), self.raw()), ("{not json", "second bad"))
        self.assertIn("Could not save", self.msg())
        self.click("Delete all")
        self.assertIsNone(self.raw(".unread"))

    def test_storage_full_is_reported_and_offers_download(self):
        self.stroke()
        self.assertFalse(self.page.locator("#rescue").is_visible())
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.stroke((0.2, 0.2), (0.8, 0.2))
        self.assertIn("Could not save", self.msg())
        name, raw = self.download(self.page.locator("#rescue"))
        self.assertEqual(len(json.loads(raw)["draw"]), 2)

    def test_second_tab_never_overwrites_newer_data(self):
        other = self.open()
        self.stroke((0.2, 0.2), (0.8, 0.2), page=other)
        self.stroke((0.2, 0.8), (0.8, 0.8))
        self.assertEqual(len(self.saved()["draw"]), 2)
        # a tab that missed the storage event must still refuse to write over newer data
        newer = self.saved()
        newer["draw"] = newer["draw"][:1]
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(newer)])
        self.stroke()
        self.assertEqual(self.saved(), newer)
        self.assertIn("another tab", self.msg())
        self.assertFalse(self.inked(0.5, 0.8))

    def test_pixel_potluck_code_adds_a_friends_squares(self):
        self.click("Pixels")
        self.page.locator("#grid").click(position={"x": 4, "y": 4})
        self.click("Show my code")
        mine = self.page.locator("#potOut").input_value()
        self.assertTrue(mine.startswith("POTLUCK1:16:"), mine)
        self.click("Clear")
        self.page.locator("#grid").click(position={"x": 200, "y": 200})
        theirs = self.saved()["pixel"]["16"]
        self.page.locator("#potIn").fill("  " + mine + "\n")
        self.click("Add their squares")
        merged = self.saved()["pixel"]["16"]
        self.assertEqual(sum(1 for c in merged if c), 2)
        self.assertEqual(merged[0], next(c for c in theirs if c))
        self.click("Undo")
        self.assertEqual(self.saved()["pixel"]["16"], theirs)
        # a code for the other size switches to that grid and leaves this one alone
        self.page.locator("#potIn").fill("POTLUCK1:32:ff0000=0-31,40")
        self.click("Add their squares")
        data = self.saved()["pixel"]
        self.assertEqual((data["size"], sum(1 for c in data["32"] if c == "#ff0000"), data["16"]), (32, 33, theirs))

    def test_pixel_potluck_refuses_bad_codes(self):
        self.click("Pixels")
        self.page.locator("#grid").click(position={"x": 4, "y": 4})
        before = self.raw()
        for bad in ("", "hello", "POTLUCK1:8:ff0000=0", "POTLUCK1:16:ff0000=256", "POTLUCK1:16:red=0",
                    "POTLUCK1:16:ff0000=5-2", "POTLUCK1:16:", "POTLUCK1:16:ff0000=0;<img src=x>",
                    "POTLUCK1:16:" + "ff0000=0;" * 5000):
            self.page.locator("#potIn").fill(bad)
            self.click("Add their squares")
            self.assertIn("not a Pixel Potluck code", self.msg(), bad[:40])
            self.assertEqual(self.raw(), before)

    # ----- added parts -----
    def photo(self, selector, *colours):
        """Put synthetic PNG pictures into a file input: each is left half one colour, right half black."""
        urls = self.page.evaluate("""cs => cs.map(c => { const k = document.createElement('canvas'); k.width = 80; k.height = 80;
            const x = k.getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 80, 80); x.fillStyle = '#000000'; x.fillRect(40, 0, 40, 80);
            return k.toDataURL(); })""", list(colours))
        self.page.locator(selector).set_input_files(
            [{"name": "s%d.png" % i, "mimeType": "image/png", "buffer": base64.b64decode(u.split(",")[1])} for i, u in enumerate(urls)])

    def painted(self, selector):
        """How many different colours a canvas holds."""
        return self.page.evaluate("""s => { const c = document.querySelector(s);
            const d = new Uint32Array(c.getContext('2d').getImageData(0, 0, c.width, c.height).data.buffer);
            return new Set(d).size; }""", selector)

    def test_wishy_washy_watercolour_is_see_through_and_kept(self):
        self.click("Red")
        self.click("Wishy-washy watercolour")
        self.page.fill("#width", "60")
        self.stroke()
        alpha = self.pixel(0.5, 0.5)[3]
        self.assertTrue(0 < alpha < 250, alpha)
        self.assertEqual(self.saved()["draw"][0]["k"], 1)
        self.page.reload()
        self.assertEqual(self.pixel(0.5, 0.5)[3], alpha)

    def test_tessellation_tango_repeats_each_stroke_across_the_tiles(self):
        self.click("Tiles")
        self.page.select_option("#across", "4")
        self.stroke((0.05, 0.1), (0.2, 0.1))
        for point in ((0.125, 0.1), (0.375, 0.1), (0.625, 0.35), (0.875, 0.85)):
            self.assertTrue(self.inked(*point), point)
        self.assertFalse(self.inked(0.125, 0.22))
        self.assertEqual((self.saved()["tile"][0]["t"], self.saved()["draw"]), (4, []))
        self.click("Undo")
        self.assertFalse(self.inked(0.375, 0.1))

    def test_snapshot_squisher_turns_a_photo_into_pixel_art(self):
        self.click("Pixels")
        self.photo("#pixPhoto", "#ff0000")
        self.page.wait_for_function("k => (localStorage.getItem(k) || '').includes('#ff0000')", arg=STORE)
        cells = self.saved()["pixel"]["16"]
        self.assertEqual((cells[0], cells[15]), ("#ff0000", "#000000"))
        self.click("Undo")
        self.assertEqual(set(self.saved()["pixel"]["16"]), {""})

    def test_crease_capers_shows_every_step_of_every_fold(self):
        self.click("Folds")
        names = self.page.eval_on_selector_all("#fold option", "o => o.map(x => x.textContent)")
        self.assertGreaterEqual(len(names), 6)
        self.assertTrue(any("plane" in n.lower() for n in names) and any("cube" in n.lower() for n in names))
        for value in self.page.eval_on_selector_all("#fold option", "o => o.map(x => x.value)"):
            self.page.select_option("#fold", value)
            while True:
                self.assertGreater(self.painted("#foldPic"), 2, value)
                self.assertTrue(self.page.locator("#foldText").inner_text(), value)
                if self.page.locator("#foldNext").is_disabled():
                    break
                self.click("Next step")
        name, raw = self.download(self.page.locator("#foldPng"))
        self.assertEqual(self.png_size(raw), (1000, 1000))

    def test_thread_tally_charts_the_pixels_in_owned_threads_with_progress(self):
        self.click("Stitch")
        self.click("Chart my pixels")
        self.assertIn("thread", self.msg())
        for colour in ("#ee0000", "#0000ee"):
            self.page.fill("#threadColour", colour)
            self.click("Add thread")
        self.click("Pixels")
        self.click("Red")
        self.page.locator("#grid").click(position={"x": 4, "y": 4})
        self.click("Stitch")
        self.click("Chart my pixels")
        chart = self.saved()["stitch"]
        self.assertEqual((chart["size"], chart["cells"][0], chart["cells"][1]), (16, 0, -1))
        self.page.locator("#chart").click(position={"x": 6, "y": 6})
        self.assertEqual(self.saved()["stitch"]["done"][0], 1)
        self.assertIn("1 of 1", self.page.locator("#chartText").inner_text())
        for kind in ("bead", "knit", "cross"):
            self.page.select_option("#chartKind", kind)
            self.assertGreater(self.painted("#chart"), 2)
        self.page.locator("#chart").focus()
        self.page.keyboard.press("Enter")
        self.assertEqual(self.saved()["stitch"]["done"][0], 0)
        self.click("Remove thread 1")
        self.assertIn("used in the chart", self.msg())
        self.assertEqual(len(self.saved()["stitch"]["threads"]), 2)
        self.page.reload()
        self.click("Stitch")
        self.assertIn("0 of 1", self.page.locator("#chartText").inner_text())

    def test_stitch_file_holds_one_cross_per_square_in_thread_order(self):
        self.click("Stitch")
        for colour in ("#ee0000", "#0000ee"):
            self.page.fill("#threadColour", colour)
            self.click("Add thread")
        self.click("Pixels")
        for name, x in (("Red", 4), ("Blue", 40)):
            self.click(name)
            self.page.locator("#grid").click(position={"x": x, "y": 4})
        self.click("Stitch")
        self.assertTrue(self.page.locator("#chartDst").is_disabled())
        self.click("Chart my pixels")
        with self.page.expect_download() as got:
            self.click("Save stitch file (DST)")
        data = Path(got.value.path()).read_bytes()
        head, body = data[:512], data[512:]
        self.assertEqual((head[:3], got.value.suggested_filename), (b"LA:", "doodledandy-stitch.dst"))
        self.assertEqual((len(body) % 3, body[-3:]), (0, b"\x00\x00\xf3"))
        self.assertIn(b"ST:%7d\r" % (len(body) // 3), head)
        self.assertIn(b"CO:%3d\r" % 1, head)
        x = y = 0
        lines, blocks = [], [[]]
        for i in range(0, len(body) - 3, 3):
            b0, b1, b2 = body[i:i + 3]
            if b2 == 0xC3:
                blocks.append([])
                continue
            bit = lambda b, n: (b >> n) & 1
            dx = (81 * (bit(b2, 2) - bit(b2, 3)) + 27 * (bit(b1, 2) - bit(b1, 3)) + 9 * (bit(b0, 2) - bit(b0, 3))
                  + 3 * (bit(b1, 0) - bit(b1, 1)) + (bit(b0, 0) - bit(b0, 1)))
            dy = -(81 * (bit(b2, 5) - bit(b2, 4)) + 27 * (bit(b1, 5) - bit(b1, 4)) + 9 * (bit(b0, 5) - bit(b0, 4))
                   + 3 * (bit(b1, 7) - bit(b1, 6)) + (bit(b0, 7) - bit(b0, 6)))
            if not b2 & 0x80:
                blocks[-1].append(((x, y), (x + dx, y + dy)))
            x, y = x + dx, y + dy
        # two crossing diagonals per square, 3 mm (30 units) a side, one block per thread
        self.assertEqual([len(b) for b in blocks], [2, 2])
        for (a, b), (c, d) in blocks:
            self.assertEqual((b[0] - a[0], b[1] - a[1]), (30, 30))
            self.assertEqual((d[0] - c[0], d[1] - c[1]), (-30, 30))
        self.assertGreater(blocks[1][0][0][0], blocks[0][0][0][0])
        self.page.select_option("#chartKind", "bead")
        self.assertTrue(self.page.locator("#chartDst").is_disabled())

    def test_string_fling_counts_the_strings_you_have_strung(self):
        self.click("Stitch")
        self.page.select_option("#nails", "36")
        self.page.select_option("#times", "3")
        self.assertIn("nail 1 to nail 3", self.page.locator("#stringText").inner_text())
        self.click("I strung it")
        self.assertIn("nail 2 to nail 6", self.page.locator("#stringText").inner_text())
        self.assertEqual(self.saved()["string"], {"nails": 36, "times": 3, "done": 1})
        self.click("Undo one string")
        self.assertEqual(self.saved()["string"]["done"], 0)
        self.assertGreater(self.painted("#strings"), 2)

    def test_snapshot_shenanigans_mosaic_letters_and_snow_globe(self):
        self.click("Photos")
        self.photo("#photoIn", "#ffffff")
        self.page.wait_for_function("() => document.getElementById('art').textContent.length > 100")
        rows = self.page.locator("#art").text_content().split("\n")
        self.assertEqual(rows[0][0], " ")
        self.assertEqual(rows[0][-1], "@")
        name, raw = self.download(self.page.locator("#artSave"))
        self.assertTrue(name.endswith(".txt"))
        self.photo("#tilesIn", "#ff0000", "#00ff00")
        self.click("Make mosaic")
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('Mosaic made')")
        name, raw = self.download(self.page.locator("#mosaicPng"))
        self.assertEqual(self.png_size(raw), (640, 640))
        self.click("Shake the globe")
        self.assertGreater(self.painted("#globe"), 3)
        self.assertEqual(self.raw(), None)  # photos are never stored

    def test_hue_hullabaloo_scores_a_matched_colour(self):
        self.click("Mix")
        self.click("New target colour")
        target = self.page.locator("#target").get_attribute("data-colour")
        self.assertRegex(target, "^#[0-9a-f]{6}$")
        found = self.page.evaluate("""t => { const set = (i, v) => { const e = document.getElementById('parts' + i);
            e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
            for (let a = 0; a <= 4; a++) for (let b = 0; b <= 4; b++) for (let c = 0; c <= 4; c++) {
              set(0, a); set(1, b); set(2, c);
              if (document.getElementById('result').getAttribute('data-colour') === t) return true; }
            return false; }""", target)
        self.assertTrue(found)
        self.click("Check my match")
        self.assertIn("100%", self.page.locator("#matchText").inner_text())

    def test_scribble_school_lessons_and_letter_trail(self):
        self.click("Lessons")
        for value in self.page.eval_on_selector_all("#lesson option", "o => o.map(x => x.value)"):
            self.page.select_option("#lesson", value)
            while not self.page.locator("#lessonNext").is_disabled():
                self.click("Next line")
            self.assertGreater(self.painted("#lessonPic"), 1, value)
        self.page.fill("#word", "")
        empty = self.painted("#trace")
        # every offered character has stroke data
        for chunk in ("ABCDEFGHIJKL", "MNOPQRSTUVWX", "YZabcdefghij", "klmnopqrstuv", "wxyz01234567", "89"):
            self.page.fill("#word", chunk)
            self.assertNotIn("No strokes", self.page.locator("#wordNote").inner_text(), chunk)
        self.page.fill("#word", "\u4e00\u4e8c\u4e09\u5341\u4eba\u516b\u53e3\u5927\u6728\u5c71")
        self.assertNotIn("No strokes", self.page.locator("#wordNote").inner_text())
        self.page.fill("#word", "A!")
        self.assertIn("No strokes for: !", self.page.locator("#wordNote").inner_text())
        before = self.page.eval_on_selector("#trace", "c => c.toDataURL()")
        self.stroke((0.1, 0.1), (0.9, 0.9), selector="#trace")
        self.assertNotEqual(self.page.eval_on_selector("#trace", "c => c.toDataURL()"), before)
        self.click("Wipe my tracing")
        self.assertEqual(self.page.eval_on_selector("#trace", "c => c.toDataURL()"), before)
        self.assertGreater(self.painted("#trace"), empty - 1)

    def test_knot_knonsense_steps_and_safety_warning(self):
        self.click("Knots")
        self.assertIn("not for climbing", self.page.locator("#tab-knots").inner_text().lower())
        values = self.page.eval_on_selector_all("#knot option", "o => o.map(x => x.value)")
        self.assertGreaterEqual(len(values), 4)
        for value in values:
            self.page.select_option("#knot", value)
            seen = set()
            while True:
                seen.add(self.page.eval_on_selector("#knotPic", "c => c.toDataURL()"))
                if self.page.locator("#knotNext").is_disabled():
                    break
                self.click("Next knot step")
            self.assertGreaterEqual(len(seen), 3, value)

    def test_round_turn_goes_twice_round_the_post(self):
        self.click("Knots")
        self.page.select_option("#knot", label="Round turn and two half hitches")
        self.assertIn("twice round the post", self.page.inner_text("#knotText"))

    def rope(self, knot, step):
        line = SOURCE.read_text(encoding="utf-8").split('["%s"' % knot)[1].split('["%s' % step)[1]
        return [tuple(map(float, p.split(","))) for p in re.search(r'"([0-9., -]{40,})"', line).group(1).split()]

    def test_both_half_hitches_end_in_a_tuck_under_a_crossing(self):
        def side(a, b, c):
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

        pts = self.rope("Round turn and two half hitches", "Go round")
        tucks = []
        for i in range(len(pts) - 1):
            for j in range(i + 2, len(pts) - 1):
                a, b, c, d = pts[i], pts[i + 1], pts[j], pts[j + 1]
                if a[1] == b[1] == 42:
                    continue  # the long part itself
                if min(a[0], b[0], c[0], d[0]) > 32 and side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                    tucks.append((j, (c[2] + d[2]) < (a[2] + b[2])))
        self.assertGreaterEqual(len(tucks), 2)
        self.assertTrue(max(tucks)[1], "the end must finish under the strand it crosses")

    def test_overhand_loop_is_made_with_the_end_that_moves(self):
        self.click("Knots")
        self.click("Next knot step")
        self.assertIn("left-hand end", self.page.inner_text("#knotText"))

    def test_dog_ears_are_where_folding_the_corner_puts_them(self):
        step = SOURCE.read_text(encoding="utf-8").split("Fold the two top corners down to make ears.")[1].split("]]")[0]
        flap = re.search(r'"F(\d+),(\d+) (\d+),(\d+) (\d+),(\d+)(?: [\d, ]+)?"', step)
        ax, ay, bx, by, tx, ty = map(float, flap.groups())
        # reflect the left corner of the triangle (10,30) across the crease a-b
        dx, dy = bx - ax, by - ay
        t = ((10 - ax) * dx + (30 - ay) * dy) / (dx * dx + dy * dy)
        self.assertAlmostEqual(tx, 2 * (ax + t * dx) - 10, delta=1.5)
        self.assertAlmostEqual(ty, 2 * (ay + t * dy) - 30, delta=1.5)

    def test_stroke_order_follows_the_cited_teaching_charts(self):
        # Scholastic "Verbal Directions for Teaching Letter Formation"; Teaching Mama "Number Rhymes".
        src = SOURCE.read_text(encoding="utf-8")
        for key, strokes in (("I", "20 26|10 30|16 36"), ("M", "00 06|00 23 40 46"), ("N", "00 06|00 46 40"),
                             ("T", "20 26|00 40"), ("a", "43 32 12 03 05 16 36 45|42 46")):
            self.assertIn('%s: "%s"' % (key, strokes), src)
        for key, strokes in (("1", "20 26"), ("4", "10 03 43|30 36"), ("5", "00 02 32 43 45 36 16 05|00 40")):
            self.assertIn('"%s": "%s"' % (key, strokes), src)

    def test_notes_say_only_what_holds(self):
        src = SOURCE.read_text(encoding="utf-8")
        self.assertIn("load the threads in the order you added them, leaving out any the chart does not use.", src)
        self.assertIn("The highest-numbered nail is at the right; count clockwise from it, starting at 1.", src)
        self.assertIn("The maps are not of real places, though a made-up name may match a real one.", src)
        self.assertNotIn("Blunt-nosed", src)

    def test_reef_knot_crosses_as_the_cited_drawing_does(self):
        """Reference: Wikimedia Commons File:Square_knot.svg (public domain), six crossings."""
        self.click("Knots")
        self.page.select_option("#knot", label="Reef knot")
        step = SOURCE.read_text(encoding="utf-8").split('["Reef knot"')[1].split('["Bring it back')[1]
        red, blue = [[tuple(map(float, p.split(","))) for p in line.split()]
                     for line in re.findall(r'"([0-9., -]{40,})"', step)[:2]]

        def meet(a, b, c, d):   # where segment a-b meets c-d: (share of a-b, height there, other height)
            den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
            if not den:
                return None
            t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
            u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
            if 0 <= t < 1 and 0 <= u < 1:
                return t, a[2] + t * (b[2] - a[2]), c[2] + u * (d[2] - c[2])

        def order(one, other):
            found = []
            for i in range(len(one) - 1):
                for j in range(len(other) - 1):
                    hit = meet(one[i], one[i + 1], other[j], other[j + 1])
                    if hit:
                        found.append((i + hit[0], "over" if hit[1] > hit[2] else "under"))
            return [kind for _, kind in sorted(found)]

        self.assertEqual(order(red, blue), ["over", "under", "over", "over", "under", "over"])
        self.assertEqual(order(blue, red), ["under", "over", "under", "under", "over", "under"])

    def test_posable_pretzel_pal_moves_turns_and_is_kept(self):
        self.click("Poser")
        shot = lambda: self.page.eval_on_selector("#figure", "c => c.toDataURL()")
        start = shot()
        self.page.select_option("#part", "la")
        self.page.locator("#side").fill("120")
        raised = shot()
        self.assertNotEqual(raised, start)
        self.page.locator("#turn").fill("90")
        self.assertNotEqual(shot(), raised)
        self.assertEqual((self.saved()["pose"]["la"][1], self.saved()["pose"]["turn"]), (120, 90))
        kept = shot()
        self.page.reload()
        self.click("Poser")
        self.assertEqual(shot(), kept)
        self.click("Sit")
        self.assertNotEqual(shot(), kept)
        name, raw = self.download(self.page.locator("#figurePng"))
        self.assertEqual(self.png_size(raw), (640, 640))

    def test_a_huge_tiled_stroke_in_a_copy_does_not_multiply_without_bound(self):
        self.stroke()
        copy = self.saved()
        copy["draw"] = [{"c": "#000000", "w": 4, "e": False, "n": 1, "t": 6, "k": 1,
                         "p": [-2000, -2000, 3000, 3000]}]
        self.page.evaluate("""() => { window.lines = 0; const was = CanvasRenderingContext2D.prototype.stroke;
            CanvasRenderingContext2D.prototype.stroke = function () { window.lines++; return was.apply(this, arguments); }; }""")
        self.restore(copy)
        self.page.wait_for_function("k => (localStorage.getItem(k) || '').includes('-2000')", arg=STORE)
        self.page.wait_for_timeout(200)
        self.assertLess(self.page.evaluate("window.lines"), 3000)

    def test_new_saves_are_copied_restored_deleted_and_old_copies_still_load(self):
        self.click("Stitch")
        self.page.fill("#threadColour", "#ee0000")
        self.click("Add thread")
        name, raw = self.download(self.page.locator("#export"))
        copy = json.loads(raw)
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.restore(copy)
        self.page.wait_for_function("k => !!localStorage.getItem(k)", arg=STORE)
        self.assertEqual(self.saved(), copy)
        old = {k: copy[k] for k in ("app", "schema", "draw", "mandala", "pixel", "fills", "mix")}
        self.put(json.dumps(old))
        self.assertNotIn("could not be read", self.msg())
        for key, bad in (("stitch", {"threads": [{"c": "red", "n": ""}]}), ("pose", {"turn": "x"}),
                         ("string", {"nails": 7, "times": 2, "done": 0}), ("tile", [{}])):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore({**copy, key: bad})
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")

    def test_make_believe_map_posters(self):
        def shot():
            return self.page.evaluate("() => document.getElementById('mapPic').toDataURL()")

        def sea():
            return self.page.evaluate("""() => { const c = document.getElementById('mapPic');
                const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0;
                for (let i = 0; i < d.length; i += 4) if (d[i] === 169 && d[i + 1] === 211 && d[i + 2] === 232) n++;
                return n; }""")

        self.click("Maps")
        first = shot()
        self.page.locator("#mapTitle").fill("Isle of Synthetic")
        titled = shot()
        self.assertNotEqual(titled, first)
        self.click("New map")
        self.assertNotEqual(shot(), titled)
        self.page.locator("#mapLand").select_option("2")
        dry = sea()
        self.page.locator("#mapLand").select_option("0")
        self.assertGreater(sea(), dry)
        kept, copy = shot(), self.saved()
        self.page.reload()
        self.click("Maps")
        self.assertEqual(shot(), kept)
        self.assertEqual(self.page.locator("#mapTitle").input_value(), "Isle of Synthetic")
        name, raw = self.download(self.page.locator("#mapPng"))
        self.assertEqual(name, "doodledandy-map.png")
        self.assertEqual(self.png_size(raw), (800, 1120))
        old = {k: v for k, v in copy.items() if k != "map"}
        self.put(json.dumps(old))
        self.assertNotIn("could not be read", self.msg())
        for bad in ({"seed": -1, "title": "", "land": 1}, {"seed": 1, "title": "x" * 41, "land": 1},
                    {"seed": 1, "title": "", "land": 3}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore({**copy, "map": bad})
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")

    def test_fits_narrow_screen_in_light_and_dark(self):
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Draw", "Mandala", "Pixels", "Colouring", "Mix", "Tiles", "Folds", "Stitch", "Photos", "Lessons",
                         "Knots", "Poser", "Maps"):
                self.click(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,canvas,#pic')]
                    .filter(e => !(e.labels && e.labels.length) && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)

    def test_a_stroke_dragged_off_the_sheet_still_loads(self):
        box = self.page.locator("#sheet").bounding_box()
        self.page.mouse.move(box["x"] + 20, box["y"] + 20)
        self.page.mouse.down()
        self.page.mouse.move(box["x"] + 6000, box["y"] - 6000)
        self.page.mouse.up()
        self.page.reload()
        self.assertNotIn("could not be read", self.msg())
        self.assertEqual(len(self.saved()["draw"]), 1)
        data = self.saved()
        data["draw"][0]["p"][0] = 99999
        self.put(json.dumps(data))
        self.assertNotIn("could not be read", self.msg())


if __name__ == "__main__":
    unittest.main()
