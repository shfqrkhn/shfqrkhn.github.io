"""B1: one proposed Library recipe record, its typed relations and what the validator refuses."""
from pathlib import Path
import re
import json
import copy
import gzip
import unittest

from builder import catalogue

RECORDS = [(r, folder) for r, folder in catalogue.records() if r["kind"] == "recipe"]


class Catalogue(unittest.TestCase):
    def test_the_real_record_is_valid(self):
        self.assertEqual([r["id"] for r, _ in RECORDS], ["eggspress-egg-salad", "quick-toast"])
        self.assertEqual(catalogue.problems(RECORDS), [])
        ingredients = catalogue.payload(RECORDS[0][0])["ingredients"]
        self.assertEqual(ingredients[0]["id"], "eggs")

    def broken(self, change):
        records = copy.deepcopy(RECORDS)
        change(records[0][0], records)
        return catalogue.problems(records)

    def test_refused(self):
        def attach(path):
            return lambda r, a: r.update(assets=[path])

        def amount(value, **more):
            return lambda r, a: r.update(quantities=[dict({"id": "x", "amt": value, "unit": "cup"}, **more)])

        cases = {
            "script attachment": attach("run.js"),
            "html attachment": attach("page.html"),
            "attachment outside": attach("../../../builder/registry.json"),
            "remote attachment": attach("https://example.com/a.png"),
            "absolute attachment": attach("C:/a.png"),
            "absent attachment": attach("nothing.png"),
            "no rights": lambda r, a: r.pop("rights"),
            "unknown rights": lambda r, a: r["rights"].update(basis="RIGHTS_UNKNOWN"),
            "no attribution": lambda r, a: r.update(attribution=""),
            "broken reference": lambda r, a: r.update(relations=[{"verb": "uses", "id": "nothing"}]),
            "unknown verb": lambda r, a: r.update(relations=[{"verb": "likes", "id": "spoonspool-recipes"}]),
            "points at itself": lambda r, a: r.update(relations=[{"verb": "requires", "id": r["id"]}]),
            "duplicate slug": lambda r, a: a.append(copy.deepcopy(a[0])),
            "unsafe slug": lambda r, a: r.update(id="Egg Salad"),
            "broken payload": lambda r, a: r.update(payload={"source": r["payload"]["source"], "block": "recipe-content", "id": "gone"}),
            "payload outside": lambda r, a: r["payload"].update(source="../x.html"),
            "negative amount": amount("-1"),
            "zero amount": amount("0"),
            "zero denominator": amount("1/0"),
            "words as amount": amount("some"),
            "backwards range": amount("3-2"),
            "amount without unit": amount("1", unit=""),
            "amount to taste": amount("1", kind="taste"),
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.assertNotEqual(self.broken(change), [])


class Method(unittest.TestCase):
    def test_the_fixturefortune_table_holds_every_match_the_app_carries(self):
        """The app's own data block is the source; this pack is what stays when the page goes."""
        text = next((Path(__file__).resolve().parents[1] / "sources" / "apps").glob("APPS-GAME-FixtureFortune-v*.html")).read_text(encoding="utf-8")
        start = text.index('id="fifa-content">') + len('id="fifa-content">')
        data = json.loads(text[start:text.index("</script>", start)])["content"]
        record = next(r for r, _ in catalogue.records() if r["id"] == "world-cup-2026-results")
        table = json.loads(gzip.decompress((Path(__file__).resolve().parents[1] / "sources" / "library" / "table"
                                            / record["id"] / record["payload"]["file"]).read_bytes()))
        rows = [dict(zip([c["id"] for c in table["columns"]], row)) for row in table["rows"]]
        self.assertEqual([r["match"] for r in rows], list(range(1, 105)))
        self.assertEqual(len({r[side] for r in rows for side in ("home", "away")}), 48)
        names = {t["id"]: t["name"] for t in data["teams"]}
        for m, row in zip(sorted(data["matches"] + data["knockout"], key=lambda m: m["no"]), rows):
            self.assertEqual((row["home"], row["away"], row["score"], row["date"], row["venue"]),
                             (names[m["teamAId"]], names[m["teamBId"]], "%d-%d" % (m["scoreA"], m["scoreB"]),
                              m["date"][:10], m["venue"]))
            self.assertEqual(row["winner"], names.get(m.get("winnerId"), ""))

    def test_the_proofpointers_pack_holds_the_five_steps_intelinsight_teaches(self):
        root = Path(__file__).resolve().parents[1] / "sources"
        app = next((root / "apps").glob("APPS-TOOL-IntelInsight-v*.html")).read_text(encoding="utf-8")
        academy = app[app.index("Method in five steps"):app.index("References to read")]
        steps = re.findall(r"<li>(.*?)</li>", academy)
        pack = json.loads((root / "library" / "guide" / "proof-pointers" / "proof-pointers.json").read_text(encoding="utf-8"))
        self.assertEqual(len(steps), 5)
        self.assertEqual([s["text"] for s in pack["sections"]], steps)


if __name__ == "__main__":
    unittest.main()
