"""The frost table pack carries the same dates as the planting calendar that made it."""
import datetime, glob, gzip, json, pathlib, re, unittest

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACK = ROOT / "sources" / "library" / "table" / "canada-frost-dates"


def day_text(day):
    """AAFC day of year (1 = 1 January) as the calendar page shows it, or empty."""
    if day is None:
        return ""
    date = datetime.date(2025, 1, 1) + datetime.timedelta(days=int(day + 0.5) - 1)
    return "%s %d" % (date.strftime("%b"), date.day)


class FrostTable(unittest.TestCase):
    def test_matches_the_calendar(self):
        page = pathlib.Path(glob.glob(str(ROOT / "sources" / "apps" / "APPS-GUID-RootRoutine-v*.html"))[0]).read_text(encoding="utf-8")
        content = json.loads(re.search(r'id="garden-content">(.*?)</script>', page, re.S).group(1))
        data = json.loads(gzip.decompress((PACK / "canada-frost-dates.json.gz").read_bytes()))
        self.assertEqual(56, len(data["rows"]))
        expected = [[name, content["provinces"][prov], day_text(spring), day_text(fall)]
                    for name, prov, _lat, _lon, spring, fall, _zone in content["places"]]
        self.assertEqual(expected, [row[:4] for row in data["rows"]])
        record = json.loads((PACK / "record.json").read_text(encoding="utf-8"))
        self.assertEqual("OGL-Canada-2.0", record["rights"]["basis"])
        self.assertIn("Natural Earth", record["attribution"])

    def test_native_newshound_links_only(self):
        page = pathlib.Path(glob.glob(str(ROOT / "sources" / "apps" / "APPS-GUID-RootRoutine-v*.html"))[0]).read_text(encoding="utf-8")
        self.assertIn("Native Newshound", page)
        for link in ("https://data.canadensys.net/vascan/", "https://nativeplantfinder.nwf.org/"):
            self.assertIn('href="%s"' % link, page)
        self.assertIn("connect-src 'none'", page)


class GardenPlace(OfflineFiles):
    def open_garden(self, place):
        page = self.tab()
        page.evaluate("""place => localStorage.setItem('omn.apps.drizzlediva-weather.v1',
            JSON.stringify({activeId: 'selected', places: [{...place, id: 'selected'}]}))""", place)
        page.goto(ORIGIN + "/apps/tickletodo-tasks/rootroutine/")
        return page

    def test_uses_a_matching_weather_place_until_the_gardener_chooses(self):
        page = self.open_garden({"name": "Toronto", "cc": "CA", "lat": 43.65, "lon": -79.38})
        picker = page.locator("#citySelector")
        self.assertEqual(picker.input_value(), "Toronto, ON")
        self.assertIn("Toronto, ON", page.locator("#cal-summary").inner_text())
        self.assertIsNone(page.evaluate("localStorage.getItem('garden.city')"))
        picker.select_option("Ottawa, ON")
        page.reload()
        self.assertEqual(picker.input_value(), "Ottawa, ON")
        picker.select_option("")
        page.reload()
        self.assertEqual(picker.input_value(), "")

    def test_does_not_use_a_distant_place_with_the_same_name(self):
        page = self.open_garden({"name": "Toronto", "cc": "CA", "lat": 48.4, "lon": -89.2})
        self.assertEqual(page.locator("#citySelector").input_value(), "")


if __name__ == "__main__":
    unittest.main()
