"""PageParrot source page, served as is over a local port, so its own CSP applies. Synthetic data, fake speech."""
import functools
import io
import json
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree import ElementTree

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-PageParrot-v0.1.0.html"
STORE = "omn.apps.pageparrot.v1"
# Records what would be spoken; tests fire the events themselves.
FAKE = """
window.utter = [];
window.SpeechSynthesisUtterance = function (text) { this.text = text; };
Object.defineProperty(window, "speechSynthesis", { configurable: true, value: {
  speak: function (u) { window.utter.push(u); }, cancel: function () {}, pause: function () {}, resume: function () {},
  getVoices: function () { return []; } } });
"""
NONE = 'Object.defineProperty(window, "speechSynthesis", { configurable: true, value: undefined });'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class PageParrot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        (Path(temp.name) / "index.html").write_text(expand_source(SOURCE), encoding="utf-8", newline="\n")  # as the build ships it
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
        self.errors = []
        self.open(FAKE)

    def open(self, script):
        ctx = self.browser.new_context(viewport={"width": 360, "height": 800})
        self.addCleanup(ctx.close)
        ctx.add_init_script(script)
        self.ctx = ctx
        self.page = self.new_page()

    def new_page(self):
        page = self.ctx.new_page()
        page.set_default_timeout(4000)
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

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def show(self, text):
        self.page.fill("#text", text)
        self.click("Show text")

    def words(self):
        return self.page.locator("#reader .w").all_inner_texts()

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def said(self):
        return self.page.evaluate("window.utter.map(u => u.text)")

    def fire(self, event, arg="{}"):
        self.page.evaluate("window.utter[window.utter.length - 1].%s(%s)" % (event, arg))

    def lit(self):
        return self.page.locator("#reader .w.on").all_inner_texts()

    def focused(self):
        return self.page.evaluate("document.activeElement.id || document.activeElement.textContent")

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text.split("<script>")[1])
        self.assertEqual(self.page.title(), "PageParrot")

    def test_text_is_shown_as_text_and_kept(self):
        self.show("<b>Hello</b> there.\nSecond line")
        self.assertEqual(self.words(), ["<b>Hello</b>", "there.", "Second", "line"])
        self.assertEqual(self.page.locator("#reader p").count(), 2)
        self.page.reload()
        self.assertEqual(self.words()[0], "<b>Hello</b>")
        self.assertEqual(self.page.input_value("#text"), "<b>Hello</b> there.\nSecond line")

    def test_settings_apply_and_persist(self):
        self.show("Some words")
        self.page.fill("#size", "40")
        self.page.fill("#line", "2")
        self.page.fill("#letter", "0.1")
        self.page.select_option("#font", "serif")
        self.page.fill("#speed", "0.7")
        self.page.reload()
        style = self.page.eval_on_selector("#reader", "e => [e.style.fontSize, e.style.lineHeight, "
                                          "e.style.letterSpacing, e.style.fontFamily]")
        self.assertEqual(style[:3], ["40px", "2", "0.1em"])
        self.assertIn("Georgia", style[3])
        self.assertEqual(self.page.input_value("#speed"), "0.7")

    def test_open_a_file(self):
        self.page.locator("#open").set_input_files(
            {"name": "story.md", "mimeType": "text/markdown", "buffer": "\ufeffA red hen".encode()})
        self.page.wait_for_selector("#reader .w")
        self.assertEqual(self.words(), ["A", "red", "hen"])
        self.assertEqual(self.saved()["text"], "A red hen")

    def test_size_caps(self):
        self.show("short")
        self.show("word " * 5000)
        self.assertIn("too long to keep", self.msg())
        self.assertEqual(self.saved()["text"], "short")
        self.page.locator("#open").set_input_files(
            {"name": "big.txt", "mimeType": "text/plain", "buffer": b"word " * 50000})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('too long to open')")
        self.assertEqual(len(self.words()), 5000)

    def test_a_long_text_does_not_erase_the_kept_one(self):
        self.show("My precious story.")
        self.show("word " * 4100)
        self.assertIn("still saved", self.msg())
        self.page.reload()
        self.assertEqual(self.page.input_value("#text"), "My precious story.")

    def test_a_failing_voice_shows_the_game_word(self):
        self.click("Find")
        self.click("Start")
        self.assertFalse(self.page.locator("#findAsk").is_visible())
        self.fire("onerror", "{error: 'synthesis-failed'}")
        self.assertTrue(self.page.locator("#findAsk b").inner_text())
        self.assertIn("voice", self.msg())


    def test_read_aloud_highlight_pause_and_stop(self):
        self.show("The cat sat. A dog ran.")
        self.page.fill("#speed", "1.2")
        self.click("Play")
        self.assertEqual(self.said(), ["The cat sat."])
        self.assertEqual(self.page.evaluate("window.utter[0].rate"), 1.2)
        self.fire("onboundary", "{name: 'word', charIndex: 4}")
        self.assertEqual(self.lit(), ["cat"])
        self.click("Pause")
        self.click("Play")
        self.assertEqual(self.said()[-1], "cat sat.")
        self.fire("onend")
        self.assertEqual(self.said()[-1], "A dog ran.")
        self.fire("onboundary", "{name: 'word', charIndex: 2}")
        self.assertEqual(self.lit(), ["dog"])
        self.click("Stop")
        self.assertEqual(self.lit(), [])
        self.fire("onend")  # a late event from the stopped voice starts nothing
        self.assertEqual(len(self.said()), 3)
        self.click("Play")
        self.assertEqual(self.said()[-1], "The cat sat.")
        self.fire("onerror", "{error: 'synthesis-failed'}")
        self.assertIn("could not read", self.msg())

    def test_tap_a_word(self):
        self.show("The rabbit, ship")
        self.page.locator("#reader .w", has_text="rabbit").click()
        self.assertEqual(self.said(), ["rabbit"])
        self.assertIn("rab · bit", self.page.locator("#chunks").inner_text())
        self.assertIn("Rough split", self.page.locator("#split").inner_text())
        self.page.keyboard.press("ArrowRight")
        self.page.keyboard.press("Enter")
        self.assertEqual(self.said()[-1], "ship")
        self.assertIn("sh · ip", self.page.locator("#chunks").inner_text())
        self.assertEqual(self.page.locator("#reader .w[tabindex='0']").count(), 1)

    def test_find_the_word(self):
        self.click("Find")
        self.click("Start")
        target = self.said()[-1]
        choices = self.page.locator("#choices button")
        self.assertEqual(choices.count(), 4)
        wrong = [w for w in choices.all_inner_texts() if w != target][0]
        self.click(wrong)
        self.assertIn("Try again", self.page.locator("#findNote").inner_text())
        self.assertEqual(self.focused(), wrong)
        self.click(target)
        self.assertIn("Yes", self.page.locator("#findNote").inner_text())
        self.assertEqual(self.focused(), "findNext")
        self.page.keyboard.press("Enter")
        self.assertEqual(self.focused(), "findHear")
        self.assertNotEqual(self.said()[-1], target)
        for _ in range(7):
            self.click(self.said()[-1])
            self.page.locator("#findNext").click()
        self.assertIn("7 of 8 right first time", self.page.locator("#findNote").inner_text())
        self.assertEqual(self.focused(), "findStart")

    def test_letters_in_order(self):
        self.click("Spell")
        self.click("Start")
        word = self.said()[-1]
        tiles = self.page.locator("#tiles button")
        self.assertEqual(sorted(tiles.all_inner_texts()), sorted(word))
        self.assertNotEqual("".join(tiles.all_inner_texts()), word)

        def tap(letter):
            self.page.locator("#tiles button:not([aria-disabled=true])", has_text=letter).first.click()

        shown = "".join(tiles.all_inner_texts())
        for letter in shown:  # wrong order: tiles come back
            tap(letter)
        self.assertIn("Not yet", self.page.locator("#spellNote").inner_text())
        self.assertEqual(self.page.locator("#tiles button[aria-disabled=true]").count(), 0)
        tap(word[0])
        self.click("Undo letter")
        self.assertEqual(self.page.locator("#answer").inner_text().strip(), "_ " * (len(word) - 1) + "_")
        for letter in word:
            tap(letter)
        self.assertIn("Yes", self.page.locator("#spellNote").inner_text())
        self.assertEqual(self.focused(), "spellNext")

    def test_without_speech_it_says_so_and_games_still_work(self):
        self.open(NONE)
        self.assertIn("not available", self.page.locator("#noSpeech").inner_text())
        self.assertTrue(self.page.locator("#play").is_disabled())
        self.show("a ship")
        self.page.locator("#reader .w", has_text="ship").click()
        self.assertIn("sh · ip", self.page.locator("#chunks").inner_text())
        self.click("Find")
        self.click("Start")
        self.click(self.page.locator("#findAsk b").inner_text())
        self.assertIn("Yes", self.page.locator("#findNote").inner_text())
        self.click("Spell")
        self.click("Start")
        self.assertTrue(self.page.locator("#spellAsk b").inner_text())

    def test_unreadable_data_is_kept_and_saving_held_for_a_second_one(self):
        self.put("{not json")
        self.assertIn("could not be read", self.msg())
        self.assertEqual(self.unread(), "{not json")
        self.show("new text")
        self.assertEqual(self.saved()["text"], "new text")
        self.put("[2]")
        self.assertIn("will not be overwritten", self.msg())
        self.show("other")
        self.assertEqual(self.page.evaluate("k => localStorage.getItem(k)", STORE), "[2]")
        self.assertEqual(self.unread(), "{not json")
        self.assertEqual(self.words(), ["other"])
        self.click("Delete all")
        self.assertIsNone(self.unread())
        self.show("again")
        self.assertEqual(self.saved()["text"], "again")

    def test_bad_values_are_clamped(self):
        self.put(json.dumps({"app": "pageparrot", "schema": 1, "size": 9999, "line": "x", "letter": -4,
                             "font": "toString", "speed": None, "text": "ok " * 9000}))
        self.assertEqual([self.page.input_value("#" + i) for i in ("size", "line", "letter", "font", "speed")],
                         ["64", "1.6", "0", "sans", "0.9"])
        self.assertLessEqual(len(self.page.input_value("#text")), 20000)
        self.assertIsNone(self.unread())

    def test_a_refused_save_warns_and_keeps_the_screen(self):
        self.show("first")
        self.page.evaluate("() => { window.real = Storage.prototype.setItem; "
                           "Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.show("second")
        self.assertIn("Could not save", self.msg())
        self.assertEqual(self.words(), ["second"])
        self.page.evaluate("() => { Storage.prototype.setItem = window.real; }")
        self.page.fill("#size", "30")
        self.assertEqual((self.saved()["text"], self.saved()["size"]), ("second", 30))

    def test_another_tab_is_not_overwritten(self):
        self.show("mine")
        first, other = self.page, self.new_page()
        self.page = other
        self.show("theirs")
        other.fill("#size", "50")
        self.page = first
        first.wait_for_function("() => document.getElementById('reader').textContent.includes('theirs')")
        self.assertEqual(first.input_value("#size"), "50")
        first.fill("#text", "half typed")  # a draft survives the other tab
        other.fill("#speed", "1.3")
        first.wait_for_function("() => document.getElementById('speed').value === '1.3'")
        self.assertEqual(first.input_value("#text"), "half typed")
        # even before the other tab is heard from, only the changed setting is written
        first.evaluate("k => { const d = JSON.parse(localStorage.getItem(k)); d.text = 'newer'; "
                       "localStorage.setItem(k, JSON.stringify(d)); }", STORE)
        first.fill("#line", "2")
        self.assertEqual((self.saved()["text"], self.saved()["line"]), ("newer", 2))

    def epub(self, extra=None, long=False, first=None):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
            z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                       '<rootfiles><rootfile full-path="OEBPS/book.opf"/></rootfiles></container>')
            z.writestr("OEBPS/book.opf", '<package xmlns="http://www.idpf.org/2007/opf"><manifest>'
                       '<item id="b" href="text/two%20b.xhtml"/><item id="a" href="text/one.xhtml"/></manifest>'
                       '<spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
            page = '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>t</title><style>p{}</style></head><body>%s</body></html>'
            z.writestr("OEBPS/text/one.xhtml", first or page % ("<h1>Opening</h1><p>The <em>red</em> hen.</p><script>alert(1)</script>"
                                                      + ("<p>%s</p>" % ("word " * 800)) * (8 if long else 0)))
            z.writestr("OEBPS/text/two b.xhtml", page % "<h2>Later</h2><p>&lt;img src=x&gt; done</p>")
            for name, data in (extra or {}).items():
                z.writestr(name, data)
        return {"name": "book.epub", "mimeType": "application/epub+zip", "buffer": out.getvalue()}

    def test_opens_an_epub_without_touching_saved_text(self):
        self.show("My own words.")
        self.page.locator("#epub").set_input_files(self.epub())
        self.page.wait_for_selector("#bookNav:not([hidden])")
        self.assertEqual(self.words(), ["Opening", "The", "red", "hen."])
        self.click("Next part")
        self.assertEqual(self.words(), ["Later", "<img", "src=x>", "done"])
        self.page.select_option("#chapter", "0")
        self.assertEqual(self.words()[0], "Opening")
        self.assertEqual(self.page.input_value("#text"), "My own words.")
        self.assertIn("My own words.", self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.click("Show text")
        self.assertFalse(self.page.locator("#bookNav").is_visible())
        self.assertEqual(self.words(), ["My", "own", "words."])

    def test_odd_style_tags_leave_the_words_and_no_style_rules(self):
        first = ('<html xmlns="http://www.w3.org/1999/xhtml"><head><title>t</title><style/></head><body>'
                 '<p style="color:red">Kept words.</p><style>p{}</style ><p>Also kept.</p></body></html>')
        self.page.locator("#epub").set_input_files(self.epub(first=first))
        self.page.wait_for_selector("#bookNav:not([hidden])")
        self.assertEqual(self.words(), ["Kept", "words.", "Also", "kept."])

    def test_long_chapters_are_split_and_locked_books_refused(self):
        self.page.locator("#epub").set_input_files(self.epub(long=True))
        self.page.wait_for_selector("#bookNav:not([hidden])")
        self.assertGreater(self.page.locator("#chapter option").count(), 2)
        locked = ('<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><EncryptedData><CipherData>'
                  '<CipherReference URI="OEBPS/text/one.xhtml"/></CipherData></EncryptedData></encryption>')
        self.page.locator("#epub").set_input_files(self.epub({"META-INF/encryption.xml": locked}))
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('locked')")
        self.page.locator("#epub").set_input_files({"name": "x.epub", "mimeType": "application/epub+zip", "buffer": b"not a zip"})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('could not be read')")

    def test_easy_read_font_is_offered(self):
        self.page.select_option("#font", "easy")
        self.assertIn("OpenDyslexic", self.page.evaluate("document.getElementById('reader').style.fontFamily"))

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.show("A cat and a dog. " * 5 + "x" * 80)
        self.page.fill("#size", "64")
        self.page.fill("#letter", "0.3")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Read", "Find", "Spell", "Book"):
                self.click(name)
                if name in ("Find", "Spell") and not dark:
                    self.click("Start")
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)


    def binder(self, title, source, url="https://example.org/a", credit=""):
        self.click("Book")
        self.page.fill("#bookTitle", title)
        self.page.fill("#bookText", source)
        self.page.fill("#bookUrl", url)
        self.page.fill("#bookCredit", credit)

    def book(self):
        with self.page.expect_download() as got:
            self.click("Make e-book")
        raw = Path(got.value.path()).read_bytes()
        z = zipfile.ZipFile(io.BytesIO(raw))
        self.assertIsNone(z.testzip())
        files = {n: z.read(n).decode("utf8") for n in z.namelist()}
        for name, text in files.items():
            if name.endswith(("xml", "opf", "xhtml")):
                ElementTree.fromstring(text.encode())
        return got.value.suggested_filename, z, files

    def test_beak_binder_makes_a_clean_epub(self):
        hostile = ('<html><head><style>p{color:red}</style></head><body><nav>Menu</nav><article><h1>Owls</h1>'
                   '<script>window.bad=1</script><p onclick="window.bad=2" style="x:y">Owls &amp; <b>mice</b>\x0b.</p>'
                   '<img src="https://example.org/x.png" onerror="window.bad=3"><iframe src="https://example.org/"></iframe>'
                   '<a href="javascript:window.bad=4">no</a> <a href="https://example.org/b">yes</a>'
                   '<unknown-tag><ul><li>one</li></ul></unknown-tag></article></body></html>')
        self.binder("Owls: a <note>", hostile)
        self.click("Add CC BY-SA 4.0 credit")
        self.assertIn("https://example.org/a", self.page.input_value("#bookCredit"))
        name, z, files = self.book()
        self.assertEqual(name, "Owls a note.epub")
        first = z.infolist()[0]
        self.assertEqual((first.filename, first.compress_type, files["mimetype"]), ("mimetype", 0, "application/epub+zip"))
        self.assertEqual(set(files), {"mimetype", "META-INF/container.xml", "OEBPS/content.opf", "OEBPS/nav.xhtml",
                                      "OEBPS/article.xhtml"})
        page = files["OEBPS/article.xhtml"]
        for banned in ("script", "onclick", "onerror", "style=", "<img", "iframe", "javascript:", "window.bad", "Menu"):
            self.assertNotIn(banned, page)
        for kept in ("Owls &amp; ", "<b>mice</b>", "<li>one</li>", 'href="https://example.org/b"',
                     "https://example.org/a", "creativecommons.org/licenses/by-sa/4.0/"):
            self.assertIn(kept, page)
        self.assertIn("Owls: a &lt;note&gt;", files["OEBPS/content.opf"])
        self.assertIsNone(self.page.evaluate("window.bad"))

    def test_beak_binder_takes_plain_text_and_a_file_and_refuses_bad_input(self):
        self.binder("", "")
        self.click("Make e-book")
        self.assertIn("title", self.msg())
        self.binder("Plain", "")
        self.click("Make e-book")
        self.assertIn("article", self.msg())
        self.binder("Plain", "x < y\nstill one\n\nSecond <b> part")
        page = self.book()[2]["OEBPS/article.xhtml"]
        self.assertIn("<p>x &lt; y<br />still one</p>", page)
        self.assertIn("Second &lt;b&gt; part", page)
        self.binder("Bad address", "words", "javascript:alert(1)")
        self.click("Make e-book")
        self.assertIn("http", self.msg())
        self.page.locator("#bookFile").set_input_files(
            {"name": "saved.html", "mimeType": "text/html", "buffer": b"<!doctype html><title>Saved owl</title><p>Hoot"})
        self.page.wait_for_function("() => document.getElementById('bookText').value.includes('Hoot')")
        self.page.fill("#bookTitle", "")
        self.page.fill("#bookUrl", "")
        self.assertEqual(self.book()[0], "Saved owl.epub")
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360)


class Claims(unittest.TestCase):
    def test_does_not_promise_that_voices_stay_local(self):
        text = SOURCE.read_text(encoding="utf-8")
        self.assertNotIn("Everything stays on this device", text)
        self.assertNotIn("to their maker", text)
        self.assertIn("Comic Neue when your device has one, otherwise Verdana", text)


if __name__ == "__main__":
    unittest.main()
