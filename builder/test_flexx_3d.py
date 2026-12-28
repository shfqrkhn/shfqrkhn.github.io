"""FlexxFiles offers a 3D view for the planned exercises only: a separate page, fetched only when opened."""
import base64
import functools
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import gzip
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "sources/apps/APPS-LIFE-FlexxFiles-v2.7.0.html"
DATA = ROOT / "sources/vendor/talktofit"
OUT = ROOT / "site/apps/flexxfiles-workout-log"
SEXES = ("male", "female")


def source():
    return APP.read_text("utf-8")


def planned():
    for block in re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', source(), re.S):
        data = json.loads(block)
        if isinstance(data, dict) and "plan" in data:
            names = set()
            def walk(node):
                if isinstance(node, dict):
                    if "id" in node and "subs" in node:
                        names.add(node["name"])
                    node = list(node.values())
                if isinstance(node, list):
                    for item in node:
                        walk(item)
            walk(data["plan"])
            return names
    raise AssertionError("no plan in FlexxFiles")


def mapping():
    return json.loads(re.search(r"const FLEXX_3D=(\{.*?\});", source()).group(1))


def files_of(clip_id, sex):
    raw = gzip.decompress((DATA / "clips" / ("%s-%s.bin.gz" % (clip_id, sex))).read_bytes())
    head = json.loads(raw[8:struct.unpack("<I", raw[4:8])[0]].rstrip(b"\0 "))
    gear = [head.get("prop"), head.get("stationary")] + [p[0] for p in head.get("pieces", [])] + head.get("rigid", [])
    names = [("equipment", g) for g in gear if g] + [("rigs", head["rig"])]
    return [DATA / folder / (name + ext) for folder, name in names for ext in (".json", ".bin.gz")]


class Data(unittest.TestCase):
    def test_every_planned_exercise_and_nothing_else_has_a_3d_view(self):
        self.assertEqual(len(planned()), 12)
        self.assertEqual(set(mapping()), planned())

    def test_every_file_a_view_needs_is_shipped_and_no_other(self):
        wanted = {DATA / "skins" / (sex + ".jpg") for sex in SEXES}
        for clip_id in mapping().values():
            for sex in SEXES:
                wanted.add(DATA / "clips" / ("%s-%s.bin.gz" % (clip_id, sex)))
                wanted.update(files_of(clip_id, sex))
        shipped = {p for folder in ("clips", "rigs", "equipment", "skins") for p in (DATA / folder).iterdir()}
        self.assertEqual(sorted(shipped), sorted(wanted))
        listed = json.loads((DATA / "exercises.json").read_text("utf-8"))
        self.assertEqual(set(listed), set(mapping().values()))

    def test_licences_travel_with_the_files(self):
        for name, holder in (("LICENSE-talktofit", "Mustafa Cihat"), ("LICENSE-three", "three.js authors"), ("LICENSE-gym3d", "Permission is hereby granted")):
            self.assertIn(holder, (DATA / name).read_text("utf-8"), name)

    def test_the_players_ids_come_from_the_browsers_uuid_maker(self):
        script = (DATA / "player.js").read_text("utf-8")
        self.assertIn("crypto.randomUUID()", script)
        self.assertNotIn("Math.random()*4294967295", script)  # three.js's own id maker

    def test_the_shipped_files_pass_the_privacy_gate(self):
        run = subprocess.run([sys.executable, "-B", str(ROOT / "site/scripts/check_privacy.py"), "--root", str(DATA)],
                             capture_output=True, text=True, env=dict(os.environ, PRIVACY_NAMES=""))
        self.assertEqual(run.returncode, 0, run.stdout[-1500:])


class Built(unittest.TestCase):
    def test_the_viewer_and_its_data_are_published_beside_the_app(self):
        for path in DATA.rglob("*"):
            if path.is_file():
                rel = path.relative_to(DATA).as_posix()
                where = OUT / "3d" / (rel if rel == "player.js" or rel.startswith("LICENSE") else "data/" + rel)
                self.assertEqual(where.read_bytes(), path.read_bytes(), rel)
        for name in ("index.html", "viewer.js"):
            self.assertTrue((OUT / "3d" / name).is_file(), name)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "site")))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/apps/flexxfiles-workout-log/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        ctx = self.browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
        self.addCleanup(ctx.close)
        self.errors, self.asked = [], []
        self.page = page = ctx.new_page()
        page.set_default_timeout(30000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url.split("/apps/")[0], "data:", "blob:", "file:")) or self.errors.append("request " + r.url))
        page.on("request", lambda r: "/3d/" in r.url and self.asked.append(r.url.split("/3d/", 1)[1]))

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def test_the_card_links_to_the_view_and_fetches_nothing_until_tapped(self):
        page = self.page
        page.goto(self.url)
        page.wait_for_selector("body.ready")
        page.click("[data-action=start-workout]")
        page.wait_for_selector("#view-train details.guide")
        name = page.locator("#view-train .current-exercise").first.inner_text()
        page.locator("#view-train details.guide summary").first.click()
        link = page.locator("#view-train details.guide").first.locator("a.view3d")
        self.assertEqual(link.get_attribute("href"), "3d/?e=" + mapping()[name])
        self.assertEqual(link.get_attribute("target"), "_blank")
        self.assertIn("noopener", link.get_attribute("rel"))
        self.assertGreaterEqual(link.bounding_box()["height"], 44)
        self.assertEqual(page.evaluate("exercise3dHtml('Hack Squat')"), "")
        self.assertEqual(page.evaluate("exercise3dHtml('toString')"), "")
        self.assertEqual(self.asked, [])

    def test_a_saved_file_offers_no_link_it_cannot_open(self):
        self.page.goto((OUT / "index.html").as_uri())
        self.page.wait_for_selector("body.ready")
        self.assertEqual(self.page.evaluate("exercise3dHtml('Leg Press')"), "")

    def show(self, query):
        self.page.goto(self.url + "3d/" + query)
        self.page.wait_for_selector("body[data-state]")
        return self.page.get_attribute("body", "data-state")

    def colours(self):
        # Counted in a blank page: the viewer's own policy need not allow it, and no image library is needed.
        shot = base64.b64encode(self.page.locator("#view").screenshot()).decode()
        counter = self.page.context.new_page()
        try:
            return counter.evaluate("""async data => {
                const image = new Image(); image.src = 'data:image/png;base64,' + data; await image.decode();
                const canvas = document.createElement('canvas'); canvas.width = image.width; canvas.height = image.height;
                const context = canvas.getContext('2d'); context.drawImage(image, 0, 0);
                const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
                return new Set(new Uint32Array(pixels.buffer)).size;
            }""", shot)
        finally:
            counter.close()

    def test_every_view_draws_a_moving_body_for_both_bodies(self):
        for name, clip_id in mapping().items():
            for sex in SEXES:
                with self.subTest(name=name, sex=sex):
                    self.assertEqual(self.show("?e=%s&body=%s" % (clip_id, sex)), "ready")
                    self.assertIn("data/clips/%s-%s.bin.gz" % (clip_id, sex), self.asked)
                    self.assertGreater(self.colours(), 100)

    def test_the_view_says_what_it_shows_and_that_no_coach_checked_it(self):
        self.show("?e=dumbbell-goblet-squat")
        text = self.page.inner_text("body")
        for part in ("Goblet Squat", "Quads", "not checked by a coach"):
            self.assertIn(part, text)
        first = self.page.locator("#view").screenshot()
        self.page.wait_for_timeout(700)
        self.assertNotEqual(first, self.page.locator("#view").screenshot(), "the body moves")
        self.page.click("#female")
        self.page.wait_for_selector("body[data-state=ready]")
        self.assertIn("data/clips/dumbbell-goblet-squat-female.bin.gz", self.asked)
        self.assertEqual(self.page.get_attribute("#female", "aria-pressed"), "true")
        for button in self.page.locator("button").all():
            self.assertGreaterEqual(button.bounding_box()["height"], 44)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"))

    def test_the_view_follows_the_easier_reading_setting(self):
        size = "parseFloat(getComputedStyle(document.documentElement).fontSize)"
        self.show("?e=dumbbell-goblet-squat")
        plain = self.page.evaluate(size)
        self.page.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({easy: true}))")
        self.show("?e=dumbbell-goblet-squat")
        self.assertAlmostEqual(self.page.evaluate(size), plain * 1.1875, places=1)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"))

    def test_an_unknown_exercise_fetches_no_data(self):
        for query in ("", "?e=../../x", "?e=toString"):
            self.assertEqual(self.show(query), "none", query)
        self.assertEqual([a for a in self.asked if a.startswith(("data/clips", "data/rigs", "data/equipment"))], [])


if __name__ == "__main__":
    unittest.main()
