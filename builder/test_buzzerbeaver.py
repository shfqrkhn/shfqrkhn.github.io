"""BuzzerBeaver source page, served as is over a local port, so its own CSP applies. Synthetic data."""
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

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-GAME-BuzzerBeaver-v0.1.0.html"
STORE = "omn.games.buzzerbeaver.v1"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class BuzzerBeaver(unittest.TestCase):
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
        ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        self.errors = []
        self.accept = True
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept() if self.accept else d.dismiss())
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

    def clock(self):
        self.page.clock.install()
        self.page.reload()

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def bracket(self, names):
        self.page.fill("#entrants", "\n".join(names))
        self.click("Make bracket")

    def win(self, match, side):
        self.page.locator("#%s button" % match).nth(side).click()

    def test_policy_and_source_rules(self):
        text = SOURCE.read_text("utf8").replace("\r\n", "\n")
        for tag, directive in (("style", "style-src"), ("script", "script-src")):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s 'sha256-%s'" % (directive, digest), text)
        self.assertIn("default-src 'none'", text)
        self.assertEqual(text.count('href="../"'), 1)
        script = text.split("<script>")[1]
        self.assertNotIn("innerHTML", script)
        self.assertNotIn("Math.random", script)
        self.assertNotRegex(script, r"\bKEY\b")
        self.assertNotIn("https:", text)
        self.assertNotRegex(text, r"@(?!media|keyframes|supports|page)[A-Za-z]")
        self.assertEqual(self.page.title(), "BuzzerBeaver")
        words = script.split('var WORDS = ("')[1].split('")')[0].replace('" +\n    "', "").split()
        self.assertGreaterEqual(len(words), 200)
        self.assertEqual(len(words), len(set(words)))

    def test_bracket_byes_winners_and_undo(self):
        self.bracket(["Ann", "Ben", "Cat", "Dan", "constructor"])
        first = self.text("#rounds [data-round='0']")
        self.assertEqual(first.count("bye"), 3)
        self.assertEqual(self.page.locator("#rounds [data-round]").count(), 3)
        self.win("m0-1", 0)
        self.win("m1-0", 0)
        self.win("m1-1", 1)
        self.win("m2-0", 0)
        self.assertIn("Winner: Ann", self.text("#champ"))
        self.page.reload()
        self.assertIn("Winner: Ann", self.text("#champ"))
        self.click("Undo pick")
        self.assertEqual(self.text("#champ"), "")
        self.assertEqual(len(self.saved()["bracket"]["picks"]), 3)

    def test_bracket_limits(self):
        for bad in (["Solo"], ["p%d" % n for n in range(65)]):
            self.bracket(bad)
            self.assertIn("2 to 64", self.text("#msg"))
            self.assertEqual(self.page.locator("#rounds [data-round]").count(), 0)
        self.bracket(["p%d" % n for n in range(64)])
        self.assertEqual(self.page.locator("#rounds [data-round]").count(), 6)
        self.bracket(["a", "b"])
        self.win("m0-0", 1)
        self.assertIn("Winner: b", self.text("#champ"))

    def test_blinds_follow_the_clock(self):
        self.clock()
        self.click("Blinds")
        self.assertFalse(self.page.is_checked("#sound"))
        self.page.fill("#mins-0", "1")
        self.page.fill("#mins-1", "2")
        self.click("Start")
        self.page.clock.fast_forward("00:30")
        self.page.clock.run_for(500)
        self.assertIn(self.text("#left"), ("0:30", "0:29"))
        self.assertTrue(self.page.locator("#mins-0").is_disabled())
        before = self.raw()
        self.page.clock.fast_forward("01:00")
        self.page.clock.run_for(500)
        self.assertIn("Level 2", self.text("#level"))
        self.assertEqual(self.raw(), before)
        self.click("Pause")
        held = self.text("#left")
        self.page.clock.fast_forward("05:00")
        self.page.clock.run_for(500)
        self.assertEqual(self.text("#left"), held)
        self.page.reload()
        self.click("Blinds")
        self.assertIn("Level 2", self.text("#level"))
        self.assertEqual(self.text("#left"), held)
        self.click("Next round")
        self.assertIn("Level 3", self.text("#level"))
        count = len(self.saved()["blinds"]["levels"])
        self.click("Add level")
        self.assertEqual(len(self.saved()["blinds"]["levels"]), count + 1)
        self.page.get_by_role("button", name="Remove level 1", exact=True).click()
        self.assertIn("Level 2", self.text("#level"))

    def test_picker_no_repeat_and_no_bias(self):
        self.click("Picker")
        self.page.fill("#pool", "Ann\nBen\nconstructor")
        self.page.check("#norepeat")
        got = []
        for _ in range(3):
            self.click("Pick a name")
            got.append(self.text("#chosen"))
        self.assertEqual(sorted(got), ["Ann", "Ben", "constructor"])
        self.click("Pick a name")
        self.assertIn("Everyone", self.text("#msg"))
        self.click("Start over")
        # 2**32 - 1 is above the largest multiple of 3, so it must be thrown away and drawn again
        self.page.evaluate("""() => { let q = [4294967295, 4]; crypto.getRandomValues = a => { a[0] = q.shift(); return a; }; }""")
        self.click("Pick a name")
        self.assertEqual(self.text("#chosen"), "Ben")

    def test_word_game_scores_and_timer(self):
        self.clock()
        self.click("Words")
        self.page.fill("#teams", "Owls\nconstructor")
        self.page.fill("#secs", "30")
        self.click("New game")
        self.click("Start round")
        first = self.text("#word")
        self.click("Got it")
        second = self.text("#word")
        self.assertNotEqual(first, second)
        self.click("Skip word")
        self.assertIn("Owls: 1", self.text("#scores"))
        self.page.clock.fast_forward("00:31")
        self.page.clock.run_for(500)
        self.assertIn("Time", self.text("#word"))
        self.assertFalse(self.page.locator("#got").is_visible())
        self.click("Next team")
        self.assertIn("constructor", self.text("#who"))
        self.click("Start round")
        self.click("Got it")
        self.page.reload()
        self.click("Words")
        self.assertIn("constructor: 1", self.text("#scores"))

    def test_impasta_imposter_one_player_has_no_word(self):
        self.click("Imposter")
        self.assertIn("Impasta Imposter", self.text("#tab-imposta h2"))
        for bad in ("2", "21", "3.5"):
            self.page.fill("#players", bad)
            self.click("Deal the word")
            self.assertIn("3 to 20", self.text("#msg"))
        self.page.fill("#players", "3")
        # first draw picks the word; 2**32 - 1 is above the largest multiple of 3 and must be drawn again; then player 2
        self.page.evaluate("""() => { let q = [0, 4294967295, 4]; crypto.getRandomValues = a => { a[0] = q.shift(); return a; }; }""")
        self.click("Deal the word")
        seen = []
        for n in (1, 2, 3):
            self.assertIn("Player %d of 3" % n, self.text("#turn"))
            self.assertEqual(self.text("#secret"), "")
            self.page.keyboard.press("Enter")
            seen.append(self.text("#secret"))
            self.page.keyboard.press("Enter")
        self.assertEqual((seen[0], seen[2]), ("apple", "apple"))
        self.assertIn("imposter", seen[1])
        self.assertNotIn("apple", self.text("#tab-imposta"))
        self.click("Reveal the imposter")
        self.assertIn("Player 2", self.text("#secret"))
        self.assertIn("apple", self.text("#secret"))

    def test_impasta_secret_is_hidden_on_leaving_and_a_double_tap_skips_nobody(self):
        self.click("Imposter")
        self.click("Deal the word")
        self.click("Show my word")
        self.click("Bracket")
        self.click("Imposter")
        self.assertEqual(self.text("#secret"), "")
        self.assertIn("Player 1 of", self.text("#turn"))
        self.click("Show my word")
        self.page.get_by_role("button", name="Hide and pass on").dblclick()
        self.assertIn("Player 2 of", self.text("#turn"))
        self.assertEqual(self.text("#secret"), "")
        self.click("Delete all")
        self.assertEqual(self.text("#turn"), "")

    def test_bingo_cards(self):
        self.click("Bingo")
        self.page.fill("#howmany", "2")
        self.click("Make cards")
        cards = self.saved()["bingo"]["cards"]
        self.assertEqual((len(cards), len(cards[0]), cards[0][12]), (2, 25, ""))
        for col in range(5):
            for row in range(5):
                cell = cards[0][row * 5 + col]
                if cell:
                    self.assertTrue(col * 15 < int(cell) <= col * 15 + 15)
        self.assertEqual(len(set(cards[0])), 25)
        self.page.fill("#items", "one\ntwo")
        self.click("Make cards")
        self.assertIn("at least 24", self.text("#msg"))
        self.page.fill("#items", "\n".join("thing %d" % n for n in range(24)))
        self.click("Make cards")
        self.assertEqual(sorted(c for c in self.saved()["bingo"]["cards"][1] if c),
                         sorted("thing %d" % n for n in range(24)))
        self.page.emulate_media(media="print")
        self.assertTrue(self.page.locator("#cards table").first.is_visible())
        self.assertFalse(self.page.locator("#items").is_visible())
        self.assertFalse(self.page.locator("h1").is_visible())

    def test_backup_restore_delete(self):
        self.bracket(["Ann", "Ben"])
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.accept = False
        self.restore(copy)
        self.page.wait_for_timeout(300)
        self.assertIsNone(self.raw())
        self.accept = True
        self.restore(copy)
        self.page.wait_for_selector("#rounds [data-round]")
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "blinds": None},
                    {**copy, "bracket": {"names": ["a", "b"], "picks": [[5, 0, 0]]}}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def test_first_unreadable_copy_is_never_replaced(self):
        self.put("{first")
        self.assertIn("could not be read", self.text("#msg"))
        self.bracket(["a", "b"])
        self.assertEqual(self.raw(".unread"), "{first")
        self.put("{second")
        self.bracket(["c", "d"])
        self.assertEqual(self.raw(".unread"), "{first")
        self.assertEqual(self.raw(), "{second")
        self.assertIn("Could not save", self.text("#msg"))

    def test_refused_save_is_told_and_screen_matches_copy(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.bracket(["a", "b"])
        self.assertIn("Could not save", self.text("#msg"))
        self.assertEqual(self.page.locator("#rounds [data-round]").count(), 1)
        self.assertEqual(self.backup()["bracket"]["names"], ["a", "b"])

    def test_second_tab_never_overwrites_newer_data(self):
        self.bracket(["a", "b"])
        newer = self.saved()
        newer["picker"]["pool"] = "written elsewhere"
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(newer)])
        self.win("m0-0", 0)
        self.assertEqual(self.saved(), newer)
        self.assertIn("another tab", self.text("#msg"))
        other = self.page.context.new_page()
        other.goto(self.url)
        other.get_by_role("button", name="Picker", exact=True).click()
        other.fill("#pool", "from the other tab")
        self.page.wait_for_function("() => document.getElementById('pool').value === 'from the other tab'")

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.bracket(["A" * 40, "b", "c"])
        self.click("Picker")
        self.page.fill("#pool", "a")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Bracket", "Blinds", "Picker", "Words", "Bingo", "Imposter"):
                self.click(name)
                if name == "Bingo":
                    self.click("Make cards")
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea,.tick')]
                    .filter(e => e.type !== 'checkbox' && e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)

    def test_keyboard_pick_keeps_focus_in_the_bracket(self):
        self.bracket("A\nB\nC\nD")
        self.page.locator("#m0-0 button").first.focus()
        self.page.keyboard.press("Enter")
        self.assertTrue(self.page.evaluate("() => !!document.activeElement.closest('#rounds')"))

    # ----- Bridge the Bezel: two phones, one board -----
    def half(self, game, side, page=None):
        page = page or self.page
        page.get_by_role("button", name="Bezel", exact=True).click()
        page.select_option("#bzGame", game)
        page.select_option("#bzSide", side)
        page.get_by_role("button", name="Set up my half", exact=True).click()

    def squares(self, page=None):
        return (page or self.page).eval_on_selector_all(
            "#bzBoard button", "b => b.map(x => x.getAttribute('aria-label'))")

    def sq(self, name, page=None):
        (page or self.page).locator('#bzBoard button[data-sq="%s"]' % name).click()

    def test_bezel_each_phone_shows_its_own_half_the_right_way_round(self):
        self.half("chess", "light")
        light = self.squares()
        self.assertEqual(len(light), 32)
        self.assertEqual([x.split(", ")[1] for x in light[-8:]],
                         ["light " + p for p in "rook knight bishop queen king bishop knight rook".split()])
        self.assertEqual([x.split(",")[0] for x in light[-8:]], [f + "1" for f in "abcdefgh"])
        self.half("chess", "dark")
        dark = self.squares()
        self.assertEqual([x.split(",")[0] for x in dark[-8:]], [f + "8" for f in "hgfedcba"])
        self.assertEqual([x.split(", ")[1] for x in dark[-8:]],
                         ["dark " + p for p in "rook knight bishop king queen bishop knight rook".split()])
        for name in ("h8", "a8"):   # as on a real board: a1 and h8 are dark, a8 and h1 are light
            shade = self.page.get_attribute('#bzBoard button[data-sq="%s"]' % name, "class")
            self.assertEqual("dk" in shade.split(), name == "h8")

    def test_bezel_draughts_start_on_dark_squares(self):
        self.half("draughts", "light")
        filled = [x.split(",")[0] for x in self.squares() if "light man" in x]
        self.assertEqual(sorted(filled), sorted("a1 c1 e1 g1 b2 d2 f2 h2 a3 c3 e3 g3".split()))
        self.half("draughts", "dark")
        filled = [x.split(",")[0] for x in self.squares() if "dark man" in x]
        self.assertEqual(sorted(filled), sorted("b8 d8 f8 h8 a7 c7 e7 g7 b6 d6 f6 h6".split()))

    def test_bezel_a_piece_crosses_from_one_phone_to_the_other(self):
        other = self.page.context.browser.new_context(viewport={"width": 390, "height": 800})
        self.addCleanup(other.close)
        two = other.new_page()
        two.goto(self.url)
        self.half("draughts", "light")
        self.half("draughts", "dark", two)
        self.sq("c3")
        self.sq("d4")
        self.assertIn("d4, light man", self.squares())
        self.sq("d4")
        self.click("Lift off the board")
        self.assertIn("d4, empty", self.squares())
        two.get_by_role("button", name="Light man", exact=True).click()
        self.sq("e5", two)
        self.assertIn("e5, light man", self.squares(two))
        self.assertIn("f6, dark man", self.squares(two))
        self.sq("f6", two)          # lands on the arrival: a capture replaces it
        self.sq("e5", two)
        self.assertIn("e5, dark man", self.squares(two))
        self.assertIn("f6, empty", self.squares(two))

    def test_bezel_board_stays_while_looking_elsewhere_and_fits(self):
        self.half("chess", "light")
        self.sq("e2")
        self.sq("e4")
        self.click("Picker")
        self.click("Bezel")
        self.assertIn("e4, light pawn", self.squares())
        self.assertIn("do not talk to each other", self.text("#tab-bezel"))
        self.accept = False
        self.click("Set up my half")
        self.assertIn("e4, light pawn", self.squares())
        for width in (320, 390):
            self.page.set_viewport_size({"width": width, "height": 800})
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), width)

    def test_herd_hunch_hippo_scores_the_common_answer(self):
        self.click("Herd")
        self.page.fill("#herdPlayers", "3")
        self.click("Start a question")
        self.assertTrue(self.text("#herdQuestion"))
        for answer in ("Pizza", " pizza! ", "soup"):
            self.click("Show the question")
            self.page.fill("#herdAnswer", answer)
            self.click("Hide and pass it on")
            self.assertEqual(self.page.input_value("#herdAnswer"), "")
        self.click("Reveal the herd")
        shown = self.text("#herdResult")
        self.assertIn("Player 1: 1", shown)
        self.assertIn("Player 2: 1", shown)
        self.assertIn("Player 3: 0", shown)
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)


if __name__ == "__main__":
    unittest.main()
