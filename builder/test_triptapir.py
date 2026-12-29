"""TripTapir source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import functools
import json
import re
import shutil
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-TripTapir-v0.1.0.html"
STORE = "omn.apps.triptapir.v1"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class TripTapir(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        shutil.copy(SOURCE, Path(temp.name) / "index.html")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=temp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(ctx.close)
        self.errors = []
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept())
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def tab(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def values(self, selector):
        return self.page.eval_on_selector_all(selector, "els => els.map(e => e.value)")

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def make_list(self, kind="camping", nights="3", weather="wet"):
        self.page.select_option("#type", kind)
        self.page.fill("#nights", nights)
        self.page.select_option("#weather", weather)
        self.click("Make list")

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text.split("<script>")[1])
        self.assertEqual(self.page.title(), "TripTapir")

    def test_packing_list(self):
        self.make_list()
        items = self.values("#packItems input[type=text]")
        self.assertIn("Tent, poles and pegs", items)
        self.assertIn("Waterproof jacket", items)
        self.assertIn("Socks x 4", items)
        self.page.locator("#packItems input[type=checkbox]").first.check()
        self.page.locator("#packItems input[type=text]").first.fill("<b>My thing</b>")
        self.page.fill("#packNew", "Kite")
        self.click("Add item")
        self.page.fill("#packName", "Weekend")
        self.click("Save list")
        self.page.reload()
        self.assertEqual(self.values("#packItems input[type=text]")[0], "<b>My thing</b>")
        self.assertTrue(self.page.locator("#packItems input[type=checkbox]").first.is_checked())
        self.make_list("city", "1", "hot")
        self.assertNotIn("Kite", self.values("#packItems input[type=text]"))
        self.page.select_option("#packSaved", "Weekend")
        self.click("Use list")
        self.assertIn("Kite", self.values("#packItems input[type=text]"))
        self.assertFalse(self.page.locator("#packItems input[type=checkbox]:checked").count())

    def test_steps(self):
        self.tab("Steps")
        self.page.select_option("#template", "Plan a trip")
        self.click("Use steps")
        first = self.values("#stepItems input[type=text]")
        self.assertGreater(len(first), 3)
        self.page.locator("#stepItems input[type=text]").first.fill("Ring a friend")
        self.page.locator("#stepItems input[type=checkbox]").first.check()
        self.page.fill("#stepNew", "Last thing")
        self.click("Add step")
        self.page.fill("#tplName", "Mine")
        self.click("Save as template")
        self.page.reload()
        self.tab("Steps")
        self.page.select_option("#template", "Mine")
        self.click("Use steps")
        again = self.values("#stepItems input[type=text]")
        self.assertEqual((again[0], again[-1], len(again)), ("Ring a friend", "Last thing", len(first) + 1))
        self.assertEqual(self.page.locator("#stepItems input[type=checkbox]:checked").count(), 0)

    def test_food_sums(self):
        self.tab("Food")
        self.page.fill("#people", "3")
        self.page.fill("#days", "2")
        water = self.page.locator("#food [data-food=water]")
        self.assertIn("18 litres", water.inner_text())
        self.assertIn("Rough guide", water.inner_text())
        water.locator("input").fill("4.5")
        self.assertIn("27 litres", water.inner_text())
        self.page.reload()
        self.tab("Food")
        self.assertIn("27 litres", water.inner_text())

    def test_layout_warnings(self):
        self.tab("Camp")
        warn = self.page.locator("#warn")
        self.click("Add fire")
        self.click("Add tent")
        self.page.fill("#posX", "0")
        self.page.fill("#posY", "0")
        self.page.locator("#pick").select_option(index=0)
        self.page.fill("#posX", "0")
        self.page.fill("#posY", "0")
        self.assertIn("overlap", warn.inner_text())
        self.page.fill("#posX", "3")  # tent is 2 m wide: 1 m gap, under the 3 m default
        self.assertIn("close to the fire", warn.inner_text())
        self.assertNotIn("overlap", warn.inner_text())
        self.page.fill("#fireGap", "0.5")
        self.assertNotIn("close to the fire", warn.inner_text())
        self.click("Right")
        self.assertEqual(self.page.input_value("#posX"), "3.25")
        box = self.page.locator("#plot [data-i='0']").bounding_box()
        scale = self.page.locator("#plot").bounding_box()["width"] / 10
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.mouse.down()
        self.page.mouse.move(box["x"] + box["width"] / 2 + 2 * scale, box["y"] + box["height"] / 2, steps=5)
        self.page.mouse.up()
        self.assertAlmostEqual(float(self.page.input_value("#posX")), 5.25, delta=0.25)
        self.click("Add car")
        self.assertEqual(self.page.locator("#plot [data-i]").count(), 3)
        self.click("Remove")
        self.assertEqual(self.page.locator("#plot [data-i]").count(), 2)

    def test_backup_restore_delete(self):
        self.make_list()
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.assertEqual(self.values("#packItems input[type=text]"), [])
        self.restore(copy)
        self.page.wait_for_selector("#packItems input[type=text]")
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "site": None},
                    {**copy, "pack": {**copy["pack"], "items": [{"t": 5, "done": False}]}}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.make_list()
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Pack", "Steps", "Food", "Camp", "Long weekends"):
                self.tab(name)
                if name == "Camp" and not dark:
                    self.click("Add car")
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,.tick,.file')]
                    .filter(e => e.type !== 'checkbox' && e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def test_unreadable_data_is_kept_and_told(self):
        self.make_list()
        bad_record = json.dumps({**self.saved(), "templates": [{}]})
        for raw in ("{not json", bad_record):
            self.put(raw)
            self.assertIn("could not be read", self.page.locator("#msg").inner_text())
            self.make_list()
            self.assertEqual(self.unread(), raw)
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_refused_save_is_not_called_saved(self):
        self.make_list()
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.page.fill("#packName", "mine")
        self.click("Save list")
        self.assertIn("Could not save", self.page.locator("#msg").inner_text())

    def test_load_caps_are_enforced_when_adding(self):
        self.make_list()
        full = self.saved()
        full["pack"]["items"] = [{"t": "x", "done": False}] * 500
        full["task"]["steps"] = [{"t": "x", "done": False}]
        full["packs"] = [{"name": "p%d" % n, "items": []} for n in range(500)]
        full["templates"] = [{"name": "t%d" % n, "steps": []} for n in range(500)]
        self.put(json.dumps(full))
        msg = self.page.locator("#msg")
        self.page.fill("#packNew", "Kite")
        self.click("Add item")
        self.assertIn("full", msg.inner_text())
        self.page.fill("#packName", "Extra")
        self.click("Save list")
        self.assertIn("full", msg.inner_text())
        self.tab("Steps")
        self.page.fill("#tplName", "Extra")
        self.click("Save as template")
        self.assertIn("full", msg.inner_text())
        self.assertEqual(self.saved(), full)

    def test_message_is_scrolled_into_view(self):
        self.page.set_viewport_size({"width": 390, "height": 500})
        self.click("Delete all")
        self.assertTrue(self.page.evaluate(
            "(r => r.top >= 0 && r.bottom <= innerHeight)(document.getElementById('msg').getBoundingClientRect())"))


    def holidays(self, year, area, take="1"):
        self.tab("Long weekends")
        self.page.fill("#bYear", year)
        self.page.select_option("#bArea", area)
        self.page.select_option("#bTake", take)
        return (self.page.locator("#bHolidays li").all_inner_texts(),
                self.page.locator("#bIdeas li").all_inner_texts())

    def test_bridge_day_holiday_table(self):
        # 2026 federal dates as listed by the Canada Revenue Agency public-holiday page
        days, _ = self.holidays("2026", "fed")
        self.assertEqual([d.split(" (")[0] for d in days], [
            "Thu 1 Jan: New Year's Day", "Fri 3 Apr: Good Friday", "Mon 18 May: Victoria Day",
            "Wed 1 Jul: Canada Day", "Mon 7 Sep: Labour Day",
            "Wed 30 Sep: National Day for Truth and Reconciliation", "Mon 12 Oct: Thanksgiving Day",
            "Wed 11 Nov: Remembrance Day", "Fri 25 Dec: Christmas Day", "Sat 26 Dec: Boxing Day"])
        self.assertIn("weekend; day off assumed Mon 28 Dec", days[-1])
        days, _ = self.holidays("2027", "on")
        self.assertEqual(len(days), 9)
        self.assertEqual(days[1], "Mon 15 Feb: Family Day")
        self.assertEqual(days[2], "Fri 26 Mar: Good Friday")
        self.assertEqual(days[3], "Mon 24 May: Victoria Day")
        self.assertIn("Tue 28 Dec", days[-1])  # Christmas Saturday and Boxing Sunday take Monday and Tuesday
        self.assertIn("Mon 27 Dec", days[-2])

    def test_bridge_day_ideas(self):
        _, ideas = self.holidays("2026", "on")
        self.assertIn("Take Fri 2 Jan off: 4 days off, Thu 1 Jan to Sun 4 Jan", ideas)
        self.assertFalse([i for i in ideas if "Jun" in i])
        _, ideas = self.holidays("2026", "on", "2")
        self.assertIn("Take Mon 29 Jun and Tue 30 Jun off: 5 days off, Sat 27 Jun to Wed 1 Jul", ideas)
        self.page.fill("#bYear", "12")
        self.assertIn("1900", self.page.locator("#bSay").inner_text())
        self.assertEqual(self.page.locator("#bIdeas li").count(), 0)

    def stored(self):
        return self.page.evaluate("k => localStorage.getItem(k)", STORE)

    def gpx(self, body):
        self.page.locator("#gpx").set_input_files(
            {"name": "synthetic.gpx", "mimeType": "application/gpx+xml", "buffer": body.encode()})

    def test_breadcrumb_buddy_follows_a_gpx_trail(self):
        self.tab("Trail")
        points = "".join('<trkpt lat="0" lon="%s"/>' % x for x in ("0", "0.01", "0.02"))
        self.gpx('<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>%s</trkseg></trk></gpx>' % points)
        say = self.page.locator("#tSay")
        self.page.wait_for_function("() => document.getElementById('tSay').textContent.includes('2.22 km')")
        self.assertEqual(self.page.locator("#tMap polyline").count(), 1)
        self.page.context.grant_permissions(["geolocation"])
        self.page.context.set_geolocation({"latitude": 0.001, "longitude": 0.01})
        self.click("Follow me")
        self.page.wait_for_function("() => document.getElementById('tSay').textContent.includes('from the trail')")
        self.assertIn("111 m from the trail", say.inner_text())
        self.assertIn("1.11 km to the end", say.inner_text())
        self.click("Stop following")
        self.gpx("not a trail")
        self.page.wait_for_function("() => document.getElementById('tSay').textContent.includes('could not be read')")
        self.assertIsNone(self.stored())

    def sky(self, prefix, lat, lon, day, time):
        self.page.fill("#%sLat" % prefix, lat)
        self.page.fill("#%sLon" % prefix, lon)
        self.page.fill("#%sDate" % prefix, day)
        self.page.fill("#%sTime" % prefix, time)
        self.page.fill("#%sZone" % prefix, "0")

    def test_twinkle_tracker_and_eclipses(self):
        self.tab("Sky")
        self.sky("sky", "45", "0", "2026-01-15", "22:00")
        self.click("Show sky")
        stars = self.page.locator("#skyStars li").all_inner_texts()
        polaris = [s for s in stars if s.startswith("Polaris")]
        self.assertRegex(polaris[0], r"^Polaris: (44|45|46)\u00b0 up, towards north$")
        self.assertFalse([s for s in stars if s.startswith("Canopus")])  # never rises at 45 north
        self.assertGreater(self.page.locator("#skyMap circle").count(), 8)
        self.page.fill("#skyDate", "2025-01-01")
        self.click("Show sky")
        text = self.page.locator("#eclipses").inner_text()
        # dates and kinds as published in NASA eclipse tables (typed from memory, checked only against this page)
        for line in ("14 Mar 2025: total lunar", "29 Mar 2025: partial solar", "7 Sep 2025: total lunar",
                     "17 Feb 2026: annular solar", "3 Mar 2026: total lunar", "12 Aug 2026: total solar",
                     "28 Aug 2026: partial lunar"):
            self.assertIn(line, text)
        self.page.fill("#skyDate", "2027-03-01")
        self.click("Show sky")
        self.assertIn("2 Aug 2027: total solar", self.page.locator("#eclipses").inner_text())

    def test_eclipse_peak_is_shown_in_utc_not_the_astronomers_clock(self):
        self.tab("Sky")
        self.sky("sky", "45", "0", "2026-08-01", "00:00")
        self.click("Show sky")
        line = [t for t in self.page.locator("#eclipses li").all_inner_texts() if t.startswith("12 Aug 2026")][0]
        hour, minute = map(int, re.search(r"peak about (\d\d):(\d\d) UTC", line).groups())
        # NASA lists greatest eclipse at 17:47:06 on its uniform clock, about 17:45:55 UTC
        self.assertLessEqual(abs(hour * 60 + minute - (17 * 60 + 46)), 0)

    def test_sky_notes_say_what_the_lists_hold(self):
        self.tab("Sky")
        text = self.page.locator("body").inner_text()
        self.assertIn("44 bright stars", text)
        self.assertIn("Very faint penumbral eclipses may be left out", text)

    def test_shady_seat_sleuth(self):
        self.tab("Seat")
        answer = self.page.locator("#seatSay")
        self.sky("seat", "0", "0", "2026-03-20", "07:00")  # just after an equinox sunrise: sun due east
        self.page.select_option("#heading", "0")
        self.click("Which side?")
        self.assertIn("Sit on the left", answer.inner_text())
        self.assertRegex(answer.inner_text(), r"(89|90|91)\u00b0")
        self.page.fill("#seatTime", "17:00")  # setting in the west
        self.click("Which side?")
        self.assertIn("Sit on the right", answer.inner_text())
        self.page.select_option("#heading", "270")
        self.click("Which side?")
        self.assertIn("ahead", answer.inner_text())
        self.page.fill("#seatTime", "00:00")
        self.click("Which side?")
        self.assertIn("below the horizon", answer.inner_text())

    def test_halfway_huddle(self):
        self.tab("Meet")
        self.page.fill("#spots", "0, 0\n0, 10")
        self.click("Find the middle")
        out = self.page.locator("#meetOut").inner_text()
        self.assertIn("0.000, 5.000", out)
        self.assertEqual(out.count("556 km"), 2)
        self.page.fill("#spots", "nowhere")
        self.click("Find the middle")
        self.assertIn("latitude, longitude", self.page.locator("#meetOut").inner_text())

    def test_look_it_up_elsewhere_is_plain_links(self):
        self.tab("Elsewhere")
        links = self.page.locator("#tab-links a")
        self.assertGreaterEqual(links.count(), 6)
        for a in links.all():
            self.assertTrue(a.get_attribute("href").startswith("https://"))
            self.assertIn("noopener", a.get_attribute("rel"))
            self.assertGreaterEqual(a.bounding_box()["height"], 43.5)

    def test_new_parts_fit_a_narrow_screen(self):
        self.page.set_viewport_size({"width": 360, "height": 800})
        for name in ("Trail", "Sky", "Seat", "Meet", "Elsewhere"):
            self.tab(name)
            if name == "Sky":
                self.sky("sky", "45", "0", "2026-01-15", "22:00")
                self.click("Show sky")
            self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 360, name)
            small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea')]
                .filter(e => e.type !== 'file' && e.offsetParent)
                .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                .map(e => e.outerHTML.slice(0, 80))""")
            self.assertEqual(small, [], name)
            unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
            self.assertEqual(unnamed, [], name)


class Claims(unittest.TestCase):
    def test_only_sourced_position_and_seat_claims(self):
        text = SOURCE.read_text("utf8")
        self.assertIn("several metres out, and more near buildings, bridges and trees", text)
        self.assertNotIn("roof may shade", text)


if __name__ == "__main__":
    unittest.main()
