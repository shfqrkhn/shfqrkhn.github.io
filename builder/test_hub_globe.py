"""Hub Today place/weather summary: no globe on Today (owner direction 2026-12-31); saved DrizzleDiva weather summary stays automatic, local-only and refreshed on return. Built site, Chromium."""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles


class HubTodaySummary(OfflineFiles):
    def page(self, fragment="", width=390):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(ORIGIN + "/" + fragment)
        self.wait(page, "()=>!!document.getElementById('todayFilter')")
        return page

    def test_today_has_no_globe_and_opens_straight_on_today_content(self):
        page = self.page()
        self.assertEqual(page.locator("#hubGlobe, .hub-globe-wrap, #hubGlobeLabel, #placeForm").count(), 0)
        self.assertFalse(page.locator("#today").is_hidden())
        self.assertTrue(page.locator("#todayFilter").is_visible())
        self.assertEqual(page.evaluate("()=>document.activeElement && document.activeElement.tagName"), "BODY")

    def test_weather_summary_tracks_saved_weather_and_clear_across_tabs(self):
        page = self.page()
        other = self.tab(beside=page)
        key = "omn.apps.drizzlediva-weather.v1"
        toronto = {"id": "yyz", "name": "Toronto", "lat": 43.65, "lon": -79.38}
        oslo = {"id": "osl", "name": "Oslo", "lat": 59.91, "lon": 10.75}
        for city in (toronto, oslo):
            other.evaluate("""([key, city, places]) => localStorage.setItem(key, JSON.stringify({
                places, activeId: city.id, units: 'c',
                cache: {[city.id]: {fc: {taken: Date.now(), d: {tz: 'UTC', days: [], current: {temp: 12}}}}}
            }))""", [key, city, [toronto, oslo]])
            self.wait(page, "()=>document.getElementById('wx') && !document.getElementById('wx').hidden")
            self.assertIn(city["name"] + ": 12", page.locator("#wx").inner_text())
        self.assertEqual(page.locator("#wx a").get_attribute("href"), "./apps/drizzlediva-weather/")
        other.evaluate("key => localStorage.removeItem(key)", key)
        self.wait(page, "()=>document.getElementById('wx').hidden")

    def test_demo_is_not_used_as_the_users_place(self):
        page = self.page()
        page.evaluate("""() => localStorage.setItem('omn.apps.drizzlediva-weather.v1', JSON.stringify({
            activeId: 'demo', places: [{id: 'demo', name: 'Example Bay', lat: 0, lon: 0}],
            cache: {demo: {fc: {taken: Date.now(), d: {tz: 'UTC', days: [], current: {temp: 20}}}}}
        }))""")
        page.reload()
        self.wait(page, "()=>document.getElementById('wx')")
        self.assertTrue(page.locator("#wx").is_hidden())

    def test_hub_today_makes_no_external_requests(self):
        page = self.tab(hub=True)
        seen = []
        page.on("request", lambda r: seen.append(r.url))
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(ORIGIN + "/")
        self.wait(page, "()=>!!document.getElementById('todayFilter')")
        page.wait_for_timeout(500)
        bad = [u for u in seen if not u.startswith(ORIGIN) and not u.startswith(("data:", "blob:"))]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
