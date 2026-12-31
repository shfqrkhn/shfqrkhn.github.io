"""SourceSifter is one screen; More points to places that find new projects. Needs a built site/."""
import datetime
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from builder.browser_harness import ORIGIN, OfflineFiles

SITE = Path(__file__).resolve().parents[1] / "site"

PLACES = ["https://github.com/trending", "https://github.com/explore", "https://news.ycombinator.com/show",
          "https://huggingface.co/models?sort=trending", "https://www.star-history.com/", "https://console.dev/",
          "https://starwire.foo/", "https://bestgithubrepositories.com/", "https://trending.co/",
          "https://hotrepo.ai/", "https://repocharts.com/", "https://daily.dev/"]
SEARCHES = [(30, "stars:>100"), (90, "stars:>1000"), (90, "topic:ai-agents stars:>100"), (90, "topic:mcp stars:>100")]


class SifterDiscovery(OfflineFiles):
    def test_places_and_dated_searches(self):
        p = self.tab()
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("console", lambda m: m.type == "error" and errors.append(m.text))
        p.set_viewport_size({"width": 390, "height": 800})
        p.goto(ORIGIN + "/library/free-apps/")
        p.click('#moreBox > summary')
        self.wait(p, "!!document.querySelector('#freshSearches a[href]')")
        self.assertTrue(p.locator("#whereToFind").is_visible())
        hrefs = p.eval_on_selector_all("#whereToFind a", "a => a.map(x => x.href)")
        for url in PLACES:
            self.assertIn(url, hrefs)
        today = datetime.datetime.now(datetime.timezone.utc).date()
        got = [parse_qs(urlsplit(h).query)["q"][0] for h in
               p.eval_on_selector_all("#freshSearches a", "a => a.map(x => x.href)")]
        self.assertEqual(["created:>%s %s" % (today - datetime.timedelta(days=d), rest) for d, rest in SEARCHES], got)
        self.assertEqual([], p.eval_on_selector_all(
            "#whereToFind a", "a => a.filter(x => x.target !== '_blank' || !x.rel.includes('noopener')).map(x => x.href)"))
        p.click('#whereToFind summary')
        self.assertTrue(p.locator("#freshSearches a").first.is_visible())
        self.assertFalse(p.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.assertEqual([], errors)

    def test_archived_entries_show_only_when_asked_for(self):
        p = self.tab()
        p.goto(ORIGIN + "/library/free-apps/")
        self.wait(p, r"/^[\d,]+ /.test(document.querySelector('#matchCount').textContent)")
        count = lambda: int(p.inner_text("#matchCount").split()[0].replace(",", ""))
        rows = p.evaluate("JSON.parse(document.getElementById('omniData').textContent).repositories"
                          ".map(r => [r.slug, r.assessment.stance])")
        archived = [slug for slug, stance in rows if stance == "historical_archive"]
        self.assertEqual(count(), len(rows) - len(archived))
        p.fill("#search", archived[0])
        self.wait(p, "[...document.querySelectorAll('.repo-row')].some(e => e.textContent.includes(%r))" % archived[0])
        p.fill("#search", "")
        self.wait(p, "document.querySelector('#matchCount').textContent.startsWith('%d ')" % (len(rows) - len(archived)))
        p.check("#showArchived")
        self.wait(p, "document.querySelector('#matchCount').textContent.startsWith('%d ')" % len(rows))

    def test_one_screen_with_details_on_tap(self):
        p = self.tab()
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_viewport_size({"width": 390, "height": 800})
        p.goto(ORIGIN + "/library/free-apps/")
        p.wait_for_selector(".repo-row")
        for selector in ("#search", "#shelfBrowse .shelf-box >> nth=0", "#shelf", "#licFilter", "#showArchived"):
            self.assertTrue(p.locator(selector).is_visible(), selector)
        for selector in (".navtab", ".audience-card", "#tryQueuePanel", "#agentView", "#compareBox",
                         ".trial-toggle", ".cmp-toggle", ".plan-pick", "#downloadCsv", "#downloadMd", "#downloadEdge",
                         "#domain", "#stance", "#sort"):
            self.assertEqual(0, p.locator(selector).count(), selector)
        # typing puts the results straight under the search box, without the groups in between
        p.fill("#search", "browser testing")
        self.assertFalse(p.locator("#shelfBrowse").is_visible())
        p.fill("#search", "")
        self.assertTrue(p.locator("#shelfBrowse").is_visible())
        p.locator(".repo-row .rtitle").first.click()
        panel = p.inner_text("#detailPanel")
        for label in ("Why consider this?", "Trade-off", "View on GitHub"):
            self.assertIn(label, panel)
        self.assertNotIn("gitmanual", p.inner_html("#detailPanel").split("<pre")[0].lower())
        self.assertFalse(p.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.assertEqual([], errors)

    def test_resume_restores_scroll_after_reload(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 400})
        p.goto(ORIGIN + "/library/free-apps/")
        p.wait_for_selector(".repo-row")
        p.evaluate("()=>window.scrollTo(0, 1000000000)")
        p.wait_for_timeout(450)
        before = p.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = p.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.sourcesifter.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        p.reload()
        p.wait_for_selector(".repo-row")
        p.wait_for_timeout(400)
        restored = p.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=250)  # catalogue rows settle after restore on this very tall page

    def test_pasted_address_opens_the_project_or_says_it_is_not_listed(self):
        p = self.tab()
        p.goto(ORIGIN + "/library/free-apps/")
        p.wait_for_selector(".repo-row")
        p.fill("#search", "https://github.com/godotengine/godot")
        p.press("#search", "Enter")
        self.assertTrue(p.locator("#detailPanel").is_visible())
        p.keyboard.press("Escape")
        p.fill("#search", "nobody-here/no-such-project")
        p.press("#search", "Enter")
        self.assertIn("Not in this catalogue", p.inner_text("#lookupFeedback"))

    def test_more_holds_one_export_and_the_agent_file(self):
        p = self.tab()
        p.goto(ORIGIN + "/library/free-apps/#view/evidence")
        self.wait(p, "document.querySelector('#moreBox').open")
        self.assertEqual(["downloadJson", "verify"], p.eval_on_selector_all("#moreBox button", "a => a.map(x => x.id)"))
        self.assertEqual("agents.txt", p.get_attribute("#agentFile", "href"))
        p.click("#verify")
        self.wait(p, "document.querySelector('#verifyStatus').textContent.startsWith('PASS')")

    def test_the_built_site_serves_the_agent_file_and_lists_it(self):
        text = (SITE / "library" / "free-apps" / "agents.txt").read_text(encoding="utf-8")
        self.assertIn("godotengine/godot\t", text)
        self.assertIn("library/free-apps/agents.txt", (SITE / "llms.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
