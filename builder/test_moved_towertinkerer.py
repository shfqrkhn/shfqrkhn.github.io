"""The old TowerTinkerer workstation page is now a Library guide and a parts table; nothing is lost.

The old data is frozen in fixtures/towertinkerer.json, so this stays true after the page is gone.
"""
import json
import sys
import unittest
from pathlib import Path

OM = Path(__file__).resolve().parent
sys.path.insert(0, str(OM))
import catalogue  # noqa: E402
import moved  # noqa: E402
from test_app_defects import Browser  # noqa: E402

FIXTURE = json.loads((OM / "fixtures" / "towertinkerer.json").read_text(encoding="utf-8"))
PAGE = "guides/towertinkerer-pc-workstation-guide"
ALIASES = ["guides/buildboss-workstation"]
GUIDE, TABLE = "library/guides/pc-workstation", "library/tables/pc-workstation-parts"
SECTIONS = {"thesis", "xeon", "gpu", "storage", "cooling", "power", "myths", "action-plan", "resources"}


def load(kind, item):
    folder = catalogue.LIBRARY / kind / item
    record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
    return record, catalogue.pack_data(record, folder)


class Packs(unittest.TestCase):
    def test_guide_complete(self):
        record, data = load("guide", "pc-workstation")
        ids = {s["id"] for s in data["sections"]}
        self.assertLessEqual(SECTIONS, ids)
        said = "\n".join(s["title"] + "\n" + s["text"] for s in data["sections"])
        for block in ("thesis", "outcome", "xeon", "gpu", "storage", "cooling", "myths", "plan"):
            for line in FIXTURE["blocks"][block]:
                self.assertIn(line, said, block)
        self.assertEqual({l["href"] for l in FIXTURE["links"]}, {s["href"] for s in data["sources"]})
        self.assertIn(FIXTURE["asOf"], said)
        for part in ("1090 W", "84%", "1400 W", "80%"):  # the old power-supply check, as one worked sum
            self.assertIn(part, said)

    def test_parts_match_old_page(self):
        _, data = load("table", "pc-workstation-parts")
        ids = [c["id"] for c in data["columns"]]
        rows = {r["part"]: r for r in (dict(zip(ids, row)) for row in data["rows"])}
        self.assertEqual(len(FIXTURE["parts"]), len(rows))
        for old in FIXTURE["parts"]:
            row = rows[old["name"]]
            self.assertEqual((old["qty"], old["max"], old["price"], FIXTURE["asOf"]),
                             (row["qty"], row["max"], row["price"], row["priced"]), old["name"])
            self.assertEqual(old["note"] or None, row["note"], old["name"])

    def test_old_links(self):
        entry = moved.load()[PAGE]
        self.assertEqual("towertinkerer-pc-workstation-guide", entry["id"])
        self.assertEqual("course-library", entry["pin"])
        self.assertEqual(ALIASES, entry["aliases"])
        self.assertEqual(GUIDE, entry["to"])
        _, data = load("guide", "pc-workstation")
        anchors = {s["id"] for s in data["sections"]}
        for old in FIXTURE["routes"]:
            family, slug = old.split("/", 1)
            path, _, anchor = entry["hash"][slug].partition("#")
            if family == "part" or slug == "component-selector-cost-estimator":
                self.assertEqual(TABLE, path, old)
            else:
                self.assertEqual(GUIDE, path, old)
                self.assertIn(anchor, anchors, old)
        self.assertEqual(GUIDE + "#resources", entry["hash"]["sources"])  # the old page's plain #sources anchor
        forwards = moved.forwards({PAGE: entry}, set())
        for old in [PAGE] + ALIASES:
            self.assertEqual(GUIDE, forwards[old]["to"])


class Cost(Browser):
    def opened(self):
        self.open(TABLE + "/")
        self.page.wait_for_selector("#table tbody tr.row input")

    def field(self, part, column):
        return self.page.locator('#table input[data-col="%s"][data-row="%s"]' % (column, part))

    def totals(self):
        return tuple(int(self.page.inner_text('[data-total="%s"]' % k).replace(",", "").split()[-1])
                     for k in ("starter", "final"))

    def test_cost_total(self):
        names = {p["id"]: p["name"] for p in FIXTURE["parts"]}
        for case in FIXTURE["totals"]:
            self.opened()
            for part, quantity in case["set"].items():
                self.field(names[part], "qty").fill(str(quantity))
            self.assertEqual((case["starter"], case["final"]), self.totals(), case["set"])
        self.assertEqual([], self.errors)

    def test_edits_bounds_and_phone_width(self):
        self.page.set_viewport_size({"width": 360, "height": 740})
        self.opened()
        cpu = FIXTURE["parts"][0]["name"]
        self.field(cpu, "price").fill("100")
        self.assertEqual((5790, 7320), self.totals())
        self.field(cpu, "qty").fill("99")  # over the maximum counts as the maximum
        self.assertEqual((5790, 7320), self.totals())
        self.field(cpu, "price").fill("-1")
        self.assertIn("Check prices", self.page.inner_text("#totals"))
        self.field(cpu, "price").fill("")
        self.assertIn("Check prices", self.page.inner_text("#totals"))
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360)
        self.assertEqual([], self.errors)


if __name__ == "__main__":
    unittest.main()
