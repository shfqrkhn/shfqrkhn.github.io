"""PuzzlePlatypus source page, served as is over a local port, so its own CSP applies. Synthetic data."""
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

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-GAME-PuzzlePlatypus-v0.1.0.html"
STORE = "omn.games.puzzleplatypus.v1"
TABS = ("Sudoku", "Reversi", "Nonogram", "Memory", "Words", "Crossword", "Mines", "Action", "Cube", "Spot")


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def sudoku_solutions(text, limit=2):
    """Independent solver: how many ways can this grid be completed (stops at limit)."""
    grid = [int(c) for c in text]

    def options(i):
        r, c = divmod(i, 9)
        used = {grid[r * 9 + k] for k in range(9)} | {grid[k * 9 + c] for k in range(9)}
        used |= {grid[(r // 3 * 3 + a) * 9 + c // 3 * 3 + b] for a in range(3) for b in range(3)}
        return [d for d in range(1, 10) if d not in used]

    def solve():
        best = None
        for i in range(81):
            if not grid[i]:
                o = options(i)
                if best is None or len(o) < len(best[1]):
                    best = (i, o)
                    if len(o) < 2:
                        break
        if best is None:
            return 1
        found = 0
        for d in best[1]:
            grid[best[0]] = d
            found += solve()
            grid[best[0]] = 0
            if found >= limit:
                break
        return found

    return solve()


def runs(line):
    return [len(x) for x in "".join(line).split("0") if x]


def nonogram_solutions(sol, n, limit=2):
    """Independent solver: count grids with the same row and column clues."""
    rows = [sol[r * n:(r + 1) * n] for r in range(n)]
    want_rows = [runs(r) for r in rows]
    want_cols = [runs(sol[c::n]) for c in range(n)]
    every = [format(v, "0%db" % n) for v in range(2 ** n)]
    choices = [[x for x in every if runs(x) == w] for w in want_rows]

    def fits(col, want, left):
        got = runs(col)
        if not got:
            return sum(want) + max(len(want) - 1, 0) <= left
        k = len(got) - 1
        if k >= len(want) or got[:k] != want[:k] or got[k] > want[k]:
            return False
        if col[-1] == "0" and got[k] != want[k]:
            return False
        rest = want[k + 1:]
        gaps = len(rest) - 1 if rest and col[-1] == "0" else len(rest)  # a trailing 0 is already a gap
        return want[k] - got[k] + sum(rest) + gaps <= left

    def walk(r, cols):
        if r == n:
            return int(all(runs(c) == w for c, w in zip(cols, want_cols)))
        found = 0
        for x in choices[r]:
            nxt = [c + b for c, b in zip(cols, x)]
            if all(fits(c, w, n - r - 1) for c, w in zip(nxt, want_cols)):
                found += walk(r + 1, nxt)
                if found >= limit:
                    break
        return found

    return walk(0, [""] * n)


def find_word(grid, size, word):
    for start in range(size * size):
        r, c = divmod(start, size)
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                er, ec = r + dr * (len(word) - 1), c + dc * (len(word) - 1)
                if (dr or dc) and 0 <= er < size and 0 <= ec < size and all(
                        grid[(r + dr * k) * size + c + dc * k] == ch for k, ch in enumerate(word)):
                    return start, er * size + ec
    raise AssertionError("not in grid: " + word)


class PuzzlePlatypus(unittest.TestCase):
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
        ctx = self.browser.new_context(viewport={"width": 360, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        self.errors = []
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept())
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def cell(self, board, i):
        self.page.locator("#%s [data-i='%d']" % (board, i)).click()

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def status(self, game):
        return self.page.locator("#%s-status" % game).inner_text()

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def test_page_rules(self):
        text = SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        for tag, name in (("style", "style-src"), ("script", "script-src")):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s 'sha256-%s'" % (name, digest), text)
        self.assertNotIn("innerHTML", text)
        self.assertNotRegex(text.replace("http://www.w3.org/2000/svg", ""), r"https?:")
        self.assertEqual([m for m in re.findall(r"@([A-Za-z]+)", text) if m not in ("media", "keyframes")], [])
        self.assertNotRegex(text, r"\bKEY\b")
        self.assertEqual(self.page.title(), "PuzzlePlatypus")

    def test_sudoku_is_unique_at_every_level(self):
        clues = {}
        for level in ("easy", "medium", "hard"):
            for _ in range(3):
                self.page.select_option("#level", level)
                self.click("New sudoku")
                game = self.saved()["sudoku"]
                self.assertEqual(sudoku_solutions(game["given"]), 1, game["given"])
                self.assertEqual(sudoku_solutions(game["solution"]), 1)
                self.assertTrue(all(g in ("0", s) for g, s in zip(game["given"], game["solution"])))
                clues.setdefault(level, []).append(81 - game["given"].count("0"))
        self.assertGreater(min(clues["easy"]), max(clues["medium"]))
        self.assertGreater(min(clues["medium"]), max(clues["hard"]))

    def test_sudoku_marks_undo_resume_and_win(self):
        self.click("New sudoku")
        game = self.saved()["sudoku"]
        blanks = [i for i, c in enumerate(game["given"]) if c == "0"]
        first = blanks[0]
        self.cell("su-board", first)
        self.click("Pencil")
        self.click("Digit 3")
        self.click("Digit 7")
        self.assertEqual(self.saved()["sudoku"]["marks"][first], (1 << 3) | (1 << 7))
        self.assertIn("notes 3 7", self.page.locator("#su-board [data-i='%d']" % first).get_attribute("aria-label"))
        self.click("Pencil")
        self.click("Digit 5")
        self.assertEqual(self.saved()["sudoku"]["cells"][first], "5")
        self.click("Undo")
        self.assertEqual(self.saved()["sudoku"]["cells"][first], "0")
        self.assertEqual(self.saved()["sudoku"]["marks"][first], (1 << 3) | (1 << 7))
        self.page.reload()
        self.assertEqual(self.saved()["sudoku"]["given"], game["given"])
        self.click("Undo")
        self.assertEqual(self.saved()["sudoku"]["marks"][first], 1 << 3)
        for i in blanks:
            self.cell("su-board", i)
            self.page.keyboard.press(game["solution"][i])
        self.assertIn("Solved", self.status("sudoku"))

    def test_sudoku_keyboard(self):
        self.click("New sudoku")
        self.cell("su-board", 0)
        self.page.keyboard.press("ArrowRight")
        self.page.keyboard.press("ArrowDown")
        self.assertEqual(self.page.evaluate("document.activeElement.dataset.i"), "10")
        self.assertEqual(self.page.locator("#su-board [tabindex='0']").count(), 1)

    def test_reversi_two_players_to_the_end(self):
        self.click("Reversi")
        self.page.select_option("#rv-mode", "two")
        self.click("New game")
        for _ in range(70):
            moves = self.page.locator("#rv-board [data-legal]")
            if not moves.count():
                break
            moves.first.click()
        self.assertRegex(self.status("reversi"), "wins|Draw")

    def test_reversi_computer_replies_and_resumes(self):
        self.click("Reversi")
        self.page.select_option("#rv-mode", "cpu")
        self.click("New game")
        self.cell("rv-board", 19)
        game = self.saved()["reversi"]
        self.assertEqual(game["turn"], "B")
        self.assertEqual(sum(c != "." for c in game["board"]), 6)
        self.page.reload()
        self.click("Reversi")
        self.assertEqual(self.saved()["reversi"], game)

    def test_reversi_can_be_won_against_the_computer(self):
        self.click("Reversi")
        self.click("New game")
        data = self.saved()
        data["reversi"] = {"mode": "cpu", "turn": "B", "board": ".WB" + "B" * 61}
        self.put(json.dumps(data))
        self.click("Reversi")
        self.cell("rv-board", 0)
        self.assertIn("Black wins", self.status("reversi"))

    def test_nonograms_are_unique_and_winnable(self):
        self.click("Nonogram")
        for size in ("5", "10"):
            for _ in range(3):
                self.page.select_option("#ng-size", size)
                self.click("New nonogram")
                game = self.saved()["nono"]
                self.assertEqual(len(game["solution"]), int(size) ** 2)
                self.assertEqual(nonogram_solutions(game["solution"], int(size)), 1, game["solution"])
        self.page.select_option("#ng-size", "5")
        self.click("New nonogram")
        game = self.saved()["nono"]
        filled = [i for i, c in enumerate(game["solution"]) if c == "1"]
        self.cell("ng-board", filled[0])
        self.page.reload()
        self.click("Nonogram")
        self.assertEqual(self.saved()["nono"]["cells"][filled[0]], "1")
        for i in filled[1:]:
            self.cell("ng-board", i)
        self.assertIn("Solved", self.status("nono"))

    def test_memory_match(self):
        self.click("Memory")
        self.click("Deal cards")
        deck = self.saved()["memory"]["deck"]
        self.assertEqual(sorted(deck), sorted(list(range(8)) * 2))
        other = next(i for i in range(16) if deck[i] != deck[0])
        self.cell("me-board", 0)
        self.cell("me-board", other)
        self.page.reload()
        self.click("Memory")
        self.assertEqual(self.saved()["memory"]["open"], [0, other])
        for face in range(8):
            for i in (i for i in range(16) if deck[i] == face):
                self.cell("me-board", i)
        self.assertIn("All pairs found", self.status("memory"))
        self.assertEqual(self.saved()["memory"]["moves"], 9)

    def solve_words(self):
        game = self.saved()["words"]
        for item in game["list"]:
            a, b = find_word(game["grid"], game["size"], item["w"])
            self.cell("ws-board", a)
            self.cell("ws-board", b)

    def test_word_search_from_own_and_built_in_words(self):
        self.click("Words")
        self.page.fill("#ws-words", "otter, Beaver\nheron <b> ab")
        self.click("New word search")
        game = self.saved()["words"]
        self.assertEqual(sorted(x["w"] for x in game["list"]), ["BEAVER", "HERON", "OTTER"])
        self.assertIn("Left out", self.msg())
        a, b = find_word(game["grid"], game["size"], "OTTER")
        self.cell("ws-board", b)
        self.cell("ws-board", a)
        self.page.reload()
        self.click("Words")
        self.assertEqual([x["w"] for x in self.saved()["words"]["list"] if x["found"]], ["OTTER"])
        self.solve_words()
        self.assertIn("All words found", self.status("words"))
        self.page.fill("#ws-words", "")
        self.click("New word search")
        self.assertGreaterEqual(len(self.saved()["words"]["list"]), 8)
        self.solve_words()
        self.assertIn("All words found", self.status("words"))

    def test_backup_restore_delete(self):
        self.click("New sudoku")
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('restored')")
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "sudoku": {**copy["sudoku"], "cells": "1"}},
                    {**copy, "reversi": {"mode": "cpu"}}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def test_restore_asks_first(self):
        self.click("New sudoku")
        copy = self.backup()
        self.click("New sudoku")
        now = self.saved()
        self.page.evaluate("() => { window.confirm = () => false; }")
        self.restore(copy)
        self.page.wait_for_timeout(300)
        self.assertEqual(self.saved(), now)

    def test_unreadable_data_is_kept_and_first_copy_never_replaced(self):
        self.put("{not json")
        self.assertIn("could not be read", self.msg())
        self.click("New sudoku")
        self.assertEqual(self.unread(), "{not json")
        self.put("{second bad")
        self.assertIn("could not be read", self.msg())
        self.click("New sudoku")
        self.assertEqual(self.unread(), "{not json")
        self.assertEqual(self.page.evaluate("k => localStorage.getItem(k)", STORE), "{second bad")
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_refused_save_is_reported(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.click("New sudoku")
        self.assertIn("Could not save", self.msg())

    def test_stale_tab_never_overwrites_newer_data(self):
        self.click("New sudoku")
        newer = self.saved()
        newer["myWords"] = "from the other tab"
        raw = json.dumps(newer)
        # written behind this page's back: no storage event reaches the writing document
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.click("New sudoku")
        self.assertEqual(self.page.evaluate("k => localStorage.getItem(k)", STORE), raw)
        self.assertIn("another tab", self.msg())

    # ----- crossword -----
    def test_crossword_is_well_formed_and_can_be_solved_by_typing(self):
        self.click("Crossword")
        for _ in range(4):
            self.click("New crossword")
            game = self.saved()["cross"]
            n, words = game["size"], game["words"]
            self.assertGreaterEqual(len(words), 6)
            grid = {}
            for w in words:
                for k, ch in enumerate(w["w"]):
                    r, c = w["r"] + (k if w["d"] == "down" else 0), w["c"] + (k if w["d"] == "across" else 0)
                    self.assertTrue(0 <= r < n and 0 <= c < n)
                    self.assertEqual(grid.setdefault(r * n + c, ch), ch)
            self.assertEqual(sorted(grid), [i for i, x in enumerate(game["cells"]) if x != "#"])
            # every run of two or more open squares is a listed word
            found = []
            for d in ("across", "down"):
                for a in range(n):
                    line = "".join(grid.get(a * n + b if d == "across" else b * n + a, " ") for b in range(n))
                    found += [x for x in line.split() if len(x) > 1]
            self.assertEqual(sorted(found), sorted(w["w"] for w in words))
        for i, w in enumerate(words):
            self.page.locator("#cw-list button").nth(i).click()
            self.page.fill("#cw-answer", w["w"].lower())
            self.click("Enter answer")
        self.assertIn("Solved", self.status("cross"))

    def test_crossword_keyboard_check_and_resume(self):
        self.click("Crossword")
        self.click("New crossword")
        game = self.saved()["cross"]
        i = next(i for i, x in enumerate(game["cells"]) if x != "#")
        w = game["words"][0]
        i = w["r"] * game["size"] + w["c"]
        wrong = "Q" if w["w"][0] != "Q" else "Z"
        self.cell("cw-board", i)
        self.page.keyboard.press(wrong.lower())
        self.assertEqual(self.saved()["cross"]["cells"][i], wrong)
        self.click("Check")
        self.assertIn("1 wrong", self.msg())
        self.page.reload()
        self.click("Crossword")
        self.assertEqual(self.saved()["cross"]["cells"][i], wrong)
        self.cell("cw-board", i)
        self.page.keyboard.press("Backspace")
        self.assertEqual(self.saved()["cross"]["cells"][i], "-")

    # ----- hex minesweeper -----
    @staticmethod
    def hex_near(i):
        r, c = divmod(i, 7)
        out = [(r, c - 1), (r, c + 1)]
        for dr in (-1, 1):
            out += [(r + dr, c), (r + dr, c + (1 if r % 2 else -1))]
        return [y * 7 + x for y, x in out if 0 <= y < 9 and 0 <= x < 7]

    def test_hex_mines_first_tap_safe_numbers_flags_and_win(self):
        self.click("Mines")
        for _ in range(3):
            self.click("New minefield")
            self.cell("mn-board", 31)
            game = self.saved()["mines"]
            self.assertEqual(game["mines"].count("1"), 10)
            self.assertEqual(game["open"][31], "1")
            self.assertEqual([game["mines"][j] for j in self.hex_near(31) + [31]], ["0"] * 7)
        for i in range(63):
            if game["open"][i] == "1":
                k = sum(game["mines"][j] == "1" for j in self.hex_near(i))
                self.assertIn("%d next to it" % k, self.page.locator("#mn-board [data-i='%d']" % i).get_attribute("aria-label"))
        mine = game["mines"].index("1")
        self.cell("mn-board", mine)
        self.click("New minefield")  # the game is over only if the mine was opened
        self.cell("mn-board", 0)
        game = self.saved()["mines"]
        mine = game["mines"].index("1")
        self.cell("mn-board", mine)
        self.assertIn("Boom", self.status("mines"))
        self.click("New minefield")
        self.cell("mn-board", 0)
        game = self.saved()["mines"]
        mine = game["mines"].index("1")
        self.page.locator("#mn-board [data-i='%d']" % mine).press("f")
        self.assertEqual(self.saved()["mines"]["open"][mine], "f")
        self.cell("mn-board", mine)  # a flag protects the tile
        self.assertEqual(self.saved()["mines"]["open"][mine], "f")
        for i in range(63):
            if game["mines"][i] == "0" and self.saved()["mines"]["open"][i] == "0":
                self.cell("mn-board", i)
        self.assertIn("Cleared", self.status("mines"))

    # ----- action games -----
    def test_pouncing_platypus_scores_by_tap_and_key(self):
        self.page.clock.install()
        self.page.reload()
        self.click("Action")
        self.click("Start pouncing")
        bug = self.page.locator("#po-board [data-bug]")
        self.assertEqual(bug.count(), 1)
        bug.click()
        self.assertEqual(self.page.locator("#po-board [data-bug]").count(), 1)
        i = int(self.page.locator("#po-board [data-bug]").get_attribute("data-i"))
        self.page.keyboard.press(str(i + 1))
        self.assertIn("Score 2", self.status("pounce"))
        self.page.clock.run_for(40000)
        self.assertIn("Time", self.status("pounce"))
        self.assertEqual(self.saved()["action"]["pounce"], 2)

    def test_dodging_ducklings_moves_crashes_and_keeps_best(self):
        self.page.clock.install()
        self.page.reload()
        self.click("Action")
        self.click("Start dodging")
        lane = lambda: int(self.page.locator("#dg-board").get_attribute("data-lane"))
        self.assertEqual(lane(), 2)
        self.page.keyboard.press("ArrowLeft")
        self.assertEqual(lane(), 1)
        self.click("Move right")
        self.assertEqual(lane(), 2)
        self.page.clock.run_for(120000)  # standing still is hit sooner or later
        self.assertIn("Bumped", self.status("dodge"))
        score = self.saved()["action"]["dodge"]
        self.assertGreater(score, 0)
        self.click("Start dodging")
        self.click("Memory")  # leaving the tab stops the game
        self.page.clock.run_for(120000)
        self.click("Action")
        self.assertIn("Stopped", self.status("dodge"))

    # ----- cube -----
    def cube(self):
        return self.saved()["cube"]["state"]

    def turn(self, seq):
        for m in seq.split():
            self.click("Turn " + m)

    def test_cube_turns_follow_a_real_cube(self):
        self.click("Cube")
        self.click("Reset cube")
        solved = "".join(f * 9 for f in "URFDLB")
        self.assertEqual(self.cube(), solved)
        self.turn("R")
        up = self.cube()[:9]
        self.assertEqual([up[2], up[5], up[8]], ["F"] * 3)
        self.turn("R'")
        self.assertEqual(self.cube(), solved)
        for face in "URFDLB":
            self.turn(" ".join([face] * 4))
            self.assertEqual(self.cube(), solved, face)
        self.turn("R U R' U' " * 5)
        self.assertNotEqual(self.cube(), solved)
        self.turn("R U R' U'")
        self.assertEqual(self.cube(), solved)
        t = "R U R' U' R' F R R U' R' U' R U R' F'"
        self.turn(t)
        self.assertNotEqual(self.cube(), solved)
        self.turn(t)
        self.assertEqual(self.cube(), solved)

    def test_cube_scramble_undo_keys_and_resume(self):
        self.click("Cube")
        self.click("Scramble")
        mixed = self.cube()
        self.assertEqual(sorted(mixed), sorted("URFDLB" * 9))
        self.assertNotEqual(mixed, "".join(f * 9 for f in "URFDLB"))
        self.page.locator("#tab-cube button", has_text="Undo").focus()
        self.page.keyboard.press("u")
        self.page.keyboard.press("Shift+F")
        self.assertNotEqual(self.cube(), mixed)
        self.page.reload()
        self.click("Cube")
        self.page.locator("#cu-undo").click()
        self.page.locator("#cu-undo").click()
        self.assertEqual(self.cube(), mixed)
        self.assertTrue(self.page.locator("#cu-undo").is_disabled())

    # ----- spot the difference -----
    def test_spot_the_difference_by_shape_not_colour(self):
        self.click("Spot")
        for _ in range(3):
            self.click("New pictures")
            game = self.saved()["spot"]
            diff = [i for i in range(16) if game["a"][i] != game["b"][i]]
            self.assertEqual(len(diff), 5)
        label = lambda board, i: self.page.locator("#%s [data-i='%d']" % (board, i)).get_attribute("aria-label")
        for i in range(16):
            self.assertEqual(label("sd-a", i) != label("sd-b", i), i in diff)
        self.cell("sd-b", next(i for i in range(16) if i not in diff))
        self.assertEqual(self.saved()["spot"]["misses"], 1)
        self.cell("sd-b", diff[0])
        self.page.reload()
        self.click("Spot")
        self.assertEqual(self.saved()["spot"]["found"], [diff[0]])
        for i in diff[1:]:
            self.cell("sd-a", i)
        self.assertIn("All 5", self.status("spot"))

    def test_new_games_backup_restore_delete_and_old_data(self):
        for tab, button in (("Crossword", "New crossword"), ("Mines", "New minefield"), ("Cube", "Scramble"),
                            ("Spot", "New pictures")):
            self.click(tab)
            self.click(button)
        self.click("Mines")
        self.cell("mn-board", 3)
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('restored')")
        self.assertEqual(self.saved(), copy)
        bad = [{**copy, "cross": {**copy["cross"], "cells": "A"}},
               {**copy, "cross": {**copy["cross"], "words": [{"w": "<B>", "r": 0, "c": 0, "d": "across"}]}},
               {**copy, "mines": {"mines": "1" * 63, "open": "0" * 63}},
               {**copy, "action": {"pounce": -1, "dodge": 0}},
               {**copy, "cube": {**copy["cube"], "state": "U" * 54}},
               {**copy, "cube": {**copy["cube"], "history": [99]}},
               {**copy, "spot": {**copy["spot"], "found": [99]}},
               {**copy, "spot": {**copy["spot"], "b": copy["spot"]["a"]}}]
        for data in bad:
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(data)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)
        old = {"app": "puzzleplatypus", "schema": 1, "myWords": "kept", "sudoku": None, "reversi": None,
               "nono": None, "memory": None, "words": None}
        self.put(json.dumps(old))
        self.assertEqual(self.msg(), "")
        self.click("Words")
        self.assertEqual(self.page.input_value("#ws-words"), "kept")

    def test_crossword_squares_are_finger_sized_and_the_grid_scrolls(self):
        self.click("Crossword")
        self.click("New crossword")
        cell, page, grid, box = self.page.evaluate("""() => { const b = document.getElementById('cw-board');
            return [Math.min(...[...b.querySelectorAll('button')].map(e => e.getBoundingClientRect().width)),
                    document.documentElement.scrollWidth, b.scrollWidth, b.parentElement.clientWidth]; }""")
        self.assertGreaterEqual(cell, 43.5)
        self.assertLessEqual(page, 360)
        self.assertGreater(grid, box)

    def test_fits_narrow_screen_in_light_and_dark(self):
        for name, button in zip(TABS, ("New sudoku", "New game", "New nonogram", "Deal cards", "New word search",
                                      "New crossword", "New minefield", "Start pouncing", "Scramble", "New pictures")):
            self.click(name)
            if name == "Nonogram":
                self.page.select_option("#ng-size", "10")
            self.click(button)
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in TABS:
                self.click(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,textarea')]
                    .filter(e => e.offsetParent).filter(e => {
                        const b = e.getBoundingClientRect(), min = e.classList.contains('cell') ? 24 : 43.5;
                        return b.height < min || b.width < min; })
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)


if __name__ == "__main__":
    unittest.main()
