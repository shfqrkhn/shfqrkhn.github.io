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
            "family": "f", "cluster": "a job", "shelf": "human|S|G", "why": "Does a thing.", "tradeoff": "MIT.", **more}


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
        return {"slug": slug, "assessment": {"cluster": cluster, "stance": stance, "github_stars_snapshot": None if stars is None else 1000 + stars,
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
        rows[1]["assessment"]["github_stars_snapshot"] = 1001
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
            "cluster": "a job", "stance": "conditional_option", "github_stars_snapshot": 1500,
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
        data = self.add(1300, "2024-01-01")
        new = data["repositories"][1]["assessment"]
        self.assertEqual((new["cluster"], new["github_created_at"], new["stance"], new["cluster_best"]),
                         ("a job", "2024-01-01", "historical_archive", "a/kept"))
        self.assertEqual(data["curation"]["counts"], {"conditional_option": 1, "historical_archive": 1})

    def test_a_stronger_newcomer_archives_the_keeper(self):
        data = self.add(1900, "2021-01-01")
        self.assertEqual([r["assessment"]["stance"] for r in data["repositories"]],
                         ["historical_archive", "conditional_option"])

    def test_the_next_best_takes_over_when_the_keeper_is_archived_on_github(self):
        data = self.add(1300, "2024-01-01")
        page = self.PAGE % s.dump(data)
        text, _ = s.mark_archived(page, ["a/kept"], "1.2.0", "2026-12-30", {"a/kept": repo("a/kept", archived=True)}.get)
        data = json.loads(s.DATA.search(text).group(2))
        self.assertEqual([r["assessment"]["stance"] for r in data["repositories"]],
                         ["historical_archive", "conditional_option"])
        self.assertEqual(data["curation"]["counts"], {"conditional_option": 1, "historical_archive": 1})


class Unfit(unittest.TestCase):
    row = BestOfCluster.row

    def test_an_unfit_row_is_archived_even_alone_and_never_wins(self):
        rows = [self.row("a/stub", 900, "2015-01-01"), self.row("a/real", 1, "2024-01-01"),
                self.row("b/shell", 5, "2015-01-01", cluster="d")]
        rows[0]["assessment"]["unfit"] = rows[2]["assessment"]["unfit"] = "no code"
        s.keep_best(rows, "2026-12-29")
        self.assertEqual([r["assessment"]["stance"] for r in rows],
                         ["historical_archive", "conditional_option", "historical_archive"])
        self.assertEqual(rows[0]["assessment"]["cluster_best"], "a/real")
        self.assertNotIn("cluster_best", rows[2]["assessment"])


class Recheck(unittest.TestCase):
    PAGE = AddingKeepsTheBest.PAGE
    page = AddingKeepsTheBest.page
    add = AddingKeepsTheBest.add

    def test_an_archived_repo_returns_only_when_it_now_beats_the_keeper(self):
        page = self.PAGE % s.dump(self.add(1300, "2021-01-01"))
        for stars, stances in ((1100, ["conditional_option", "historical_archive"]),
                               (10000, ["historical_archive", "conditional_option"])):
            facts = {"a/new": repo("a/new", stargazers_count=stars), "a/kept": repo("a/kept", stargazers_count=1500)}
            data = json.loads(s.DATA.search(s.recheck(page, ["a/new"], "1.2.0", "2026-12-30", facts.get)).group(2))
            self.assertEqual([r["assessment"]["stance"] for r in data["repositories"]], stances)
            self.assertEqual(data["artifact_version"], "1.2.0")

    def test_a_recheck_clears_the_unfit_mark_of_the_named_repo_only(self):
        data = self.add(1900, "2021-01-01")
        data["repositories"][1]["assessment"]["unfit"] = "no code"
        facts = {"a/new": repo("a/new", stargazers_count=1900), "a/kept": repo("a/kept", stargazers_count=1500)}
        out = s.recheck(self.PAGE % s.dump(data), ["a/new"], "1.2.0", "2026-12-30", facts.get)
        new = json.loads(s.DATA.search(out).group(2))["repositories"][1]["assessment"]
        self.assertEqual((new.get("unfit"), new["stance"]), (None, "conditional_option"))


class Shelved(unittest.TestCase):
    """Every current entry sits in one browse group, so the list never turns back into one long pile."""
    data = dict(PAGE_DATA, repositories=[
        {"slug": "k/%d" % i, "organization": {"shelf": "human|S|Full"},
         "assessment": {"cluster": "job %d" % i, "stance": "conditional_option"}} for i in range(25)])

    def screen(self, **more):
        e = entry("a/ok", **more)
        return s.screen([e], self.data, {"a/ok": repo("a/ok")})

    def test_a_new_job_needs_a_well_formed_group_with_room(self):
        for shelf in ("", "people|S|G", "human|S", "human|S|Full"):
            self.assertEqual(self.screen(shelf=shelf)[1], {"a/ok": "shelf"}, shelf)
        self.assertEqual(self.screen()[1], {})

    def test_a_known_job_passes_its_group_on(self):
        ok = self.screen(shelf="", cluster="job 3")[0]
        self.assertEqual(ok[0]["shelf"], "human|S|Full")

    def test_the_group_is_stored_and_follows_a_revived_row(self):
        adding = AddingKeepsTheBest()
        data = adding.add(1300, "2024-01-01")
        self.assertEqual(data["repositories"][1]["organization"]["shelf"], "human|S|G")
        kept, new = data["repositories"]
        kept["organization"], kept["assessment"]["unfit"] = {"shelf": "human|S|Old"}, "no code"
        del new["organization"]["shelf"]
        s.keep_best(data["repositories"], "2026-12-29")
        self.assertEqual(new["organization"]["shelf"], "human|S|Old")


class Floor(unittest.TestCase):
    row = BestOfCluster.row

    def test_under_a_thousand_stars_is_archived_even_alone(self):
        rows = [self.row("a/few", 0, "2015-01-01"), self.row("b/thousand", 0, "2015-01-01", cluster="d")]
        rows[0]["assessment"]["github_stars_snapshot"], rows[1]["assessment"]["github_stars_snapshot"] = 999, 1000
        s.keep_best(rows, "2026-12-29")
        self.assertEqual([r["assessment"]["stance"] for r in rows], ["historical_archive", "conditional_option"])
        self.assertNotIn("cluster_best", rows[0]["assessment"])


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
