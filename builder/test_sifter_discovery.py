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


if __name__ == "__main__":
    unittest.main()
