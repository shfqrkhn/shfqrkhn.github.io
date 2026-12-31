"""GrumbleGoose, served as is from a temp dir. Synthetic data."""
import base64
import csv
import functools
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared kit style is put in by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-TOOL-GrumbleGoose-v0.1.0.html"
STORE = "omn.tools.grumblegoose.v1"
# Farewell Ferret: the only outside addresses the page may carry, each one opened and read on 2026-12-26
CANCEL_LINKS = [
    "https://support.apple.com/en-ca/118428",
    "https://plus.crave.ca/en/faq/plans-billing-bundles/canceling-or-pausing-my-crave-subscription/",
    "https://help.disneyplus.com/article/disneyplus-cancel",
    "https://help.dropbox.com/plans/downgrade-dropbox-individual-plans",
    "https://support.google.com/googleplay/answer/7018481?hl=en-CA",
    "https://support.microsoft.com/en-us/accounts-billing/subscriptions/cancel-your-microsoft-subscription",
    "https://help.netflix.com/en/node/407",
    "https://en-americas-support.nintendo.com/app/answers/detail/a_id/41196",
    "https://www.playstation.com/en-ca/support/subscriptions/cancel-playstation-plus/",
    "https://www.siriusxm.ca/help/manage-or-cancel-service/",
    "https://support.spotify.com/ca-en/article/cancel-premium/",
    "https://support.google.com/youtube/answer/6308278?hl=en-CA",
    "https://ised-isde.canada.ca/site/office-consumer-affairs/en",
]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class GrumbleGoose(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, folder)
        (Path(folder) / "index.html").write_text(expand_source(str(SOURCE)), "utf-8", newline="")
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
        self.page.set_default_timeout(5000)
        self.problems = []
        self.page.on("console", lambda m: m.type in ("error", "warning") and self.problems.append(m.text))
        self.page.on("pageerror", lambda e: self.problems.append(str(e)))
        self.page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                     or self.problems.append("network " + r.url))
        self.page.goto(self.url)
        self.open_all()

    def tearDown(self):
        self.assertEqual(self.problems, [])

    def open_all(self):
        self.page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")

    def fill(self, **values):
        for name, value in values.items():
            self.page.fill("#" + name, str(value))

    def value(self, name):
        return self.page.input_value("#" + name)

    def answer(self, accept):
        asked = []
        self.page.once("dialog", lambda d: (asked.append(d.type), d.accept() if accept else d.dismiss()))
        return asked

    def download(self, button):
        with self.page.expect_download() as download:
            self.page.click("#" + button)
        return download.value.suggested_filename, Path(download.value.path()).read_bytes().decode("utf-8")

    def stored(self, key=STORE):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def add_noise(self, date="2026-03-02", time="23:15", mins=20, loud="Loud", note="music"):
        self.fill(noise_date=date, noise_time=time, noise_mins=mins, noise_note=note)
        self.page.select_option("#noise_loud", loud)
        self.page.click("#noise_add")

    def add_room(self, name):
        self.fill(room_new=name)
        self.page.click("#room_add")

    def test_static_rules(self):
        html = expand_source(str(SOURCE)).replace("\r\n", "\n")  # universal newlines: LF
        self.assertEqual(html.count('href="../"'), 1)
        self.assertIn("default-src 'none'", html)
        for tag in ("script", "style"):
            body = re.search("<%s>(.*?)</%s>" % (tag, tag), html, re.S).group(1)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), html)
        self.assertNotIn("innerHTML", html)
        self.assertIn('STORE = "%s"' % STORE, html)
        self.assertIsNone(re.search(r"\bKEY\b", html))
        self.assertLessEqual(set(re.findall(r"@[A-Za-z]+", html)), {"@media", "@keyframes"})  # CSS only
        self.assertEqual(set(re.findall(r"https?://[^'\" )]+", html)), {"http://www.w3.org/2000/svg"} | set(CANCEL_LINKS))
        self.assertIn("not legal advice", html)

    def test_each_letter(self):
        self.fill(let_name="A Writer", let_to="Example Shop", let_what="a kettle", let_ref="Z9",
                  let_date="2026-03-05", let_detail="It leaks.")
        for kind, words in (("complaint", "complain about a kettle"), ("refund", "refund"),
                            ("cancel", "cancel"), ("delete", "delete the personal data")):
            self.page.select_option("#let_type", kind)
            self.page.click("#let_make")
            text = self.value("let_text")
            for part in (words, "A Writer", "Example Shop", "Z9", "It leaks.", "5 March 2026"):
                self.assertIn(part, text, kind)

    def test_letter_details_progress(self):
        expect(self.page.locator("#let_progress")).to_have_text("Letter details: 0 of 4 filled.")
        self.fill(let_name="A Writer", let_to="Example Shop")
        expect(self.page.locator("#let_progress")).to_have_text("Letter details: 2 of 4 filled.")
        self.page.reload()
        expect(self.page.locator("#let_progress")).to_have_text("Letter details: 2 of 4 filled.")

    def test_canadian_delete_letter(self):
        self.assertFalse(self.page.locator("#let_eel").is_visible())
        self.fill(let_name="A Writer", let_to="Example Shop")
        self.page.select_option("#let_type", "delete-ca")
        self.assertIn("not legal advice", self.page.inner_text("#let_eel"))
        for part in ("instead of PIPEDA", "up to 30 more days"):
            self.assertIn(part, self.page.inner_text("#let_eel"))
        self.page.click("#let_make")
        text = self.value("let_text")
        for part in ("PIPEDA", "withdraw my consent", "legal or contractual restrictions and reasonable notice",
                     "no longer need", "Principle 4.9", "within 30 days"):
            self.assertIn(part, text)
        self.page.reload()
        self.assertEqual(self.page.input_value("#let_type"), "delete-ca")

    def test_letter_gaps_and_email(self):
        self.page.click("#let_make")
        self.assertIn("[your name]", self.value("let_text"))
        self.assertNotIn("Email:", self.value("let_text"))
        self.fill(let_email="writer at test")
        self.page.click("#let_make")
        self.assertIn("Email: writer at test", self.value("let_text"))

    def test_edits_are_kept_unless_confirmed(self):
        self.page.click("#let_make")
        self.fill(let_text="My own words")
        asked = self.answer(False)
        self.page.click("#let_make")
        self.assertEqual(asked, ["confirm"])
        self.assertEqual(self.value("let_text"), "My own words")
        self.page.reload()
        self.assertEqual(self.value("let_text"), "My own words")
        self.open_all()
        self.answer(True)
        self.page.click("#let_make")
        self.assertIn("Yours sincerely", self.value("let_text"))

    def test_copy_download_print_letter(self):
        self.fill(let_text="Line one\n<b>two</b>")
        self.assertEqual(self.download("let_download"), ("grumblegoose-letter.txt", "Line one\n<b>two</b>"))
        self.page.evaluate("() => { navigator.clipboard.writeText = t => { window.copied = t; return Promise.resolve(); }; }")
        self.page.click("#let_copy")
        expect(self.page.locator("#let_out")).to_contain_text("Copied")
        self.assertEqual(self.page.evaluate("window.copied"), "Line one\n<b>two</b>")
        self.page.evaluate("window.print = () => { window.printed = true; }")
        self.page.click("#let_print")
        self.assertTrue(self.page.evaluate("window.printed"))
        self.page.emulate_media(media="print")
        self.assertEqual(self.page.inner_text("body").strip(), "Line one\n<b>two</b>")

    def test_room_report(self):
        self.fill(rep_place="Flat 1", rep_in="2026-01-02", rep_out="2026-11-30")
        self.add_room("Kitchen")
        self.add_room("Hall")
        self.page.get_by_label("Kitchen at move in").fill("Clean, one chip")
        self.page.get_by_label("Kitchen at move out").fill("Two chips")
        self.page.reload()
        self.open_all()
        self.assertEqual(self.page.get_by_label("Kitchen at move out").input_value(), "Two chips")
        self.page.evaluate("window.print = () => {}")
        self.page.click("#rep_print")
        self.page.emulate_media(media="print")
        text = self.page.inner_text("body")
        for part in ("Flat 1", "2 January 2026", "30 November 2026", "Kitchen", "Clean, one chip", "Two chips",
                     "Hall", "Signed"):
            self.assertIn(part, text)
        self.assertNotIn("Noise diary", text)
        self.page.emulate_media(media="screen")
        self.answer(False)
        self.page.get_by_role("button", name="Remove Kitchen").click()
        self.assertEqual(len(json.loads(self.stored())["rooms"]), 2)
        self.answer(True)
        self.page.get_by_role("button", name="Remove Kitchen").click()
        self.assertEqual([r["name"] for r in json.loads(self.stored())["rooms"]], ["Hall"])

    def test_noise_diary(self):
        self.page.click("#noise_add")
        expect(self.page.locator("#noise_out")).to_contain_text("how long")
        self.add_noise()
        self.add_noise(date="2026-03-01", time="02:00", mins=5, loud="Faint", note="dog")
        rows = self.page.locator("#noise_list li")
        expect(rows).to_have_count(2)
        expect(rows.first).to_contain_text("dog")  # oldest first
        self.assertEqual(self.value("noise_note"), "")
        self.page.evaluate("window.print = () => {}")
        self.page.click("#noise_print")
        self.page.emulate_media(media="print")
        self.assertIn("23:15", self.page.inner_text("body"))
        self.page.emulate_media(media="screen")
        self.answer(True)
        rows.first.get_by_role("button").click()
        expect(rows).to_have_count(1)

    def test_csv_guards_formulas(self):
        notes = ["=1+1", "+1", "-1", "\uff1d1", "  =2", "@x", 'say "hi", twice']
        for note in notes:
            self.add_noise(note=note)
        name, text = self.download("noise_csv")
        self.assertEqual(name, "grumblegoose-noise.csv")
        rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"), newline="")))
        self.assertEqual(rows[0], ["Date", "Time", "Minutes", "How loud", "Note"])
        self.assertEqual([r[4] for r in rows[1:]], ["'" + n.strip() for n in notes[:-1]] + [notes[-1]])  # notes are trimmed

    def restore(self, data):
        self.page.set_input_files("#restore", {"name": "b.json", "mimeType": "application/json",
                                               "buffer": data.encode()})

    def test_backup_restore_delete(self):
        self.fill(let_name="A Writer")
        self.add_room("Hall")
        self.add_noise()
        copy = json.loads(self.download("export")[1])
        self.assertEqual(copy["fields"]["let_name"], "A Writer")
        self.answer(False)
        self.page.click("#wipe")
        self.assertEqual(self.value("let_name"), "A Writer")
        self.answer(True)
        self.page.click("#wipe")
        self.assertEqual(self.value("let_name"), "")
        self.assertIsNone(self.stored())
        asked = self.answer(False)
        self.restore(json.dumps(copy))
        expect(self.page.locator("#data_out")).to_contain_text("Not restored")
        self.assertEqual(asked, ["confirm"])
        self.answer(True)
        self.restore(json.dumps(copy))
        expect(self.page.locator("#let_name")).to_have_value("A Writer")
        expect(self.page.locator("#noise_list li")).to_have_count(1)
        expect(self.page.get_by_label("Hall at move in")).to_be_visible()
        entry = copy["noise"][0]
        for bad in ("nonsense", "[]", json.dumps(dict(copy, app="other")),
                    json.dumps(dict(copy, fields={"let_name": 5})), json.dumps(dict(copy, rooms=[{"name": "x"}])),
                    json.dumps(dict(copy, noise=[dict(entry, loud="Deafening")])),
                    json.dumps(dict(copy, noise=[dict(entry, date="soon")]))):
            self.page.evaluate("document.getElementById('data_out').textContent = ''")
            self.restore(bad)
            expect(self.page.locator("#data_out")).to_contain_text("Not restored")
        self.assertEqual(self.value("let_name"), "A Writer")

    def test_other_tab_is_reloaded(self):
        other = self.page.context.new_page()
        other.goto(self.url)
        other.fill("#let_name", "Other")
        expect(self.page.locator("#let_name")).to_have_value("Other")
        self.fill(let_to="Example Shop")
        self.assertEqual(json.loads(self.stored())["fields"], {"let_name": "Other", "let_to": "Example Shop"})

    def test_newer_data_is_not_overwritten(self):
        self.fill(let_name="Mine")
        newer = json.dumps({"app": "grumblegoose", "schema": 1, "fields": {"let_name": "Newer"}, "rooms": [], "noise": []})
        # written by this same tab, so no storage event arrives first
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, newer])
        self.fill(let_to="Example Shop")
        self.assertEqual(json.loads(self.stored())["fields"], {"let_name": "Newer"})
        expect(self.page.locator("#data_out")).to_contain_text("another tab")
        self.assertEqual(self.value("let_name"), "Newer")

    def test_unreadable_data_is_kept(self):
        self.page.evaluate("k => localStorage.setItem(k, '{broken')", STORE)
        self.page.reload()
        self.open_all()
        expect(self.page.locator("#data_out")).to_contain_text("could not be read")
        self.assertEqual(self.stored(STORE + ".unread"), "{broken")
        # a second unreadable copy must not replace the first: saving stops instead
        self.page.evaluate("k => localStorage.setItem(k, '{worse')", STORE)
        self.page.reload()
        self.open_all()
        self.fill(let_name="x")
        self.assertEqual((self.stored(), self.stored(STORE + ".unread")), ("{worse", "{broken"))
        self.answer(True)
        self.page.click("#wipe")
        self.assertIsNone(self.stored(STORE + ".unread"))

    def test_failed_save_is_reported(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.fill(let_name="x")
        expect(self.page.locator("#data_out")).to_contain_text("Not saved")
        expect(self.page.locator("#data_out")).to_be_in_viewport()

    def test_farewell_ferret_cancel_links(self):
        links = self.page.locator("#ferret a")
        self.assertEqual(links.evaluate_all("a => a.map(e => e.getAttribute('href'))"), CANCEL_LINKS)
        for i in range(links.count()):
            self.assertIn("noopener", links.nth(i).get_attribute("rel"))
            self.assertIn("noreferrer", links.nth(i).get_attribute("rel"))
            self.assertEqual(links.nth(i).get_attribute("target"), "_blank")
            self.assertGreaterEqual(links.nth(i).bounding_box()["height"], 44)
        expect(self.page.locator("#ferret")).to_contain_text("Checked 2026-12-26")
        expect(self.page.get_by_role("heading", name="Farewell Ferret")).to_be_visible()

    def test_width_targets_labels_and_looks(self):
        self.fill(let_name="w" * 150, let_what="w" * 150)
        self.page.click("#let_make")
        self.add_room("w" * 80)
        self.add_noise(note="w" * 300)
        for _ in range(2):
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
            self.page.click("#look")
        small = self.page.evaluate("""[...document.querySelectorAll('button,input,select,textarea,summary')]
          .filter(e => e.offsetParent && e.type !== 'file')
          .filter(e => e.getBoundingClientRect().height < 44).map(e => e.outerHTML)""")
        self.assertEqual(small, [])
        bare = self.page.evaluate("""[...document.querySelectorAll('input,select,textarea')]
          .filter(e => !e.labels.length).map(e => e.id)""")
        self.assertEqual(bare, [])


if __name__ == "__main__":
    unittest.main()
