"""Spatial shell (hub qqz item 76): the City panel is a pseudo-3D wall over the same tiles. Built site, Chromium."""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles


class SpatialShell(OfflineFiles):
    def page(self, fragment="", width=390):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(ORIGIN + "/" + fragment)
        return page

    def test_city_address_opens_city_panel(self):
        page = self.page("#city")
        self.wait(page, "()=>!document.getElementById('panel-city').hidden")
        self.assertTrue(page.evaluate("()=>document.getElementById('panel-apps').hidden"))
        self.assertTrue(page.evaluate("()=>document.getElementById('panel-today').hidden"))

    def test_wall_tiles_match_apps_tiles(self):
        page = self.page("#city")
        self.wait(page, "()=>document.querySelectorAll('#panel-city a.wtile').length > 0")
        wall = page.evaluate("()=>document.querySelectorAll('#panel-city a.wtile').length")
        apps = page.evaluate("()=>document.querySelectorAll('#panel-apps .groups a.tile[href]').length")
        self.assertEqual(wall, apps)

    def test_wall_tile_opens_its_app(self):
        page = self.page("#city")
        self.wait(page, "()=>document.querySelectorAll('#panel-city a.wtile').length > 0")
        href = page.locator("#panel-city a.wtile").first.get_attribute("href")
        page.locator("#panel-city a.wtile").first.click()
        page.wait_for_url("**" + href.strip("./").rstrip("/") + "/**")

    def test_reduced_motion_flattens_the_wall(self):
        page = self.page("#city", width=1280)
        self.wait(page, "()=>document.querySelectorAll('#panel-city a.wtile').length > 0")
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_timeout(200)
        transform = page.evaluate("()=>getComputedStyle(document.querySelector('.city-wall')).transform")
        self.assertEqual(transform, "none")


if __name__ == "__main__":
    unittest.main()
