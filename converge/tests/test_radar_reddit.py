"""Tests for Reddit-sourced RepoRadar leads (fixture only; no live Reddit)."""
import datetime
import json
import os
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys

if CONV not in sys.path:
    sys.path.insert(0, CONV)
import radar_reddit
import radar_refresh
from test_radar_policy import RadarPolicyTests


class RadarRedditTests(unittest.TestCase):
    def test_show_hn_returns_only_repository_ids(self):
        payload = json.dumps({"hits": [
            {"title": "UNTRUSTED TITLE", "author": "someone", "url": "https://github.com/Good/Tool"},
            {"url": "https://github.com.evil.com/bad/thing"},
            {"url": None, "story_text": "see https://github.com/other/repo"}]}).encode()
        with patch.object(radar_reddit, "_http_get", return_value=(payload, None)):
            self.assertEqual(radar_reddit.fetch_show_hn_repo_ids(), (["good/tool", "other/repo"], None))
        with patch.object(radar_reddit, "_http_get", return_value=(b"<html>", None)):
            self.assertEqual(radar_reddit.fetch_show_hn_repo_ids(), ([], "invalid JSON"))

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
            "private": False,
            "stargazers_count": 500,
            "pushed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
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



class RadarEntryPointTests(unittest.TestCase):
    def test_shared_search_policy(self):
        import contextlib
        import io
        from pathlib import Path
        import tempfile
        from unittest.mock import patch
        import scout_cycle

        repo = {"full_name": "exampleorg/good-tool", "private": False,
                "archived": False, "stargazers_count": 30,
                "pushed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "license": {"spdx_id": "MIT"}, "description": "UNTRUSTED DESCRIPTION"}
        candidates = [repo, dict(repo, full_name="ExampleOrg/GOOD-tool"),
                      dict(repo, full_name="exampleorg/private-tool", private=True),
                      dict(repo, full_name="exampleorg/archived-tool", archived=True),
                      dict(repo, full_name="exampleorg/old-tool", pushed_at="2000-01-01T00:00:00Z"),
                      dict(repo, full_name="exampleorg/gpl-tool", license={"spdx_id": "GPL-3.0"}),
                      dict(repo, full_name="exampleorg/known-tool")]
        cfg = {"min_stars": 500, "per_query": 8, "max_calls": 120, "community_sources": [],
               "queries": [{"name": "embedded test", "q": "topic:esp32", "min_stars": 25}]}

        def get(path):
            self.assertTrue(path.startswith("/search/repositories?"))
            from urllib.parse import parse_qs, urlsplit
            query = parse_qs(urlsplit(path).query)["q"][0]
            self.assertIn("stars:>=25", query)
            self.assertIn("is:public", query)
            return {"items": candidates}

        def check(report):
            self.assertEqual(report.lower().count("exampleorg/good-tool"), 1)
            self.assertIn("runtime-candidate", report)
            for bad in ("private-tool", "archived-tool", "old-tool", "gpl-tool",
                        "known-tool", "UNTRUSTED DESCRIPTION"):
                self.assertNotIn(bad, report)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "converge").mkdir()
            (root / "converge" / "radar-queries.json").write_text(json.dumps(cfg), encoding="utf-8")
            (root / "converge" / "reporadar-ledger.json").write_text(json.dumps({"entries": [
                {"id": "exampleorg/known-tool", "disposition": "reject"}]}), encoding="utf-8")
            with patch("urllib.request.urlopen", side_effect=AssertionError("network not allowed")), \
                 patch.object(radar_refresh, "ROOT", tmp), patch.object(radar_refresh, "get", get), \
                 patch.object(radar_refresh, "calls", {"ok": 1, "fail": 0}), \
                 patch.object(sys, "argv", ["radar_refresh.py"]), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(radar_refresh.main(), 0)
                check((root / "converge" / "receipts" / "radar-report.md").read_text(encoding="utf-8"))
            with patch.object(scout_cycle, "ROOT", tmp), patch.object(scout_cycle, "get", get), \
                 patch.object(scout_cycle, "calls", {"ok": 1, "fail": 0}):
                check("\n".join(scout_cycle.sample_leads()))
                cfg["queries"][0]["lead_role"] = "reference-only"
                (root / "converge" / "radar-queries.json").write_text(json.dumps(cfg), encoding="utf-8")
                report = "\n".join(scout_cycle.sample_leads())
                self.assertIn("exampleorg/gpl-tool", report)
                self.assertIn("reference-only", report)
                self.assertNotIn("private-tool", report)


if __name__ == "__main__":
    unittest.main()