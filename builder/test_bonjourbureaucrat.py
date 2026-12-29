"""BonjourBureaucrat source page, served as is over a local port, so its own CSP applies. Synthetic data."""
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

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-BonjourBureaucrat-v0.1.0.html"
STORE = "omn.apps.bonjourbureaucrat.v1"
NUMBERS = {
    "France": ["112"], "Germany": ["110", "112"], "Italy": ["112"], "Portugal": ["112"], "Spain": ["112"],
    "United Kingdom": ["999", "112"], "United States": ["911"], "Canada": ["911"], "Mexico": ["911"],
    "Japan": ["110", "119"], "Australia": ["000", "112"], "New Zealand": ["111"],
}
LANGUAGES = ["French", "German", "Italian", "Japanese", "Portuguese", "Spanish"]
CUISINES = ["French", "Italian", "Japanese", "Mexican", "Spanish"]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class BonjourBureaucrat(unittest.TestCase):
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

    def open(self):
        page = self.ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept() if self.accept else d.dismiss())
        page.goto(self.url)
        return page

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def raw(self, key=STORE):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def saved(self):
        return json.loads(self.raw())

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def options(self, select):
        return self.page.eval_on_selector_all(select + " option", "els => els.map(e => e.textContent)")

    def test_home_link_policy_and_source_rules(self):
        text = SOURCE.read_bytes().decode("utf8").replace("\r\n", "\n")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        for tag in ("script", "style"):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        script = text.split("<script>")[1]
        for bad in ("innerHTML", "DOMParser", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(bad, script)
        self.assertIsNone(re.search(r"KEY\s*=\s*\"omn\.", script))
        self.assertIsNone(re.search(r"[0-9][0-9]:[0-9][0-9]", text))
        self.assertIsNone(re.search(r"@(?!media|keyframes)\w", text))
        self.assertEqual(self.page.title(), "BonjourBureaucrat")

    def test_every_country_shows_its_numbers_and_source(self):
        self.assertEqual(sorted(self.options("#country")[1:]), sorted(NUMBERS))
        for country, numbers in NUMBERS.items():
            self.page.select_option("#country", label=country)
            self.assertEqual(self.page.locator("#numbers a[href^='tel:']").evaluate_all(
                "els => els.map(e => e.getAttribute('href').slice(4))"), numbers, country)
            self.assertIn("Confirm locally", self.page.locator("#sos").inner_text(), country)
            self.assertGreater(self.page.locator("#from a[href^='https://']").count(), 0, country)
            self.assertIn("checked 2026-12", self.page.locator("#from").inner_text(), country)

    def test_every_language_has_phrases_with_pronunciation(self):
        self.assertEqual(self.options("#lang"), LANGUAGES)
        for language in LANGUAGES:
            self.page.select_option("#lang", label=language)
            self.assertGreaterEqual(self.page.locator("#phrases li").count(), 10, language)
            self.assertEqual(self.page.locator("#phrases li").count(), self.page.locator("#phrases .say-it").count())

    def test_every_dish_says_often_contains_and_search_narrows(self):
        self.assertEqual(self.options("#cuisine"), CUISINES)
        self.assertIn("ask staff", self.page.locator("#menu").inner_text().lower())
        for cuisine in CUISINES:
            self.page.select_option("#cuisine", label=cuisine)
            dishes = self.page.locator("#dishes li")
            self.assertGreaterEqual(dishes.count(), 6, cuisine)
            for text in dishes.all_inner_texts():
                self.assertIn("Usually made with", text)
                self.assertIn("Often contains", text)
        self.page.select_option("#cuisine", label="French")
        self.page.fill("#find", "CREPE")
        self.assertEqual(self.page.locator("#dishes li").count(), 1)
        self.page.fill("#find", "zzz")
        self.assertIn("No dish", self.page.locator("#dishes").inner_text())

    def test_notes_and_choices_are_kept_and_deleted(self):
        self.assertIsNone(self.raw())
        self.page.select_option("#lang", label="Japanese")
        self.page.select_option("#country", label="Japan")
        self.page.select_option("#cuisine", label="Mexican")
        self.page.fill("#stay", "<img src=x onerror=alert(1)>")
        self.page.fill("#other", "line one\nline two")
        self.page.reload()
        self.assertEqual(self.page.input_value("#stay"), "<img src=x onerror=alert(1)>")
        self.assertEqual(self.page.input_value("#other"), "line one\nline two")
        self.assertEqual(self.page.input_value("#lang"), "ja")
        self.assertEqual(self.page.input_value("#country"), "jp")
        self.assertEqual(self.page.input_value("#cuisine"), "mx")
        self.assertEqual(self.page.locator("img").count(), 0)
        self.accept = False
        self.click("Delete all")
        self.assertIsNotNone(self.raw())
        self.accept = True
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.assertEqual(self.page.input_value("#stay"), "")

    def test_print_shows_the_card_and_notes_only(self):
        self.page.select_option("#country", label="France")
        self.page.fill("#other", "blue suitcase")
        self.page.emulate_media(media="print")
        for shown in ("#sos", "#phrases", "#printed"):
            self.assertTrue(self.page.locator(shown).is_visible(), shown)
        self.assertIn("blue suitcase", self.page.locator("#printed").inner_text())
        for gone in ("#menu", "#other", "#lang", "#print", "#wipe"):
            self.assertFalse(self.page.locator(gone).is_visible(), gone)

    def test_a_refused_save_warns(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.page.fill("#stay", "typed")
        self.assertIn("Could not save", self.msg())
        self.assertIn("typed", self.page.locator("#printed").text_content())

    def test_unreadable_data_is_kept_and_a_second_one_holds_saving(self):
        self.put("{not json")
        self.assertIn("could not be read", self.msg())
        self.assertEqual(self.raw(STORE + ".unread"), "{not json")
        self.page.fill("#stay", "after")
        self.assertEqual(self.saved()["notes"]["stay"], "after")
        self.put("[2]")
        self.assertIn("will not be overwritten", self.msg())
        self.page.fill("#stay", "again")
        self.assertEqual((self.raw(), self.raw(STORE + ".unread")), ("[2]", "{not json"))
        self.click("Delete all")
        self.assertEqual((self.raw(), self.raw(STORE + ".unread")), (None, None))

    def test_loaded_data_is_clamped(self):
        raw = json.dumps({"app": "bonjourbureaucrat", "schema": 1, "lang": "xx", "country": "toString",
                          "cuisine": 5, "notes": {"stay": "s" * 5000, "other": 7}})
        self.put(raw)
        self.assertEqual(len(self.page.input_value("#stay")), 500)
        self.assertEqual(self.page.input_value("#country"), "")
        self.assertEqual(self.page.input_value("#lang"), "fr")
        self.assertEqual(self.raw(STORE + ".unread"), raw)

    def test_another_tab_is_followed_not_overwritten(self):
        self.page.fill("#stay", "mine")
        other = self.open()
        other.fill("#stay", "theirs")
        self.page.wait_for_function("() => document.getElementById('stay').value === 'theirs'")
        newer = self.saved()
        newer["notes"]["stay"] = "unheard"
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(newer)])
        self.page.fill("#other", "stale")
        self.assertEqual(self.saved()["notes"]["stay"], "unheard")
        self.assertEqual(self.page.input_value("#stay"), "unheard")
        self.assertIn("another tab", self.msg())

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.page.select_option("#country", label="Australia")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for language in LANGUAGES:
                self.page.select_option("#lang", label=language)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, language)
            small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea,a.ib,a.num')]
                .filter(e => e.getClientRects().length)
                .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                .map(e => e.outerHTML.slice(0, 80))""")
            self.assertEqual(small, [], dark)
            unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
            self.assertEqual(unnamed, [], dark)

    def test_allergy_alpaca_card_in_the_chosen_language(self):
        self.assertEqual(self.page.locator("#allergyCard").inner_text(), "")
        self.page.locator("#allergyPick summary").click()
        self.page.check("#al-peanut")
        self.page.check("#al-milk")
        card = self.page.locator("#allergyCard").inner_text()
        self.assertIn("cacahu\u00e8tes", card)
        self.assertIn("lait", card)
        self.assertIn("I must avoid all food containing: milk, peanuts", card)
        self.assertIn("Je souffre d\u2019allergies alimentaires graves", card)
        self.assertIn("FARE", card)
        self.assertIn("confirm", self.page.locator("#allergyPick").inner_text().lower())
        self.page.select_option("#lang", "de")
        self.assertIn("Erdn\u00fcsse", self.page.locator("#allergyCard").inner_text())
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360)


class Safety(unittest.TestCase):
    """Facts a traveller could be hurt by."""
    page = SOURCE.read_text(encoding="utf-8")

    def test_germany_lists_the_police_number(self):
        self.assertIn('de: ["Germany", [["110", "Police"], ["112", "Ambulance, fire"]]', self.page)

    def test_dishes_name_the_hidden_allergens(self):
        self.assertIn("gluten (soy sauce), egg", self.page)
        self.assertIn("gluten (in the pasta)", self.page)
        self.assertNotIn("shellfish, molluscs", self.page)


if __name__ == "__main__":
    unittest.main()
