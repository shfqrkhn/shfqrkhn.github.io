"""PlanePeeper is a byte-pinned single HTML file hosted inside the site."""
import hashlib
import json
import pathlib
import unittest
from playwright.sync_api import sync_playwright

from builder.browser_harness import ORIGIN, OfflineFiles

SITE = pathlib.Path(__file__).resolve().parents[1] / "site"
ROUTE = "/apps/planepeeper-flight-map/"
VERSION = "0.9.0-single.5"
APP_ID = "planepeeper-flight-map"


class HubExternal(unittest.TestCase):
    def test_planepeeper_is_a_local_tile_with_its_licence(self):
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 390, "height": 844})
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto((SITE / "index.html").as_uri())
            tile = pg.locator('#panel-apps .groups a.tile[data-id="planepeeper-flight-map"]').first
            tile.wait_for(state="attached", timeout=5000)
            self.assertEqual((tile.get_attribute("href"), tile.get_attribute("target")), ("." + ROUTE, None))
            html = (SITE / "index.html").read_text(encoding="utf-8")
            self.assertIn("AGPL-3.0", html)
            catalog = json.loads(pg.locator("#catalogData").inner_text())
            entry = next(a for a in catalog["apps"] if a["id"] == APP_ID)
            self.assertEqual((entry["version"], entry["address"], entry["license"]), (VERSION, "." + ROUTE, "AGPL-3.0-only"))
            self.assertEqual(entry["form"], "single")
            self.assertFalse(entry["archived"])
            pg.evaluate("window.omnevumShowPanel('apps')")
            tile.locator("xpath=ancestor::details").evaluate("e => e.open = true")
            tile.scroll_into_view_if_needed()
            self.assertEqual(tile.locator(".tg").inner_text(), "Flight Map")
            other = pg.locator('a.tile[data-id="drizzlediva-weather"]').first
            self.assertAlmostEqual(tile.bounding_box()["width"], other.bounding_box()["width"], delta=1)
            self.assertEqual(errors, [])
            b.close()

    def test_build_preserves_the_standalone_html_bytes(self):
        root = SITE.parent
        registry = json.loads((root / "builder/registry.json").read_text(encoding="utf-8"))
        entry = next(app for app in registry["pages"] if app["id"] == APP_ID)
        source = (root / "sources" / entry["source"]).read_bytes()
        folder = SITE / ROUTE.strip("/")
        self.assertEqual(hashlib.sha256(source).hexdigest(), entry["standalone_sha256"])
        self.assertEqual((folder / "index.html").read_bytes(), source)
        self.assertEqual([file.name for file in folder.iterdir()], ["index.html"])


class PlanePeeperBrowser(OfflineFiles):
    def test_local_airport_bookmark_opens_weather_link_without_provider_access(self):
        page = self.tab()
        page.goto(ORIGIN + ROUTE + "?city=cyyz")
        forecast = page.get_by_role("link", name="Forecast in DrizzleDiva")
        forecast.wait_for(state="visible", timeout=15000)
        self.assertIn("city=yyz", page.url)
        self.assertRegex(forecast.get_attribute("href"), r"(?i)/apps/drizzlediva-weather/#.*iata=yyz")


if __name__ == "__main__":
    unittest.main()
