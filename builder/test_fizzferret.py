"""FizzFerret source page, served as is over a local port, so its own CSP applies."""
import functools
import shutil
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-FizzFerret-v0.1.0.html"

COUNT = """id => { const c = document.getElementById(id), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  let all = 0, low = 0;
  for (let i = 3; i < d.length; i += 4) if (d[i]) { all++; if (i / 4 >= c.width * c.height / 2) low++; }
  return [all, low]; }"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class FizzFerret(unittest.TestCase):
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

    def open(self, **options):
        ctx = self.browser.new_context(viewport={"width": 360, "height": 800}, accept_downloads=True, **options)
        self.addCleanup(ctx.close)
        self.page = page = ctx.new_page()
        page.set_default_timeout(8000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def material(self, name):
        self.page.locator("#mats").get_by_role("button", name=name, exact=True).click()

    def count(self, canvas="sand"):
        return self.page.evaluate(COUNT, canvas)

    def running(self, canvas):
        return self.page.get_attribute("#" + canvas, "data-running")

    def image(self, canvas):
        return self.page.evaluate("id => document.getElementById(id).toDataURL()", canvas)

    def slide(self, selector, value):
        self.page.eval_on_selector(selector, """(e, v) => { e.value = v;
            e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }""", str(value))

    def hide(self, hidden):
        self.page.evaluate("""h => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => h});
            document.dispatchEvent(new Event('visibilitychange')); }""", hidden)

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text.split("<script>")[1])
        self.assertEqual(self.page.title(), "FizzFerret")

    def test_sand_drop_pause_step_clear(self):
        self.click("Pause")
        self.assertEqual(self.running("sand"), "false")
        self.assertEqual(self.count()[0], 0)
        self.page.get_by_role("button", name="Drop", exact=True).focus()
        self.page.keyboard.press("Enter")
        dropped, low = self.count()
        self.assertGreater(dropped, 0)
        self.assertEqual(low, 0)
        for _ in range(100):
            self.page.evaluate("document.getElementById('sandStep').click()")
        self.assertEqual(self.count(), [dropped, dropped])
        self.click("Clear")
        self.assertEqual(self.count()[0], 0)

    def test_every_material_and_pointer(self):
        self.click("Pause")
        for name in ("Sand", "Water", "Wall", "Plant", "Fire"):
            self.material(name)
            self.click("Drop")
            self.assertGreater(self.count()[0], 0, name)
            self.material("Erase")
            self.click("Drop")
            self.assertEqual(self.count()[0], 0, name)
        self.material("Wall")
        self.page.locator("#sand").scroll_into_view_if_needed()
        self.page.locator("#sand").click()
        small = self.count()[0]
        self.click("Clear")
        self.slide("#brush", 8)
        self.page.locator("#sand").click()
        self.assertGreater(self.count()[0], small)

    def test_loop_stops_when_hidden(self):
        self.assertEqual(self.running("sand"), "true")
        self.assertEqual(self.running("plate"), "false")
        self.hide(True)
        self.assertEqual(self.running("sand"), "false")
        self.hide(False)
        self.assertEqual(self.running("sand"), "true")
        self.click("Sound")
        self.assertEqual((self.running("sand"), self.running("plate")), ("false", "true"))
        self.click("Snow")
        self.assertEqual((self.running("sand"), self.running("plate")), ("false", "false"))

    def test_reduced_motion_starts_paused(self):
        self.open(reduced_motion="reduce")
        self.assertEqual(self.running("sand"), "false")
        self.click("Sound")
        self.assertEqual(self.running("plate"), "false")
        self.click("Play")
        self.assertEqual(self.running("plate"), "true")

    def test_snow_is_remade_from_its_seed(self):
        self.click("Snow")
        self.assertIn("toy model, not a physics simulation", self.page.locator("#tab-snow").inner_text())
        self.page.fill("#seed", "42")
        self.click("Grow")
        first = self.image("flake")
        self.page.fill("#seed", "43")
        self.click("Grow")
        self.assertNotEqual(self.image("flake"), first)
        self.page.fill("#seed", "42")
        self.click("Grow")
        self.assertEqual(self.image("flake"), first)
        self.slide("#humidity", 9)
        self.assertNotEqual(self.image("flake"), first)
        humid = self.image("flake")
        self.slide("#temperature", 9)
        self.assertNotEqual(self.image("flake"), humid)

    def test_snow_is_six_fold_and_saves_png(self):
        self.click("Snow")
        # Compare the picture with itself turned 60 degrees: hex cell centres land on cell centres.
        differ = self.page.evaluate("""() => { const a = document.getElementById('flake'), b = document.createElement('canvas');
            b.width = a.width; b.height = a.height; const g = b.getContext('2d');
            g.translate(a.width / 2, a.height / 2); g.rotate(Math.PI / 3); g.drawImage(a, -a.width / 2, -a.height / 2);
            const x = a.getContext('2d').getImageData(0, 0, a.width, a.height).data, y = g.getImageData(0, 0, a.width, a.height).data;
            let ice = 0, bad = 0;
            for (let i = 0; i < x.length; i += 4) { if (x[i] > 128) { ice++; if (y[i] < 60) bad++; } }
            return [ice, bad / ice]; }""")
        self.assertGreater(differ[0], 500)
        self.assertLess(differ[1], 0.02)
        with self.page.expect_download() as download:
            self.click("Save PNG")
        self.assertEqual(download.value.suggested_filename, "fizzferret-crystal-1.png")
        self.assertEqual(Path(download.value.path()).read_bytes()[:4], b"\x89PNG")

    def test_sound_grains_settle_on_the_lines(self):
        self.click("Sound")
        self.click("Pause")
        far = "() => Number(document.getElementById('plate').dataset.spread)"
        before = self.page.evaluate(far)
        for _ in range(60):
            self.page.evaluate("document.getElementById('plateStep').click()")
        self.assertLess(self.page.evaluate(far), before / 3)
        self.slide("#modeM", 5)
        self.assertGreater(self.page.evaluate(far), before / 3)
        self.slide("#modeN", 5)
        self.assertIn("different", self.page.locator("#plateNote").inner_text())

    def test_tone_only_on_press(self):
        self.page.add_init_script("""window.made = 0; const Real = window.AudioContext;
            window.AudioContext = class extends Real { constructor() { super(); window.made++; } };""")
        self.page.reload()
        self.click("Sound")
        self.slide("#modeM", 4)
        self.assertEqual(self.page.evaluate("window.made"), 0)
        self.click("Play quiet tone")
        self.assertEqual(self.page.evaluate("window.made"), 1)

    def test_saves_nothing(self):
        self.click("Drop")
        self.page.locator("#look").click()
        self.click("Snow")
        self.click("New seed")
        self.click("Sound")
        self.assertEqual(self.page.evaluate("localStorage.length + sessionStorage.length"), 0)

    def test_fits_narrow_screen_in_light_and_dark(self):
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
                self.assertEqual(self.page.get_attribute("html", "data-look"), "charcoal")
            for name in ("Sand", "Snow", "Sound"):
                self.page.locator(".modes").get_by_role("button", name=name, exact=True).click()
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,input')]
                    .filter(e => e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,canvas')]
                    .filter(e => !(e.labels && e.labels.length) && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)


    def toy(self, name):
        self.page.locator(".modes").get_by_role("button", name=name, exact=True).click()

    def test_marble_mayhem_rolls_down_drawn_ramps(self):
        self.toy("Marbles")
        self.click("Pause")
        self.click("Clear ramps")
        self.click("Drop marble")
        y = lambda: float(self.page.get_attribute("#run", "data-y"))
        for _ in range(200):
            self.page.evaluate("document.getElementById('runStep').click()")
        self.assertEqual(self.page.get_attribute("#run", "data-marbles"), "0")
        self.click("Starter run")
        self.click("Drop marble")
        for _ in range(60):
            self.page.evaluate("document.getElementById('runStep').click()")
        x = float(self.page.get_attribute("#run", "data-x"))
        self.assertGreater(x, 45)
        self.assertLess(y(), 200)

    def test_periodic_picnic(self):
        self.toy("Elements")
        cells = self.page.locator("#ptable button")
        self.assertEqual(cells.count(), 118)
        self.page.locator("#ptable").get_by_role("button", name="Iron, 26").click()
        shown = self.page.locator("#element").inner_text()
        for part in ("Iron", "Fe", "26", "Group 8", "Period 4", "transition metal"):
            self.assertIn(part, shown)
        self.page.locator("#ptable").get_by_role("button", name="Uranium, 92").click()
        self.assertIn("actinide", self.page.locator("#element").inner_text())
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360)

    def test_kitchen_cauldron_has_safety_notes(self):
        self.toy("Lab")
        items = self.page.locator("#tab-lab details")
        self.assertGreaterEqual(items.count(), 6)
        for n in range(items.count()):
            items.nth(n).evaluate("d => d.open = true")
            self.assertIn("Safety:", items.nth(n).inner_text())
        self.assertIn("adult", self.page.locator("#tab-lab").inner_text())

    def test_draught_dragon_needs_two_openings(self):
        self.toy("Air")
        self.assertIn("toy", self.page.locator("#tab-air").inner_text())
        out = lambda: self.page.locator("#airOut").inner_text()
        for box in self.page.locator("#tab-air input[type=checkbox]").all():
            if box.is_checked():
                box.uncheck()
        self.assertIn("No air moves", out())
        self.page.get_by_label("West window").check()
        self.assertIn("No air moves", out())
        self.page.get_by_label("East window").check()
        self.assertIn("No air moves", out())
        for name in ("Hall door", "Bedroom door"):
            self.page.get_by_label(name).check()
        self.assertNotIn("No air moves", out())

    def test_wobble_walkers_learn(self):
        self.toy("Walkers")
        far = lambda: float(self.page.get_attribute("#walk", "data-best"))
        first = far()
        self.click("Evolve 10 rounds")
        self.page.wait_for_function("() => document.getElementById('walk').dataset.round === '10'")
        self.assertGreater(far(), first)
        self.assertLess(far(), 2000)

    def test_new_toys_fit_and_save_nothing(self):
        for name in ("Marbles", "Elements", "Lab", "Air", "Walkers"):
            self.toy(name)
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, name)
            small = self.page.evaluate("""() => [...document.querySelectorAll('button,input,summary')]
                .filter(e => e.offsetParent)
                .filter(e => (e.type === 'checkbox' ? e.closest('label') : e).getBoundingClientRect().height < 43.5)
                .map(e => e.outerHTML.slice(0, 80))""")
            self.assertEqual(small, [], name)
        self.assertEqual(self.page.evaluate("localStorage.length + sessionStorage.length"), 0)


if __name__ == "__main__":
    unittest.main()
