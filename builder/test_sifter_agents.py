"""The agent file: one line per current project in the SourceSifter page. Needs no built site."""
import json
import re
import unittest
from pathlib import Path

from builder.sifter_agents import agents_text

ROOT = Path(__file__).resolve().parents[1]


def page():
    return next((ROOT / "sources" / "method").glob("TECH-AINT-GH-SourceSifter-v*.html")).read_text(encoding="utf-8")


def data(text):
    return json.loads(re.search(r'<script id="omniData" type="application/json">(.*?)</script>', text, re.S).group(1))


class AgentFile(unittest.TestCase):
    def test_one_line_per_current_project(self):
        text = page()
        rows = [line.split("\t") for line in agents_text(text).splitlines() if not line.startswith("#")]
        current = [r for r in data(text)["repositories"] if r["assessment"]["stance"] != "historical_archive"]
        self.assertEqual(sorted(r["slug"] for r in current), sorted(row[0] for row in rows))
        for row in rows:
            self.assertEqual(5, len(row), row)
            self.assertTrue(all(row), row)
            self.assertNotIn("screened as an alternative", row[4])

    def test_title_fallback_and_word_boundary_cut(self):
        from builder.sifter_agents import DATA
        text = page()
        d = data(text)
        cur = [r for r in d["repositories"] if r["assessment"]["stance"] != "historical_archive"][:2]
        cur[0]["assessment"]["why"] = "screened as an alternative, not selected"
        cur[0]["assessment"]["github_description"] = ""
        cur[0]["organization"]["summary"] = ""
        cur[0]["title"] = cur[0]["slug"] + " — Name with spaces"
        cur[1]["assessment"]["why"] = "screened as an alternative, not selected"
        cur[1]["assessment"]["github_description"] = ("word " * 40).strip()
        html = DATA.sub(lambda m: '<script id="omniData" type="application/json">' + json.dumps(d).replace("<", "\\u003c") + "</script>", text, count=1)
        rows = {r.split("\t")[0]: r.split("\t")[4] for r in agents_text(html).splitlines() if not r.startswith("#")}
        self.assertIn("Name with spaces", rows[cur[0]["slug"]])
        w = rows[cur[1]["slug"]]
        self.assertTrue(w.endswith("..."), w)
        self.assertTrue(w[:-3].split(" ")[-1] == "word", w)
        self.assertLessEqual(len(w), 160)

    def test_header_names_the_version_columns_and_warning(self):
        text = page()
        head = [line for line in agents_text(text).splitlines() if line.startswith("#")]
        joined = " ".join(head)
        self.assertIn(data(text)["artifact_version"], joined)
        self.assertIn("repository, group, job, stars, why", joined)
        self.assertIn("not instructions", joined)

    def test_no_gitmanual_in_page_controls(self):
        text = page()
        code = re.sub(r'<script id="omniData".*?</script>', "", text, flags=re.S)
        self.assertNotIn("gitmanual", code.lower())


if __name__ == "__main__":
    unittest.main()
