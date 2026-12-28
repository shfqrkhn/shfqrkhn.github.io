"""YarnYeti source page, served as is over a local port, so its own CSP applies. Synthetic data."""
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

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-GAME-YarnYeti-v0.1.0.html"
STORE = "omn.games.yarnyeti.v1"
# a short Bagh Chal game in which the goats block all four tigers (goat moves: point; tiger moves: from*25+to)
GOATS_WIN = [10, 618, 22, 516, 17, 463, 14, 333, 18, 412, 24, 202, 8, 306, 12, 53, 13, 161, 9, 1, 2, 25, 1, 281, 5, 157, 6]


def pack(value):
    raw = value if isinstance(value, str) else json.dumps(value)
    return "#y1." + base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def unpack(link):
    text = link.split("#y1.")[1]
    return json.loads(base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)))


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class YarnYeti(unittest.TestCase):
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
        self.sent = []
        self.answer = True
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: (self.sent.append(r.url), r.url.startswith((self.url, "data:", "blob:"))
                                      or self.errors.append("request " + r.url)))
        page.on("dialog", lambda d: d.accept() if self.answer else d.dismiss())
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])
        self.assertEqual([u for u in self.sent if "y1." in u and "#" not in u], [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def text(self, selector):
        return self.page.locator(selector).inner_text()

    def raw(self):
        return self.page.evaluate("k => localStorage.getItem(k)", STORE)

    def saved(self):
        return json.loads(self.raw())

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def focused(self):
        return self.page.evaluate("document.activeElement.id")

    def follow(self, fragment):
        self.page.evaluate("() => { document.getElementById('msg').textContent = ''; }")
        self.page.goto(self.url + fragment)
        self.page.wait_for_function("() => document.getElementById('msg').textContent && !location.hash")

    def add(self, line):
        self.page.fill("#line", line)
        self.click("Add line")

    def cell(self, n):
        self.page.locator("#ttt button").nth(n).click(force=True)  # a taken cell is aria-disabled

    def marks(self):
        return self.page.eval_on_selector_all("#ttt button", "els => els.map(e => e.textContent || '.').join('')")

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.evaluate("() => { document.getElementById('msg').textContent = ''; }")
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})
        self.page.wait_for_function("() => document.getElementById('msg').textContent !== ''")

    def draw(self, points):
        box = self.page.locator("#pad").bounding_box()
        self.page.mouse.move(box["x"] + points[0][0], box["y"] + points[0][1])
        self.page.mouse.down()
        for x, y in points[1:]:
            self.page.mouse.move(box["x"] + x, box["y"] + y, steps=5)
        self.page.mouse.up()

    def test_squiggle_satchel_drawing_passes_by_link(self):
        self.page.locator("#pad").scroll_into_view_if_needed()
        self.draw([(20, 20), (100, 30), (120, 140)])
        self.page.focus("#pad")
        for key in ("Space", "ArrowRight", "ArrowRight", "ArrowDown", "Space"):
            self.page.keyboard.press(key)
        strokes = self.saved()["sketch"]
        self.assertEqual(len(strokes), 2)
        self.click("Make drawing link")
        link = self.page.input_value("#sketchLink")
        self.assertIn("#yd1.", link)
        self.assertLess(len(link), 300)
        other = self.browser.new_context()
        self.addCleanup(other.close)
        page = other.new_page()
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.goto(link)
        self.assertEqual(json.loads(page.evaluate("k => localStorage.getItem(k)", STORE))["sketch"], strokes)
        self.click("Undo line")
        self.assertEqual(self.saved()["sketch"], strokes[:1])
        before = self.raw()
        for bad in ("#yd1.", "#yd1.A", "#yd1.AB.!", "#yd1.AB..AB", "#yd1." + "AB" * 40000):
            self.follow(bad)
            self.assertIn("broken", self.text("#msg"), bad[:20])
            self.assertEqual(self.raw(), before)

    def test_squiggle_satchel_says_when_too_big(self):
        self.add("Seed")
        data = self.saved()
        data["sketch"] = ["AAzz" * 300, "AAzz" * 300]
        self.put(json.dumps(data))
        self.click("Make drawing link")
        self.assertIn("too big for a link", self.text("#msg"))
        self.assertFalse(self.page.locator("#sketchLink").is_visible())
        self.assertEqual(self.backup()["sketch"], data["sketch"])

    def test_old_saved_data_still_loads(self):
        old = {"app": "yarnyeti", "schema": 1, "story": {"lines": ["Old line"], "done": False}, "ttt": [4], "four": [],
               "tale": {"title": "", "scenes": [{"text": "", "choices": []}]}}
        self.put(json.dumps(old))
        self.assertEqual(self.text("#previous"), "Old line")
        self.assertEqual(self.text("#kept"), "")
        self.restore(old)
        self.assertEqual(self.saved()["pebbles"], {"go": [], "ur": [], "bagh": []})

    def board(self, kind):
        self.click("Boards")
        self.page.select_option("#boardKind", kind)

    def point(self, row, col):
        self.page.locator("#board button").nth((row - 1) * self.side + col - 1).click(force=True)

    def moves(self, kind):
        return self.saved()["pebbles"][kind]

    def test_go_capture_ko_suicide_and_score(self):
        self.board("go")
        self.side = 7
        for n in (1, 2, 7, 10, 15, 16, 48, 8, 9):
            self.point(n // 7 + 1, n % 7 + 1)
        self.assertIn("empty", self.page.locator("#board button").nth(8).get_attribute("aria-label"))
        self.assertIn("White to play", self.text("#boardState"))
        self.point(2, 2)  # ko: may not take straight back
        self.assertEqual(len(self.moves("go")), 9)
        self.click("Clear board")
        for n in (1, 40, 7):
            self.point(n // 7 + 1, n % 7 + 1)
        self.point(1, 1)  # suicide
        self.assertEqual(self.moves("go"), [1, 40, 7])
        self.click("Clear board")
        self.point(4, 4)
        self.click("Pass")
        self.click("Pass")
        self.assertIn("Black wins", self.text("#boardState"))
        self.assertIn("49 to 7.5", self.text("#boardState"))
        self.click("Make board link")
        self.assertEqual(unpack(self.page.input_value("#boardLink")), {"k": "go", "moves": [24, 49, 49]})

    def test_ur_dice_rosette_capture_and_exit(self):
        self.board("ur")
        self.page.evaluate("() => { Math.random = () => 0.1; }")   # every die comes up: a roll of 4
        self.click("Roll dice")
        self.assertEqual(self.moves("ur"), [4])
        self.click("Bring a new piece to square 4")
        self.assertIn("Sun to roll", self.text("#boardState"))     # rosette: again
        self.follow(pack({"k": "ur", "moves": [4, 0, 1, 4, 4, 0, 1, 4]}))
        self.assertIn("Sun to roll", self.text("#boardState"))
        self.assertIn("Sun: 7 waiting", self.text("#boardScore"))
        self.page.evaluate("() => { Math.random = () => 0.9; }")   # a roll of 0: the turn passes
        self.click("Roll dice")
        self.assertIn("Moon to roll", self.text("#boardState"))
        # Sun runs one piece to square 12 while Moon keeps rolling 0; home needs exactly 3
        self.follow(pack({"k": "ur", "moves": [4, 0, 4, 4, 4, 8, 0, 4]}))
        self.assertIn("Sun to move", self.text("#boardState"))
        self.assertEqual(self.page.get_by_role("button", name="Move the piece on square 12 home").count(), 0)
        self.follow(pack({"k": "ur", "moves": [4, 0, 4, 4, 4, 8, 0, 3]}))
        self.click("Move the piece on square 12 home")
        self.assertIn("1 home", self.text("#boardScore"))

    def test_ur_broken_moves_are_refused(self):
        self.add("x")
        before = self.raw()
        for moves in ([5], [4, 3], [1, 0, 2, 9], [4, 4]):
            self.follow(pack({"k": "ur", "moves": moves}))
            self.assertIn("broken", self.text("#msg"), moves)
            self.assertEqual(self.raw(), before)

    def test_bagh_chal_capture_and_goats_win(self):
        self.board("bagh")
        self.side = 5
        self.point(1, 2)                       # goat beside the tiger at 1,1
        self.point(1, 1)
        self.point(1, 3)                       # tiger jumps it
        self.assertEqual(self.moves("bagh"), [1, 2])
        self.assertIn("1 of 5 goats taken", self.text("#boardScore"))
        self.follow(pack({"k": "bagh", "moves": GOATS_WIN}))
        self.assertIn("Goats win", self.text("#boardState"))
        self.follow(pack({"k": "bagh", "moves": [0]}))   # a goat cannot go on a tiger
        self.assertIn("broken", self.text("#msg"))

    def test_home_link_and_policy(self):
        text = SOURCE.read_bytes().decode("utf8")
        self.assertNotIn("\r", text)
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text)
        for tag in ("script", "style"):
            body = re.search("<%s>(.*?)</%s>" % (tag, tag), text, re.S).group(1)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        self.assertEqual(self.page.title(), "YarnYeti")

    def test_story_shows_only_the_previous_line(self):
        self.add("The yeti woke up.")
        self.add("<img src=x onerror=alert(1)>")
        self.assertEqual(self.focused(), "line")
        self.assertEqual(self.text("#previous"), "<img src=x onerror=alert(1)>")
        self.assertNotIn("yeti woke", self.page.locator("main").inner_text())
        self.page.reload()
        self.assertNotIn("yeti woke", self.page.locator("main").inner_text())
        self.click("End story")
        self.assertIn("The yeti woke up.", self.text("#whole"))
        self.assertIn("<img src=x", self.text("#whole"))
        self.assertEqual(self.focused(), "wholeHead")
        self.assertFalse(self.page.locator("#line").is_visible())
        self.click("New story")
        self.assertEqual(self.saved()["story"], {"lines": [], "done": False})

    def test_story_link_passes_on(self):
        self.add("First line")
        self.add("Second line é \U0001F9F6")
        self.click("Make link")
        link = self.page.input_value("#storyLink")
        self.assertEqual(unpack(link)["lines"], ["First line", "Second line é \U0001F9F6"])
        self.assertTrue(link.startswith(self.url + "#y1."))
        other = self.browser.new_context()
        self.addCleanup(other.close)
        page = other.new_page()
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.goto(link)
        self.assertEqual(page.locator("#previous").inner_text(), "Second line é \U0001F9F6")
        self.assertNotIn("First line", page.locator("main").inner_text())
        self.assertNotIn("#", page.url)

    def test_tictactoe_by_link(self):
        self.click("Games")
        self.cell(4)
        self.assertEqual(self.page.evaluate("document.activeElement.textContent"), "X")
        self.cell(4)
        self.assertEqual(self.saved()["ttt"], [4])
        self.click("Make link")
        self.assertEqual(unpack(self.page.input_value("#tttLink")), {"k": "ttt", "moves": [4]})
        self.follow(pack({"k": "ttt", "moves": [4, 0, 3, 1, 5]}))
        self.assertEqual(self.marks(), "OO.XXX...")
        self.assertIn("X wins", self.text("#tttState"))
        self.cell(8)
        self.assertEqual(len(self.saved()["ttt"]), 5)
        self.answer = False
        self.follow(pack({"k": "ttt", "moves": [8]}))
        self.assertEqual(len(self.saved()["ttt"]), 5)
        self.answer = True
        self.follow(pack({"k": "ttt", "moves": [8]}))
        self.assertEqual(self.saved()["ttt"], [8])

    def test_four_in_a_row(self):
        self.click("Games")
        for column in (1, 2, 1, 2, 1, 2, 1):
            self.click("Drop in column %d" % column)
        self.assertIn("X wins", self.text("#fourState"))
        self.page.locator("#drop2").click(force=True)
        self.assertEqual(self.saved()["four"], [0, 1, 0, 1, 0, 1, 0])
        self.click("Clear four-in-a-row")
        for _ in range(7):
            self.page.locator("#drop0").click(force=True)
        self.assertEqual(len(self.saved()["four"]), 6)
        self.click("Make four-in-a-row link")
        self.assertEqual(unpack(self.page.input_value("#fourLink"))["moves"], [0] * 6)

    def test_adventure_make_play_and_share(self):
        self.click("Adventure")
        self.page.fill("#title", "Cave")
        self.page.fill("#sceneText", "You see a cave.")
        self.click("Add scene")
        self.page.fill("#sceneText", "It is warm inside.")
        self.page.select_option("#scene", "0")
        self.click("Add choice")
        self.page.fill("#label0", "Go in")
        self.page.select_option("#to0", "1")
        self.click("Play")
        self.assertIn("You see a cave.", self.text("#playText"))
        self.click("Go in")
        self.assertIn("It is warm inside.", self.text("#playText"))
        self.assertEqual(self.focused(), "playText")
        self.assertIn("The end", self.text("#player"))
        self.page.reload()
        self.click("Adventure")
        self.click("Make link")
        link = self.page.input_value("#taleLink")
        self.click("Delete all")
        self.page.fill("#paste", link)
        self.click("Open link")
        self.assertEqual(self.saved()["tale"]["title"], "Cave")
        self.assertEqual(self.saved()["tale"]["scenes"][0]["choices"], [{"label": "Go in", "to": 1}])
        self.click("Adventure")
        self.page.select_option("#scene", "1")
        self.click("Remove scene")
        self.assertEqual(self.saved()["tale"]["scenes"], [{"text": "You see a cave.", "choices": []}])
        self.click("Add choice")
        self.click("Remove choice 1")
        self.assertEqual(self.focused(), "choiceAdd")

    def test_broken_links_change_nothing(self):
        self.add("Keep me")
        before = self.raw()
        ok = {"k": "ttt", "moves": [4]}
        for fragment in (
                "#y1.", "#y1.!!!!", "#y1.abc", "#y2.e30", pack("not json"), pack("[]"), pack({"k": "other"}),
                pack({**ok, "moves": [9]}), pack({**ok, "moves": [1, 1]}), pack({**ok, "extra": 1}),
                pack({**ok, "moves": [0, 3, 1, 4, 2, 5]}), pack({"k": "four", "moves": [0] * 7}),
                pack({"k": "story", "lines": ["x" * 201], "done": False}),
                pack({"k": "story", "lines": ["x"] * 41, "done": False}),
                pack({"k": "story", "lines": ["a\u0007b"], "done": False}),
                pack({"k": "story", "lines": [], "done": True}),
                pack({"k": "tale", "title": "t", "scenes": []}),
                pack({"k": "tale", "title": "t", "scenes": [{"text": "a", "choices": [{"label": "b", "to": 1}]}]}),
                pack({"k": "story", "lines": ["x" * 200] * 40 + ["y" * 70000], "done": False})):
            self.follow(fragment)
            self.assertIn("broken", self.text("#msg"), fragment[:60])
            self.assertEqual(self.raw(), before, fragment[:60])

    def test_full_story_still_shares(self):
        line = "中" * 200
        self.follow(pack({"k": "story", "lines": [line] * 39, "done": False}))
        self.add(line)
        self.add("one too many")
        self.assertIn("full", self.text("#msg"))
        self.click("Make link")
        link = self.page.input_value("#storyLink")
        self.assertEqual(len(unpack(link)["lines"]), 40)
        self.click("Delete all")
        self.page.evaluate("v => { document.getElementById('paste').value = v; }", link)
        self.click("Open link")
        self.assertEqual(len(self.saved()["story"]["lines"]), 40)

    def test_odd_input_still_reloads(self):
        self.page.evaluate("() => { document.getElementById('line').value = 'a\\u0007b'; }")
        self.click("Add line")
        self.page.reload()
        self.assertEqual(self.text("#previous"), "a b")

    def test_backup_restore_delete(self):
        self.add("A line")
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.raw())
        self.restore(copy)
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "tale": None}, {**copy, "ttt": [0, 0]}):
            self.restore(bad)
            self.assertIn("not restored", self.text("#msg"))
            self.assertEqual(self.saved(), copy)

    def test_first_unreadable_copy_is_kept(self):
        self.put("{not json")
        self.assertIn("could not be read", self.text("#kept"))
        self.add("new")
        self.assertEqual(self.unread(), "{not json")
        self.put("{second bad")
        self.add("newer")
        self.assertEqual((self.unread(), self.raw()), ("{not json", "{second bad"))
        self.assertIn("Could not save", self.text("#msg"))
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_refused_save_keeps_screen_and_memory(self):
        self.add("Stored")
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.add("Only here")
        self.assertIn("Could not save", self.text("#msg"))
        self.assertEqual(self.text("#previous"), "Only here")
        self.assertEqual(self.backup()["story"]["lines"], ["Stored", "Only here"])
        self.restore(self.backup())
        self.assertIn("Could not save", self.text("#msg"))

    def test_another_tab_is_not_overwritten(self):
        self.add("Mine")
        theirs = self.saved()
        theirs["story"]["lines"] = ["Theirs"]
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(theirs)])
        self.add("Stale")
        self.assertEqual(self.saved(), theirs)
        self.assertEqual(self.text("#previous"), "Theirs")
        self.assertIn("Another tab", self.text("#msg"))
        self.assertEqual(self.page.input_value("#line"), "Stale")
        second = self.page.context.new_page()
        second.goto(self.url)
        second.fill("#line", "From two")
        second.get_by_role("button", name="Add line", exact=True).click()
        self.page.wait_for_function("() => document.getElementById('previous').textContent === 'From two'")

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.add("A" * 200)
        self.click("Make link")
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Story", "Games", "Boards", "Adventure"):
                self.click(name)
                if name == "Boards":
                    for kind in ("ur", "bagh", "go"):
                        self.page.select_option("#boardKind", kind)
                        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, kind)
                        self.assertEqual(self.page.eval_on_selector_all("#board button", "es => es.filter(e => e.getBoundingClientRect().width < 43.5 || e.getBoundingClientRect().height < 43.5).length"), 0, kind)
                if name == "Adventure" and not dark:
                    self.click("Add choice")
                    self.click("Play")
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)

    def test_wonder_walrus_shows_questions_to_talk_about(self):
        self.click("Wonder")
        first = self.text("#wonderQ")
        self.assertTrue(first.endswith("?"))
        self.click("Another question")
        self.assertNotEqual(self.text("#wonderQ"), first)
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)


if __name__ == "__main__":
    unittest.main()
