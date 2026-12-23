"""Repositories the owner asked to have catalogued are listed in the current SourceSifter page."""
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASKED = ["sickn33/agentic-awesome-skills", "4ian/gdevelop", "BruceDevices/firmware",
         "ForeactLabs/OpenExecutive", "seemoo-lab/openhaystack"]


class RequestedRepos(unittest.TestCase):
    def test_every_requested_repository_is_listed(self):
        pages = sorted((ROOT / "sources/method").glob("TECH-AINT-GH-SourceSifter-v*.html"))
        self.assertEqual(len(pages), 1, "one current catalogue page")
        page = pages[0].read_text(encoding="utf-8")
        data = json.loads(re.search(r'<script id="omniData" type="application/json">(.*?)</script>', page, re.S).group(1))
        have = {r["slug"].lower() for r in data["repositories"]}
        self.assertEqual([s for s in ASKED if s.lower() not in have], [])
        self.assertIn(data["artifact_version"], pages[0].name)
        self.assertEqual(data["counts"]["unique_repositories"], len(data["repositories"]))


if __name__ == "__main__":
    unittest.main()
