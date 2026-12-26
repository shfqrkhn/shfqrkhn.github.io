"""GenreGenie source page, served as is over a local port, so its own CSP applies. Synthetic data."""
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

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-GenreGenie-v0.1.0.html"
STORE = "omn.references.genregenie.v1"
SECTIONS = ("ideas", "films", "listen", "styles")


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class GenreGenie(unittest.TestCase):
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
        self.ctx = ctx = self.browser.new_context(viewport={"width": 360, "height": 800})
        self.addCleanup(ctx.close)
        self.errors = []
        self.accept = True
        self.page = self.open()

    def open(self, hash=""):
        page = self.ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:")) or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept() if self.accept else d.dismiss())
        page.goto(self.url + hash)
        return page

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def raw(self, key=STORE):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def saved(self):
        return json.loads(self.raw())

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def tick(self, key):
        return self.page.locator("#tick-" + key)

    def search(self, text):
        self.page.fill("#find", text)

    def shown(self, section):
        return self.page.locator("#%s [data-key]:visible" % section).count()

    def test_home_link_policy_and_source_rules(self):
        text = SOURCE.read_bytes().decode("utf8").replace("\r\n", "\n")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        for tag in ("script", "style"):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        script = text.split("<script>")[1]
        for banned in ("innerHTML", "DOMParser", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(banned, script)
        self.assertIsNone(re.search(r"\sstyle=", text))
        self.assertIsNone(re.search(r"\b[0-9]{1,2}:[0-9]{2}\b", text))
        self.assertLessEqual(set(re.findall(r"@[A-Za-z]+", text)), {"@media", "@keyframes"})
        self.assertEqual(self.page.title(), "GenreGenie")

    def test_four_sections_with_direct_links(self):
        for name in SECTIONS:
            self.assertEqual(self.page.locator('nav a[href="#%s"]' % name).count(), 1)
            self.assertGreaterEqual(self.page.locator("#%s [data-key]" % name).count(), 4, name)
        page = self.open("#listen")
        page.wait_for_function("() => Math.abs(document.getElementById('listen').getBoundingClientRect().top) < 200")
        self.assertGreaterEqual(self.page.locator("#films svg[role=img][aria-label]").count(), 2)
        keys = self.page.eval_on_selector_all("[data-key]", "els => els.map(e => e.dataset.key)")
        self.assertEqual(len(keys), len(set(keys)))

    def test_every_style_link_has_a_target_and_the_reverse_link(self):
        links = self.page.evaluate("""() => [...document.querySelectorAll('#styles a[data-rel]')].map(a =>
            [a.closest('[data-key]').dataset.key, a.dataset.rel, a.getAttribute('href').slice(1)])""")
        self.assertGreater(len(links), 20)
        have = {(a, rel, b) for a, rel, b in links}
        for a, rel, b in links:
            self.assertEqual(self.page.locator('[id="%s"]' % b).count(), 1, b)
            self.assertIn((b, "led" if rel == "from" else "from", a), have)

    def test_style_link_opens_the_target_and_clears_search(self):
        page = self.open("#style-dub")
        self.assertTrue(page.locator("#style-dub > details > summary").is_visible())
        self.assertTrue(page.locator("#style-dub a[data-rel=from]").first.is_visible())
        self.search("bossa")
        self.page.locator('#style-bossa a[data-rel=from][href="#style-jazz"]').click()
        self.page.locator("#style-jazz > details[open]").wait_for()
        self.assertEqual(self.page.input_value("#find"), "")
        self.assertEqual(self.page.evaluate("document.activeElement.closest('[data-key]').id"), "style-jazz")

    def test_search_filters_every_section(self):
        total = [self.shown(s) for s in SECTIONS]
        self.search("reggae")
        self.assertGreater(self.shown("styles"), 0)
        self.assertEqual(self.shown("listen"), 0)
        self.assertTrue(self.page.locator("#listen .none").is_visible())
        self.search("BOLERO")
        self.assertEqual(self.shown("listen"), 1)
        self.search("")
        self.assertEqual([self.shown(s) for s in SECTIONS], total)

    def test_ticks_are_saved_and_can_hide(self):
        self.tick("shot-close").check()
        self.tick("listen-canon").focus()
        self.page.keyboard.press("Space")
        self.assertEqual(self.saved(), {"app": "genregenie", "schema": 1, "tried": ["shot-close", "listen-canon"]})
        self.page.reload()
        self.assertTrue(self.tick("shot-close").is_checked())
        self.assertIn("2 of", self.page.locator("#count").inner_text())
        self.page.locator("#hide").check()
        self.assertFalse(self.tick("shot-close").is_visible())
        self.page.locator("#hide").uncheck()
        self.tick("shot-close").uncheck()
        self.assertEqual(self.saved()["tried"], ["listen-canon"])

    def test_another_tab_is_merged_not_overwritten(self):
        other = self.open()
        other.locator("#tick-shot-wide").check()
        self.page.wait_for_function("() => document.getElementById('tick-shot-wide').checked")
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)",
                           [STORE, json.dumps({"app": "genregenie", "schema": 1, "tried": ["shot-close"]})])
        self.tick("listen-canon").check()
        self.assertEqual(self.saved()["tried"], ["shot-close", "listen-canon"])
        self.assertTrue(self.tick("shot-close").is_checked())

    def test_unreadable_data_is_kept_and_a_second_one_holds_saving(self):
        self.put("{not json")
        self.assertIn("could not be read", self.msg())
        self.assertEqual(self.raw(STORE + ".unread"), "{not json")
        self.put("[2]")
        self.assertIn("will not be overwritten", self.msg())
        self.tick("shot-close").check()
        self.assertEqual((self.raw(), self.raw(STORE + ".unread")), ("[2]", "{not json"))
        self.accept = False
        self.page.click("#wipe")
        self.assertEqual(self.raw(), "[2]")
        self.accept = True
        self.page.click("#wipe")
        self.assertEqual((self.raw(), self.raw(STORE + ".unread")), (None, None))
        self.assertFalse(self.tick("shot-close").is_checked())

    def test_a_refused_save_warns(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.tick("shot-close").check()
        self.assertIn("Could not save", self.msg())
        self.assertTrue(self.tick("shot-close").is_checked())

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.page.eval_on_selector_all("details", "els => els.forEach(e => e.open = true)")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, dark)
            small = self.page.evaluate("""() => [...document.querySelectorAll('button,summary,input[type=text],a.ib,nav a,a[data-rel],label.tick')]
                .filter(e => e.getClientRects().length)
                .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                .map(e => e.outerHTML.slice(0, 80))""")
            self.assertEqual(small, [], dark)
            unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input')]
                .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
            self.assertEqual(unnamed, [], dark)


    def test_more_public_domain_works(self):
        for words in ("Vivaldi", "Mozart", "Saint-Sa", "Smetana", "Dvo", "Debussy"):
            self.search(words)
            self.assertEqual(self.shown("listen"), 1, words)
            self.assertGreaterEqual(self.page.locator("#listen [data-key]:visible ol li").count(), 4, words)

    def test_moment_magnet_marks_are_your_own_and_saved(self):
        box = self.page.locator("#listen-canon")
        box.locator("summary").click()
        mark = box.get_by_role("button", name="Mark this moment")
        self.assertTrue(mark.is_disabled())
        self.page.clock.install()
        box.get_by_role("button", name="Start timer").click()
        self.page.clock.run_for(5000)
        mark.click()
        self.page.clock.run_for(65000)
        mark.click()
        self.assertEqual(box.locator("ol .mark").all_inner_texts()[:2], ["Your mark: 0:05", "Your mark: 1:10"])
        self.assertEqual(self.saved()["marks"], {"listen-canon": [5, 70]})
        self.page.reload()
        self.assertEqual(box.locator("ol .mark").nth(1).text_content(), "Your mark: 1:10")
        box.locator("summary").click()
        box.get_by_role("button", name="Clear my marks").click()
        self.assertNotIn("marks", self.saved())
        self.assertEqual(box.locator("ol .mark:visible").count(), 0)

    def test_bad_marks_are_dropped_and_delete_all_clears_marks(self):
        self.put(json.dumps({"app": "genregenie", "schema": 1, "tried": [], "marks": {
            "listen-canon": [1, "x"], "listen-fifth": [3, None, 9], "nope": [1]}}))
        self.assertIn("could not be read", self.msg())
        self.assertEqual(self.page.locator("#listen-fifth ol .mark").nth(2).text_content(), "Your mark: 0:09")
        self.assertEqual(self.page.locator("#listen-canon ol .mark").nth(0).text_content(), "")
        self.page.click("#wipe")
        self.assertIsNone(self.raw())
        self.assertEqual(self.page.locator("#listen-fifth ol .mark").nth(2).text_content(), "")


if __name__ == "__main__":
    unittest.main()
