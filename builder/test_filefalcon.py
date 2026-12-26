"""FileFalcon source page, served as is over a local port, so its own CSP applies. Synthetic files."""
import base64
import functools
import hashlib
import re
import shutil
import struct
import tempfile
import io
import sys
import threading
import unittest
import zipfile
import zlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the libraries are inlined by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-TOOL-FileFalcon-v0.1.0.html"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def png(width, height, rows=None):
    """An RGB PNG. Without rows only the header is honest (for the pixel limit)."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    raw = b"".join(b"\0" + bytes(v for px in row for v in px) for row in rows or [])
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def docx():
    """A small Word file: a heading, bold text and a two-column table."""
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    run = lambda t, b="": "<w:r>%s<w:t>%s</w:t></w:r>" % (b, t)
    para = lambda t, style="", b="": "<w:p>%s%s</w:p>" % (
        style and '<w:pPr><w:pStyle w:val="%s"/></w:pPr>' % style, run(t, b))
    row = lambda *cells: "<w:tr>%s</w:tr>" % "".join("<w:tc>%s</w:tc>" % para(c) for c in cells)
    parts = {
        "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/></Types>',
        "_rels/.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="a" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/></Relationships>',
        "word/document.xml": "<w:document %s><w:body>%s%s<w:tbl>%s%s</w:tbl></w:body></w:document>" % (
            w, para("Trip plan", "Heading1"), para("Pack early", b="<w:rPr><w:b/></w:rPr>"),
            row("Item", "Count"), row("Socks | wool", "4")),
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, body in parts.items():
            z.writestr(name, body)
    return out.getvalue()


def wav():
    """Half a second of quiet 8-bit mono sound."""
    data = bytes([128, 140] * 2000)
    return (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 8000, 1, 8)
            + b"data" + struct.pack("<I", len(data)) + data)


def exif():
    """A little-endian APP1 block: camera, date taken and a place."""
    def ifd(at, entries):
        head, tail = struct.pack("<H", len(entries)), b""
        data_at = at + 2 + 12 * len(entries) + 4
        for tag, kind, count, value in entries:
            if len(value) > 4:
                head += struct.pack("<HHII", tag, kind, count, data_at + len(tail))
                tail += value
            else:
                head += struct.pack("<HHI", tag, kind, count) + value.ljust(4, b"\0")
        return head + struct.pack("<I", 0) + tail

    def text(tag, value):
        return (tag, 2, len(value) + 1, value.encode() + b"\0")

    def angle(tag, d, m, s):
        return (tag, 5, 3, struct.pack("<6I", d, 1, m, 1, s, 1))

    def first(sub, gps):
        return ifd(8, [text(0x10F, "TestMake"), text(0x110, "TestCam 3000"),
                       (0x8769, 4, 1, struct.pack("<I", sub)), (0x8825, 4, 1, struct.pack("<I", gps))])

    sub_at = 8 + len(first(0, 0))
    sub = ifd(sub_at, [text(0x9003, "2001:02:03 04:05:06")])
    gps_at = sub_at + len(sub)
    gps = ifd(gps_at, [text(1, "N"), angle(2, 51, 30, 0), text(3, "W"), angle(4, 0, 7, 30)])
    body = b"Exif\0\0II*\0" + struct.pack("<I", 8) + first(sub_at, gps_at) + sub + gps
    return b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body


class FileFalcon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.temp = Path(temp.name)
        (cls.temp / "index.html").write_text(expand_source(str(SOURCE)), "utf8", newline="")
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
        page.set_default_timeout(8000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: (self.errors.append("dialog " + d.message), d.dismiss()))
        page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def open(self, name, data):
        self.page.evaluate("() => document.getElementById('report').hidden = true")
        files = data if isinstance(data, str) else {"name": name, "mimeType": "application/octet-stream", "buffer": data}
        self.page.locator("#file").set_input_files(files)
        self.page.wait_for_selector("#report[data-done]:not([hidden])")

    def text(self, selector):
        return self.page.locator(selector).text_content()

    def jpeg(self):
        url = self.page.evaluate("""() => { const c = document.createElement('canvas'); c.width = 80; c.height = 60;
            const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 80, 60); return c.toDataURL('image/jpeg'); }""")
        raw = base64.b64decode(url.split(",")[1])
        return raw[:2] + exif() + raw[2:]

    def pixel(self, x, y):
        return self.page.evaluate("([x, y]) => [...document.getElementById('photo').getContext('2d')"
                                  ".getImageData(x, y, 1, 1).data].slice(0, 3)", [x, y])

    def add_box(self, left, top, width, height, how="black"):
        self.page.select_option("#how", how)
        for key, value in (("#boxX", left), ("#boxY", top), ("#boxW", width), ("#boxH", height)):
            self.page.fill(key, str(value))
        self.page.locator("#boxH").press("Enter")

    def saved_copy(self):
        with self.page.expect_download() as download:
            self.page.get_by_role("button", name="Save a tidy copy", exact=True).press("Enter")
        return download.value.suggested_filename, Path(download.value.path()).read_bytes()

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertIn("img-src data:;", text)
        for tag in ("script", "style"):
            policy = re.search("%s-src ([^;\"]+)" % tag, text).group(1)
            for body in re.findall("<%s>(.*?)</%s>" % (tag, tag), text, re.S):
                digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
                self.assertIn("'sha256-%s'" % digest, policy)
        self.assertNotIn("innerHTML", text)
        self.assertEqual(self.page.title(), "FileFalcon")

    def test_content_is_compared_with_name(self):
        self.open("holiday.txt", png(1, 1, [[(1, 2, 3)]]))
        self.assertIn("PNG image", self.text("#kind"))
        self.assertIn("does not match", self.text("#match"))
        self.open("holiday.PNG", png(1, 1, [[(1, 2, 3)]]))
        self.assertIn("name fits", self.text("#match"))
        for name, data, kind in (("a.jpg", b"%PDF-1.7\n\0", "PDF"), ("a.docx", b"PK\x03\x04\0\0\0\0", "ZIP"),
                                 ("photo.jpg", b"MZ\x90\0\x03\0\0\0", "Windows program")):
            self.open(name, data)
            self.assertIn(kind, self.text("#kind"))
        self.assertIn("does not match", self.text("#match"))

    def test_markup_is_only_ever_text(self):
        for name, kind, data in (("a.html", "HTML", "<!doctype html><img src=x onerror=alert(1)><script>alert(2)</script>"),
                                 ("a.svg", "SVG", "<svg xmlns='http://www.w3.org/2000/svg' onload='alert(3)'></svg>"),
                                 ("<img src=x>.txt", "Text", "<b>bold</b>")):
            self.open(name, data.encode())
            self.assertIn(kind, self.text("#kind"))
            self.assertEqual(self.text("#view pre"), data)
            self.assertEqual(self.page.locator("#report img, #report script, #report svg, #report b b").count(), 0)

    def test_json_is_indented_without_changing_values(self):
        self.open("a.json", b'{"big":12345678901234567890,"s":"a,{b}\\"","list":[1,[]]}')
        shown = self.text("#view pre")
        self.assertIn('{\n  "big": 12345678901234567890,\n  "s": "a,{b}\\"",\n  "list": [\n    1,\n    []\n  ]\n}', shown)
        self.open("a.json", b"{broken")
        self.assertIn("not valid JSON", self.text("#view"))
        self.assertEqual(self.text("#view pre"), "{broken")
        self.open("deep.json", b"[" * 3000 + b"1" + b"]" * 3000)
        self.assertLess(len(self.text("#view pre")), 200001)

    def test_csv_table_and_row_limit(self):
        self.open("a.csv", b'name,note\r\n"Smith, J","said ""hi""\nthen left"\r\n<i>x</i>,2\r\n')
        cells = self.page.locator("#view td").all_text_contents()
        self.assertEqual(cells, ["name", "note", "Smith, J", 'said "hi"\nthen left', "<i>x</i>", "2"])
        self.open("many.csv", "".join("%d;b\n" % n for n in range(900)).encode())
        self.assertEqual(self.page.locator("#view tr").count(), 500)
        self.assertEqual(self.page.locator("#view tr").first.locator("td").count(), 2)
        self.assertIn("first 500 rows", self.text("#view"))

    def test_long_text_is_cut_and_said(self):
        self.open("long.txt", b"a" * 1500000)
        self.assertEqual(len(self.text("#view pre")), 200000)
        self.assertIn("Only the start", self.text("#view"))

    def test_hex_and_sha256(self):
        data = bytes(range(256)) * 40
        self.open("a.bin", data)
        self.assertIn("Unknown", self.text("#kind"))
        shown = self.text("#view pre")
        self.assertTrue(shown.startswith("00000000  00 01 02 03"), shown[:60])
        self.assertEqual(len(shown.strip().split("\n")), 256)
        self.page.wait_for_function("() => document.getElementById('hash').textContent.length === 64")
        self.assertEqual(self.text("#hash"), hashlib.sha256(data).hexdigest())

    def test_large_file_is_named_but_not_read(self):
        big = self.temp / "big.zip"
        with big.open("wb") as handle:
            handle.write(b"PK\x03\x04")
            handle.truncate(50 * 1024 * 1024 + 1)
        self.open("big.zip", str(big))
        self.assertIn("ZIP", self.text("#kind"))
        self.assertIn("over 50 MB", self.text("#view"))
        self.assertIn("Not worked out", self.text("#hash"))

    def test_photo_details_are_shown(self):
        self.open("trip.jpg", self.jpeg())
        facts = self.text("#exif")
        for part in ("2001:02:03 04:05:06", "TestMake TestCam 3000", "51.500000, -0.125000"):
            self.assertIn(part, facts)
        self.open("plain.png", png(1, 1, [[(1, 2, 3)]]))
        self.assertIn("No EXIF date, camera or location", self.text("#exif"))

    def test_tidy_copy_drops_metadata(self):
        source = self.jpeg()
        self.assertIn(b"TestCam", source)
        self.open("trip.jpg", source)
        name, copy = self.saved_copy()
        self.assertEqual(name, "picture-tidy.jpg")
        self.assertEqual(copy[:3], b"\xff\xd8\xff")
        for part in (b"Exif", b"TestCam", b"TestMake", b"2001:02:03"):
            self.assertNotIn(part, copy)
        self.open("copy.jpg", copy)
        self.assertIn("No EXIF date, camera or location", self.text("#exif"))

    def red(self, width=400, height=40):
        self.open("red.png", png(width, height, [[(255, 0, 0)] * width] * height))
        self.page.wait_for_selector("#photo")

    def test_a_blur_never_uncovers_a_black_out(self):
        self.red(80, 80)
        self.add_box(0, 0, 100, 100, "black")
        self.add_box(0, 0, 100, 100, "blur")
        self.assertEqual(self.pixel(40, 40), [0, 0, 0])

    def test_a_box_covers_its_whole_far_edge(self):
        self.red()
        self.add_box(25.2, 0, 24.95, 100)
        self.assertEqual(self.pixel(200, 5), [0, 0, 0])

    def test_details_and_copy_name_claim_no_more_than_is_checked(self):
        self.open("IMG_20010203_0405.png", png(1, 1, [[(1, 2, 3)]]))
        self.assertIn("No EXIF date", self.text("#exif"))
        self.assertIn("other hidden details", self.text("#exif"))
        self.assertEqual(self.saved_copy()[0], "picture-tidy.png")

    def test_cover_boxes_from_the_keyboard(self):
        rows = [[(255, 255, 255) if (x // 2 + y // 2) % 2 else (200, 0, 0) for x in range(100)] for y in range(100)]
        self.open("card.png", png(100, 100, rows))
        before = [self.pixel(x, 20) for x in range(10, 50, 2)]
        self.add_box(10, 10, 40, 20, "blur")
        after = [self.pixel(x, 20) for x in range(10, 50, 2)]
        spread = lambda values: max(v[1] for v in values) - min(v[1] for v in values)
        self.assertEqual(spread(before), 255)
        self.assertLess(spread(after), 40)
        self.add_box(60, 60, 30, 30)
        self.assertEqual(self.pixel(75, 75), [0, 0, 0])
        name, copy = self.saved_copy()
        self.assertEqual(name, "picture-tidy.png")
        self.page.get_by_role("button", name="Remove box 2", exact=True).press("Enter")
        self.assertNotEqual(self.pixel(75, 75), [0, 0, 0])
        self.open("copy.png", copy)
        self.assertEqual(self.pixel(75, 75), [0, 0, 0])

    def test_cover_box_by_dragging(self):
        self.open("white.png", png(100, 100, [[(255, 255, 255)] * 100] * 100))
        self.page.select_option("#how", "black")
        photo = self.page.locator("#photo")
        photo.scroll_into_view_if_needed()
        box = photo.bounding_box()
        at = lambda f: (box["x"] + box["width"] * f, box["y"] + box["height"] * f)
        self.page.mouse.move(*at(0.2))
        self.page.mouse.down()
        self.page.mouse.move(*at(0.6), steps=4)
        self.page.mouse.up()
        self.assertEqual(self.pixel(40, 40), [0, 0, 0])
        self.assertEqual(self.pixel(80, 80), [255, 255, 255])

    def test_many_comments_do_not_freeze_the_page(self):
        self.open("trap.txt", b"<!--" + b"--><!--" * 280)
        self.assertNotIn("SVG", self.text("#kind"))
        self.open("drawing.svg", b"<?xml version='1.0'?>\n<!-- a -->\n<!-- b -->\n<!DOCTYPE svg>\n<svg></svg>")
        self.assertIn("SVG drawing", self.text("#kind"))

    def test_hostile_files_do_not_break_the_page(self):
        self.open("bomb.png", png(60000, 60000))
        self.assertIn("too large to open", self.text("#view"))
        self.open("cut.jpg", b"\xff\xd8\xff\xe1\xff\xffExif\0\0II*\0\xff\xff\xff\x7f")
        self.assertIn("could not be opened", self.text("#view"))
        self.assertEqual(self.page.locator("#view pre").count(), 1)
        loop = b"Exif\0\0MM\0*" + struct.pack(">IHHHIII", 8, 1, 0x10F, 2, 0xFFFFFFFF, 0xFFFFFFF0, 8)
        self.open("loop.jpg", b"\xff\xd8\xff\xe1" + struct.pack(">H", len(loop) + 2) + loop + b"\xff\xd9")
        self.open("empty.txt", b"")
        self.assertIn("Empty", self.text("#kind"))

    def markdown(self):
        with self.page.expect_download() as download:
            self.page.get_by_role("button", name="Save as Markdown", exact=True).press("Enter")
        return download.value.suggested_filename, Path(download.value.path()).read_text("utf8")

    def test_csv_saves_as_a_markdown_table(self):
        self.open("shop.list.csv", b'item,note\r\nmilk,"2 | cold\nsoon"\r\neggs\r\n')
        name, text = self.markdown()
        self.assertEqual(name, "shop.list.md")
        self.assertEqual(text, "| item | note |\n| --- | --- |\n| milk | 2 \\| cold soon |\n| eggs |  |\n")

    def test_html_saves_as_markdown_without_running_or_loading_it(self):
        self.open("page.html", b"<!doctype html><title>t</title><style>p{}</style><h1>Head</h1>"
                  b"<p>Some <b>bold</b> <a href='https://example.org/a?one=1' onclick='alert(4)'>link</a> <a href='javascript:alert(1)'>bad</a></p>"
                  b"<img src='https://example.org/x.png' onerror='alert(2)'><script>alert(3)</script>"
                  b"<ul><li style='color:red'>one</li></ul><table><tr><th>a</th></tr><tr><td>1</td></tr></table>")
        name, text = self.markdown()
        self.assertEqual(name, "page.md")
        for part in ("# Head", "**bold**", "[link](https://example.org/a?one=1)", " bad", "one", "| a |\n| --- |\n| 1 |"):
            self.assertIn(part, text)
        for part in ("alert", "javascript:", "x.png", "p{}"):
            self.assertNotIn(part, text)

    def test_markdown_escapes_hold_after_a_backslash(self):
        self.open("odd.html", rb"<table><tr><th><code>x\|y</code></th><th>b</th></tr><tr><td>p|q\</td><td>\&lt;i&gt;</td></tr></table>"
                  rb"<p><a href='https://example.org/a\)b' title='t\\'>end</a></p>")
        text = self.markdown()[1]
        for part in (r"| `x\|y` | b |", r"| p\|q\\ | \\\<i> |", r'(https://example.org/a\\\)b "t\\\\")'):
            self.assertIn(part, text)

    def test_word_saves_as_markdown(self):
        self.open("Report.DOCX", docx())
        name, text = self.markdown()
        self.assertEqual(name, "Report.md")
        for part in ("# Trip plan", "**Pack early**", "| Item | Count |\n| --- | --- |\n| Socks \\| wool | 4 |"):
            self.assertIn(part, text)

    def test_markdown_is_offered_only_where_it_works(self):
        button = self.page.get_by_role("button", name="Save as Markdown", exact=True)
        for name, data in (("a.txt", b"words"), ("a.zip", b"PK\x03\x04\0\0\0\0"), ("p.png", png(1, 1, [[(1, 2, 3)]]))):
            self.open(name, data)
            self.assertFalse(button.is_visible(), name)
        self.open("broken.docx", b"PK\x03\x04\0\0\0\0")
        button.press("Enter")
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('could not be turned')")

    def test_media_policy_allows_blob_only(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(re.findall("media-src ([^;\"]+)", text), ["blob:"])

    def test_sound_plays_from_a_blob_address(self):
        self.open("beep.wav", wav())
        player = self.page.locator("#view audio")
        self.assertTrue(player.evaluate("e => e.controls && !e.autoplay && e.src.startsWith('blob:')"))
        self.assertTrue(player.get_attribute("aria-label"))
        self.page.wait_for_function("() => document.querySelector('#view audio').duration > 0.4")
        self.assertIn("Playback Puffin", self.text("#view"))
        self.assertGreaterEqual(player.bounding_box()["height"], 44)
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        address = player.get_attribute("src")
        self.open("a.txt", b"words")
        self.assertEqual(self.page.locator("#view audio").count(), 0)
        self.assertFalse(self.page.evaluate("u => fetch(u).then(() => true, () => false)", address))
        self.errors.clear()  # the refused fetch above is reported by the page's policy

    def test_video_plays(self):
        data = self.page.evaluate("""() => new Promise(done => {
            const c = document.createElement('canvas'); c.width = 640; c.height = 360; const g = c.getContext('2d');
            const r = new MediaRecorder(c.captureStream(30), {mimeType: 'video/webm'}), parts = [];
            r.ondataavailable = e => parts.push(e.data);
            r.onstop = async () => done(Array.from(new Uint8Array(await new Blob(parts).arrayBuffer())));
            let n = 0; const t = setInterval(() => { g.fillStyle = n % 2 ? '#f00' : '#00f'; g.fillRect(0, 0, 640, 360);
              if (++n > 10) { clearInterval(t); r.stop(); } }, 40);
            r.start(); })""")
        self.open("clip.webm", bytes(data))
        self.page.wait_for_function("() => document.querySelector('#view video').videoWidth === 640")
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)

    def test_media_the_browser_cannot_play_is_said(self):
        self.open("broken.mp4", b"\0\0\0\x18ftypisom\0\0\0\0isommp41" + bytes(64))
        expect(self.page.locator("#view")).to_contain_text("This browser cannot play this file")
        self.assertEqual(self.page.locator("#view video, #view audio").count(), 0)
        self.assertEqual(self.page.locator("#view pre").count(), 1)

    def test_a_name_alone_gets_no_player(self):
        self.open("fake.mp3", b"just words")
        self.assertEqual(self.page.locator("#view video, #view audio").count(), 0)

    def test_nothing_about_files_is_saved(self):
        self.open("secret.txt", b"secret words")
        self.assertEqual(self.page.evaluate("() => Object.keys(localStorage)"), [])
        self.page.locator("#look").click()
        self.assertEqual(self.page.evaluate("() => Object.keys(localStorage)"), ["hub.prefs.v1"])
        self.assertNotIn("secret", self.page.evaluate("() => localStorage.getItem('hub.prefs.v1')"))

    def test_fits_narrow_screen_in_light_and_dark(self):
        wide = ",".join("column%d" % n for n in range(30))
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name, data in (("a" * 120 + ".csv", wide.encode()), ("p.png", png(900, 2, [[(0, 0, 0)] * 900] * 2))):
                self.open(name, data)
                if name == "p.png":
                    self.add_box(0, 0, 10, 100)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)


if __name__ == "__main__":
    unittest.main()
