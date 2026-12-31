"""Spatial shell: the duplicate City panel was removed (owner direction 2026-12-31) — Apps is the single canonical tile list. Built site, Chromium."""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles


class SpatialShell(OfflineFiles):
    def page(self, fragment="", width=390):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(ORIGIN + "/" + fragment)
        return page

    def test_no_city_panel_tab_or_wall(self):
        page = self.page("#city")
        self.wait(page, "()=>!document.getElementById('panel-today').hidden")
        self.assertEqual(page.locator("#panel-city").count(), 0)
        self.assertEqual(page.locator('[data-omn-panel-target="city"]').count(), 0)
        self.assertEqual(page.locator(".city-wall .wtile").count(), 0)

    def test_apps_panel_holds_the_single_tile_list(self):
        page = self.page("#apps")
        self.wait(page, "()=>document.querySelectorAll('#panel-apps .groups a.tile[href]').length > 0")
        self.assertEqual(page.locator("a.wtile").count(), 0)


if __name__ == "__main__":
    unittest.main()
