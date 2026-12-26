"""MemoirMarmot source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import functools
import json
import shutil
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-MemoirMarmot-v0.1.0.html"
STORE = "omn.apps.memoirmarmot.v1"
SECRET = "synthetic pass phrase"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class MemoirMarmot(unittest.TestCase):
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
        self.page = self.open()

    def open(self):
        page = self.ctx.new_page()
        page.set_default_timeout(8000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept())
        page.goto(self.url)
        return page

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def raw(self, key=STORE):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def add(self, name, born=""):
        self.click("People")
        self.page.fill("#newName", name)
        self.click("Add person")
        if born:
            self.page.fill("#born", born)

    def answer(self, text):
        self.click("Stories")
        self.page.locator("#questions textarea").first.fill(text)

    def backup(self, secret=SECRET):
        self.page.fill("#pass1", secret)
        self.page.fill("#pass2", secret)
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return Path(download.value.path()).read_text("utf8")

    def restore(self, raw, secret=SECRET):
        self.page.evaluate("() => document.getElementById('msg').textContent = ''")
        self.page.fill("#openPass", secret)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.replace('Opening the copy...', '') !== ''")

    def ask(self, name, text):
        self.click("Question")
        self.page.fill("#dailyWho", name)
        self.page.fill("#dailyText", text)
        self.click("Save answer")

    def write(self, to, date, text):
        self.click("Letters")
        self.page.fill("#letterTo", to)
        self.page.fill("#letterDate", date)
        self.page.fill("#letterText", text)
        self.click("Seal letter")

    def test_question_of_the_day(self):
        self.page.clock.set_fixed_time("2030-03-10T12:00:00")
        self.page.reload()
        self.click("Question")
        self.assertIn("Quizzical Quokka", self.page.locator("#tab-daily h2").first.inner_text())
        first = self.page.inner_text("#dailyQuestion")
        self.ask("Ada <b>x</b>", "")
        self.assertIn("answer", self.msg())
        self.ask("Ada <b>x</b>", "Porridge.")
        self.ask("Ben", "Toast.")
        self.ask("Ben", "Eggs.")
        self.page.reload()
        self.click("Question")
        self.assertEqual(self.page.inner_text("#dailyQuestion"), first)
        rows = self.page.locator("#dailyPast li")
        self.assertEqual(rows.count(), 2)
        for part in (first, "2030-03-10", "Ben", "Eggs."):
            self.assertIn(part, self.page.inner_text("#dailyPast"))
        self.assertEqual(self.page.locator("#dailyPast b b").count(), 0)
        self.page.clock.set_fixed_time("2030-03-11T12:00:00")
        self.page.reload()
        self.click("Question")
        self.assertNotEqual(self.page.inner_text("#dailyQuestion"), first)

    def test_letter_stays_closed_until_its_date(self):
        self.page.clock.set_fixed_time("2030-03-10T12:00:00")
        self.page.reload()
        self.click("Letters")
        said = self.page.inner_text("#tab-letters")
        for part in ("Postdated Possum", "cannot truly enforce", "stored readably on this device"):
            self.assertIn(part, said)
        self.write("Kid", "2030-03-10", "Too soon.")
        self.assertIn("after today", self.msg())
        self.write("Kid", "2030-04-01", "Hidden words.")
        self.assertIn("2030-04-01", self.page.inner_text("#letters"))
        self.assertNotIn("Hidden words", self.page.locator("main").text_content())
        self.assertEqual(self.page.input_value("#letterText"), "")
        self.page.evaluate("() => { window.print = () => {}; }")
        self.click("Print pages")
        self.assertNotIn("Hidden words", self.page.locator("#book").text_content())
        self.page.clock.set_fixed_time("2030-04-01T08:00:00")
        self.page.reload()
        self.click("Letters")
        self.click("Open letter 1")
        self.assertIn("Hidden words.", self.page.inner_text("#letters"))

    def test_new_things_are_in_the_locked_copy_and_old_saves_load(self):
        self.ask("Ada", "Porridge.")
        self.write("Kid", "2199-01-01", "Hidden words.")
        before = self.saved()
        copy = self.backup()
        self.page.fill("#dailyText", "draft") if self.page.locator("#dailyText").is_visible() else None
        self.click("Delete all")
        self.assertEqual(self.page.locator("#dailyText").input_value(), "")
        self.restore(copy)
        self.assertEqual(self.saved(), before)
        old = {"app": "memoirmarmot", "schema": 1, "people": []}
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(old)])
        self.page.reload()
        self.assertNotIn("could not be read", self.msg())
        self.click("Question")
        self.assertEqual(self.page.locator("#dailyPast li").count(), 1)
        self.assertIn("No answers yet", self.page.inner_text("#dailyPast"))

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text.split("<script>")[1])
        self.assertEqual(self.page.title(), "MemoirMarmot")

    def test_answers_are_kept_per_person(self):
        self.add("Ada <b>Example</b>")
        self.answer("A blue door.")
        self.add("Ben Example")
        self.click("Stories")
        self.assertEqual(self.page.locator("#questions textarea").first.input_value(), "")
        self.page.select_option("#theme", "work")
        self.answer("Baked bread.")
        self.page.reload()
        self.click("Stories")
        self.page.select_option("#who", label="Ada <b>Example</b>")
        self.assertEqual(self.page.locator("#questions textarea").first.input_value(), "A blue door.")
        self.assertEqual(self.page.locator("main b b").count(), 0)

    def test_tree_and_timeline(self):
        self.add("Gran Example", "1930")
        self.add("Mum Example", "1958")
        self.page.select_option("#parent1", label="Gran Example")
        self.add("Kid Example", "1990")
        self.page.select_option("#parent1", label="Mum Example")
        self.page.select_option("#who", label="Gran Example")
        offered = self.page.locator("#parent1 option").all_inner_texts()
        self.assertNotIn("Kid Example", offered)   # a descendant cannot be a parent
        self.page.fill("#eventYear", "1950")
        self.page.fill("#eventText", "Moved to the coast")
        self.click("Add event")
        self.click("Tree")
        self.assertIn("Kid Example", self.page.locator("#tree > li > ul > li > ul > li").inner_text())
        self.click("Timeline")
        rows = self.page.locator("#timeline li").all_inner_texts()
        self.assertEqual([r[:4] for r in rows], ["1930", "1950", "1958", "1990"])
        self.click("People")
        self.click("Delete person")
        self.assertEqual([p["parents"] for p in self.saved()["people"]], [[], ["p2"]])

    def test_bad_year_is_refused_and_data_reloads(self):
        self.add("Ada Example", "1950")
        self.page.fill("#born", "12")
        self.page.locator("#born").blur()
        self.assertIn("Year", self.msg())
        self.assertEqual(self.page.input_value("#born"), "1950")
        self.page.fill("#name", "   ")
        self.page.locator("#name").blur()
        self.assertEqual(self.page.input_value("#name"), "Ada Example")
        self.page.reload()
        self.assertNotIn("could not be read", self.msg())
        self.assertEqual(self.saved()["people"][0]["born"], 1950)

    def test_locked_file_round_trip_and_wrong_password(self):
        self.add("Ada Example", "1950")
        self.answer("A blue door.")
        copy = self.backup()
        self.assertNotIn("Ada", copy)
        self.assertNotIn("blue door", copy)
        self.assertGreaterEqual(json.loads(copy)["iterations"], 600000)
        self.assertEqual(self.page.input_value("#pass1"), "")
        before = self.saved()
        self.click("Delete all")
        self.restore(copy, "not the right one")
        self.assertIn("Wrong password", self.msg())
        self.assertIsNone(self.raw())
        for bad in ("not json", json.dumps(before), json.dumps({**json.loads(copy), "iterations": 1})):
            self.restore(bad)
            self.assertIn("not restored", self.msg())
            self.assertIsNone(self.raw())
        self.restore(copy)
        self.assertIn("restored", self.msg())
        self.assertEqual(self.saved(), before)

    def test_short_or_unmatched_password_makes_no_file(self):
        downloads = []
        self.page.on("download", lambda d: downloads.append(d))
        for one, two in (("short", "short"), (SECRET, SECRET + "x")):
            self.page.fill("#pass1", one)
            self.page.fill("#pass2", two)
            self.page.locator("#export").click()
            self.assertIn("password", self.msg())
        self.page.wait_for_timeout(300)
        self.assertEqual(downloads, [])

    def test_print_pages(self):
        self.add("Ada <i>Example</i>", "1950")
        self.answer("A blue door.")
        self.page.evaluate("() => { window.print = () => { window.printed = true; }; }")
        self.click("Print pages")
        self.assertTrue(self.page.evaluate("window.printed"))
        self.page.emulate_media(media="print")
        book = self.page.locator("#book").inner_text()
        self.assertIn("Ada <i>Example</i>", book)
        self.assertIn("A blue door.", book)
        self.assertFalse(self.page.locator("#tab-stories").is_visible())

    def test_failed_save_keeps_screen_and_memory_and_says_so(self):
        self.add("Ada Example")
        old = self.raw()
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.add("Ben Example")
        self.assertIn("Not saved", self.msg())
        self.assertEqual(self.page.locator("#who option").all_inner_texts(), ["Ada Example", "Ben Example"])
        self.assertEqual(self.raw(), old)
        self.assertIn("locked", self.backup())

    def test_first_unreadable_copy_is_kept(self):
        self.page.evaluate("k => localStorage.setItem(k, '{first')", STORE)
        self.page.reload()
        self.assertIn("could not be read", self.msg())
        self.add("Ada Example")
        self.assertEqual(self.raw(STORE + ".unread"), "{first")
        self.page.evaluate("k => localStorage.setItem(k, '{second')", STORE)
        self.page.reload()
        self.add("Ben Example")
        self.assertEqual((self.raw(), self.raw(STORE + ".unread")), ("{second", "{first"))
        self.click("Delete all")
        self.assertIsNone(self.raw(STORE + ".unread"))

    def test_loop_in_family_is_unreadable(self):
        self.add("Ada Example")
        self.add("Ben Example")
        data = self.saved()
        data["people"][0]["parents"] = ["p2"]
        data["people"][1]["parents"] = ["p1"]
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(data)])
        self.page.reload()
        self.assertIn("could not be read", self.msg())

    def test_other_tab_is_followed_and_focus_kept(self):
        self.add("Ada Example")
        other = self.open()
        self.page.locator("#born").focus()
        other.fill("#name", "Ada Changed")
        self.page.wait_for_function("() => document.getElementById('name').value === 'Ada Changed'")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "born")

    def test_other_tab_is_not_overwritten_when_this_one_has_unsaved_work(self):
        self.add("Ada Example")
        other = self.open()
        self.page.evaluate("""() => { window.real = Storage.prototype.setItem;
            Storage.prototype.setItem = () => { throw new Error('full'); }; }""")
        self.page.fill("#name", "Mine")
        self.page.evaluate("() => { Storage.prototype.setItem = window.real; }")
        other.fill("#name", "Theirs")
        self.page.locator("#conflict").wait_for()
        self.page.fill("#name", "Mine again")
        self.assertEqual(self.saved()["people"][0]["name"], "Theirs")
        self.assertEqual(self.page.input_value("#name"), "Mine again")
        self.click("Keep this version")
        self.assertEqual(self.saved()["people"][0]["name"], "Mine again")
        self.assertFalse(self.page.locator("#conflict").is_visible())

    def test_focus_after_removing(self):
        self.add("Ada Example")
        self.page.fill("#eventYear", "1950")
        self.page.fill("#eventText", "Something")
        self.click("Add event")
        self.click("Remove event 1")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "eventYear")
        self.click("Delete person")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "newName")

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.add("Ada Example", "1950")
        self.add("B" * 80)
        self.ask("C" * 80, "D" * 300)
        self.write("E" * 80, "2199-01-01", "F")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("People", "Stories", "Tree", "Timeline", "Question", "Letters"):
                self.click(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)


if __name__ == "__main__":
    unittest.main()
