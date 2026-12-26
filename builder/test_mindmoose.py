"""MindMoose source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import shutil
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-MindMoose-v0.1.0.html"
STORE = "omn.apps.mindmoose.v1"
OUTLINE = "Trip\n  Pack\n    Tent\n    Stove\n  Food\n"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class MindMoose(unittest.TestCase):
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
        self.ctx = ctx = self.browser.new_context(viewport={"width": 360, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=self.url.rstrip("/"))
        self.errors = []
        self.accept = True
        self.page = self.open()

    def open(self):
        page = self.ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept() if self.accept else d.dismiss())
        page.goto(self.url)
        return page

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def type(self, text):
        self.page.fill("#text", text)
        self.page.evaluate("() => new Promise(done => setTimeout(done))")  # drawn after the last input event

    def labels(self):
        return self.page.eval_on_selector_all("#map .node text.label", "els => els.map(e => e.textContent)")

    def node(self, label):
        return self.page.locator("#map .node").filter(has=self.page.locator("text.label", has_text=label)).first

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def raw(self, key=STORE):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def saved(self):
        return json.loads(self.raw())

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def download(self, name):
        with self.page.expect_download() as download:
            self.click(name)
        return download.value.suggested_filename, Path(download.value.path()).read_bytes()

    def test_home_link_and_policy(self):
        text = SOURCE.read_bytes().decode("utf8").replace("\r\n", "\n")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        for tag in ("script", "style"):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        script = text.split("<script>")[1]
        self.assertNotIn("innerHTML", script)
        self.assertNotIn("DOMParser", script)
        self.assertIsNone(re.search(r"KEY\s*=\s*\"omn\.", script))
        self.assertEqual(self.page.title(), "MindMoose")

    def test_indented_outline_draws_a_tree(self):
        self.type(OUTLINE)
        self.assertEqual(self.labels(), ["Trip", "Pack", "Tent", "Stove", "Food"])
        self.assertEqual(self.page.locator("#map path.link").count(), 4)
        x = lambda t: self.node(t).bounding_box()["x"]
        self.assertLess(x("Trip"), x("Pack"))
        self.assertLess(x("Pack"), x("Tent"))
        self.assertAlmostEqual(x("Pack"), x("Food"), delta=1)
        self.type("A\n\tB\n\t\tC\n\tD")
        self.assertEqual(self.page.locator("#map path.link").count(), 3)

    def test_markdown_headings_and_lists(self):
        self.type("# Plan\n## Work\n- email\n  - reply\n* call\n## Home\n1. tidy\n")
        self.assertEqual(self.labels(), ["Plan", "Work", "email", "reply", "call", "Home", "tidy"])
        x = lambda t: self.node(t).bounding_box()["x"]
        self.assertAlmostEqual(x("Work"), x("Home"), delta=1)
        self.assertAlmostEqual(x("email"), x("call"), delta=1)
        self.assertLess(x("email"), x("reply"))

    def test_several_top_lines_hang_from_the_map_name(self):
        self.page.fill("#name", "Ideas")
        self.type("one\ntwo")
        self.assertEqual(self.labels(), ["Ideas", "one", "two"])

    def test_user_text_stays_text(self):
        self.type("<img src=x onerror=alert(1)>\n  </text><script>bad()</script>\n  moose \U0001F98C \x01ok")
        self.assertEqual(self.labels()[0], "<img src=x onerror=alert(1)>")
        self.assertEqual(self.page.locator("#map img, #map script").count(), 0)
        _, data = self.download("Download SVG")
        ET.fromstring(data)

    def test_fold_by_click_and_keyboard_keeps_focus(self):
        self.type(OUTLINE)
        self.node("Pack").click()
        self.assertEqual(self.labels(), ["Trip", "Pack", "Food"])
        self.assertEqual(self.node("Pack").get_attribute("aria-expanded"), "false")
        self.page.reload()
        self.assertEqual(self.labels(), ["Trip", "Pack", "Food"])
        self.node("Pack").focus()
        self.page.keyboard.press("Enter")
        self.assertEqual(len(self.labels()), 5)
        self.page.keyboard.press("Space")
        self.assertEqual(len(self.labels()), 3)
        self.assertEqual(self.page.evaluate("document.activeElement.getAttribute('aria-expanded')"), "false")
        self.assertIsNone(self.node("Food").get_attribute("tabindex"))

    def test_zoom_and_fit(self):
        self.type("root\n" + "".join("  item %d\n" % n for n in range(40)))
        width = lambda: self.page.locator("#map").bounding_box()["width"]
        start = width()
        self.click("Zoom in")
        self.assertGreater(width(), start)
        self.click("Zoom out")
        self.click("Zoom out")
        self.assertLess(width(), start)
        self.click("Fit")
        box = self.page.locator("#map").bounding_box()
        view = self.page.locator("#view").bounding_box()
        self.assertLessEqual(box["width"], view["width"])
        self.assertLessEqual(box["height"], view["height"])

    def test_downloads_and_copy(self):
        self.page.fill("#name", "My plan")
        self.type(OUTLINE)
        self.page.locator("#look").click()  # dark screen, the image must still read on its own
        name, data = self.download("Download SVG")
        self.assertEqual(name, "My plan.svg")
        svg = ET.fromstring(data)
        ns = "{http://www.w3.org/2000/svg}"
        back = svg.find(ns + "rect")
        self.assertEqual(back.get("fill"), "#ffffff")
        texts = [t for t in svg.iter(ns + "text")]
        self.assertIn("Stove", [t.text for t in texts])
        self.assertTrue(all(t.get("fill") == "#1a1816" for t in texts))
        self.assertTrue(all(p.get("fill") == "none" and p.get("stroke") for p in svg.iter(ns + "path")))
        name, data = self.download("Download PNG")
        self.assertEqual((name, data[:8]), ("My plan.png", b"\x89PNG\r\n\x1a\n"))
        name, data = self.download("Download text")
        self.assertEqual((name, data.decode()), ("My plan.txt", OUTLINE))
        self.click("Copy text")
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('Copied')")
        self.assertEqual(self.page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n"), OUTLINE)

    def test_large_map_still_makes_a_png(self):
        self.type("root\n" + "".join("  item %d\n" % n for n in range(499)))
        _, data = self.download("Download PNG")
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")

    def test_named_maps_and_delete_confirmation(self):
        self.page.fill("#name", "First")
        self.type("alpha")
        self.click("New map")
        self.assertEqual(self.page.input_value("#text"), "")
        self.page.fill("#name", "Second")
        self.type("beta")
        self.page.select_option("#maps", label="First")
        self.assertEqual(self.labels(), ["alpha"])
        self.page.reload()
        self.assertEqual(self.page.input_value("#text"), "alpha")
        self.accept = False
        self.click("Delete map")
        self.assertEqual(len(self.saved()["maps"]), 2)
        self.accept = True
        self.click("Delete map")
        self.assertEqual([m["name"] for m in self.saved()["maps"]], ["Second"])
        self.assertEqual(self.labels(), ["beta"])
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "drop")
        self.click("Delete map")
        self.assertEqual((len(self.saved()["maps"]), self.page.input_value("#text")), (1, ""))

    def test_caps_are_said(self):
        self.type("root\n" + "  x\n" * 600)
        self.assertEqual(len(self.labels()), 500)
        self.assertIn("500", self.page.locator("#capped").inner_text())
        self.type("".join(" " * n + "d%d\n" % n for n in range(20)))
        self.assertEqual(len(self.labels()), 10)
        self.assertIn("10 levels", self.page.locator("#capped").inner_text())
        self.type("y" * 200)
        self.assertIn("shortened", self.page.locator("#capped").inner_text())
        self.type("fine")
        self.assertEqual(self.page.locator("#capped").inner_text(), "")

    def test_a_refused_save_warns_and_screen_matches(self):
        self.type("kept")
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.type("newer")
        self.assertIn("Could not save", self.msg())
        self.assertEqual(self.labels(), ["newer"])
        self.click("New map")
        self.assertEqual(self.page.locator("#maps option").count(), 2)
        self.page.select_option("#maps", index=0)
        self.assertEqual(self.page.input_value("#text"), "newer")
        self.assertEqual(self.saved()["maps"][0]["text"], "kept")

    def test_unreadable_data_is_kept_and_a_second_one_holds_saving(self):
        self.put("{not json")
        self.assertIn("could not be read", self.msg())
        self.assertEqual(self.raw(STORE + ".unread"), "{not json")
        self.type("after")
        self.assertEqual(self.saved()["maps"][0]["text"], "after")
        self.put("[2]")
        self.assertIn("will not be overwritten", self.msg())
        self.type("again")
        self.assertEqual((self.raw(), self.raw(STORE + ".unread")), ("[2]", "{not json"))
        self.click("Delete all")
        self.assertEqual((self.raw(), self.raw(STORE + ".unread")), (None, None))
        self.type("fresh")
        self.assertEqual(self.saved()["maps"][0]["text"], "fresh")

    def test_loaded_data_is_clamped_and_reloads(self):
        raw = json.dumps({"app": "mindmoose", "schema": 1, "current": 99, "maps":
                          [{"name": "n" * 500, "text": "t" * 50000, "folded": [5, "a"]}, None]
                          + [{"name": 7}] * 60})
        self.put(raw)
        self.assertEqual(self.page.locator("#maps option").count(), 30)
        self.assertEqual(self.raw(STORE + ".unread"), raw)
        self.page.select_option("#maps", index=0)
        self.assertEqual(len(self.page.input_value("#text")), 20000)
        self.assertEqual(len(self.page.input_value("#name")), 60)
        stored = self.raw()
        self.page.reload()
        self.assertEqual(self.raw(), stored)
        self.assertEqual(self.msg(), "")

    def test_choosing_a_map_elsewhere_does_not_switch_this_tab(self):
        self.type("first")
        self.click("New map")
        self.type("second")
        self.page.select_option("#maps", "0")
        other = self.open()
        other.select_option("#maps", "1")
        self.page.wait_for_timeout(200)
        self.assertEqual(self.page.input_value("#text"), "first")
        self.assertEqual(self.page.input_value("#maps"), "0")


    def test_another_tab_is_not_overwritten(self):
        self.type("mine")
        other = self.open()
        other.fill("#text", "theirs")
        self.page.wait_for_function("() => document.getElementById('text').value === 'theirs'")
        # A write this tab has not heard about (no storage event in the writing tab).
        newer = self.saved()
        newer["maps"][0]["text"] = "unheard"
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(newer)])
        self.type("stale")
        self.assertEqual(self.saved()["maps"][0]["text"], "unheard")
        self.assertEqual(self.page.input_value("#text"), "unheard")
        self.assertIn("another tab", self.msg())

    def test_unsaved_work_survives_a_change_in_another_tab(self):
        self.type("mine")
        other = self.open()
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.type("unsaved")
        other.fill("#text", "theirs")
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('another tab')")
        self.assertEqual(self.page.input_value("#text"), "unsaved")

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.type(OUTLINE + "  " + "long words " * 8)
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, dark)
            small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea,a.ib,.node[role=button]')]
                .filter(e => e.getClientRects().length)
                .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                .map(e => e.outerHTML.slice(0, 80))""")
            self.assertEqual(small, [], dark)
            unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
            self.assertEqual(unnamed, [], dark)


if __name__ == "__main__":
    unittest.main()
