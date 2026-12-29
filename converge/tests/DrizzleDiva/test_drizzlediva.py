"""DrizzleDiva without a browser: calculation and service tests (Node), page freshness, size and policy."""
import importlib.util
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "sources" / "drizzlediva"


class DrizzleDiva(unittest.TestCase):
    def test_calculations_and_services(self):
        node = shutil.which("node")
        if not node:
            raise unittest.SkipTest("Node.js is not installed")
        files = sorted(str(p) for p in (SRC / "tests").glob("*.test.js"))
        self.assertEqual(len(files), 4)
        r = subprocess.run([node, "--test", *files], capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-2500:])

    def test_page_matches_its_sources(self):
        pages = list((ROOT / "sources" / "apps").glob("APPS-APPS-DrizzleDiva-v*.html"))
        self.assertEqual(len(pages), 1)
        spec = importlib.util.spec_from_file_location("drizzlediva_build", SRC / "scripts" / "build_page.py")
        maker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(maker)
        self.assertEqual(maker.OUT, pages[0])
        self.assertTrue(maker.build() == pages[0].read_bytes(), "run python sources/drizzlediva/scripts/build_page.py")

    def test_built_page_size_and_hosts(self):
        page = ROOT / "site" / "apps" / "drizzlediva-weather" / "index.html"
        if not page.exists():
            raise unittest.SkipTest("run python builder/build.py first")
        self.assertLess(page.stat().st_size, 250_000)
        html = page.read_text(encoding="utf-8")
        self.assertNotRegex(html, r"<script[^>]+src=[\"']https?:")
        hosts = set(re.search(r"connect-src ([^;\"]*)", html).group(1).split()) - {"'self'"}
        self.assertEqual(hosts, {"https://" + h for h in ("api.open-meteo.com", "ensemble-api.open-meteo.com", "archive-api.open-meteo.com", "geocoding-api.open-meteo.com", "api.weather.gc.ca", "api.weather.gov", "air-quality-api.open-meteo.com", "previous-runs-api.open-meteo.com", "api.brightsky.dev", "api.met.no", "data.weather.gov.hk",
            "nominatim.openstreetmap.org", "overpass-api.de", "en.wikipedia.org", "query.wikidata.org", "date.nager.at", "api.frankfurter.dev", "earthquake.usgs.gov", "eonet.gsfc.nasa.gov", "services.swpc.noaa.gov", "ll.thespacedevs.com", "api.wikimedia.org", "api.wheretheiss.at")})
        self.assertIn("frame-src 'self'", html)
        self.assertNotIn("'unsafe-inline'", re.search(r"script-src ([^;]*)", html).group(1))


if __name__ == "__main__":
    unittest.main()
