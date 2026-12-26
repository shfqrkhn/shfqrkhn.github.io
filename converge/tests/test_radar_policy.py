"""Offline regression oracles for the shared RepoRadar intake policy."""
import datetime
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from radar_policy import (RUNTIME, REFERENCE, license_label, query_policy,
                          repo_passes_filters, search_query)


def example(**changes):
    repo = dict(full_name="ExampleOrg/example-tool", private=False, archived=False,
                stargazers_count=100, pushed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                license={"spdx_id": "MIT"})
    repo.update(changes)
    return repo


class RadarPolicyTests(unittest.TestCase):
    def test_common_filter(self):
        cfg = {"min_stars": 50}
        self.assertTrue(repo_passes_filters(example(), cfg, {}, set()))
        for repo in (example(private=True), example(private=None), example(archived=True),
                     example(archived=None), example(stargazers_count=49),
                     example(stargazers_count="100"), example(pushed_at="2000-01-01T00:00:00Z"),
                     example(pushed_at="bad"), example(full_name="org/project/more"),
                     example(license={"spdx_id": "GPL-3.0"}),
                     example(license={"spdx_id": "MPL-2.0"}), example(license=None),
                     example(license="MIT")):
            with self.subTest(repo=repo):
                self.assertFalse(repo_passes_filters(repo, cfg, {}, set()))
        self.assertFalse(repo_passes_filters(example(), cfg, {"exampleorg/example-tool": {}}, set()))
        self.assertFalse(repo_passes_filters(example(), cfg, {}, {"exampleorg/example-tool"}))

    def test_reference_role_and_low_star_override(self):
        global_cfg = {"min_stars": 500}
        query = {"q": "topic:e-paper", "min_stars": 25, "lead_role": REFERENCE}
        policy = query_policy(global_cfg, query)
        repo = example(stargazers_count=25, license={"spdx_id": "NOASSERTION"})
        self.assertTrue(repo_passes_filters(repo, policy, {}, set()))
        self.assertFalse(repo_passes_filters(repo, global_cfg, {}, set()))
        self.assertFalse(repo_passes_filters(dict(repo, private=True), policy, {}, set()))
        self.assertEqual(global_cfg, {"min_stars": 500})
        self.assertIn("stars:>=25", search_query(query, policy))
        self.assertIn("is:public", search_query(query, policy))
        self.assertEqual(query_policy(global_cfg, {"q": "topic:pwa"})["lead_role"], RUNTIME)

    def test_created_window_narrows_to_new_repositories(self):
        query = {"q": "topic:mcp", "created_days": 90}
        since = (datetime.date.today() - datetime.timedelta(days=90)).isoformat()
        self.assertIn("created:>" + since, search_query(query, query_policy({"min_stars": 100}, query)))
        self.assertNotIn("created:", search_query({"q": "topic:mcp"}, query_policy({"min_stars": 100}, {})))

    def test_bad_policy_fails_closed(self):
        for q in ({"min_stars": -1}, {"min_stars": True}, {"lead_role": "adopt"}):
            with self.subTest(q=q):
                with self.assertRaises(ValueError):
                    query_policy({"min_stars": 500}, q)
        self.assertFalse(repo_passes_filters(example(), {"lead_role": "adopt"}, {}, set()))
        self.assertEqual(license_label(example(license={"spdx_id": "MIT\nprivate"})), "NONE")


if __name__ == "__main__":
    unittest.main()
