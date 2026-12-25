"""SlySolve boards stay frozen per seed; saves carry rulesVersion; an unknown version leaves the old score alone.
Needs a built site/. Synthetic data only."""
import json
import subprocess
import unittest
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
KEY = "omn.games.slysolve-puzzle-parlour.v1"
# (family, size, seed, start cells, fewest presses) frozen from rules version 1. A change here means saved
# puzzles and shared links no longer replay: raise RULES_VERSION instead of editing these.
FROZEN = [
    ("lights", 5, "omnevum-1", "0011101000100101010101110", 7),
    ("lights", 3, "a", "111010111", 3),
    ("dials", 4, "daily-2026-12-13", "0010212111101120", 6),
    ("dials", 3, "Zz_9-x", "010012100", 5),
    ("lights", 7, "x", "0110000100100111100111101101111001001111101000111", 9),
]
PAGE = "games/dicedigest-board-game-guides"  # the puzzles play inside DiceDigest
SOLVED = {"family": "lights", "seed": "keep-me", "size": 3, "moves": 4, "at": 1700000000000}


def node(code):
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, cwd=ROOT, timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


class SeededBoards(unittest.TestCase):
    def test_seeded_boards_replay(self):
        got = node("const m=require('./sources/engine/ENGN-SlySolve-Core.js');"
                   "console.log(JSON.stringify(" + json.dumps(FROZEN) + ".map(([id,n,s])=>{const f=m.FAMILIES[id],r=f.start(s,n);"
                   "return [id,n,s,r.cells.join(''),f.par(s,n)]})))")
        self.assertEqual([list(x) for x in FROZEN], got)

    def test_engine_names_its_rules_version(self):
        self.assertEqual(1, node("console.log(require('./sources/engine/ENGN-SlySolve-Core.js').RULES_VERSION)"))


class SaveVersion(OfflineFiles):
    def open_route(self, name):  # a served page: the page's content-security policy refuses its inline script from file://
        p = self.tab(hub=True)
        p.goto(ORIGIN + "/" + name + "/#puzzles")
        return p

    def stored(self, page):
        return json.loads(page.evaluate("k => localStorage.getItem(k)", KEY))

    def test_saves_carry_rules_version(self):
        p = self.open_route(PAGE)
        p.locator("#board button").first.click()
        data = self.stored(p)
        self.assertEqual(1, data["rulesVersion"])
        self.assertEqual(1, data["game"]["log"].__len__())

    def test_unknown_version_leaves_old_score_alone(self):
        p = self.open_route(PAGE)
        future = {"schema": 2, "rulesVersion": 99, "dailies": ["2026-12-01"], "solved": [SOLVED],
                  "game": {"family": "lights", "seed": "keep-me", "size": 3, "log": [0, 1], "won": False}}
        p.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, json.dumps(future)])
        p.reload()
        p.locator("#board button").first.wait_for()
        # Opening, and even playing, must not rewrite the old score or drop its days.
        p.locator("#board button").first.click()
        data = self.stored(p)
        self.assertEqual([SOLVED], data["solved"])
        self.assertEqual(["2026-12-01"], data["dailies"])
        # The old move log is not replayed under rules it was not made for.
        self.assertNotEqual([0, 1], data["game"]["log"][:2])
        self.assertIn("Best results", p.locator("#hist summary").inner_text())
        self.assertIn("4", p.locator("#histBody").text_content())

    def test_saved_without_a_version_is_version_one(self):
        p = self.open_route(PAGE)
        old = {"schema": 2, "dailies": [], "solved": [SOLVED],
               "game": {"family": "lights", "seed": "keep-me", "size": 3, "log": [0], "won": False}}
        p.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, json.dumps(old)])
        p.reload()
        p.locator("#board button").first.wait_for()
        p.locator("#board button").first.click()
        data = self.stored(p)
        self.assertEqual([0, 0], data["game"]["log"])  # the old log was replayed, then one more press
        self.assertEqual(1, data["rulesVersion"])


if __name__ == "__main__":
    unittest.main()
