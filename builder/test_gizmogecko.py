"""GizmoGecko source page, served as is over a local port, so its own CSP applies. Synthetic input."""
import base64
import functools
import hashlib
import re
import shutil
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-GizmoGecko-v0.1.0.html"

# Records which side each tone is wired to, and how many audio contexts were made.
SPY = """(() => {
  window.sides = []; window.contexts = 0;
  const connect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (to, out, inp) {
    if (to instanceof ChannelMergerNode) window.sides.push(inp);
    return connect.apply(this, arguments);
  };
  const Real = window.AudioContext;
  window.AudioContext = class extends Real { constructor() { super(); window.contexts++; } };
})()"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class GizmoGecko(unittest.TestCase):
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
        self.errors = []
        self.open()

    def open(self, init=None, **options):
        ctx = self.browser.new_context(viewport={"width": 360, "height": 740}, **options)
        self.addCleanup(ctx.close)
        if init:
            ctx.add_init_script(init)
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def text(self, selector):
        return self.page.locator(selector).inner_text()

    def focused(self):
        return self.page.evaluate("document.activeElement.id")

    def test_home_link_and_policy(self):
        text = SOURCE.read_bytes().decode("utf8").replace("\r\n", "\n")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        for tag in ("style", "script"):
            body = re.search("<%s>(.*?)</%s>" % (tag, tag), text, re.S).group(1)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        for banned in ("innerHTML", "setItem", "getUserMedia", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(banned, text.split("<script>")[1], banned)
        self.assertEqual(self.page.title(), "GizmoGecko")

    def test_keys_are_listed_and_tab_and_escape_stay_free(self):
        self.page.keyboard.down("a")
        self.assertIn("a (KeyA)", self.text("#keyLast"))
        self.assertIn("KeyA", self.text("#keyHeld"))
        self.page.keyboard.up("a")
        self.assertNotIn("KeyA", self.text("#keyHeld"))
        self.page.keyboard.press("a")
        self.page.keyboard.press("Space")
        self.assertEqual(self.page.locator("#keySeen li").count(), 2)
        self.page.locator("#capture").focus()
        self.page.keyboard.press("Tab")
        self.assertNotEqual(self.focused(), "capture")
        self.click("Clear keys")
        self.assertEqual(self.page.locator("#keySeen li").count(), 0)

    def test_capture_mode(self):
        self.assertIn("hold Escape", self.text("#tab-keys"))
        self.click("Start capture")
        for key in ("Tab", "Space", "Enter", "Escape"):
            self.page.keyboard.press(key)
        self.assertEqual(self.focused(), "capture")
        self.assertEqual(self.text("#capture"), "Stop capture")
        self.assertEqual(self.page.locator("#keySeen li").count(), 4)
        self.page.keyboard.down("Escape")
        self.page.wait_for_function("() => document.getElementById('capture').textContent === 'Start capture'")
        self.page.keyboard.up("Escape")
        self.page.keyboard.press("Tab")
        self.assertNotEqual(self.focused(), "capture")
        self.click("Start capture")
        self.click("Stop capture")
        self.assertEqual(self.text("#capture"), "Start capture")

    def test_mouse_buttons_wheel_and_bounce(self):
        self.click("Mouse")
        self.page.locator("#mousePad").scroll_into_view_if_needed()
        box = self.page.locator("#mousePad").bounding_box()
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        for button in ("left", "right", "middle"):
            self.page.mouse.down(button=button)
            self.page.mouse.up(button=button)
        for name in ("Left: 1", "Right: 1", "Middle: 1"):
            self.assertIn(name, self.text("#mouseCounts"))
        self.assertIn("Fast repeats: 0", self.text("#mouseBounce"))
        self.page.wait_for_timeout(600)
        self.page.mouse.down()
        self.page.mouse.up()
        self.page.mouse.down()
        self.page.mouse.up()
        self.assertIn("Fast repeats: 1", self.text("#mouseBounce"))
        self.page.mouse.wheel(0, 100)
        self.page.wait_for_function("() => document.getElementById('mouseWheel').textContent.includes('down 1')")
        self.click("Reset mouse")
        self.assertIn("Left: 0", self.text("#mouseCounts"))

    def test_touch_count_and_drawing(self):
        self.open(has_touch=True)
        self.click("Touch")
        send = """([type, id, x]) => { const c = document.getElementById('touchArea'), r = c.getBoundingClientRect();
            c.dispatchEvent(new PointerEvent(type, {pointerType: 'touch', pointerId: id, bubbles: true,
                clientX: r.left + x, clientY: r.top + 20})); }"""
        for event in (["pointerdown", 1, 10], ["pointerdown", 2, 60], ["pointermove", 1, 40]):
            self.page.evaluate(send, event)
        self.assertIn("Touching now: 2", self.text("#touchCount"))
        for event in (["pointerup", 1, 40], ["pointercancel", 2, 60]):
            self.page.evaluate(send, event)
        self.assertIn("Touching now: 0", self.text("#touchCount"))
        self.assertIn("Most at once: 2", self.text("#touchCount"))
        inked = "() => { const c = document.getElementById('touchArea'); return c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(v => v); }"
        self.assertTrue(self.page.evaluate(inked))
        self.click("Clear drawing")
        self.assertFalse(self.page.evaluate(inked))

    def test_controller_and_drift(self):
        self.click("Pad")
        self.assertIn("No controller seen", self.text("#padState"))
        self.page.evaluate("""() => { const pad = {index: 0, id: '<b>Synthetic pad</b>', axes: [0.25, 0],
            buttons: [{pressed: true, value: 1}, {pressed: false, value: 0}]};
            navigator.getGamepads = () => [pad]; }""")
        self.page.wait_for_function("() => document.getElementById('padList').textContent.includes('Synthetic pad')")
        shown = self.text("#padList")
        for part in ("<b>Synthetic pad</b>", "Button 0: pressed", "Axis 0: 0.25"):
            self.assertIn(part, shown)
        self.click("Check drift")
        self.page.wait_for_function("() => document.getElementById('drift').textContent.includes('Axis 0')")
        self.assertIn("Axis 0: 0.25, may drift", self.text("#drift"))
        self.assertIn("Axis 1: 0.00, steady", self.text("#drift"))

    def test_resting_triggers_are_not_called_drift(self):
        self.click("Pad")
        self.page.evaluate("""() => { const pad = {index: 0, id: 'p', mapping: '', axes: [0.02, -1], buttons: []};
            navigator.getGamepads = () => [pad]; }""")
        self.page.wait_for_function("() => document.getElementById('padList').textContent.includes('Axis 1')")
        self.click("Check drift")
        self.page.wait_for_function("() => document.getElementById('drift').textContent.includes('Axis 1')")
        self.assertIn("not judged", self.text("#drift"))
        self.assertNotIn("may drift", self.text("#drift"))

    def test_releasing_command_clears_held_keys(self):
        self.page.keyboard.down("Meta")
        self.page.evaluate("() => document.dispatchEvent(new KeyboardEvent('keydown', {key: 'c', code: 'KeyC', bubbles: true}))")
        self.page.keyboard.up("Meta")
        self.assertEqual(self.text("#keyHeld"), "None")


    def test_screen_colours_close_by_tap_or_escape(self):
        self.click("Screen")
        colour = "() => getComputedStyle(document.getElementById('fill')).backgroundColor"
        self.click("Red")
        self.assertEqual(self.page.evaluate(colour), "rgb(255, 0, 0)")
        size = self.page.locator("#fill").bounding_box()
        self.assertEqual((size["width"], size["height"]), (360, 740))
        self.page.locator("#fill").click()
        self.assertFalse(self.page.locator("#fill").is_visible())
        self.click("Black")
        self.assertEqual(self.page.evaluate(colour), "rgb(0, 0, 0)")
        self.page.keyboard.press("Escape")
        self.page.locator("#fill").wait_for(state="hidden")
        self.assertEqual(self.page.evaluate("document.activeElement.textContent"), "Black")

    def test_speaker_sides_only_on_a_press(self):
        self.open(init=SPY)
        self.click("Sound")
        self.assertEqual(self.page.evaluate("contexts"), 0)
        self.click("Play left")
        self.click("Play right")
        self.assertEqual(self.page.evaluate("[sides, contexts]"), [[0, 1], 1])

    def test_device_panel(self):
        self.click("Device")
        shown = self.text("#tab-device")
        for part in ("Screen size", "Pixel ratio", "Language", "Time zone", "Processor cores", "Online",
                     "Nothing is sent anywhere"):
            self.assertIn(part, shown)

    def test_unsupported_features_say_so(self):
        self.open(init="delete window.AudioContext; delete window.webkitAudioContext;"
                       "Object.defineProperty(Navigator.prototype, 'getGamepads', {value: undefined});")
        self.click("Pad")
        self.assertIn("no game controller support", self.text("#padState"))
        self.click("Sound")
        self.assertIn("cannot play test tones", self.text("#soundState"))
        self.assertTrue(self.page.get_by_role("button", name="Play left").is_disabled())
        self.click("Touch")
        self.assertIn("No touch screen", self.text("#touchState"))

    def test_turnitoff_turnip_prints_only_the_filled_sheet(self):
        self.click("Help")
        self.assertIn("TurnItOffTurnip", self.text("#tab-help h2"))
        self.assertIn("Do not write passwords", self.text("#sheet"))
        self.assertEqual(self.page.locator("input[type=password]").count(), 0)
        for label in self.page.locator("#tab-help label").all_inner_texts():
            self.assertNotRegex(label.lower(), "password|pin")
        self.page.get_by_label("Who to call").fill("<b>Sam</b>")
        self.page.get_by_label("Phone number").fill("01234 567890")
        self.page.get_by_label("How to restart").fill("Hold the button.\nWait.")
        sheet = self.text("#sheet")
        for part in ("<b>Sam</b>", "01234 567890", "Hold the button.\nWait."):
            self.assertIn(part, sheet)
        self.page.locator("#look").click()
        self.page.emulate_media(media="print")
        self.assertEqual(self.page.locator("body").inner_text().strip(), self.text("#sheet").strip())
        self.assertEqual(self.page.evaluate("getComputedStyle(document.querySelector('#sheet h3')).color"), "rgb(0, 0, 0)")
        self.page.emulate_media(media="screen")
        self.page.evaluate("() => { window.printed = 0; window.print = () => window.printed++; }")
        self.click("Print the sheet")
        self.assertEqual(self.page.evaluate("printed"), 1)
        self.assertEqual(self.page.evaluate("localStorage.length + sessionStorage.length"), 0)

    def test_nothing_is_saved_and_the_hub_look_is_used(self):
        self.click("Look: switch to Dark")
        self.assertEqual(self.page.locator("html").get_attribute("data-look"), "charcoal")
        self.assertEqual(self.page.evaluate("localStorage.length + sessionStorage.length"), 0)
        self.open(init="localStorage.setItem('hub.prefs.v1', '{\"look\":\"black\"}')")
        self.assertEqual(self.page.locator("html").get_attribute("data-look"), "black")

    def test_fits_narrow_screen_in_light_and_dark(self):
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Keys", "Mouse", "Touch", "Pad", "Screen", "Sound", "Device", "Help"):
                self.click(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,a,input,textarea')]
                    .filter(e => e.offsetParent && !e.classList.contains('skip'))
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)


    def test_gizmoguts_shows_what_is_inside_gadgets(self):
        self.page.set_viewport_size({"width": 390, "height": 800})
        self.click("Guts")
        self.assertIn("GizmoGuts", self.text("#tab-guts h2"))
        self.assertIn("Do not open", self.text("#tab-guts"))
        items = self.page.locator("#tab-guts details")
        self.assertGreaterEqual(items.count(), 6)
        kettle = items.filter(has_text="Electric kettle")
        self.assertFalse(kettle.locator("dl").is_visible())
        kettle.locator("summary").press("Enter")
        self.assertIn("Thermostat", kettle.locator("dl").inner_text())
        for n in range(items.count()):
            items.nth(n).evaluate("d => d.open = true")
            self.assertGreaterEqual(items.nth(n).locator("dt").count(), 3)
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.page.evaluate("""() => [...document.querySelectorAll('button,a,input,select,summary')]
            .filter(e => e.offsetParent && !e.classList.contains('skip') && !e.closest('p'))
            .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
            .map(e => e.outerHTML.slice(0, 80))"""), [])


    def narrow_enough(self, name):
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, name)
        small = self.page.evaluate("""() => [...document.querySelectorAll('button,a,input,select,summary')]
            .filter(e => e.offsetParent && !e.classList.contains('skip') && !e.closest('p'))
            .filter(e => (e.type === 'checkbox' ? e.closest('label') : e).getBoundingClientRect().height < 43.5)
            .map(e => e.outerHTML.slice(0, 80))""")
        self.assertEqual(small, [], name)

    def test_part_parade_takes_drawn_machines_apart(self):
        self.click("Guts")
        parade = self.page.locator("#parade figure")
        self.assertEqual(parade.count(), 3)
        part = parade.first.locator("svg [data-dx]").first
        self.assertIsNone(part.get_attribute("transform"))
        button = parade.first.get_by_role("button", name="Take apart")
        button.click()
        self.assertIn("translate", part.get_attribute("transform"))
        parade.first.get_by_role("button", name="Put together").click()
        self.assertIsNone(part.get_attribute("transform"))
        for n in range(3):
            self.assertGreaterEqual(parade.nth(n).locator("figcaption li").count(), 3)
        self.narrow_enough("guts")

    def test_gate_gaggle_and_truth_table(self):
        self.click("Circuits")
        self.page.get_by_label("Gate").select_option("AND")
        self.assertIn("off", self.text("#gateOut"))
        self.page.get_by_label("Input A").check()
        self.page.get_by_label("Input B").check()
        self.assertIn("on", self.text("#gateOut"))
        self.assertEqual(self.page.locator("#truth tbody tr").count(), 4)
        self.page.get_by_label("Gate").select_option("XOR")
        self.assertIn("off", self.text("#gateOut"))
        self.page.get_by_label("Gate").select_option("NOT")
        self.assertEqual(self.page.locator("#truth tbody tr").count(), 2)
        self.narrow_enough("circuits")

    def test_resistor_rainbow(self):
        self.click("Circuits")
        for name, value in (("Band 1", "4"), ("Band 2", "7"), ("Multiplier", "2"), ("Tolerance", "5")):
            self.page.get_by_label(name).select_option(value)
        self.assertIn("4.7 kilohms", self.text("#bandOut"))
        self.page.get_by_label("Supply volts").fill("5")
        self.page.get_by_label("LED volts").fill("2")
        self.page.get_by_label("LED milliamps").fill("10")
        self.assertIn("300 ohms", self.text("#ledOut"))
        self.assertIn("330", self.text("#ledOut"))

    def test_notes_do_not_overstate_real_breadboards_or_thunderbolt(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn("centre gap splits each row", source)
        self.assertIn("1 and 2 used the Mini DisplayPort shape", source)

    def test_breadboard_buddy_judges_the_circuit(self):
        self.click("Circuits")
        def wire(**holes):
            for key, value in holes.items():
                self.page.locator("#" + key).select_option(value)
            return self.text("#boardOut")
        self.assertIn("lights", wire(r1="+", r2="1", led1="1", led2="-", w1="", w2=""))
        self.assertIn("backwards", wire(led1="-", led2="1"))
        self.assertIn("No resistor", wire(led1="+", led2="-"))
        self.assertIn("Short circuit", wire(w1="+", w2="-"))
        self.assertIn("same row", wire(w1="", w2="", led1="2", led2="2"))
        self.assertIn("lights", wire(led1="3", led2="-", r1="1", r2="3", w1="+", w2="1"))

    def test_care_guides_are_honest_and_link_to_official_pages(self):
        self.click("Care")
        page = self.page.locator("#tab-care")
        for name in ("CableConundrum", "BloatBouncer", "UpdateUmpire", "SnoopSniffer"):
            self.assertIn(name, page.inner_text())
        for n in range(page.locator("details").count()):
            page.locator("details").nth(n).evaluate("d => d.open = true")
        text = page.inner_text()
        for part in ("cannot prove a phone is safe", "USB-C is a plug shape", "Windows 10", "14 October 2025",
                     "usually safe to disable"):
            self.assertIn(part, text)
        hosts = page.locator("a").evaluate_all("a => a.map(e => new URL(e.href).hostname)")
        self.assertTrue(set(hosts) >= {"support.microsoft.com", "support.apple.com", "support.google.com"})
        self.narrow_enough("care")


if __name__ == "__main__":
    unittest.main()
