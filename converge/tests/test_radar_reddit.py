"""Tests for Reddit-sourced SourceSifter leads (fixture only; no live Reddit)."""
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys

if CONV not in sys.path:
    sys.path.insert(0, CONV)
import radar_reddit
import radar_refresh


class RadarRedditTests(unittest.TestCase):
    def test_extract_strict_github_hosts(self):
        text = (
            "https://github.com/good/tool "
            "https://github.com.evil.com/bad/thing "
            "https://evil.com/github.com/fake/repo "
            "https://www.github.com/AnotherOne/ok-repo"
        )
        got = radar_reddit.extract_github_repo_ids(text)
        self.assertIn("good/tool", got)
        self.assertIn("anotherone/ok-repo", got)
        self.assertFalse(any("evil" in x for x in got))

    def test_fixture_json_never_needs_title_field(self):
        fix = os.path.join(os.path.dirname(__file__), "fixtures", "reddit_new.json")
        with open(fix, encoding="utf-8") as fh:
            payload = json.load(fh)
        ids = []
        for t in radar_reddit.reddit_post_urls_from_json(payload):
            ids.extend(radar_reddit.extract_github_repo_ids(t))
        self.assertEqual(sorted(ids), ["oss-example/demo-tool", "validorg/valid-repo"])
        self.assertNotIn("untrusted_user", json.dumps(ids))
        self.assertNotIn("IGNORE", json.dumps(ids))

    def test_repo_passes_filters(self):
        cfg = {"min_stars": 100}
        known = {"already/there": {}}
        seen = set()
        repo = {
            "full_name": "new/proj",
            "archived": False,
            "stargazers_count": 500,
            "pushed_at": "2026-11-01T00:00:00Z",
            "license": {"spdx_id": "MIT"},
        }
        self.assertTrue(radar_refresh.repo_passes_filters(repo, cfg, known, seen))
        repo["license"] = {"spdx_id": "GPL-3.0-only"}
        self.assertFalse(radar_refresh.repo_passes_filters(repo, cfg, known, seen))

    def test_subreddit_slug(self):
        self.assertEqual(radar_reddit.subreddit_slug({"name": "BestGitHubRepos"}), "BestGitHubRepos")
        self.assertEqual(
            radar_reddit.subreddit_slug({"url": "https://www.reddit.com/r/sideprojects/"}),
            "sideprojects",
        )


if __name__ == "__main__":
    unittest.main()