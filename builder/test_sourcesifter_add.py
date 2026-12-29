"""The catalogue update workflow: entry wording, screening and facts, without the network."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "converge"))
import sourcesifter_add as s  # noqa: E402

PAGE_DATA = {"repositories": [{"slug": "Old/Listed"}],
             "taxonomy": {"primary_domains": [{"name": "D", "topics": [{"name": "T"}]}]}}


def entry(slug, **more):
    return {"slug": slug, "name": slug, "domain": "D", "topic": "T", "stream": "build",
            "family": "f", "why": "Does a thing.", "tradeoff": "MIT.", **more}


def repo(name, **more):
    return {"full_name": name, "license": {"spdx_id": "MIT"}, "description": "d", "stargazers_count": 1,
            "pushed_at": "2026-01-01T00:00:00Z", "archived": False, "private": False, **more}


class Wording(unittest.TestCase):
    def test_reasons_for_searching_are_rewritten(self):
        self.assertEqual(s.neutral("GPL-3.0; idea only for MIT apps."),
                         "GPL-3.0; copyleft, so reusing its code carries that licence.")
        self.assertEqual(s.neutral("AGPL-3.0; idea only."), "AGPL-3.0; copyleft, so reusing its code carries that licence.")
        self.assertEqual(s.neutral("MIT; under the 14-day adoption window."), "MIT; very new.")
        self.assertEqual(s.neutral("Weak by its own and our tests."), "Weak by its own tests.")
        self.assertEqual(s.neutral("MIT; previously queued skip is stale."), "MIT.")


class Descriptions(unittest.TestCase):
    def test_a_sentence_the_privacy_gate_refuses_is_left_out(self):
        self.assertEqual(s.public_summary("Print sheets.  Created " "by Some Person Name."), "Print sheets.")
        self.assertEqual(s.public_summary("A gallery. By @somebody."), "A gallery.")
        self.assertEqual(s.public_summary("Plain notes app."), "Plain notes app.")


class Screening(unittest.TestCase):
    def screen(self, entries, facts):
        return s.screen(entries, PAGE_DATA, facts)

    def test_only_usable_repositories_pass_and_every_other_is_named(self):
        entries = [entry("a/ok"), entry("a/gone"), entry("a/old"), entry("a/private"), entry("a/moved"),
                   entry("a/ok2", stream="ebook"), entry("A/OK"), entry("a/where", topic="nowhere"),
                   entry("a/said", why="We queued this for our app.")]
        facts = {"a/ok": repo("a/ok"), "a/gone": None, "a/old": repo("a/old", archived=True),
                 "a/private": repo("a/private", private=True), "a/moved": repo("old/listed"),
                 "a/ok2": repo("a/ok2"), "a/where": repo("a/where"), "a/said": repo("a/said")}
        ok, rejected = self.screen(entries, facts)
        self.assertEqual([e["slug"] for e in ok], ["a/ok", "a/ok2"])
        self.assertEqual(ok[1]["stream"], "explore")
        self.assertEqual(rejected, {"a/gone": "unavailable", "a/old": "archived", "a/private": "private",
                                    "a/moved": "listed", "A/OK": "duplicate", "a/where": "taxonomy",
                                    "a/said": "wording"})


class Facts(unittest.TestCase):
    def test_one_query_covers_a_batch_and_missing_ones_are_none(self):
        asked = []

        def run(query):
            asked.append(query)
            return {"r0": {"nameWithOwner": "New/Name", "isArchived": False, "isPrivate": False, "isDisabled": False,
                           "licenseInfo": None, "description": None, "stargazerCount": 3,
                           "pushedAt": "2026-02-02T00:00:00Z"}, "r1": None}

        got = s.facts(["a/b", "c/d"], run=run)
        self.assertEqual(len(asked), 1)
        self.assertEqual(got["c/d"], None)
        self.assertEqual(got["a/b"]["full_name"], "New/Name")
        self.assertEqual(got["a/b"]["stargazers_count"], 3)
        self.assertEqual(got["a/b"]["license"], None)

    def test_a_slug_that_is_not_owner_and_name_is_never_sent(self):
        got = s.facts(['a/b") { x } #', "plain"], run=lambda q: self.fail("sent " + q))
        self.assertEqual(list(got.values()), [None, None])

    def test_only_a_listed_repository_github_calls_archived_is_marked(self):
        rows = [{"slug": "A/Old", "assessment": {"github_archived_snapshot": False}},
                {"slug": "a/live", "assessment": {"github_archived_snapshot": False}}]
        data = {"repositories": rows, "artifact_version": "1.0.0",
                "release_manifest": {"change_log": []}, "curation": {}}
        page = ('<meta name="catalogue-version" content="1.0.0">'
                '<meta name="catalogue-parent-version" content="0.9.0">'
                '<title>SourceSifter GitHub Catalogue v1.0.0</title><div class="topmeta"><span>v1.0.0 x</span>'
                "</div>RESOURCE CATALOGUE v1.0.0<script>if(d.artifact_version!=='1.0.0')x()</script>"
                '<script id="omniData" type="application/json">%s</script>' % s.dump(data))
        facts = {"a/old": repo("a/old", archived=True), "a/live": repo("a/live"), "a/absent": None}
        out, marked = s.mark_archived(page, ["a/old", "a/live", "a/absent"], "1.0.1", "2026-12-28", facts.get)
        self.assertEqual(marked, ["A/Old"])
        got = s.json.loads(s.DATA.search(out).group(2))
        self.assertEqual([r["assessment"]["github_archived_snapshot"] for r in got["repositories"]], [True, False])
        self.assertEqual((got["artifact_version"], got["parent_artifact_version"]), ("1.0.1", "1.0.0"))
        self.assertEqual(got["release_manifest"]["change_log"][0]["change"],
                         "Mark 1 repository archived on GitHub: A/Old.")
        self.assertIn("artifact_version!=='1.0.1'", out)
        self.assertIn("RESOURCE CATALOGUE v1.0.1", out)


if __name__ == "__main__":
    unittest.main()
