"""The home page lists an app hosted elsewhere as a marked external link that keeps its licence in the catalog."""
import json
import pathlib
import unittest
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[1] / "site"
URL = "https://shfqrkhn.github.io/planepeeper/"
VERSION = "0.9.0-single.5"


class HubExternal(unittest.TestCase):
    def test_planepeeper_is_an_external_tile_with_its_licence(self):
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 390, "height": 844})
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto((SITE / "index.html").as_uri())
            tile = pg.locator('a.tile.ext[data-id="planepeeper-flight-map"]').first
            tile.wait_for(state="attached", timeout=5000)
            self.assertEqual((tile.get_attribute("href"), tile.get_attribute("target")), (URL, "_blank"))
            self.assertIn("opens another site", tile.get_attribute("title"))
            html = (SITE / "index.html").read_text(encoding="utf-8")
            self.assertIn("AGPL-3.0", html)
            catalog = json.loads(pg.locator("#catalogData").inner_text())
            entry = next(a for a in catalog["apps"] if a["id"] == "planepeeper-flight-map")
            self.assertEqual((entry["version"], entry["address"], entry["license"]), (VERSION, URL, "AGPL-3.0-only"))
            pg.evaluate("const p=document.getElementById('panel-apps');p.hidden=false;p.style.display='block';document.querySelector('#panel-apps details[data-s=archive]').open=true")
            tile.scroll_into_view_if_needed()
            self.assertEqual(tile.locator(".tg").inner_text(), "Flight Map")
            other = pg.locator('a.tile[data-id="drizzlediva-weather"]').first
            self.assertAlmostEqual(tile.bounding_box()["width"], other.bounding_box()["width"], delta=1)
            self.assertEqual(errors, [])
            b.close()


if __name__ == "__main__":
    unittest.main()
