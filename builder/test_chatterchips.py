"""ChatterChips, served as is from a temp dir. Synthetic data; speech is stubbed."""
import base64
import functools
import hashlib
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

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-TOOL-ChatterChips-v0.1.0.html"
STORE = "omn.tools.chatterchips.v1"

SPEECH = """(() => {
  window.spoken = [];
  window.voices = VOICES;
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
  Object.defineProperty(window, "speechSynthesis", { configurable: true, value: {
    getVoices: () => window.voices, cancel: () => {}, addEventListener: () => {},
    speak: (u) => window.spoken.push({ text: u.text, voice: u.voice ? u.voice.name : null }) } });
})()"""
NO_SPEECH = "Object.defineProperty(window, 'speechSynthesis', {configurable: true, value: undefined})"
LOCAL = {"name": "Device voice", "voiceURI": "local", "lang": "en-US", "localService": True, "default": False}
ONLINE = {"name": "Online voice", "voiceURI": "online", "lang": "en-US", "localService": False, "default": True}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class ChatterChips(unittest.TestCase):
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
        self.problems = []
        self.page = self.open()

    def open(self, speech=None, clock=False):
        context = self.browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        self.addCleanup(context.close)
        context.add_init_script(speech or SPEECH.replace("VOICES", json.dumps([ONLINE, LOCAL])))
        page = context.new_page()
        page.set_default_timeout(5000)
        page.on("console", lambda m: m.type in ("error", "warning") and self.problems.append(m.text))
        page.on("pageerror", lambda e: self.problems.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.problems.append("network " + r.url))
        if clock:
            page.clock.install()
        page.goto(self.url)
        self.expand(page)
        return page

    def expand(self, page):
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")

    def tearDown(self):
        self.assertEqual(self.problems, [])

    def tile(self, text):
        return self.page.locator("#tiles button", has_text=text).first

    def strip(self):
        return self.page.inner_text("#strip")

    def spoken(self):
        return self.page.evaluate("window.spoken")

    def add(self, text, cat="mine", page=None):
        page = page or self.page
        page.fill("#tile_text", text)
        page.select_option("#tile_cat", cat)
        page.click("#tile_save")

    def stored(self, key=STORE):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def texts(self):
        return [t["text"] for t in json.loads(self.stored())["tiles"]]

    def reload(self):
        self.page.reload()
        self.expand(self.page)

    def test_static_rules(self):
        html = expand_source(str(SOURCE)).replace("\r\n", "\n")  # universal newlines: LF
        self.assertEqual(html.count('href="../"'), 1)
        self.assertIn("default-src 'none'", html)
        for tag in ("script", "style"):
            body = re.search("<%s>(.*?)</%s>" % (tag, tag), html, re.S).group(1)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), html)
        self.assertNotIn("innerHTML", html)
        self.assertNotIn("http://", html.replace("http://www.w3.org/2000/svg", ""))
        self.assertNotIn("https://", html)
        self.assertIsNone(re.search(r"@(?!media|keyframes)[A-Za-z]", html))
        self.assertIn('var STORE = "%s"' % STORE, html)

    def test_tap_speak_backspace_clear(self):
        self.tile("Yes").click()
        self.tile("Please").click()
        self.assertIn("Yes Please", self.strip())
        self.assertEqual([s["text"] for s in self.spoken()], ["Yes", "Please"])
        self.page.click("#speak")
        self.assertEqual(self.spoken()[-1], {"text": "Yes Please", "voice": "Device voice"})
        self.page.click("#back")
        self.assertNotIn("Please", self.strip())
        self.page.click("#clear")
        self.assertNotIn("Yes", self.strip())

    def test_speak_button_shows_speaking_state_until_clear(self):
        self.tile("Yes").click()
        self.page.click("#speak")
        expect(self.page.locator("#speak")).to_contain_text("Speaking")
        self.assertEqual(self.page.get_attribute("#speak", "aria-pressed"), "true")
        self.page.click("#clear")
        expect(self.page.locator("#speak")).to_have_text("Speak")
        self.assertEqual(self.page.get_attribute("#speak", "aria-pressed"), "false")

    def test_categories(self):
        self.page.click("#cat_needs")
        self.tile("drink").click()
        self.assertIn("drink", self.strip())
        self.assertEqual(self.page.get_attribute("#cat_needs", "aria-pressed"), "true")
        self.assertGreaterEqual(self.page.locator("#cats button").count(), 4)

    def test_voice_is_on_device_and_says_so(self):
        expect(self.page.locator("#voice_note")).to_contain_text("on-device")
        self.page.select_option("#voice", "online")
        expect(self.page.locator("#voice_note")).to_contain_text("online")
        self.reload()
        self.assertEqual(self.page.input_value("#voice"), "online")

    def test_only_online_voice_is_said_plainly(self):
        self.page = self.open(SPEECH.replace("VOICES", json.dumps([ONLINE])))
        expect(self.page.locator("#voice_note")).to_contain_text("No on-device voice")

    def test_no_speech(self):
        self.page = self.open(NO_SPEECH)
        expect(self.page.locator("#voice_note")).to_contain_text("cannot speak")
        self.tile("Yes").click()
        self.page.click("#speak")
        self.assertIn("Yes", self.strip())
        self.page.click("#show_strip")
        expect(self.page.locator("#big_text")).to_have_text("Yes")

    def test_own_tiles_add_edit_remove(self):
        self.add("Blue blanket please")
        self.page.click("#cat_mine")
        self.tile("Blue blanket").click()
        self.assertIn("Blue blanket please", self.strip())
        self.reload()
        self.page.click("#own li button:has-text('Edit')")
        self.assertEqual(self.page.input_value("#tile_text"), "Blue blanket please")
        self.add("Red blanket please", "needs")
        self.assertEqual(self.texts(), ["Red blanket please"])
        self.page.click("#cat_needs")
        expect(self.tile("Red blanket")).to_be_visible()
        self.page.once("dialog", lambda d: d.dismiss())
        self.page.click("#own li button:has-text('Remove')")
        self.assertEqual(self.texts(), ["Red blanket please"])
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#own li button:has-text('Remove')")
        self.assertEqual(self.texts(), [])
        self.add("   ")
        expect(self.page.locator("#tile_out")).to_contain_text("Write")
        self.assertEqual(self.texts(), [])

    def test_scanning(self):
        self.page = self.open(clock=True)
        marked = self.page.locator(".scan")
        self.page.click("#scan_start")
        expect(marked).to_have_text("Yes")
        self.page.clock.run_for(1850)
        expect(marked).to_have_text("No")
        self.page.keyboard.press("Space")
        self.assertEqual(self.strip().strip(), "No")
        expect(marked).to_have_text("Yes")
        self.page.keyboard.press("Enter")
        self.assertEqual(self.strip().strip(), "No Yes")
        self.page.click("#scan_select")
        self.assertEqual(self.strip().strip(), "No Yes Yes")
        self.assertEqual(len(self.spoken()), 3)
        self.page.click("#scan_stop")
        expect(marked).to_have_count(0)
        expect(self.page.locator("#scan_select")).to_be_hidden()
        self.page.clock.run_for(5000)
        expect(marked).to_have_count(0)

    def test_scan_speed_and_escape(self):
        self.page = self.open(clock=True)
        self.page.fill("#speed", "3000")
        self.page.click("#scan_start")
        self.page.clock.run_for(2900)
        expect(self.page.locator(".scan")).to_have_text("Yes")
        self.page.clock.run_for(200)
        expect(self.page.locator(".scan")).to_have_text("No")
        self.page.keyboard.press("Escape")
        expect(self.page.locator(".scan")).to_have_count(0)
        self.reload()
        self.assertEqual(self.page.input_value("#speed"), "3000")

    def test_scan_reaches_controls_and_closes_big_message(self):
        self.page = self.open(clock=True)
        self.tile("Yes").click()
        self.page.click("#scan_start")

        def reach(label):
            for _ in range(40):
                if self.page.inner_text(".scan").strip() == label:
                    return self.page.keyboard.press("Space")
                self.page.clock.run_for(1800)
            self.fail("never highlighted " + label)

        reach("Show big")
        expect(self.page.locator("#big")).to_be_visible()
        self.page.keyboard.press("Space")
        expect(self.page.locator("#big")).to_be_hidden()
        reach("Next group")
        self.assertEqual(self.page.get_attribute("#cat_needs", "aria-pressed"), "true")
        reach("Stop scanning")
        expect(self.page.locator(".scan")).to_have_count(0)

    def test_big_message(self):
        self.page.fill("#message", "I can hear you. I need time.")
        self.page.click("#show_message")
        expect(self.page.locator("#big_text")).to_have_text("I can hear you. I need time.")
        self.assertGreaterEqual(self.page.evaluate("parseFloat(getComputedStyle(big_text).fontSize)"), 32)
        self.page.click("#big_close")
        expect(self.page.locator("#big")).to_be_hidden()

    def test_support_card(self):
        self.page.check("#level_low")
        self.page.check("#help_quiet")
        self.page.fill("#note", "Text me instead")
        self.reload()
        self.page.click("#show_card")
        shown = self.page.inner_text("#big_text")
        for part in ("running low", "quiet", "Text me instead"):
            self.assertIn(part, shown)

    def backup(self):
        with self.page.expect_download() as download:
            self.page.click("#export")
        return json.loads(Path(download.value.path()).read_text("utf-8"))

    def restore(self, data):
        self.page.set_input_files("#restore", {"name": "b.json", "mimeType": "application/json",
                                               "buffer": data.encode()})

    def test_backup_restore_delete(self):
        self.add("Window open please")
        self.page.check("#level_tired")
        copy = self.backup()
        self.assertEqual(copy["tiles"][0]["text"], "Window open please")
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.assertIsNone(self.stored())
        expect(self.page.locator("#own li")).to_have_count(0)
        asked = []
        self.page.once("dialog", lambda d: (asked.append(d.type), d.dismiss()))
        self.restore(json.dumps(copy))
        expect(self.page.locator("#data_out")).to_contain_text("nothing was changed")
        self.assertEqual(asked, ["confirm"])
        self.page.once("dialog", lambda d: d.accept())
        self.restore(json.dumps(copy))
        expect(self.page.locator("#own li")).to_have_count(1)
        self.assertTrue(self.page.is_checked("#level_tired"))
        tile = copy["tiles"][0]
        for bad in ("nonsense", "[]", "null", json.dumps(dict(copy, app="other")),
                    json.dumps(dict(copy, tiles=[dict(tile, cat="constructor")])),
                    json.dumps(dict(copy, tiles=[tile, tile])), json.dumps(dict(copy, tiles=[None])),
                    json.dumps(dict(copy, level="constructor")),
                    json.dumps(dict(copy, helps={"constructor": True})), json.dumps(dict(copy, speed=1))):
            self.page.evaluate("document.getElementById('data_out').textContent = ''")
            self.restore(bad)
            expect(self.page.locator("#data_out")).to_contain_text("Not restored")
        self.assertEqual(self.texts(), ["Window open please"])

    def test_constructor_id(self):
        self.add("First")
        copy = self.backup()
        copy["tiles"] = [{"id": "constructor", "cat": "mine", "text": "Odd one"}]
        self.page.once("dialog", lambda d: d.accept())
        self.restore(json.dumps(copy))
        expect(self.page.locator("#own")).to_contain_text("Odd one")
        self.page.click("#own li button:has-text('Edit')")
        self.add("Still fine")
        self.assertEqual(self.texts(), ["Still fine"])

    def test_two_tabs_keep_both(self):
        other = self.page.context.new_page()
        other.goto(self.url)
        self.expand(other)
        self.add("From other tab", page=other)
        expect(self.page.locator("#own")).to_contain_text("From other tab")
        self.add("From this tab")
        self.assertEqual(self.texts(), ["From other tab", "From this tab"])

    def test_newer_data_is_not_overwritten_without_an_event(self):
        self.add("Mine")
        newer = json.loads(self.stored())
        newer["tiles"].append({"id": "n1", "cat": "mine", "text": "Newer"})
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(newer)])
        self.page.check("#help_quiet")
        self.assertEqual(self.texts(), ["Mine", "Newer"])

    def test_unreadable_data_is_kept(self):
        self.page.evaluate("k => localStorage.setItem(k, '{broken')", STORE)
        self.reload()
        expect(self.page.locator("#data_out")).to_contain_text("could not be read")
        self.assertEqual(self.stored(STORE + ".unread"), "{broken")
        self.assertEqual(self.stored(), "{broken")
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.assertIsNone(self.stored(STORE + ".unread"))

    def test_failed_save_is_reported(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.add("Kept for now")
        expect(self.page.locator("#data_out")).to_contain_text("Not saved")
        expect(self.page.locator("#data_out")).to_be_in_viewport()

    LOCK = """(() => { window.locks = []; Object.defineProperty(navigator, "wakeLock", { configurable: true, value: {
      request: async t => { const l = { type: t, released: false, release: async () => { l.released = true; } }; window.locks.push(l); return l; } } }); })()"""

    def prompter(self, motion="no-preference", lock=True):
        self.page = self.open()
        self.page.emulate_media(reduced_motion=motion)
        self.page.add_init_script(self.LOCK if lock else
                                  "Object.defineProperty(navigator, 'wakeLock', {configurable: true, value: undefined})")
        self.reload()
        self.page.fill("#script", "\n".join("Line %d <b>x</b>" % n for n in range(200)))
        self.page.click("#prompt_open")

    def top(self):
        return self.page.evaluate("document.getElementById('prompt_box').scrollTop")

    def locks(self):
        return self.page.evaluate("window.locks.map(l => l.released)")

    def test_prompter_scrolls_pauses_and_keeps_the_screen_awake(self):
        self.prompter()
        self.assertIn("Scrolling Sloth", self.page.inner_text("#talk ~ details:has(#script) summary"))
        expect(self.page.locator("#prompt_play")).to_have_text("Pause")
        self.page.wait_for_function("() => prompt_box.scrollTop > 5")
        self.assertEqual(self.page.locator("#prompt_text b").count(), 0)
        self.assertEqual(self.locks(), [False])
        self.page.click("#prompt_play")
        expect(self.page.locator("#prompt_play")).to_have_text("Start")
        self.assertEqual(self.locks(), [True])
        held = self.top()
        self.page.wait_for_timeout(300)
        self.assertEqual(self.top(), held)
        self.page.focus("#prompt_box")
        self.page.keyboard.press("Space")
        self.page.wait_for_function("h => prompt_box.scrollTop > h", arg=held)
        self.page.keyboard.press("Escape")
        expect(self.page.locator("#prompter")).to_be_hidden()
        self.page.wait_for_function("() => window.locks.every(l => l.released)")  # the close event is async
        self.assertEqual(self.locks(), [True, True])

    def test_prompter_waits_under_reduced_motion_and_without_wake_lock(self):
        self.prompter("reduce", lock=False)
        expect(self.page.locator("#prompt_play")).to_have_text("Start")
        self.page.wait_for_timeout(300)
        self.assertEqual(self.top(), 0)
        self.page.click("#prompt_play")
        self.page.wait_for_function("() => prompt_box.scrollTop > 2")
        expect(self.page.locator("#prompt_awake")).to_contain_text("cannot keep")

    def test_prompter_settings_are_kept_and_backed_up(self):
        self.prompter()
        self.page.fill("#prompt_speed", "120")
        self.page.fill("#prompt_size", "64")
        self.page.check("#prompt_mirror")
        self.assertEqual(self.page.evaluate("getComputedStyle(prompt_text).fontSize"), "64px")
        self.assertIn("-1", self.page.evaluate("getComputedStyle(prompt_text).transform"))
        small = self.page.evaluate("""[...prompter.querySelectorAll('button,input')].map(e => e.type === 'checkbox' ? e.closest('label') : e)
          .filter(e => e.getBoundingClientRect().height < 44 || e.getBoundingClientRect().right > 390).map(e => e.outerHTML)""")
        self.assertEqual(small, [])
        self.assertLessEqual(self.page.evaluate("prompt_box.scrollWidth - prompt_box.clientWidth"), 0)
        self.page.click("#prompt_close")
        copy = self.backup()
        self.assertEqual((copy["roll"], copy["size"], copy["mirror"]), (120, 64, True))
        self.assertIn("Line 199", copy["script"])
        self.page.once("dialog", lambda d: d.accept())
        self.page.click("#wipe")
        self.assertEqual(self.page.input_value("#script"), "")
        self.page.once("dialog", lambda d: d.accept())
        self.restore(json.dumps(copy))
        expect(self.page.locator("#data_out")).to_have_text("Restored.")
        self.assertEqual(json.loads(self.stored()), copy)
        old = {k: v for k, v in copy.items() if k not in ("script", "roll", "size", "mirror")}
        self.page.once("dialog", lambda d: d.accept())
        self.restore(json.dumps(old))
        expect(self.page.locator("#script")).to_have_value("")
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(old)])
        self.reload()
        expect(self.page.locator("#data_out")).to_have_text("")
        self.assertEqual(self.page.input_value("#prompt_speed"), "40")

    def test_width_targets_labels_and_looks(self):
        self.add("x" * 200)
        self.page.click("#cat_mine")
        self.page.click("#own li button:has-text('Edit')")
        for _ in range(2):
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
            self.page.click("#look")
        small = self.page.evaluate("""[...document.querySelectorAll('button,input,select,textarea,summary')]
          .filter(e => e.offsetParent && e.type !== 'file')
          .map(e => (e.type === 'checkbox' || e.type === 'radio' ? e.closest('label') : e))
          .filter(e => e.getBoundingClientRect().height < 44).map(e => e.outerHTML)""")
        self.assertEqual(small, [])
        bare = self.page.evaluate("""[...document.querySelectorAll('input,select,textarea')]
          .filter(e => !e.labels.length).map(e => e.id)""")
        self.assertEqual(bare, [])

    def test_scanning_waits_while_hidden(self):
        self.click_scan()
        hide = "v => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => v}); document.dispatchEvent(new Event('visibilitychange')); }"
        self.page.evaluate(hide, True)
        self.page.evaluate(hide, False)
        expect(self.page.locator("#scan_bar")).to_be_visible()

    def click_scan(self):
        self.expand(self.page)
        self.page.locator("#scan_start").click()

    def test_the_first_unreadable_copy_is_never_replaced(self):
        for raw in ("{first", "{second"):
            self.page.evaluate("a => localStorage.setItem(a[0], a[1])", [STORE, raw])
            self.page.reload()
        self.assertEqual(self.stored(STORE + ".unread"), "{first")


if __name__ == "__main__":
    unittest.main()
