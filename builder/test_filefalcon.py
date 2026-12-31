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
from xml.etree import ElementTree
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


def zipped(parts, method=zipfile.ZIP_DEFLATED):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", method) as z:
        for name, body in parts.items():
            z.writestr(name, body)
    return out.getvalue()


RELS = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>'
OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def rels(*items):
    return RELS % "".join('<Relationship Id="%s" Type="%s/%s" Target="%s"/>' % (i, OFFICE, kind, to) for i, kind, to in items)


def xlsx():
    """Two sheets (the second listed first, to check the order), shared and inline words, a date, a gap and a formula."""
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="%s"' % OFFICE
    sheet = lambda rows: "<worksheet %s><sheetData>%s</sheetData></worksheet>" % (ns, rows)
    return zipped({
        "xl/workbook.xml": '<workbook %s><sheets><sheet name="Costs" sheetId="2" r:id="b"/>'
            '<sheet name="Spare" sheetId="1" state="hidden" r:id="a"/></sheets></workbook>' % ns,
        "xl/_rels/workbook.xml.rels": rels(("a", "worksheet", "worksheets/sheet1.xml"), ("b", "worksheet", "/xl/worksheets/sheet2.xml")),
        "xl/sharedStrings.xml": '<sst %s><si><t>Item</t></si><si><r><t>Te</t></r><r><t>a | *bags*</t></r><rPh><t>no</t></rPh></si></sst>' % ns,
        "xl/styles.xml": '<styleSheet %s><numFmts><numFmt numFmtId="164" formatCode="[$-809]dd/mm/yyyy"/></numFmts>'
            '<cellXfs><xf numFmtId="0"/><xf numFmtId="164"/></cellXfs></styleSheet>' % ns,
        "xl/worksheets/sheet1.xml": sheet('<row r="1"><c r="A1" t="inlineStr"><is><t>kept</t></is></c></row>'),
        "xl/worksheets/sheet2.xml": sheet(
            '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1" t="str"><v>When</v></c></row>'
            '<row r="3"><c r="A3" t="s"><v>1</v></c><c r="B3"><f>1+2</f><v>3</v></c><c r="C3" s="1"><v>45292</v></c></row>'),
    })


def pptx():
    """Two slides in an order that differs from their file names: a title, indented points, a table and a speaker note."""
    ns = ('xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
          'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="%s"' % OFFICE)
    para = lambda t, lvl=0: '<a:p><a:pPr lvl="%d"/><a:r><a:t>%s</a:t></a:r></a:p>' % (lvl, t)
    shape = lambda kind, body: ('<p:sp><p:nvSpPr><p:nvPr>%s</p:nvPr></p:nvSpPr><p:txBody>%s</p:txBody></p:sp>'
                                % (kind and '<p:ph type="%s"/>' % kind, body))
    cell = lambda t: "<a:tc><a:txBody>%s</a:txBody></a:tc>" % para(t)
    table = "<p:graphicFrame><a:graphic><a:graphicData><a:tbl>%s</a:tbl></a:graphicData></a:graphic></p:graphicFrame>" % (
        "".join("<a:tr>%s%s</a:tr>" % (cell(a), cell(b)) for a, b in (("Day", "Plan"), ("One", "Walk"))))
    slide = lambda body, more="": "<p:sld %s%s><p:cSld><p:spTree>%s</p:spTree></p:cSld></p:sld>" % (ns, more, body)
    return zipped({
        "ppt/presentation.xml": '<p:presentation %s><p:sldIdLst><p:sldId id="256" r:id="s2"/><p:sldId id="257" r:id="s1"/>'
            '</p:sldIdLst></p:presentation>' % ns,
        "ppt/_rels/presentation.xml.rels": rels(("s1", "slide", "slides/slide1.xml"), ("s2", "slide", "slides/slide2.xml")),
        "ppt/slides/slide1.xml": slide(table, ' show="0"'),
        "ppt/slides/slide2.xml": slide(shape("title", para("Spring outing")) + shape("", para("Bring water") + para("two bottles", 1))),
        "ppt/slides/_rels/slide2.xml.rels": rels(("n", "notesSlide", "../notesSlides/notesSlide1.xml")),
        "ppt/notesSlides/notesSlide1.xml": "<p:notes %s><p:cSld><p:spTree>%s%s</p:spTree></p:cSld></p:notes>" % (
            ns, shape("sldNum", para("7")), shape("body", para("Say hello first"))),
    })


def pdf(*streams, trailer=b""):
    """A bare PDF: one compressed content stream for each page."""
    out = b"%PDF-1.7\n"
    for n, body in enumerate(streams):
        out += b"%d 0 obj\n<< /Filter /FlateDecode >>\nstream\n%s\nendstream\nendobj\n" % (n + 1, zlib.compress(body))
    return out + b"trailer\n<< " + trailer + b" >>\n%%EOF\n"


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

    def test_resume_restores_scroll_after_reload(self):
        self.page.set_viewport_size({"width": 390, "height": 400})
        self.page.evaluate("()=>window.scrollTo(0, 1000000000)")
        self.page.wait_for_timeout(450)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.filefalcon.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.wait_for_timeout(400)
        restored = self.page.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=60)

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        built = expand_source(str(SOURCE)).replace("\r\n", "\n")  # pins are checked on what the build ships
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertIn("img-src data:;", text)
        for tag in ("script", "style"):
            policy = re.search("%s-src ([^;\"]+)" % tag, built).group(1)
            for body in re.findall("<%s>(.*?)</%s>" % (tag, tag), built, re.S):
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

    def test_excel_saves_each_sheet_as_a_table(self):
        self.open("Spend.xlsx", xlsx())
        name, text = self.markdown()
        self.assertEqual(name, "Spend.md")
        self.assertEqual(text, "## Costs\n\n| Item |  | When |\n| --- | --- | --- |\n| Tea \\| \\*bags\\* | 3 | 2024-01-01 |\n"
                               "\n## Spare (hidden sheet)\n\n| kept |\n| --- |\n")

    def test_slides_save_in_show_order_with_notes(self):
        self.open("talk.pptx", pptx())
        name, text = self.markdown()
        self.assertEqual(name, "talk.md")
        self.assertEqual(text, "## Slide 1: Spring outing\n\n- Bring water\n  - two bottles\n\nNotes:\n\nSay hello first\n"
                               "\n## Slide 2 (hidden)\n\n| Day | Plan |\n| --- | --- |\n| One | Walk |\n")

    def test_office_xml_entities_cdata_comments_and_broken_tags(self):
        ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:rel="%s"' % OFFICE
        def book(cell):
            return zipped({
                "xl/workbook.xml": "<?xml version='1.0'?>\n<!-- <sheet name='no'/> --><workbook %s><sheets>"
                    "<sheet name='A &amp; B &#x2713;' sheetId='1' rel:id='a'/></sheets></workbook>" % ns,
                "xl/_rels/workbook.xml.rels": rels(("a", "worksheet", "worksheets/sheet1.xml")),
                "xl/worksheets/sheet1.xml": "<worksheet %s><sheetData><row>%s</row></sheetData></worksheet>" % (ns, cell),
            })
        self.open("odd.xlsx", book('<c r="A1" t="inlineStr"><is><t>&lt;x&gt; &quot;q&quot; &amp;lt; <![CDATA[1<2 &amp;]]></t></is></c>'))
        _, text = self.markdown()
        self.assertIn("## A & B \u2713\n", text)
        self.assertIn('x> "q" &', text)
        self.assertIn("2 &amp;", text.replace("\\", ""))
        self.open("torn.xlsx", book('<c r="A1"><v>1</c></v>'))
        self.page.get_by_role("button", name="Save as Markdown", exact=True).press("Enter")
        expect(self.page.locator("#msg")).to_contain_text("could not be turned")

    def test_simple_pdf_text_saves_as_markdown(self):
        self.open("letter.pdf", pdf(b"BT (# not a heading) Tj ET BT (Caf\\351 \\223open\\224) Tj ET BT [(Sec) -20 (ond)] TJ ET",
                                    b"BT (Page two <b>) Tj ET"))
        name, text = self.markdown()
        self.assertEqual(name, "letter.md")
        self.assertEqual(text, "\\# not a heading Caf\u00e9 \u201copen\u201d Second\n\nPage two \\<b>\n")

    def test_pdf_headings_lists_and_paragraphs_save_as_markdown(self):
        self.open("plan.pdf", pdf(
            b"BT /F1 24 Tf 72 720 Td (Trip plan) Tj ET "
            b"BT /F1 12 Tf 72 690 Td (Pack early and travel) Tj 0 -14 Td (light on the day.) Tj "
            b"0 -30 Td (\\225 Water) Tj 0 -14 Td (\\225 Hat) Tj 0 -30 Td (1. Leave) Tj 0 -14 Td (2. Arrive) Tj ET",
            b"BT /F1 16 Tf 1 0 0 1 72 720 Tm (Costs) Tj /F1 12 Tf 14 TL T* [(Under) -300 (ten)] TJ (a head.) ' ET"))
        self.assertEqual(self.markdown()[1], "# Trip plan\n\nPack early and travel light on the day.\n\n- Water\n- Hat\n\n"
                                             "1. Leave\n2. Arrive\n\n## Costs\n\nUnder ten a head.\n")

    def test_pdf_and_office_limits_are_said(self):
        button = self.page.get_by_role("button", name="Save as Markdown", exact=True)
        def press(name, data, words):
            self.open(name, data)
            button.press("Enter")
            expect(self.page.locator("#msg")).to_contain_text(words)
        press("locked.pdf", pdf(b"BT (x) Tj ET", trailer=b"/Encrypt 9 0 R"), "password")
        press("scan.pdf", pdf(b"q 1 0 0 1 0 0 cm /Im0 Do Q"), "not read any text")
        press("glyphs.pdf", pdf(b"BT (\\000\\003\\000\\004) Tj ET"), "not read any text")
        press("broken.xlsx", b"PK\x03\x04\0\0\0\0", "could not be turned")
        press("bomb.pptx", zipped({"ppt/presentation.xml": b" " * (41 * 1024 * 1024)}), "could not be turned")
        with self.page.expect_download() as download:
            self.open("mixed.pdf", pdf(b"BT (Seen) Tj <0041> Tj ET"))
            button.press("Enter")
        self.assertEqual(Path(download.value.path()).read_text("utf8"), "Seen\n")
        expect(self.page.locator("#msg")).to_contain_text("Some text could not be read")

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

    def paper(self, kind):
        self.page.evaluate("() => { window.printed = 0; window.print = () => window.printed++; }")
        self.page.get_by_role("button", name=kind).press("Enter")

    def print_out(self):
        self.page.get_by_role("button", name="Print", exact=True).press("Enter")
        self.assertEqual(self.page.evaluate("window.printed"), 1)
        self.page.emulate_media(media="print")
        self.assertFalse(self.page.locator("#file").is_visible())
        self.assertFalse(self.page.locator("#paper h2").is_visible())
        self.assertTrue(self.page.locator("#paperOut").is_visible())

    def paper_fits(self):
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.page.evaluate("""() => [...document.querySelectorAll('#paper button,#paper select,#paper input,#paper textarea')]
            .filter(e => e.offsetParent && (e.getBoundingClientRect().height < 43.5 || !e.labels.length && e.tagName !== 'BUTTON'))
            .map(e => e.outerHTML.slice(0, 80))"""), [])
        self.assertEqual(self.page.evaluate("() => Object.keys(localStorage)"), [])

    def test_calendar_prints_a_month_or_a_year(self):
        self.paper("Calendar Caterpillar")
        self.page.fill("#calYear", "2028")
        self.page.select_option("#calMonth", "2")
        cells = self.page.locator("#paperOut table tbody td").all_text_contents()
        self.assertEqual(cells.index("1"), 2)  # 1 February 2028 is a Tuesday, weeks starting Sunday
        self.assertEqual([c for c in cells if c][-1], "29")
        self.page.select_option("#calStart", "1")
        self.assertEqual(self.page.locator("#paperOut table tbody td").all_text_contents().index("1"), 1)
        self.assertEqual(self.page.locator("#paperOut thead th").first.text_content(), "Mon")
        self.paper_fits()
        self.page.select_option("#calMonth", "all")
        self.assertEqual(self.page.locator("#paperOut table").count(), 12)
        self.paper_fits()
        self.print_out()
        self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", self.page.pdf(prefer_css_page_size=True))), 12)

    def test_calendar_refuses_a_bad_year(self):
        self.paper("Calendar Caterpillar")
        self.page.fill("#calYear", "12")
        self.assertEqual(self.page.locator("#paperOut table").count(), 0)
        self.assertIn("year from", self.text("#paperNote"))

    def test_booklet_folds_pages_in_order(self):
        self.paper("Booklet Badger")
        words = " ".join("word%d" % n for n in range(1500)) + " <img src=x onerror=alert(1)>"
        self.page.fill("#bookTitle", "Small guide")
        self.page.fill("#bookText", words)
        self.page.locator("#bookText").dispatch_event("change")
        sides = self.page.locator("#paperOut .side")
        pages = sides.count() * 2
        self.assertEqual(pages % 4, 0)
        self.assertGreaterEqual(pages, 8)
        numbers = [int(n) for n in self.page.locator("#paperOut .leaf").evaluate_all("e => e.map(x => x.dataset.page)")]
        self.assertEqual(numbers[:4], [pages, 1, 2, pages - 1])
        self.assertEqual(sorted(numbers), list(range(1, pages + 1)))
        body = dict(zip(numbers, self.page.locator("#paperOut .leaf .words").all_text_contents()))
        self.assertIn("Small guide", body[1])
        self.assertEqual(" ".join(body[n] for n in range(2, pages + 1)).split(), words.split())
        self.assertEqual(self.page.locator("#paperOut img").count(), 0)
        self.paper_fits()
        self.print_out()
        self.assertEqual(self.page.evaluate("""() => [...document.querySelectorAll('#paperOut .words')]
            .filter(e => e.scrollHeight > e.clientHeight).length"""), 0)
        self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", self.page.pdf(prefer_css_page_size=True))), pages // 2)

    def test_booklet_says_when_text_is_too_long(self):
        self.paper("Booklet Badger")
        self.page.locator("#bookText").evaluate("e => { e.value = 'long words here '.repeat(6000); e.dispatchEvent(new Event('change')); }")
        self.assertIn("too long", self.text("#paperNote"))
        self.assertEqual(self.page.locator("#paperOut .side").count(), 0)
        self.paper_nothing_prints()

    def paper_nothing_prints(self):
        self.page.get_by_role("button", name="Print", exact=True).press("Enter")
        self.assertEqual(self.page.evaluate("window.printed"), 0)

    def test_play_sheets_print_on_one_page(self):
        self.paper("Grid Gibbon")
        self.assertEqual(self.page.locator("#paperOut svg circle").count(), 100)
        self.page.select_option("#gameKind", "ships")
        self.assertEqual(self.page.locator("#paperOut svg[role=img]").count(), 2)
        self.paper_fits()
        self.print_out()
        self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", self.page.pdf(prefer_css_page_size=True))), 1)

    def test_nothing_about_files_is_saved(self):
        self.open("secret.txt", b"secret words")
        self.assertEqual(self.page.evaluate("() => Object.keys(localStorage)"), [])
        self.page.locator("#look").click()
        self.assertEqual(self.page.evaluate("() => Object.keys(localStorage)"), ["hub.prefs.v1"])
        self.assertNotIn("secret", self.page.evaluate("() => localStorage.getItem('hub.prefs.v1')"))

    def test_edit_hints_are_hints_not_proof(self):
        def tag(n, value, at):
            return struct.pack("<HHII", n, 2, len(value) + 1, at)
        ifd0 = 8 + 2 + 3 * 12 + 4
        soft, changed, taken = b"Pixel Mangler 9\0", b"2002:01:01 00:00:00\0", b"2001:02:03 04:05:06\0"
        sub = ifd0 + len(soft) + len(changed)
        tiff = (b"II*\0" + struct.pack("<IH", 8, 3) + tag(0x131, soft[:-1], ifd0) + tag(0x132, changed[:-1], ifd0 + len(soft))
                + struct.pack("<HHII", 0x8769, 4, 1, sub) + struct.pack("<I", 0) + soft + changed
                + struct.pack("<H", 1) + tag(0x9003, taken[:-1], sub + 18) + struct.pack("<I", 0) + taken)

        def app1(body):
            return b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body
        xmp = (b"http://ns.adobe.com/xap/1.0/\0<x:xmpmeta><rdf:Description xmp:CreatorTool=\"Retoucher <b>X</b>\" "
               b"photoshop:ColorMode=\"3\"/><xmpMM:History/></x:xmpmeta>")
        plain = self.jpeg()
        self.open("edited.jpg", plain[:2] + app1(b"Exif\0\0" + tiff) + app1(xmp) + b"\xff\xeb\x00\x08jumbc2pa" + plain[2:])
        hints = self.text("#edits")
        for part in ("Pixel Mangler 9", "2002:01:01 00:00:00", "Retoucher <b>X</b>", "Photoshop", "editing history", "Content Credentials"):
            self.assertIn(part, hints)
        self.assertIn("not proof", self.text("#details"))
        self.open("trip.jpg", self.jpeg())
        self.assertIn("No editing traces", self.text("#edits"))
        self.assertIn("not mean", self.text("#edits"))

    def test_chat_keepsake_book(self):
        self.paper("Keepsake Kookaburra")
        chat = ("[2024-01-02, 10:15:30 PM] Sam: hello <img src=x onerror=alert(1)>\n"
                "second line\n"
                "1/3/24, 09:00 - Alex: morning\n"
                "1/3/24, 09:01 - Alex added Sam\n")
        self.page.fill("#chatTitle", "Our chat")
        self.page.locator("#chatFile").set_input_files({"name": "c.txt", "mimeType": "text/plain", "buffer": chat.encode()})
        self.page.wait_for_selector("#paperOut .msg")
        book = self.text("#paperOut")
        for part in ("Our chat", "2024-01-02", "Sam", "hello <img src=x onerror=alert(1)>", "second line", "morning", "Alex added Sam"):
            self.assertIn(part, book)
        self.assertEqual(self.page.locator("#paperOut .msg").count(), 2)
        self.assertEqual(self.page.locator("#paperOut img").count(), 0)
        self.assertIn("2 messages", self.text("#paperNote"))
        self.paper_fits()
        self.print_out()

    def test_chat_keepsake_book_needs_a_chat(self):
        self.paper("Keepsake Kookaburra")
        self.page.fill("#chatText", "just some words")
        self.page.locator("#chatText").dispatch_event("change")
        self.assertIn("No chat messages", self.text("#paperNote"))
        self.paper_nothing_prints()

    def test_chat_book_controls_and_preview_are_styled_on_screen(self):
        self.paper("Keepsake Kookaburra")
        self.page.fill("#chatText", "1/3/24, 09:00 - Sam: hello\nsecond line")
        self.page.locator("#chatText").dispatch_event("change")
        got = self.page.evaluate("""() => { const f = document.getElementById('chatFile'), c = document.querySelector('#paperOut .chat');
            return [f.getBoundingClientRect().height >= 43.5, getComputedStyle(c).whiteSpace]; }""")
        self.assertEqual(got, [True, "pre-wrap"])

    def test_slideshow_sloth_saves_powerpoint(self):
        self.page.fill("#deckText", "Trip <plan> & \"notes\"\nPack bags\n- Buy snacks\n\nSecond slide\nThe end\x01")
        with self.page.expect_download() as got:
            self.page.click("#deckSave")
        self.assertEqual(got.value.suggested_filename, "slides.pptx")
        with zipfile.ZipFile(got.value.path()) as z:
            self.assertIsNone(z.testzip())
            parts = {n: ElementTree.fromstring(z.read(n)) for n in z.namelist()}
        for name in ("[Content_Types].xml", "ppt/presentation.xml", "ppt/slideMasters/slideMaster1.xml",
                     "ppt/slideLayouts/slideLayout1.xml", "ppt/theme/theme1.xml", "ppt/slides/slide2.xml"):
            self.assertIn(name, parts)
        self.assertNotIn("ppt/slides/slide3.xml", parts)
        words = [t.text for t in parts["ppt/slides/slide1.xml"].iter("{http://schemas.openxmlformats.org/drawingml/2006/main}t")]
        self.assertEqual(words, ["Trip <plan> & \"notes\"", "Pack bags", "Buy snacks"])
        self.assertIn("2 slides", self.text("#deckNote"))
        self.assertEqual([k for k in self.page.evaluate("() => Object.keys(localStorage)") if not k.startswith("omn.resume.")], [])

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
