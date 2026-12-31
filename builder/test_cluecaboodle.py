"""ClueCaboodle source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-GAME-ClueCaboodle-v0.1.0.html"
STORE = "omn.games.cluecaboodle.v1"
DECODER = Path(__file__).resolve().parents[1] / "sources/vendor/qr-decode.js"
# Reads a picture of a code with a decoder by a different author than the encoder, in a blank page of its own.
READ = """url => new Promise((ok, bad) => { const i = new Image(); i.onload = () => {
    const c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
    const x = c.getContext('2d'); x.drawImage(i, 0, 0);
    try { ok(QRDecode(x.getImageData(0, 0, c.width, c.height))); } catch (e) { bad(e); } }; i.src = url; })"""


WIKI = "https://en.wiktionary.org/w/api.php"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class ClueCaboodle(unittest.TestCase):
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
        ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        self.ctx = ctx
        self.errors = []
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        # the one outside address, and only once a test has tapped for it
        self.asked = False
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or (self.asked and r.url.startswith(WIKI + "?"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept())
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def text(self, selector):
        return self.page.locator(selector).inner_text()

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def raw(self, suffix=""):
        return self.page.evaluate("k => localStorage.getItem(k)", STORE + suffix)

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def focused(self):
        return self.page.evaluate("document.activeElement.id")

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def add_clue(self, n, clue, word=""):
        self.click("Add clue")
        self.page.fill("#clue-%d" % n, clue)
        self.page.fill("#word-%d" % n, word)

    def solid(self, colour):
        data = self.page.evaluate("""c => { const v = document.createElement('canvas'); v.width = v.height = 40;
            const x = v.getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 40, 40); return v.toDataURL(); }""", colour)
        return {"name": "synthetic.png", "mimeType": "image/png", "buffer": base64.b64decode(data.split(",")[1])}

    def test_hue_hullabaloo_judges_colour(self):
        self.click("Hunt")
        self.add_clue(0, "Something like a postbox")
        self.page.select_option("#colour-0", "red")
        self.add_clue(1, "Something like the sea")
        self.page.select_option("#colour-1", "blue")
        self.click("Start hunt")
        self.assertIn("not objects", self.text("#play"))
        self.page.set_input_files("#photo", self.solid("#20a040"))
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('Not yet')")
        self.page.set_input_files("#photo", {"name": "bad.png", "mimeType": "image/png", "buffer": b"not a picture"})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('could not be read')")
        self.page.set_input_files("#photo", self.solid("#d01818"))
        self.page.wait_for_function("() => document.getElementById('play').textContent.includes('the sea')")
        self.page.set_input_files("#photo", self.solid("#1850d0"))
        self.page.wait_for_function("() => document.getElementById('play').textContent.includes('finished')")
        self.assertNotIn("data:", self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def test_hunt_link_passes_the_hunt_on(self):
        self.click("Hunt")
        self.page.fill("#huntTitle", "Park")
        self.add_clue(0, "By the old gate", "fig")
        self.page.select_option("#colour-0", "green")
        self.click("Make hunt link")
        link = self.page.input_value("#huntLink")
        self.assertIn("#h1.", link)
        self.click("Delete all")
        self.page.fill("#paste", link)
        self.click("Open hunt link")
        self.assertEqual(self.saved()["hunt"]["clues"], [{"clue": "By the old gate", "word": "fig", "colour": "green"}])
        self.page.goto(self.url + "#h1.e30")
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('broken')")
        self.assertEqual(self.saved()["hunt"]["title"], "Park")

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

    def test_square_safari_puts_the_hunt_in_one_printed_code(self):
        self.click("Hunt")
        self.page.fill("#huntTitle", "Caf\u00e9 trail")
        for n in range(6):
            self.add_clue(n, "Clue number %d: " % n + "by the old gate. " * 8, "fig%d" % n)
        self.click("Make one-code poster")
        link = self.decode("#square canvas")
        self.assertTrue(link.startswith(self.url + "#h1."), link[:80])
        hunt = self.saved()["hunt"]
        self.page.evaluate("() => { window.print = () => { window.printed = true; }; }")
        self.click("Print poster")
        self.page.wait_for_function("() => window.printed === true")
        self.page.emulate_media(media="print")
        self.assertTrue(self.page.locator("#poster img").is_visible())
        self.assertIn("Caf\u00e9 trail", self.text("#poster"))
        self.assertNotIn("old gate", self.text("#poster"))
        self.assertFalse(self.page.locator("#clue-0").is_visible())
        self.page.emulate_media(media="screen")
        self.page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
        self.assertFalse(self.page.locator("#poster").is_visible())
        self.page.fill("#clue-0", "changed")
        self.assertFalse(self.page.locator("#square").is_visible())
        self.click("Delete all")
        self.page.goto(link)  # what a phone camera does with the code
        self.page.wait_for_function("k => (localStorage.getItem(k) || '').includes('fig5')", arg=STORE)
        self.assertEqual(self.saved()["hunt"]["clues"], hunt["clues"])

    def test_square_safari_says_when_the_hunt_is_too_big(self):
        self.click("Hunt")
        self.add_clue(0, "x")
        full = self.saved()
        full["hunt"]["clues"] = [{"clue": "long clue " * 30, "word": ""}] * 12
        self.put(json.dumps(full))
        self.click("Hunt")
        self.click("Make one-code poster")
        self.assertIn("too big for one code", self.text("#msg"))
        self.assertFalse(self.page.locator("#square").is_visible())

    def test_bad_colour_is_not_restored(self):
        self.click("Hunt")
        self.add_clue(0, "x")
        copy = self.backup()
        for colour in ("puce", None):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore({**copy, "hunt": {**copy["hunt"], "clues": [{"clue": "x", "word": "", "colour": colour}]}})
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text[text.index("<script>"):])
        self.assert_pins(expand_source(SOURCE))
        self.assertNotIn("geolocation", text)
        self.assertNotIn("getUserMedia", text)
        self.assertEqual(self.page.title(), "ClueCaboodle")

    def test_dice_held_note_counts_held(self):
        self.assertEqual(self.text("#diceHeldNote"), "0 of 5 held.")
        self.page.select_option("#diceCount", "4")
        self.assertEqual(self.text("#diceHeldNote"), "0 of 4 held.")
        self.page.locator("#hold-0").click()
        self.assertEqual(self.text("#diceHeldNote"), "1 of 4 held.")

    def test_resume_restores_scroll_after_reload(self):
        self.page.set_viewport_size({"width": 390, "height": 400})
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.cluecaboodle.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        restored = self.page.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=60)

    def test_dice_roll_hold_and_keep(self):
        self.page.select_option("#diceCount", "4")
        self.click("Roll dice")
        words = self.page.locator("#dice b").all_inner_texts()
        self.assertEqual(len(words), 4)
        self.page.locator("#hold-0").click()
        for _ in range(8):
            self.click("Roll dice")
        self.assertEqual(self.page.locator("#dice b").first.inner_text(), words[0])
        self.assertEqual(self.focused(), "roll")
        now = self.page.locator("#dice b").all_inner_texts()
        self.page.reload()
        self.assertEqual(self.page.locator("#dice b").all_inner_texts(), now)
        self.assertEqual(self.page.locator("#hold-0").get_attribute("aria-pressed"), "true")
        self.click("Add to notebook")
        self.assertIn(now[1], self.saved()["notes"][0]["text"])

    def cells(self):
        return self.page.eval_on_selector_all(
            "#dungeon [data-x]", "els => els.map(e => [+e.dataset.x, +e.dataset.y, e.dataset.room || ''])")

    def test_map_is_seeded_and_every_room_is_reachable(self):
        self.click("Map")
        seen = []
        for size in ("small", "medium", "large"):
            for seed in ("fern", "otter 7", "zz", "lantern"):
                self.page.select_option("#mapSize", size)
                self.page.fill("#seed", seed)
                self.click("Draw map")
                cells = self.cells()
                floor = {(x, y) for x, y, _ in cells}
                reached, todo = set(), [(cells[0][0], cells[0][1])]
                while todo:
                    x, y = todo.pop()
                    if (x, y) in floor and (x, y) not in reached:
                        reached.add((x, y))
                        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
                self.assertEqual(reached, floor, (size, seed))
                rooms = {r for _, _, r in cells if r}
                self.assertGreater(len(rooms), 2)
                self.assertEqual(self.page.locator("#rooms li").count(), len(rooms))
                seen.append(sorted(cells))
        self.assertEqual(len({json.dumps(c) for c in seen}), len(seen))
        self.page.reload()
        self.click("Map")
        self.assertEqual(sorted(self.cells()), seen[-1])

    def test_notebook(self):
        self.click("World")
        self.click("Add entry")
        self.assertEqual(self.focused(), "name-0")
        self.page.select_option("#kind-0", "Place")
        self.page.fill("#name-0", "<b>Reed Bridge</b>")
        self.page.fill("#text-0", "Creaks.\nTwice.")
        self.click("Add entry")
        self.page.reload()
        self.click("World")
        self.assertEqual(self.page.input_value("#name-0"), "<b>Reed Bridge</b>")
        self.assertEqual(self.page.input_value("#text-0"), "Creaks.\nTwice.")
        self.page.locator("#gone-0").focus()
        self.page.keyboard.press("Enter")
        self.assertEqual(len(self.saved()["notes"]), 1)
        self.assertEqual(self.focused(), "gone-0")

    def test_hunt_order_cards_and_play(self):
        self.click("Hunt")
        self.page.fill("#huntTitle", "Garden hunt")
        self.add_clue(0, "Where boots wait")
        self.add_clue(1, "Under the loud pot", "Purple Fig")
        self.page.locator("#up-1").focus()
        self.page.keyboard.press("Enter")
        self.assertEqual(self.page.input_value("#clue-0"), "Under the loud pot")
        self.assertEqual(self.focused(), "down-0")
        self.page.evaluate("() => { window.print = () => { window.printed = true; }; }")
        self.click("Print cards")
        self.assertTrue(self.page.evaluate("window.printed"))
        self.page.emulate_media(media="print")
        cards = self.text("#cards")
        self.assertIn("Under the loud pot", cards)
        self.assertIn("Where boots wait", cards)
        self.assertNotIn("Purple Fig", cards)
        self.assertFalse(self.page.locator("#clue-0").is_visible())
        self.page.emulate_media(media="screen")
        self.click("Start hunt")
        self.assertFalse(self.page.locator("#clue-0").is_visible())
        self.assertIn("Under the loud pot", self.text("#play"))
        self.page.fill("#answer", "plum")
        self.click("Check")
        self.assertIn("Not yet", self.text("#msg"))
        self.page.fill("#answer", "  purple   FIG ")
        self.page.press("#answer", "Enter")
        self.assertIn("Where boots wait", self.text("#play"))
        self.assertEqual(self.focused(), "found")
        self.page.reload()
        self.click("Hunt")
        self.assertIn("Where boots wait", self.text("#play"))
        self.click("Found it")
        self.assertIn("finished", self.text("#play"))
        self.click("Back to clues")
        self.assertEqual(self.focused(), "start")
        self.page.locator("#gone-0").click()
        self.assertEqual(len(self.saved()["hunt"]["clues"]), 1)

    def test_limits_keep_saved_data_loadable(self):
        self.click("Hunt")
        self.click("Add clue")
        self.page.evaluate("""() => { const e = document.getElementById('word-0'); e.value = 'w'.repeat(999);
            e.dispatchEvent(new Event('input')); }""")
        full = self.saved()
        self.assertEqual(len(full["hunt"]["clues"][0]["word"]), 60)
        full["hunt"]["clues"] = [{"clue": "x", "word": ""}] * 50
        full["notes"] = [{"kind": "Lore", "name": "", "text": ""}] * 200
        self.put(json.dumps(full))
        self.click("Hunt")
        self.click("Add clue")
        self.assertIn("full", self.text("#msg"))
        self.click("World")
        self.click("Add entry")
        self.assertIn("full", self.text("#msg"))
        self.assertEqual(self.saved(), full)

    def test_backup_restore_delete(self):
        self.click("Roll dice")
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent === 'Copy restored.'")
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "hunt": None},
                    {**copy, "hunt": {**copy["hunt"], "at": 3}},
                    {**copy, "dice": {**copy["dice"], "roll": [99] * 9}}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def test_first_unreadable_copy_is_kept(self):
        self.put("{not json")
        self.assertIn("could not be read", self.text("#msg"))
        self.click("Roll dice")
        self.assertEqual(self.raw(".unread"), "{not json")
        self.put("second bad")
        self.click("Roll dice")
        self.assertEqual((self.raw(), self.raw(".unread")), ("second bad", "{not json"))
        self.assertIn("Could not save", self.text("#msg"))
        self.click("Delete all")
        self.assertIsNone(self.raw(".unread"))

    def test_a_refused_save_is_told_and_screen_matches_copy(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.click("Hunt")
        self.click("Add clue")
        self.assertIn("Could not save", self.text("#msg"))
        self.assertEqual(self.page.locator("#clues > li").count(), len(self.backup()["hunt"]["clues"]))

    def test_another_tab_is_not_overwritten(self):
        self.click("Roll dice")
        other = self.saved()
        other["notes"] = [{"kind": "Lore", "name": "theirs", "text": ""}]
        raw = json.dumps(other)
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])  # no storage event here
        self.click("Roll dice")
        self.assertEqual(self.raw(), raw)
        self.assertIn("Another tab", self.text("#msg"))
        second = self.page.context.new_page()
        second.goto(self.url)
        second.get_by_role("button", name="World", exact=True).click()
        second.fill("#name-0", "renamed")
        self.click("World")
        self.page.wait_for_function("() => document.getElementById('name-0').value === 'renamed'")

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.click("Roll dice")
        self.click("Map")
        self.click("Draw map")
        self.click("World")
        self.click("Add entry")
        self.click("Hunt")
        self.click("Add clue")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Dice", "Map", "World", "Hunt"):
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

    # ----- Word Wombat: offline rhymes from the CMU Pronouncing Dictionary, origins on Wiktionary -----
    def wombat(self, word):
        self.page.get_by_label("Word to rhyme").fill(word)
        self.click("Find rhymes")
        self.page.locator("#ww-out h3", has_text=word.strip().lower()).wait_for()

    def listed(self, part):
        return set(re.findall(r"[a-z']+", " ".join(self.page.locator("#ww-out ." + part + " .ww-words").all_inner_texts())))

    def fits(self):
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        small = self.page.evaluate("""() => [...document.querySelectorAll('button,input,summary,#tab-wombat a')]
            .filter(e => e.type !== 'file' && e.getClientRects().length && e.checkVisibility())
            .filter(e => e.getBoundingClientRect().height < 43.5).map(e => e.outerHTML.slice(0, 80))""")
        self.assertEqual(small, [])

    def test_word_wombat_finds_rhymes_offline(self):
        self.click("Rhyme")
        self.assertTrue(self.page.url.endswith("#rhymes"))
        self.wombat("  Cat ")
        self.assertLessEqual({"hat", "bat", "flat", "that"}, self.listed("ww-full"))
        self.assertNotIn("cat", self.listed("ww-full"))
        self.assertIn("cap", self.listed("ww-near"))
        self.assertNotIn("cap", self.listed("ww-full"))
        self.assertNotIn("dog", self.listed("ww-full") | self.listed("ww-near"))
        self.wombat("nation")
        self.assertLessEqual({"station", "celebration"}, self.listed("ww-full"))
        self.fits()
        # the dictionary gives two sounds for this spelling; both are used
        self.wombat("read")
        self.assertLessEqual({"bed", "need"}, self.listed("ww-full"))
        link = self.page.get_by_role("link", name="Where \u201cread\u201d comes from (Wiktionary)")
        self.assertEqual(link.get_attribute("href"), "https://en.wiktionary.org/wiki/read")
        self.assertIn("noreferrer", link.get_attribute("rel"))
        self.page.get_by_label("Word to rhyme").fill("Zzqx <b>x</b>")
        self.page.get_by_label("Word to rhyme").press("Enter")
        out = self.page.locator("#ww-out")
        out.get_by_text("not in Word Wombat's list").wait_for()
        self.assertEqual(out.locator("b").count(), 0)
        self.assertEqual(out.get_by_role("link").get_attribute("href"),
                         "https://en.wiktionary.org/wiki/zzqx%20%3Cb%3Ex%3C%2Fb%3E")
        self.fits()
        self.click("Delete all")
        self.assertEqual(self.page.input_value("#ww-q"), "")
        self.assertEqual(out.inner_text(), "")

    def test_word_wombat_shows_the_origin_only_after_a_tap(self):
        extract = ("== English ==\n\n\n=== Etymology 1 ===\n\nFrom Middle English <b>cat</b>.\n\n"
                   "==== Noun ====\n\ncat (plural cats)\n\n=== Etymology 2 ===\n\nClipping of catalogue.\n\n"
                   "== French ==\n\n=== Etymology ===\n\nNot this one.")
        replies = [{"query": {"pages": [{"title": "cat", "extract": extract}]}},
                   {"query": {"pages": [{"title": "cat", "missing": True}]}}]
        seen = []
        def answer(route):
            seen.append(route.request.url)
            route.fulfill(json=replies[len(seen) - 1], headers={"access-control-allow-origin": "*"})
        self.page.route(WIKI + "?*", answer)
        self.click("Rhyme")
        self.wombat("cat")
        self.assertEqual(seen, [])
        self.asked = True
        self.click("Show the origin of cat here (asks Wiktionary)")
        out = self.page.locator("#ww-origin")
        out.get_by_text("Clipping of catalogue.").wait_for()
        shown = out.inner_text()
        self.assertIn("From Middle English <b>cat</b>.", shown)
        self.assertNotIn("plural cats", shown)
        self.assertNotIn("Not this one", shown)
        self.assertIn("CC BY-SA 4.0", shown)
        self.assertEqual(out.locator("b").count(), 0)
        self.assertEqual(len(seen), 1)
        self.assertIn("titles=cat", seen[0])
        self.fits()
        self.wombat("cat")
        self.click("Show the origin of cat here (asks Wiktionary)")
        self.page.locator("#ww-origin").get_by_text("no origin").wait_for()

    def test_word_wombat_link_and_credits(self):
        self.page.goto(self.url + "#rhymes")
        self.page.get_by_label("Word to rhyme").wait_for()
        self.click("Dice")
        self.assertFalse(self.page.url.endswith("#rhymes"))
        self.page.evaluate("() => { location.hash = '#rhymes'; }")
        self.page.get_by_label("Word to rhyme").wait_for()
        self.page.get_by_text("Word Wombat credits and licences").click()
        text = self.text("#tab-wombat")
        for part in ("74790861f652b15e4ac49015a90074ad62a27690", "Carnegie Mellon University. All rights reserved.",
                     "THIS SOFTWARE IS PROVIDED BY CARNEGIE MELLON UNIVERSITY", "wordlist-english",
                     "Copyright 2000-2016 by Kevin Atkinson"):
            self.assertIn(part, text)
        self.fits()

    def test_cipher_chinchilla_caesar_vigenere_enigma_and_puzzle(self):
        self.click("Cipher")
        page = self.page
        for kind, key, text, want in (("caesar", "3", "HELLO", "KHOOR"), ("vigenere", "LEMON", "ATTACKATDAWN", "LXFOPVEFRNHR"),
                                      ("enigma", "AAA", "AAAAA", "BDZGO")):
            page.select_option("#cipherKind", kind)
            page.fill("#cipherKey", key)
            page.fill("#cipherIn", text)
            self.assertEqual(self.text("#cipherOut"), want, kind)
        page.fill("#cipherIn", "BDZGO")
        self.assertEqual(self.text("#cipherOut"), "AAAAA")   # Enigma undoes itself
        page.select_option("#cipherKind", "caesar")
        page.fill("#cipherKey", "3")
        page.fill("#cipherIn", "KHOOR")
        page.check("#cipherBack")
        self.assertEqual(self.text("#cipherOut"), "HELLO")
        page.uncheck("#cipherBack")
        page.fill("#cipherIn", "Meet at noon!")
        self.click("Make puzzle")
        card = self.text("#puzzle")
        self.assertIn("Phhw dw qrrq!", card)
        self.assertNotIn("Meet at noon", card)
        self.click("Show the answer")
        self.assertIn("Meet at noon!", self.text("#puzzle"))
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)


if __name__ == "__main__":
    unittest.main()
