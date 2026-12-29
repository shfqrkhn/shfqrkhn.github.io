"""The catalogue update workflow: entry wording, screening and facts, without the network."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "converge"))
import sourcesifter_add as s  # noqa: E402

PAGE_DATA = {"repositories": [{"slug": "Old/Listed"}],
             "taxonomy": {"primary_domains": [{"name": "D", "topics": [{"name": "T"}]}]}}


def entry(slug, **more):
    return {"slug": slug, "name": slug, "domain": "D", "topic": "T", "stream": "build",
            "family": "f", "cluster": "a job", "why": "Does a thing.", "tradeoff": "MIT.", **more}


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


class ClusterRequired(unittest.TestCase):
    def test_an_entry_that_names_no_cluster_is_left_out(self):
        e = entry("a/ok")
        del e["cluster"]
        self.assertEqual(s.screen([e], PAGE_DATA, {"a/ok": repo("a/ok")})[1], {"a/ok": "cluster"})


class BestOfCluster(unittest.TestCase):
    def row(self, slug, stars, created, cluster="c", stance="conditional_option", archived=False):
        return {"slug": slug, "assessment": {"cluster": cluster, "stance": stance, "github_stars_snapshot": stars,
                                             "github_created_at": created, "github_archived_snapshot": archived}}

    def stances(self, rows):
        s.keep_best(rows, "2026-12-29")
        return {r["slug"]: r["assessment"]["stance"] for r in rows}

    def test_most_stars_wins_and_the_rest_are_archived(self):
        rows = [self.row("a/small", 5, "2015-01-01"), self.row("a/big", 50, "2024-01-01"),
                self.row("b/alone", 1, "2025-01-01", cluster="d")]
        self.assertEqual(self.stances(rows), {"a/small": "historical_archive", "a/big": "conditional_option",
                                              "b/alone": "conditional_option"})
        self.assertEqual(rows[0]["assessment"]["cluster_best"], "a/big")
        self.assertNotIn("cluster_best", rows[1]["assessment"])

    def test_the_older_one_wins_a_tie(self):
        rows = [self.row("a/new", 5, "2024-01-01"), self.row("a/old", 5, "2015-01-01")]
        self.assertEqual(self.stances(rows)["a/new"], "historical_archive")

    def test_a_repo_github_archived_only_wins_alone(self):
        rows = [self.row("a/dead", 500, "2015-01-01", archived=True), self.row("a/live", 5, "2024-01-01")]
        self.assertEqual(self.stances(rows), {"a/dead": "historical_archive", "a/live": "conditional_option"})
        self.assertEqual(self.stances([self.row("a/dead", 500, "2015-01-01", archived=True)]),
                         {"a/dead": "conditional_option"})

    def test_a_stronger_newcomer_replaces_the_keeper_and_can_be_undone(self):
        rows = [self.row("a/keeper", 50, "2020-01-01", stance="priority_pilot")]
        rows.append(self.row("a/newcomer", 90, "2024-01-01"))
        self.assertEqual(self.stances(rows)["a/keeper"], "historical_archive")
        rows[1]["assessment"]["github_stars_snapshot"] = 1
        self.assertEqual(self.stances(rows)["a/keeper"], "priority_pilot")
        self.assertNotIn("stance_before_archive", rows[0]["assessment"])

    def test_a_keeper_archived_before_the_rule_returns_as_an_option(self):
        self.assertEqual(self.stances([self.row("a/only", 2, "2020-01-01", stance="historical_archive")]),
                         {"a/only": "conditional_option"})

    def test_a_row_with_no_star_count_ranks_as_none(self):
        rows = [self.row("a/unknown", None, "2015-01-01"), self.row("a/known", 1, "2024-01-01")]
        self.assertEqual(self.stances(rows)["a/unknown"], "historical_archive")

    def test_a_row_without_a_cluster_is_refused(self):
        with self.assertRaises(ValueError):
            s.keep_best([{"slug": "a/b", "assessment": {"stance": "conditional_option"}}], "2026-12-29")

    def test_one_under_a_year_old_does_not_beat_an_older_one(self):
        rows = [self.row("a/hype", 9000, "2026-08-01"), self.row("a/proven", 50, "2020-01-01")]
        self.assertEqual(self.stances(rows), {"a/hype": "historical_archive", "a/proven": "conditional_option"})
        rows = [self.row("a/hype", 9000, "2026-08-01"), self.row("a/newer", 50, "2026-09-01")]
        self.assertEqual(self.stances(rows)["a/hype"], "conditional_option")

    def test_an_old_archived_entry_with_no_cluster_stays_out(self):
        rows = [{"slug": "a/past", "assessment": {"stance": "historical_archive"}}, self.row("a/now", 1, "2024-01-01")]
        self.assertEqual(self.stances(rows), {"a/past": "historical_archive", "a/now": "conditional_option"})


class AddingKeepsTheBest(unittest.TestCase):
    PAGE = ('<meta name="catalogue-version" content="1.0.0">'
            '<meta name="catalogue-parent-version" content="0.9.0">'
            '<title>SourceSifter GitHub Catalogue v1.0.0</title><div class="topmeta"><span>v1.0.0 x</span>'
            '</div><footer>RESOURCE CATALOGUE v1.0.0</footer>'
            '<script id="omniData" type="application/json">%s</script>')

    def page(self):
        listed = {"slug": "a/kept", "assessment": {
            "cluster": "a job", "stance": "conditional_option", "github_stars_snapshot": 50,
            "github_created_at": "2020-01-01", "github_archived_snapshot": False}}
        return self.PAGE % s.dump({
            "repositories": [listed], "artifact_version": "1.0.0", "release_manifest": {"change_log": []},
            "counts": {"unique_repositories": 1, "researched_additions": 0, "reference_repositories": 0},
            "curation": {"counts": {"conditional_option": 1, "historical_archive": 0}},
            "taxonomy": {"primary_domains": [{"name": "D", "count": 1, "topics": [{"name": "T", "count": 1}]}]}})

    def add(self, stars, created):
        facts = {"a/new": repo("a/new", stargazers_count=stars, created_at=created + "T00:00:00Z")}
        text = s.add(self.page(), [entry("a/new")], "1.1.0", "2026-12-29", lookup=facts.get)[0]
        return json.loads(s.DATA.search(text).group(2))

    def test_a_weaker_newcomer_goes_straight_to_the_archive(self):
        data = self.add(3, "2024-01-01")
        new = data["repositories"][1]["assessment"]
        self.assertEqual((new["cluster"], new["github_created_at"], new["stance"], new["cluster_best"]),
                         ("a job", "2024-01-01", "historical_archive", "a/kept"))
        self.assertEqual(data["curation"]["counts"], {"conditional_option": 1, "historical_archive": 1})

    def test_a_stronger_newcomer_archives_the_keeper(self):
        data = self.add(90, "2021-01-01")
        self.assertEqual([r["assessment"]["stance"] for r in data["repositories"]],
                         ["historical_archive", "conditional_option"])

    def test_the_next_best_takes_over_when_the_keeper_is_archived_on_github(self):
        data = self.add(3, "2024-01-01")
        page = self.PAGE % s.dump(data)
        text, _ = s.mark_archived(page, ["a/kept"], "1.2.0", "2026-12-30", {"a/kept": repo("a/kept", archived=True)}.get)
        data = json.loads(s.DATA.search(text).group(2))
        self.assertEqual([r["assessment"]["stance"] for r in data["repositories"]],
                         ["historical_archive", "conditional_option"])
        self.assertEqual(data["curation"]["counts"], {"conditional_option": 1, "historical_archive": 1})


class Facts(unittest.TestCase):
    def test_one_query_covers_a_batch_and_missing_ones_are_none(self):
        asked = []

        def run(query):
            asked.append(query)
            return {"r0": {"nameWithOwner": "New/Name", "isArchived": False, "isPrivate": False, "isDisabled": False,
                           "licenseInfo": None, "description": None, "stargazerCount": 3,
                           "createdAt": "2025-05-05T01:02:03Z",
                           "pushedAt": "2026-02-02T00:00:00Z"}, "r1": None}

        got = s.facts(["a/b", "c/d"], run=run)
        self.assertEqual(len(asked), 1)
        self.assertEqual(got["c/d"], None)
        self.assertEqual(got["a/b"]["full_name"], "New/Name")
        self.assertEqual(got["a/b"]["stargazers_count"], 3)
        self.assertEqual(got["a/b"]["created_at"], "2025-05-05T01:02:03Z")
        self.assertIn("createdAt", asked[0])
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
