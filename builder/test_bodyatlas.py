"""Anatomy Armadillo (3D body atlas) source page, served over a local port with its real data, so its own CSP applies."""
import functools
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources/apps/APPS-GUID-AnatomyArmadillo-v0.1.0.html"
DATA = ROOT / "sources/vendor/bodyparts3d"
GROUPS = ("bones", "muscles", "organs")
# how many canvas pixels differ from the top left one, which is background
PAINTED = """()=>{const c=document.getElementById('view'),g=document.createElement('canvas');g.width=c.width;g.height=c.height;
const x=g.getContext('2d');x.drawImage(c,0,0);const d=x.getImageData(0,0,g.width,g.height).data;let n=0;
for(let i=0;i<d.length;i+=4)if(d[i]!==d[0]||d[i+1]!==d[1]||d[i+2]!==d[2]||d[i+3]!==d[3])n++;return n}"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Data(unittest.TestCase):
    def test_each_group_file_holds_exactly_the_meshes_its_index_names(self):
        index = json.loads((DATA / "index.json").read_text("utf-8"))
        self.assertEqual(sorted(index["groups"]), sorted(GROUPS))
        for group, parts in index["groups"].items():
            raw = gzip.decompress((DATA / (group + ".bin.gz")).read_bytes())
            self.assertEqual(len(raw), sum(6 * nv + 2 * ni for _, nv, ni in parts), group)
            at = 0
            for name, nv, ni in parts:
                self.assertTrue(name and 0 < nv <= 65535 and ni % 3 == 0, name)
                indices = memoryview(raw)[at + 6 * nv: at + 6 * nv + 2 * ni].cast("H")
                self.assertLess(max(indices), nv, name)
                at += 6 * nv + 2 * ni
        # the source files the wrist bands under organs; they belong with the muscles
        self.assertEqual([n for n, _, _ in index["groups"]["organs"] if "retinaculum" in n.lower()], [])
        self.assertIn("CC BY 4.0", (DATA / "ATTRIBUTION.md").read_text("utf-8"))


class PrivacyGate(unittest.TestCase):
    """Packed numbers are not text; only these exact files are scanned like images, and a changed copy is not."""
    def run_gate(self, raw):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "mesh.bin.gz").write_bytes(raw)
            return subprocess.run([sys.executable, "-B", str(ROOT / "site/scripts/check_privacy.py"), "--root", temp],
                                  capture_output=True, text=True, env=dict(os.environ, PRIVACY_NAMES="")).returncode

    def test_the_shipped_shape_files_pass(self):
        for group in GROUPS:
            self.assertEqual(self.run_gate((DATA / (group + ".bin.gz")).read_bytes()), 0, group)

    def test_a_changed_copy_is_read_as_text_again(self):
        raw = gzip.decompress((DATA / "bones.bin.gz").read_bytes())
        self.assertEqual(self.run_gate(gzip.compress(raw + b" follow @someoneelse ")), 1)


class Built(unittest.TestCase):
    def test_the_built_mode_carries_the_page_and_its_data(self):
        out = ROOT / "site/library/body-atlas"
        self.assertIn("Anatomy Armadillo", (out / "index.html").read_text("utf-8"))
        for name in ["index.json", "ATTRIBUTION.md"] + [g + ".bin.gz" for g in GROUPS]:
            self.assertEqual((out / name).read_bytes(), (DATA / name).read_bytes(), name)


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        shutil.copy(SOURCE, Path(temp.name) / "index.html")
        for name in ["index.json"] + [g + ".bin.gz" for g in GROUPS]:
            shutil.copy(DATA / name, Path(temp.name) / name)
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=temp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        ctx = self.browser.new_context(viewport={"width": 390, "height": 800})
        self.addCleanup(ctx.close)
        self.errors, self.asked = [], []
        self.page = page = ctx.new_page()
        page.set_default_timeout(15000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:")) or self.errors.append("request " + r.url))
        page.on("request", lambda r: r.url.endswith((".gz", ".json")) and self.asked.append(r.url.rsplit("/", 1)[1]))
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def load(self):
        self.page.click("#load")
        self.page.locator("#tools").wait_for()

    def test_nothing_is_downloaded_until_asked_then_only_bones(self):
        self.assertEqual(self.asked, [])
        self.assertIn("MB", self.page.inner_text("#load"))
        self.load()
        self.assertEqual(sorted(self.asked), ["bones.bin.gz", "index.json"])
        self.assertGreater(self.page.evaluate(PAINTED), 2000)

    def test_ticking_muscles_downloads_and_draws_them(self):
        self.load()
        before = self.page.locator("#view").screenshot()
        self.page.check('[data-group="muscles"]')
        self.page.locator("#state", has_text="Muscles shown").wait_for()
        self.assertIn("muscles.bin.gz", self.asked)
        self.assertNotIn("organs.bin.gz", self.asked)
        self.assertNotEqual(self.page.locator("#view").screenshot(), before)

    def test_finding_a_part_names_it_and_can_show_it_alone(self):
        self.load()
        self.page.fill("#find", "left femur")
        self.page.locator("#found button").first.click()
        self.assertIn("femur", self.page.inner_text("#name").lower())
        all_bones = self.page.evaluate(PAINTED)
        self.page.check("#only")
        self.assertTrue(0 < self.page.evaluate(PAINTED) < all_bones)

    def test_a_tap_on_the_model_names_the_part_under_it(self):
        self.load()
        self.page.fill("#find", "left femur")
        self.page.locator("#found button").first.click()
        self.page.check("#only")
        self.page.fill("#find", "")
        box = self.page.locator("#view").bounding_box()
        hit = self.page.evaluate("""()=>{const c=document.getElementById('view'),g=document.createElement('canvas');
          g.width=c.width;g.height=c.height;const x=g.getContext('2d');x.drawImage(c,0,0);
          const d=x.getImageData(0,0,g.width,g.height).data,at=[];
          for(let i=0;i<d.length;i+=4)if(d[i+3]&&(d[i]!==d[0]||d[i+1]!==d[1]||d[i+2]!==d[2]))at.push(i/4);
          const p=at[at.length>>1];return [(p%g.width)/g.width,Math.floor(p/g.width)/g.height]}""")
        self.page.evaluate("()=>{document.getElementById('name').textContent=''}")
        self.page.mouse.click(box["x"] + hit[0] * box["width"], box["y"] + hit[1] * box["height"])
        self.assertIn("femur", self.page.inner_text("#name").lower())

    def test_buttons_turn_the_body_and_the_page_fits_a_phone(self):
        self.load()
        before = self.page.locator("#view").screenshot()
        self.page.get_by_role("button", name="Turn right").click()
        self.assertNotEqual(self.page.locator("#view").screenshot(), before)
        self.page.check('[data-group="organs"]')
        self.page.locator("#state", has_text="Organs shown").wait_for()
        self.assertTrue(self.page.evaluate("()=>document.documentElement.scrollWidth<=innerWidth"))
        small = self.page.eval_on_selector_all("main button, main label", "all=>all.filter(e=>e.offsetParent&&e.getBoundingClientRect().height<44).map(e=>e.textContent)")
        self.assertEqual(small, [])

    def test_the_credit_and_the_limit_are_on_the_page(self):
        text = self.page.inner_text("main")
        for words in ("BodyParts3D", "CC BY 4.0", "not medical advice", "male"):
            self.assertIn(words, text)


if __name__ == "__main__":
    unittest.main()
