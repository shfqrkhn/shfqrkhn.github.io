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

    def test_globe_without_saved_place_prompts_once(self):
        page = self.page()
        self.wait(page, "()=>!!document.querySelector('#hubGlobe')")
        self.assertIn("your place", page.locator("#hubGlobeLabel").inner_text().lower())

    def test_reduced_motion_globe_is_static(self):
        page = self.page(width=1280)
        page.emulate_media(reduced_motion="reduce")
        self.wait(page, "()=>{const c=document.querySelector('#hubGlobe'); return c && c.dataset.motion==='still'}")

    def test_place_picker_saves_and_centres(self):
        page = self.page()
        self.wait(page, "()=>!!document.getElementById('placeForm')")
        page.fill("#placeName", "Oslo")
        page.fill("#placeLat", "59.91")
        page.fill("#placeLon", "10.75")
        page.click("#placeForm button[type='submit']")
        self.wait(page, "()=>document.querySelector('#hubGlobe').dataset.place==='Oslo'")
        saved = page.evaluate("()=>localStorage.getItem('hub.place.v1')")
        self.assertIn("Oslo", saved or "")
        self.assertTrue(page.locator("#hubGlobeLabel").inner_text().startswith("Oslo"))
        page.reload()
        self.wait(page, "()=>document.querySelector('#hubGlobe').dataset.place==='Oslo'")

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
