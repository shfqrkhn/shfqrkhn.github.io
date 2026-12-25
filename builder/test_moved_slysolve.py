"""SlySolve now plays inside DiceDigest: same boards, links, saved game and backup file.

The backup in fixtures/slysolve.json was made by the old page's Back up button, so this stays true after it is gone.
"""
import json
import sys
import unittest
from pathlib import Path

OM = Path(__file__).resolve().parent
sys.path[:0] = [str(OM), str(OM.parent)]
import moved  # noqa: E402
from builder.test_seeded_boards import FROZEN  # noqa: E402
from test_app_defects import Browser  # noqa: E402
from test_moved import Server  # noqa: E402

BACKUP = json.loads((OM / "fixtures" / "slysolve.json").read_text(encoding="utf-8"))["backup"]
KEY = "omn.games.slysolve-puzzle-parlour.v1"
OLD, HOST = "games/slysolve-puzzle-parlour", "games/dicedigest-board-game-guides"


class Forward(unittest.TestCase):
    def test_entry(self):
        entry = moved.load()[OLD]
        self.assertEqual(("slysolve-puzzle-parlour", "dicedigest-board-game-guides", HOST, "puzzles"),
                         (entry["id"], entry["pin"], entry["to"], entry["fragment"]))

    def test_old_addresses(self):
        from playwright.sync_api import sync_playwright
        script = moved.nf_script(moved.forwards({OLD: moved.load()[OLD]}, set()))
        lost = "<!doctype html><title>Lost</title><script>%s</script>" % script
        base = Server(self, {"/%s/" % HOST: "<!doctype html>x"}, lost).base
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            for old, new in (("/#dials/4/daily-2026-12-13", "/#dials/4/daily-2026-12-13"), ("/", "/#puzzles"),
                             ("/#daily/dials", "/#daily/dials"), ("/#puzzle/5/omnevum-1", "/#puzzle/5/omnevum-1")):
                page.goto("about:blank")
                page.goto(base + "/" + OLD + old, wait_until="load")
                page.wait_for_load_state("load")
                self.assertEqual("/" + HOST + new, page.url[len(base):], old)
            browser.close()


class Play(Browser):
    def dice(self, fragment=""):
        page = self.open(HOST + "/" + fragment)
        page.wait_for_selector("#root > *")
        return page

    def board(self, page, family):
        size = int(page.locator("#board").get_attribute("data-n"))
        cells = page.locator("#board button")
        if family == "dials":
            return "".join(cells.nth(i).inner_text() for i in range(size * size))
        return "".join("1" if cells.nth(i).get_attribute("aria-pressed") == "true" else "0" for i in range(size * size))

    def seed(self, state):
        self.dice()
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, json.dumps(state)])
        self.page.goto("about:blank")

    def stored(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", KEY))

    def test_old_links_open_the_same_boards(self):
        for family, size, seed, cells, _ in FROZEN:
            page = self.dice("#%s/%d/%s" % (family, size, seed))
            page.wait_for_function("n => document.querySelector('#board')?.dataset.n === n", arg=str(size))
            self.assertEqual(cells, self.board(page, family), seed)
            self.page.goto("about:blank")
        self.assertEqual([], self.errors)

    def test_saved_game_continues(self):
        self.seed(BACKUP)
        page = self.dice("#puzzles")
        self.assertEqual("Moves 3", page.inner_text("#moves"))
        self.assertEqual("Solved 2", page.inner_text("#solved"))
        page.click("#hist summary")
        self.assertIn("3 by 3", page.inner_text("#histBody"))
        page.locator("#board button").first.click()
        self.assertEqual([1, 7, 12, 0], self.stored()["game"]["log"])

    def test_reload_keeps_the_puzzle(self):
        page = self.dice("#lights/5/omnevum-1")
        page.reload()
        page.wait_for_selector("#board button")
        self.assertTrue(page.url.endswith("#lights/5/omnevum-1"), page.url)
        self.assertEqual(FROZEN[0][3], self.board(page, "lights"))
        self.assertIn("omnevum-1", page.title())
        self.assertIn("DiceDigest", page.title())

    def test_older_links(self):
        for fragment in ("#daily", "#daily/dials", "#puzzle/5/omnevum-1", "#puzzles"):
            page = self.dice(fragment)
            page.wait_for_selector("#board button")
            self.page.goto("about:blank")
        self.assertEqual([], self.errors)

    def test_old_backup_restores(self):
        page = self.dice("#puzzles")
        page.on("dialog", lambda d: d.accept())
        page.set_input_files("#importFile", self.upload(BACKUP))
        page.wait_for_function("() => document.querySelector('#msg').textContent === 'Backup restored.'")
        self.assertEqual("Moves 3", page.inner_text("#moves"))
        with page.expect_download() as download:
            page.click("#export")
        self.assertEqual("slysolve-backup.json", download.value.suggested_filename)
        self.assertEqual(BACKUP, json.loads(download.value.path().read_text("utf-8")))

    def test_both_pages_open_keep_each_others_wins(self):  # one saved record, two live pages
        other = {"family": "lights", "seed": "other-tab", "size": 3, "moves": 4, "at": 5}
        for address in (HOST + "/#lights/5/omnevum-1", OLD + "/#lights/5/omnevum-1"):
            page = self.open(address)
            page.wait_for_selector("#board button")
            page.evaluate("([k, r]) => localStorage.setItem(k, JSON.stringify({schema: 2, rulesVersion: 0, game: null,"
                          " solved: [r], dailies: ['2026-01-02']}))", [KEY, other])
            page.locator("#board button").first.click()
            self.assertEqual([other], self.stored()["solved"], address)
            self.assertEqual(["2026-01-02"], self.stored()["dailies"], address)
            self.page.evaluate("() => localStorage.clear()")
            self.page.goto("about:blank")

    def test_restore_replaces_rather_than_merges(self):
        page = self.dice("#puzzles")
        page.evaluate("([k]) => localStorage.setItem(k, JSON.stringify({schema: 2, rulesVersion: 0, game: null,"
                      " solved: [{family: 'lights', seed: 'gone', size: 3, moves: 4, at: 5}], dailies: []}))", [KEY])
        page.on("dialog", lambda d: d.accept())
        page.set_input_files("#importFile", self.upload(BACKUP))
        page.wait_for_function("() => document.querySelector('#msg').textContent === 'Backup restored.'")
        self.assertEqual(BACKUP["solved"], self.stored()["solved"])

    def upload(self, data):
        return {"name": "slysolve-backup.json", "mimeType": "application/json", "buffer": json.dumps(data).encode("utf-8")}

    def test_shelf_file_unchanged(self):
        self.seed(BACKUP)
        page = self.dice("#help")
        with page.expect_download() as download:
            page.get_by_role("button", name="Export").first.click()
        data = json.loads(download.value.path().read_text("utf-8"))["data"]
        self.assertEqual({"codex_save_v7", "dicedigest.playlog.v1"}, set(data))

    def test_bad_link_is_harmless(self):
        page = self.dice("#lights/999/x")
        page.wait_for_selector("#board button")
        self.assertIn("not found", page.inner_text("#msg"))
        self.assertEqual([], self.errors)

    def test_in_and_out_of_the_puzzles(self):
        page = self.dice()
        page.get_by_role("button", name="SlySolve puzzles").click()
        page.wait_for_selector("#board button")
        page.click("#new")
        self.assertIn("#lights/", page.url)
        page.get_by_role("button", name="Back").first.click()
        page.wait_for_selector("#q")
        page.go_back()
        page.wait_for_selector("#board button")
        self.assertEqual([], self.errors)

    def test_guides_unaffected(self):
        page = self.dice("#game/catan")
        self.assertEqual(0, page.locator("#board").count())
        self.assertIn("DiceDigest", page.title())

    def test_today_looks_like_the_other_days(self):
        page = self.dice("#puzzles")
        heights = page.eval_on_selector_all("#month li", "days => [...new Set(days.map(d => Math.round(d.offsetHeight)))]")
        self.assertEqual(1, len(heights), heights)

    def test_phone_width(self):
        self.page.set_viewport_size({"width": 360, "height": 740})
        page = self.dice("#lights/7/x")
        page.wait_for_selector("#board button")
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 360)


if __name__ == "__main__":
    unittest.main()
