"""DoodleDandy source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared kit style is inlined by the build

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
        (Path(temp.name) / "index.html").write_text(expand_source(str(SOURCE)), "utf-8", newline="")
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
        text = expand_source(str(SOURCE))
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

    def test_only_the_kept_parts_are_offered(self):
        tabs = self.page.eval_on_selector_all("[data-tab]", "b => b.map(x => x.dataset.tab)")
        self.assertEqual(tabs, ["draw", "mandala", "pixel", "colour", "mix", "tile"])
        for gone in ("#pixPhoto", "#potMake", "#newTarget", "#tab-folds", "#tab-stitch", "#tab-photos",
                     "#tab-lessons", "#tab-knots", "#tab-pose", "#tab-map"):
            self.assertEqual(self.page.locator(gone).count(), 0, gone)

    def test_saved_work_of_other_parts_survives_load_save_copy_and_restore(self):
        kept = {
            "stitch": {"threads": [{"c": "#ee0000", "n": "red"}], "kind": "bead", "size": 16,
                       "cells": [0] + [-1] * 255, "done": [1] + [0] * 255},
            "string": {"nails": 36, "times": 3, "done": 5},
            "pose": {"turn": 90, "la": [0, 120, 10], "ra": [0, 10, 10], "ll": [0, 5, 0], "rl": [0, 5, 0], "body": [5, 0, 0]},
            "map": {"seed": 42, "title": "Isle of Synthetic", "land": 2},
        }
        self.stroke()
        self.put(json.dumps({**self.saved(), **kept}))
        self.assertNotIn("could not be read", self.msg())
        self.stroke((0.2, 0.2), (0.8, 0.2))
        self.assertEqual({k: self.saved()[k] for k in kept}, kept)
        name, raw = self.download(self.page.locator("#export"))
        copy = json.loads(raw)
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.restore(copy)
        self.page.wait_for_function("k => !!localStorage.getItem(k)", arg=STORE)
        self.assertEqual(self.saved(), copy)
        for key, bad in (("stitch", {"threads": [{"c": "red", "n": ""}]}), ("pose", {"turn": "x"}),
                         ("string", {"nails": 7, "times": 2, "done": 0}), ("tile", [{}]),
                         ("map", {"seed": -1, "title": "", "land": 1})):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore({**copy, key: bad})
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)
        old = {k: copy[k] for k in ("app", "schema", "draw", "mandala", "pixel", "fills", "mix")}
        self.put(json.dumps(old))
        self.assertNotIn("could not be read", self.msg())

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

    def test_fits_narrow_screen_in_light_and_dark(self):
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Draw", "Mandala", "Pixels", "Colouring", "Mix", "Tiles"):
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
