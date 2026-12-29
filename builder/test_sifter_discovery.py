"""SourceSifter's Explore view points to places that find new projects. Needs a built site/."""
import datetime
import unittest
from urllib.parse import parse_qs, urlsplit

from builder.browser_harness import ORIGIN, OfflineFiles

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
        p.click('.navtab[data-view="explore"]')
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
        p.click('.navtab[data-view="library"]')
        self.wait(p, r"/^[\d,]+ /.test(document.querySelector('#matchCount').textContent)")
        count = lambda: int(p.inner_text("#matchCount").split()[0].replace(",", ""))
        rows = p.evaluate("JSON.parse(document.getElementById('omniData').textContent).repositories"
                          ".map(r => [r.slug, r.assessment.stance])")
        archived = [slug for slug, stance in rows if stance == "historical_archive"]
        self.assertEqual(count(), len(rows) - len(archived))
        p.fill("#search", archived[0])
        self.wait(p, "[...document.querySelectorAll('.repo-row')].some(e => e.textContent.includes(%r))" % archived[0])
        p.fill("#search", "")
        self.wait(p, "document.querySelector('#matchCount').textContent.startsWith(%r)" % format(len(rows) - len(archived), ","))
        p.click("details summary >> text=filters") if not p.is_visible("#stance") else None
        p.select_option("#stance", "historical_archive")
        self.wait(p, "document.querySelector('#matchCount').textContent.startsWith(%r)" % format(len(archived), ","))


if __name__ == "__main__":
    unittest.main()
