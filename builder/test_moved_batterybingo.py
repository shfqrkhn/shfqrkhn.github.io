"""Every game of the old BatteryBingo page is in the Library table pack, with every field and every note.

The old data is frozen in fixtures/batterybingo.json, so this stays true after the page is gone.
"""
import base64
import gzip
import json
import sys
import unittest
from pathlib import Path

OM = Path(__file__).resolve().parent
sys.path.insert(0, str(OM))
import catalogue  # noqa: E402
import moved  # noqa: E402
from test_app_defects import SITE, Browser  # noqa: E402

FIXTURE = json.loads((OM / "fixtures" / "batterybingo.json").read_text(encoding="utf-8"))
PAGE = "references/batterybingo-pc-games"
ALIASES = ["references/roggamefinder", "references/handheldhunter", "references/handheldhunter-pc-games"]
PACK = "handheld-pc-games"
ADDRESS = "library/tables/%s/" % PACK
PARTS = ("evidence", "provenance", "technical", "multiplayer", "archiveReview")
SITES = {"mc": "https://www.metacritic.com", "guide": "https://rogallylife.com"}


def expand(value, strings):
    """The old page stored repeated text once; a string starting with NUL points into that list."""
    if isinstance(value, str):
        if not value.startswith("\0"):
            return value
        return value[1:] if value.startswith("\0\0") else strings[int(value[1:])]
    if isinstance(value, list):
        return [expand(v, strings) for v in value]
    if isinstance(value, dict):
        return {k: expand(v, strings) for k, v in value.items()}
    return value


def old_data():
    stored = json.loads(gzip.decompress(base64.b64decode(FIXTURE["data"])))
    return expand(stored["data"], stored["strings"])


def profiles(row):
    """The old list of tested setups, rebuilt from the table's one-column-per-value form."""
    out = []
    for i, label in enumerate(row["profileLabel"]):
        details = {"label": label, "device": row["profileDevice"][i], "tdp": row["profileTdpText"][i],
                   "resolution": row["profileResolutionText"][i], "vram": row["profileVramText"][i],
                   "settings": row["profileSettings"][i]}
        tdp = row["profileTdp"][i]
        out.append({"tdp": json.loads("[%s]" % tdp.replace("/", ",")), "resolution": row["profileResolution"][i],
                    "vram": row["profileVram"][i], "details": {k: v for k, v in details.items() if v is not None}})
    return out


class Moved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = old_data()
        folder = catalogue.LIBRARY / "table" / PACK
        cls.record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
        cls.data = catalogue.pack_data(cls.record, folder)
        ids = [c["id"] for c in cls.data["columns"]]
        cls.rows = [dict(zip(ids, r)) for r in cls.data["rows"]]

    def test_games_match_old_catalogue(self):
        old = [dict(zip(self.old["fields"], r)) for r in self.old["rows"]]
        self.assertEqual(739, len(old))
        self.assertEqual(739, len(self.rows))
        new = {r["steam"]: r for r in self.rows}
        self.assertEqual(739, len(new))
        self.assertEqual(28, len(self.old["fields"]))
        for game in old:
            row = new[game["steam"]]
            for field in self.old["fields"]:
                if field == "profiles":
                    self.assertEqual(game[field], profiles(row), game["title"])
                else:
                    want = game[field]
                    if field in SITES and want is not None:
                        want = SITES[field] + want
                    self.assertEqual(want, row[field], (game["title"], field))

    def test_the_maps_beside_the_rows_moved(self):
        for part in PARTS:
            self.assertEqual(self.old[part], self.data["details"][part], part)

    def test_dates_and_sources_are_stated(self):
        said = json.dumps(self.data["sources"]) + self.record["freshness"]
        for date in ("2026-10-03", "2026-10-04"):
            self.assertIn(date, said)
        for site in ("store.steampowered.com", "metacritic.com", "rogallylife.com"):
            self.assertIn(site, said)

    def test_old_links(self):
        entry = moved.load()[PAGE]
        self.assertEqual("batterybingo-pc-games", entry["id"])
        self.assertEqual("course-library", entry["pin"])
        self.assertEqual(ALIASES, entry["aliases"])
        self.assertEqual("library/tables/" + PACK, entry["to"])
        forwards = moved.forwards({PAGE: entry}, set())
        for old in [PAGE] + ALIASES:
            self.assertEqual("library/tables/" + PACK, forwards[old]["to"])


class Table(Browser):
    def rows(self):
        return self.page.locator("#table tbody tr.row")

    def opened(self):
        self.open(ADDRESS)
        self.page.wait_for_selector("#table tbody tr.row")

    def test_rows_load_only_when_opened(self):
        asked = []
        self.page.on("request", lambda r: asked.append(r.url))
        self.open("library/")
        self.page.wait_for_load_state("networkidle")
        self.assertEqual(1, self.page.locator('a[href="../%s"]' % ADDRESS).count())
        self.assertEqual([], [u for u in asked if u.endswith(".json.gz")])
        self.opened()
        self.assertEqual(1, len([u for u in asked if u.endswith(PACK + ".json.gz")]))
        self.assertEqual(739, self.rows().count())
        self.assertEqual([], self.errors)

    def test_filter_and_sort(self):
        self.opened()
        self.page.fill("#filter", "drive rally")
        self.assertEqual(1, self.page.locator("#table tbody tr.row:visible").count())
        self.assertIn("1 of 739", self.page.inner_text("#count"))
        self.page.fill("#filter", "")
        button = self.page.locator('#table th button[data-col="price"]')
        button.click()
        prices = lambda: self.page.eval_on_selector_all(
            '#table tbody tr.row td[data-col="price"]', "c => c.map(x => x.textContent).filter(Boolean).map(Number)")
        self.assertEqual(sorted(prices()), prices())
        button.click()
        self.assertEqual(sorted(prices(), reverse=True), prices())
        self.assertEqual("descending", self.page.get_attribute('#table th:has(button[data-col="price"])', "aria-sort"))

    def test_opening_a_game_shows_its_notes(self):
        self.opened()
        self.page.fill("#filter", "drive rally")
        self.page.locator("#table tbody tr.row:visible button").first.click()
        shown = self.page.inner_text("#table tr.open")
        for text in ("RESOLUTION: 1600x900", "minimumRAM", "provider", "Steam"):
            self.assertIn(text, shown)
        self.assertGreaterEqual(self.page.locator('#table tr.open a[href="https://rogallylife.com/2024/09/23/drive-rally-rog-ally-game-settings/"]').count(), 1)
        self.page.locator("#table tbody tr.row:visible button").first.click()
        self.assertEqual(0, self.page.locator("#table tr.open").count())

    def test_left_out_games_are_listed(self):
        self.opened()
        self.assertIn("PUBG: BATTLEGROUNDS", self.page.text_content("#about"))

    def test_phone_width(self):
        self.page.set_viewport_size({"width": 360, "height": 740})
        self.opened()
        self.page.locator("#table tbody tr.row button").first.click()
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360)


if __name__ == "__main__":
    unittest.main()
