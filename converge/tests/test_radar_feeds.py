"""Tests for feed and README index helpers (fixtures only; no live network)."""
import os
import sys
import unittest

CONV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if CONV not in sys.path:
    sys.path.insert(0, CONV)
import radar_feeds


class RadarFeedTests(unittest.TestCase):
    def test_atom_fixture_extracts_github_only(self):
        fix = os.path.join(os.path.dirname(__file__), "fixtures", "sample_feed.atom")
        with open(fix, "rb") as fh:
            data = fh.read()
        texts = radar_feeds.texts_from_rss_or_atom(data)
        ids = []
        seen = set()
        for t in texts:
            for rid in radar_feeds.radar_reddit.extract_github_repo_ids(t):
                if rid not in seen:
                    seen.add(rid)
                    ids.append(rid)
        self.assertEqual(sorted(ids), ["oss-example/demo-tool", "validorg/valid-repo"])


if __name__ == "__main__":
    unittest.main()