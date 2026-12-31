"""FolderFlamingo source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import datetime
import functools
import hashlib
import json
import re
import sys
import tempfile
import threading
import unittest
import zlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-FolderFlamingo-v0.1.0.html"
STORE = "omn.apps.folderflamingo.v1"
TABS = ("Sitter", "Folder", "Kit", "VisitVole", "People", "Codes")
DECODER = Path(__file__).resolve().parents[1] / "sources/vendor/qr-decode.js"
# Reads a picture of a code with a decoder by a different author than the encoder, in a blank page of its own.
READ = """url => new Promise((ok, bad) => { const i = new Image(); i.onload = () => {
    const c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
    const x = c.getContext('2d'); x.drawImage(i, 0, 0);
    try { ok(QRDecode(x.getImageData(0, 0, c.width, c.height))); } catch (e) { bad(e); } }; i.src = url; })"""
# A stand-in camera: a canvas the test draws on, handed out as the video stream.
CAMERA = """() => { const c = document.createElement('canvas'); c.width = c.height = 600; window.__cam = c;
    const x = c.getContext('2d'); let img = null;
    setInterval(() => { x.fillStyle = '#fff'; x.fillRect(0, 0, 600, 600); if (img) x.drawImage(img, 50, 50, 500, 500); }, 40);
    window.__show = url => new Promise(ok => { const i = new Image(); i.onload = () => { img = i; ok(); }; i.src = url; });
    window.__tracks = [];
    navigator.mediaDevices.getUserMedia = () => { const s = c.captureStream(20); window.__tracks.push(...s.getTracks()); return Promise.resolve(s); }; }"""


def day(offset):
    return (datetime.date.today() + datetime.timedelta(days=offset)).isoformat()


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class FolderFlamingo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        (Path(temp.name) / "index.html").write_bytes(expand_source(SOURCE).encode("utf-8"))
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
        self.ctx = ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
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
        page.on("dialog", lambda d: (self.asked.append(d.message), d.accept() if self.accept else d.dismiss()))
        page.goto(self.url)
        return page

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def fill(self, label, value):
        self.page.get_by_label(label, exact=True).fill(value)

    def value(self, label):
        return self.page.get_by_label(label, exact=True).input_value()

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def raw(self):
        return self.page.evaluate("k => localStorage.getItem(k)", STORE)

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def printed(self, button):
        self.page.evaluate("() => { window.printed = 0; window.print = () => { window.printed++; }; }")
        self.click(button)
        self.assertEqual(self.page.evaluate("window.printed"), 1)
        self.page.emulate_media(media="print")
        self.assertFalse(self.page.locator(".wrap").is_visible())
        text = self.page.locator("#print").inner_text()
        self.page.emulate_media(media="screen")
        self.assertFalse(self.page.locator("#print").is_visible())
        return text

    def add_paper(self, what="Synthetic deed"):
        self.click("Folder")
        self.click("Add paper")
        self.page.locator("#list-papers input").first.fill(what)

    def test_filed_progress_counts_every_list(self):
        self.assertEqual(self.page.inner_text("#listsProgress"), "0 items filed.")
        self.add_paper()
        self.assertEqual(self.page.inner_text("#listsProgress"), "1 item filed.")

    def test_resume_restores_scroll_after_reload(self):
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.folderflamingo.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        after = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(after, 100)
        self.assertAlmostEqual(after, before, delta=60)

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assert_pins(expand_source(SOURCE))
        self.assertNotIn("innerHTML", text)
        self.assertNotRegex(text, r"\bKEY\s*=")
        ats = set(re.findall(r"@([A-Za-z]+)", re.sub(r"(?m)^@@(QRGEN|QRSCAN|RESUME)@@$|/\* @@KIT-CSS:[A-Za-z]+@@ \*/", "", text)))
        self.assertLessEqual(ats, {"media", "keyframes"})  # CSS at-rules only
        self.assertEqual(self.page.title(), "FolderFlamingo")

    def test_sitter_sheets_print_only_the_chosen_one(self):
        self.page.select_option("#kind", "pet")
        self.fill("Pet name", "Testpet")
        self.fill("Food and water", "Two scoops\nFresh water")
        self.page.select_option("#kind", "child")
        self.fill("Child name", "Testchild")
        self.add_paper()
        self.page.reload()
        self.page.select_option("#kind", "pet")
        self.assertEqual(self.value("Pet name"), "Testpet")
        text = self.printed("Print sitter sheet")
        self.assertIn("Two scoops\nFresh water", text)
        self.assertNotIn("Testchild", text)
        self.assertNotIn("Synthetic deed", text)

    def test_folder_rows_and_warning(self):
        self.click("Folder")
        warn = self.page.locator("#tab-folder .warn").inner_text()
        for word in ("passwords", "PINs", "unencrypted"):
            self.assertIn(word, warn)
        self.add_paper("<b>Will</b>")
        for button, box in (("Add bill", "bills"), ("Add contact", "contacts"), ("Add thing", "things")):
            self.click(button)
            self.page.locator("#list-%s input" % box).first.fill("Row in " + box)
        self.page.reload()
        self.click("Folder")
        text = self.printed("Print folder")
        for want in ("<b>Will</b>", "Row in bills", "Row in contacts", "Row in things"):
            self.assertIn(want, text)
        self.accept = False
        self.click("Remove paper 1")
        self.assertEqual(len(self.saved()["lists"]["papers"]), 1)
        self.accept = True
        self.click("Remove paper 1")
        self.assertEqual(self.saved()["lists"]["papers"], [])

    def test_kit_soonest_first_and_power_cut_plan(self):
        self.click("Kit")
        for n, (name, date) in enumerate((("Batteries", day(90)), ("Undated torch", ""), ("Old water", day(-3))), 1):
            self.click("Add item")
            self.fill("Item %d" % n, name)
            self.fill("Quantity %d" % n, "2")
            self.fill("Replace by %d" % n, date)
        order = self.page.locator("#kitOrder li").all_inner_texts()
        self.assertEqual([t.split(" (")[0] for t in order], ["Old water", "Batteries", "Undated torch"])
        self.assertIn("past", order[0])
        self.click("Add number")
        self.fill("Who 1", "Power company")
        self.fill("Power-cut plan", "Keep the freezer shut")
        text = self.printed("Print kit and plan")
        self.assertLess(text.index("Old water"), text.index("Batteries"))
        self.assertIn("Power company", text)
        self.assertIn("Keep the freezer shut", text)

    def test_visitvole_notebook(self):
        self.click("VisitVole")
        self.assertIn("not medical advice", self.page.locator("#tab-visit").inner_text())
        self.click("Add visit")
        self.fill("Visit date 1", day(-1))
        self.fill("Questions 1", "Synthetic question")
        self.fill("What was said 1", "Synthetic answer")
        self.click("Add medicine")
        self.fill("Medicine 1", "Testamol")
        self.page.get_by_label("Current 1", exact=True).select_option("yes")
        self.page.get_by_label("Did it help 1", exact=True).select_option("no")
        self.page.reload()
        self.click("VisitVole")
        text = self.printed("Print notebook")
        for want in ("Synthetic question", "Synthetic answer", "Testamol", "Did it help: No", "not medical advice"):
            self.assertIn(want, text)

    def test_people_overdue_first(self):
        self.click("People")
        for n, (name, last) in enumerate((("Recent", day(-1)), ("Late", day(-40)), ("Never", "")), 1):
            self.click("Add person")
            self.fill("Name %d" % n, name)
            self.fill("Every how many days %d" % n, "7")
            self.fill("Last contact %d" % n, last)
        order = self.page.locator("#peopleOrder li")
        self.assertEqual([t.split(":")[0] for t in order.all_inner_texts()], ["Never", "Late", "Recent"])
        self.assertIn("33 days overdue", order.nth(1).inner_text())
        self.click("Talked today, person 3")
        self.assertEqual(self.value("Last contact 3"), day(0))
        self.assertEqual(order.first.inner_text().split(":")[0], "Late")
        text = self.printed("Print people")
        self.assertLess(text.index("Late"), text.index("Recent"))

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.evaluate("() => document.getElementById('msg').textContent = ''")
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})
        self.page.wait_for_function("() => document.getElementById('msg').textContent !== ''")

    def decode(self, selector):
        url = self.page.eval_on_selector(selector, "c => c.toDataURL()")
        if not hasattr(self, "reader"):
            self.reader = self.ctx.new_page()
            self.reader.add_script_tag(path=str(DECODER))
        return self.reader.evaluate(READ, url)

    def assert_pins(self, text):
        """Every inline script and style, with vendor markers expanded as the build does, is pinned by hash."""
        for tag in ("style", "script"):
            bodies = re.findall(r"<%s>(.*?)</%s>" % (tag, tag), text, re.S)
            self.assertTrue(bodies)
            for body in bodies:
                digest = base64.b64encode(hashlib.sha256(body.replace("\r\n", "\n").encode()).digest()).decode()
                self.assertIn("'sha256-%s'" % digest, text)

    def wifi(self, name, password, security="WPA", hidden=False):
        self.click("Codes")
        self.fill("Network name", name)
        self.fill("Wi-Fi password", password)
        self.page.get_by_label("Security", exact=True).select_option(security)
        self.page.get_by_label("Hidden network", exact=True).set_checked(hidden)
        self.click("Make Wi-Fi card")

    def test_wifi_wallaby_card(self):
        self.wifi('Caf\u00e9;Net:"1",\\', 'p;a:s,s"w\\rd', "WPA", True)
        self.assertEqual(self.decode("#wifiCard canvas"),
                         'WIFI:T:WPA;S:Caf\u00e9\\;Net\\:\\"1\\"\\,\\\\;P:p\\;a\\:s\\,s\\"w\\\\rd;H:true;;')
        text = self.printed("Print Wi-Fi card")
        for want in ('Caf\u00e9;Net:"1",\\', 'p;a:s,s"w\\rd'):
            self.assertIn(want, text)
        self.assertIsNone(self.raw())  # nothing typed here is saved
        self.fill("Network name", "Other")
        self.assertFalse(self.page.locator("#wifiCard").is_visible())
        self.wifi("Open net", "ignored", "nopass")
        self.assertEqual(self.decode("#wifiCard canvas"), "WIFI:T:nopass;S:Open net;;")
        self.click("Delete all")
        self.assertEqual((self.value("Network name"), self.value("Wi-Fi password")), ("", ""))
        self.assertFalse(self.page.locator("#wifiCard").is_visible())
        self.wifi("Net", "")
        self.assertIn("password", self.msg())
        self.assertFalse(self.page.locator("#wifiCard").is_visible())
        self.wifi("", "x")
        self.assertIn("network name", self.msg())

    def synthetic(self):
        """Restore enough synthetic rows that a send needs several pieces; return what is saved."""
        self.click("People")
        self.click("Add person")
        data = self.saved()
        data["lists"]["people"] = [{**data["lists"]["people"][0], "name": "Synthetic person %d \u00e9" % n} for n in range(30)]
        self.restore(data)
        return self.saved()

    def frames(self, only=""):
        self.click("Codes")
        self.fill("Only these pieces (blank for all)", only)
        self.click("Start sending")
        count = self.page.locator("#relayCount").inner_text()
        shown = len(self.page.locator("#relayCount").get_attribute("data-play").split(","))
        out = []
        for _ in range(shown):
            out.append(self.decode("#relayCode"))
            self.click("Next piece")
        return count, out

    def test_relayraccoon_send_is_every_byte_and_only_the_asked_pieces(self):
        self.page.emulate_media(reduced_motion="reduce")
        data = self.synthetic()
        count, frames = self.frames()
        self.assertGreater(len(frames), 4)
        self.assertTrue(count.startswith("Piece 1 of %d" % len(frames)), count)
        parts = [f.split(".", 4) for f in frames]
        self.assertEqual({p[0] for p in parts}, {"RR1"})
        self.assertEqual([int(p[2]) for p in parts], list(range(1, len(frames) + 1)))
        raw = b"".join(base64.urlsafe_b64decode(p[4] + "=" * (-len(p[4]) % 4)) for p in parts)
        self.assertEqual(parts[0][1], "%08x-%d" % (zlib.crc32(raw), len(raw)))
        self.assertEqual(json.loads(raw), data)
        _, some = self.frames("2, 4-5")
        self.assertEqual(some, [frames[1], frames[3], frames[4]])
        self.fill("Only these pieces (blank for all)", "0, 999")
        self.click("Start sending")
        self.assertIn("pieces", self.msg())

    def test_relayraccoon_reduced_motion_waits_and_otherwise_plays(self):
        self.synthetic()
        self.page.emulate_media(reduced_motion="reduce")
        self.click("Codes")
        self.click("Start sending")
        self.page.wait_for_timeout(1500)
        self.assertTrue(self.page.locator("#relayCount").inner_text().startswith("Piece 1 "))
        self.click("Play")
        self.page.wait_for_function("() => !document.getElementById('relayCount').textContent.startsWith('Piece 1 ')")
        self.click("Pause")
        self.click("Stop sending")
        self.assertFalse(self.page.locator("#relayCode").is_visible())
        self.page.emulate_media(reduced_motion="no-preference")
        self.click("Start sending")
        self.page.wait_for_function("() => !document.getElementById('relayCount').textContent.startsWith('Piece 1 ')")
        self.click("Folder")  # leaving the tab stops it

    def pictures(self, frames):
        """Draw frame strings as code pictures with the app's own generator, to feed the camera stand-in."""
        return [self.page.evaluate("""s => { const q = qrcode(0, 'M'); q.addData(s); q.make(); const n = q.getModuleCount();
            const c = document.createElement('canvas'); c.width = c.height = (n + 8) * 4; const x = c.getContext('2d');
            x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.fillStyle = '#000';
            for (let r = 0; r < n; r++) for (let k = 0; k < n; k++) if (q.isDark(r, k)) x.fillRect(4 * k + 16, 4 * r + 16, 4, 4);
            return c.toDataURL(); }""", f) for f in frames]

    def show_frames(self, pics, got):
        for pic in pics:
            self.page.evaluate("u => window.__show(u)", pic)
            self.page.wait_for_function("n => document.getElementById('relayGot').dataset.seen.split(',').includes(n)",
                                        arg=str(got[pics.index(pic)]))

    def test_relayraccoon_camera_resumes_and_asks_for_what_is_missing(self):
        self.page.emulate_media(reduced_motion="reduce")
        data = self.synthetic()
        _, frames = self.frames()
        pics = self.pictures(frames)
        n = len(pics)
        self.click("Delete all")
        self.page.evaluate(CAMERA)
        self.click("Codes")
        self.click("Start camera")
        self.show_frames([pics[0], pics[2]], [1, 3])
        status = self.page.locator("#relayGot").inner_text()
        self.assertIn("2 of %d" % n, status)
        self.assertIn("Missing: 2, 4-%d" % n, status)
        self.click("Stop camera")
        self.assertEqual(self.page.evaluate("window.__tracks.map(t => t.readyState)"), ["ended"])
        self.click("Folder")
        self.click("Codes")
        self.click("Start camera")
        rest = [1] + list(range(3, n))
        for i in rest[:-1]:
            self.show_frames([pics[i]], [i + 1])
        self.assertIsNone(self.raw())
        self.page.evaluate("u => window.__show(u)", pics[rest[-1]])
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('received')")
        self.assertEqual(self.saved(), data)
        self.assertIn("Replace", self.asked[-1])
        self.assertEqual(self.page.evaluate("window.__tracks.map(t => t.readyState)"), ["ended", "ended"])

    def upload(self, frames):
        files = [{"name": "p%d.png" % i, "mimeType": "image/png", "buffer": base64.b64decode(u.split(",")[1])}
                 for i, u in enumerate(self.pictures(frames))]
        self.page.evaluate("() => document.getElementById('msg').textContent = ''")
        self.page.locator("#relayPics").set_input_files(files)

    def frame(self, raw, i=1, n=1, crc=None):
        key = "%08x-%d" % (zlib.crc32(raw) if crc is None else crc, len(raw))
        size = -(-len(raw) // n)
        chunk = base64.urlsafe_b64encode(raw[(i - 1) * size:i * size]).decode().rstrip("=")
        return "RR1.%s.%d.%d.%s" % (key, i, n, chunk)

    def test_relayraccoon_pictures_and_bad_input(self):
        self.add_paper()
        data = self.saved()
        good = json.dumps({**data, "plan": "From the other phone \u00e9"}).encode()
        self.click("Codes")
        for bad in (self.frame(b'{"app":"other"}'), self.frame(good, crc=1), self.frame(b"not json")):
            self.upload([bad])
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not used')")
            self.assertEqual(self.saved(), data)
        self.upload(["https://example.invalid/", "RR1.zz.1.1.AA", "RR1.00000000-9999999.1.1.AA", "RR1.00000000-2.3.2.AA"])
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('No piece')")
        self.upload([self.frame(good, 1, 2)])
        self.page.wait_for_function("() => document.getElementById('relayGot').textContent.includes('1 of 2')")
        self.upload([self.frame(b"something else", 1, 2)])
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('different send')")
        self.click("Clear received pieces")
        self.assertIn("Nothing received", self.page.locator("#relayGot").inner_text())
        self.accept = False
        self.upload([self.frame(good, 2, 2), self.frame(good, 1, 2)])
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('Kept what was here')")
        self.assertEqual(self.saved(), data)
        self.accept = True
        self.click("Use received copy")
        self.assertEqual(self.saved()["plan"], "From the other phone \u00e9")
        self.upload([self.frame(good, 1, 2)])
        self.page.wait_for_function("() => document.getElementById('relayGot').textContent.includes('1 of 2')")
        self.click("Delete all")
        self.assertIn("Nothing received", self.page.locator("#relayGot").inner_text())

    def test_relayraccoon_says_when_there_is_no_camera(self):
        self.page.evaluate("() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new Error('no')); }")
        self.click("Codes")
        self.click("Start camera")
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('camera could not be opened')")

    def test_backup_restore_delete(self):
        self.add_paper()
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.accept = False
        self.add_paper("Keep me")
        before = self.saved()
        self.page.locator("#restore").set_input_files(
            {"name": "s.json", "mimeType": "application/json", "buffer": json.dumps(copy).encode()})
        self.page.wait_for_timeout(300)
        self.assertEqual(self.saved(), before)
        self.assertIn("Replace", self.asked[-1])
        self.accept = True
        self.restore(copy)
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "lists": None},
                    {**copy, "sitter": {**copy["sitter"], "home": {"address": 5}}},
                    {**copy, "lists": {**copy["lists"], "meds": [{"name": "x", "how": "", "current": "constructor",
                                                                 "helped": "", "note": ""}]}}):
            self.restore(bad)
            self.assertIn("not restored", self.msg())
            self.assertEqual(self.saved(), copy)

    def test_locked_copy_of_the_folder(self):
        self.add_paper("Synthetic sealed will")
        self.click("Folder")
        self.page.fill("#lock1", "short")
        self.page.fill("#lock2", "short")
        self.page.click("#lockSave")
        self.assertIn("8 characters", self.msg())
        self.page.fill("#lock1", "synthetic pass phrase")
        self.page.fill("#lock2", "synthetic pass phrase")
        with self.page.expect_download() as got:
            self.page.click("#lockSave")
        copy = Path(got.value.path()).read_text("utf-8")
        self.assertNotIn("sealed", copy)
        self.assertEqual(self.page.input_value("#lock1"), "")
        self.page.click("#wipe")
        self.page.fill("#openPass", "wrong pass phrase")
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent.startsWith('Wrong password')")
        self.page.fill("#openPass", "synthetic pass phrase")
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent === 'Copy restored.'")
        self.assertIn("Synthetic sealed will", self.raw())

    def test_constructor_is_only_text(self):
        self.add_paper("constructor")
        self.click("People")
        self.click("Add person")
        self.fill("Name 1", "__proto__")
        self.page.reload()
        self.click("Folder")
        self.assertIn("constructor", self.printed("Print folder"))
        self.assertEqual(self.saved()["lists"]["people"][0]["name"], "__proto__")

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def test_unreadable_data_is_kept_and_told(self):
        self.put("{not json")
        self.assertIn("could not be read", self.msg())
        self.add_paper()
        self.assertEqual(self.unread(), "{not json")
        self.put("{another bad one")  # the first copy is not replaced, so nothing may overwrite this one
        self.add_paper()
        self.assertEqual((self.raw(), self.unread()), ("{another bad one", "{not json"))
        self.assertIn("Could not save", self.msg())
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_refused_save_is_not_called_saved(self):
        self.add_paper()
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.click("Add bill")
        self.assertIn("Could not save", self.msg())
        self.assertNotIn("added", self.msg())

    def test_a_second_tab_keeps_newer_data(self):
        # this tab misses every storage event, then tries to save over newer data
        self.page.add_init_script("addEventListener('storage', e => e.stopImmediatePropagation(), true)")
        self.page.reload()
        self.add_paper("First")
        other = self.open()
        first, self.page = self.page, other
        self.add_paper("Newer")
        self.page = first
        self.page.locator("#list-papers input").first.fill("Stale")
        self.assertEqual(self.saved()["lists"]["papers"][0]["what"], "Newer")
        self.assertIn("another tab", self.msg())
        self.assertEqual(self.page.locator("#list-papers input").first.input_value(), "Newer")

    def test_fits_narrow_screen_in_light_and_dark(self):
        for name, button in zip(TABS, ("", "Add paper", "Add item", "Add medicine", "Add person", "Make Wi-Fi card")):
            self.click(name)
            if button:
                self.click(button)
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in TABS:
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
        self.assertTrue(self.page.evaluate(
            "(r => r.top >= 0 && r.bottom <= innerHeight)(document.getElementById('msg').getBoundingClientRect())"))

    def test_a_failed_save_never_removes_a_row_the_person_did_not_pick(self):
        self.click("Folder")
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        before = self.page.get_by_role("button", name=re.compile("^Remove ")).count()
        self.assertEqual(before, 0)
        self.page.get_by_role("button", name=re.compile("^Add ")).first.click()
        self.page.get_by_role("button", name=re.compile("^Remove ")).first.click()
        self.assertEqual(self.page.get_by_role("button", name=re.compile("^Remove ")).count(), 0)

    def test_an_impossible_date_is_not_restored(self):
        self.click("People")
        self.click("Add person")
        data = self.saved()
        data["lists"]["people"][0]["last"] = "2026-02-30"
        self.page.locator("#restore").set_input_files(files=[{
            "name": "copy.json", "mimeType": "application/json", "buffer": json.dumps(data).encode()}])
        self.page.get_by_text("was not restored").wait_for()


if __name__ == "__main__":
    unittest.main()
