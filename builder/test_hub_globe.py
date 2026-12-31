"""Globe landing (hub qqz item 77): Today opens on the globe hero with the saved place centred. Built site, Chromium."""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles


class HubGlobe(OfflineFiles):
    def page(self, fragment="", width=390, place=None):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 844})
        if place is not None:
            page.add_init_script("localStorage.setItem('hub.place.v1', %r)" % place)
        page.goto(ORIGIN + "/" + fragment)
        return page

    def test_globe_hero_shows_saved_place_centred(self):
        page = self.page(place='{"schemaVersion":1,"name":"Toronto","lat":43.65,"lon":-79.38}')
        self.wait(page, "()=>{const c=document.querySelector('#hubGlobe'); return c && c.dataset.place==='Toronto'}")
        self.assertTrue(page.locator("#hubGlobeLabel").inner_text().startswith("Toronto"))

    def test_globe_without_any_place_shows_default_without_form(self):
        page = self.page()
        self.wait(page, "()=>!!document.querySelector('#hubGlobe')")
        self.assertEqual(page.locator("#hubGlobeLabel").inner_text().strip(), "Your globe")
        self.assertEqual(page.locator("#placeForm").count(), 0)
        self.assertIsNone(page.evaluate("()=>document.querySelector('#hubGlobe').dataset.place"))

    def test_reduced_motion_globe_is_static(self):
        page = self.page(width=1280)
        page.emulate_media(reduced_motion="reduce")
        self.wait(page, "()=>{const c=document.querySelector('#hubGlobe'); return c && c.dataset.motion==='still'}")

    def test_globe_centres_on_weather_place_without_typing(self):
        page = self.page()
        page.evaluate("()=>localStorage.setItem('omn.apps.drizzlediva-weather.v1', JSON.stringify({places:[{id:'iq',name:'Iqaluit',lat:63.73,lon:-68.51}],activeId:'iq',cache:{},units:'c'}))")
        page.reload()
        self.wait(page, "()=>document.querySelector('#hubGlobe').dataset.place==='Iqaluit'")
        self.assertTrue(page.locator("#hubGlobeLabel").inner_text().startswith("Iqaluit"))
        self.assertEqual(page.locator("#placeForm").count(), 0)
        self.assertIsNone(page.evaluate("()=>localStorage.getItem('hub.place.v1')"))

    def test_globe_makes_no_external_requests(self):
        page = self.tab(hub=True)
        seen = []
        page.on("request", lambda r: seen.append(r.url))
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(ORIGIN + "/")
        self.wait(page, "()=>!!document.querySelector('#hubGlobe')")
        bad = [u for u in seen if not u.startswith(ORIGIN) and not u.startswith(("data:", "blob:"))]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
