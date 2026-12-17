"""Run directly after build.py. A directory of independently rendered pages is also accepted."""
import csv
import io
import json
from pathlib import Path
import re
import sys
import traceback
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from playwright.sync_api import sync_playwright


def source(name):
    if len(sys.argv) >= 2:
        return Path(sys.argv[1]).resolve() / (name + '.html')
    site = Path(__file__).resolve().parents[3] / "site"
    return next(p for p in site.glob("*/*/index.html") if p.parent.name.replace("-", "").startswith(name))


def go(page, name, route):
    page.goto(source(name).as_uri() + '#' + route)
    page.wait_for_function("r => location.hash === '#' + r && !!document.querySelector('main h1')", arg=route)
    page.wait_for_timeout(50)


def btn(page, label):
    return page.get_by_role("button", name=label, exact=True)


def download(page, label):
    with page.expect_download() as event:
        btn(page, label).first.click()
    return event.value.path().read_text(encoding="utf8")


def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url


def test_kd_baseline(page):
    with TemporaryDirectory() as folder:
        fixture = Path(folder) / "reader.html"
        src = source("ratiorodeo").read_text(encoding="utf8")
        match = re.search('<template data-kd="base">(.*?)</template>', src, re.S)
        base = json.loads(match[1])
        base["levels"][0]["chapters"][0]["explain"] = "Identical\n\nIdentical"
        fixture.write_text(src[:match.start(1)] + json.dumps(base).replace("<", "\\u003c")
                           + src[match.end(1):], encoding="utf8")
        page.goto(fixture.as_uri() + "#r-calc-cvp")
        page.get_by_text("Notes and highlights", exact=True).click()
        page.locator(".kd-mark").nth(1).press("Enter")
        page.goto(fixture.as_uri() + "#me")
        page.get_by_label("Text size").select_option("130")
        data = json.loads(download(page, "Save progress file"))
        assert data["data"]["highlights"]["calc-cvp"] == [1]
        data["data"]["size"] = 100
        file = {"name": "file.json", "mimeType": "application/json", "buffer": json.dumps(data).encode()}
        before = page.evaluate("JSON.stringify(localStorage)")
        page.locator("#rf").set_input_files(file)
        btn(page, "Keep my progress").click()
        assert page.evaluate("JSON.stringify(localStorage)") == before
        page.locator("#rf").set_input_files(file)
        btn(page, "Merge progress").wait_for()
        assert "130%" in page.inner_text("main") and "100%" in page.inner_text("main")
        btn(page, "Merge progress").click()
        page.goto(fixture.as_uri() + "#r-calc-cvp")
        page.reload()
        assert page.locator(".highlighted").all_text_contents() == ["Identical"]
        assert page.locator(".highlighted").get_attribute("data-para") == "1"
        assert page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)>20")
        fits(page)


ACTIVITIES = {
    "ampauditor": "simple-payback", "ratiorodeo": "sim-cvp sim-variances",
    "bargainbout": "offer", "batchbrigade": "schedule pdca-loop",
    "changechisel": "versions review-path", "debtdial": "sim-amortize",
    "diagramduel": "system-labels", "influenceinn": "perception-check",
    "mendmentor": "uptime spares", "outlieroutpost": "box-plot",
    "packetpicnic": "allocate services impact", "pivotpassport": "strategy wedges",
    "scruplescale": "star resume", "specspinner": "clarity-check requirement-draft", "trialtrek": "entry",
    "widgetwhisperer": "annual-cost", "outlieroutpost": "box-plot own-sample",
}


def test_kd_2(page):
    missing = []
    for name, ids in ACTIVITIES.items():
        go(page, name, "play")
        for key in ids.split():
            if not page.locator(f'a[href="#a-{key}"]').count():
                missing.append((name, key))
        fits(page)
    assert not missing, missing


def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text).splitlines()


def store_key(page):
    return page.evaluate("Object.keys(localStorage).find(k => k.endsWith('.progress')) || ''")


def seed(page, edit):
    """Change the saved state in place, then reload so the page reads it."""
    key = store_key(page)
    assert key, "no progress key yet"
    data = json.loads(page.evaluate("k => localStorage.getItem(k)", key))
    edit(data)
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [key, json.dumps(data)])
    page.reload()
    page.wait_for_function("!!document.querySelector('main h1')")
    page.wait_for_timeout(50)


def poke(page):
    """Make the page save once, so a progress key exists."""
    go(page, "ratiorodeo", "me")
    page.get_by_label("Text size").select_option("115")
    page.wait_for_timeout(50)


def test_kd_3(page):
    """E14: a chart downloads as a plain SVG and as a PNG."""
    go(page, "ratiorodeo", "a-sim-cvp")
    assert page.locator("button", has_text="Download SVG").count() >= 1
    with page.expect_download() as event:
        page.locator("button", has_text="Download SVG").first.click()
    assert event.value.suggested_filename.endswith(".svg")
    text = event.value.path().read_text(encoding="utf8")
    root = ElementTree.fromstring(text)
    assert root.tag.endswith("svg") and len(root.attrib["viewBox"].split()) == 4
    tags = {e.tag.split("}")[-1] for e in root.iter()}
    assert not tags & {"script", "foreignObject", "image", "a", "use"}, tags
    assert not [a for e in root.iter() for a in e.attrib if a.lower().startswith("on") or "href" in a.lower() or a == "class"]
    assert "title" in tags
    assert "fill" in text and "stroke" in text
    with page.expect_download() as event:
        page.locator("button", has_text="Download PNG").first.click()
    assert event.value.suggested_filename.endswith(".png")
    assert event.value.path().read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    fits(page)


def test_kd_4(page):
    """E15: the Review plan days become one all-day event each, with a stable UID."""
    poke(page)
    seed(page, lambda d: d.update(first="2028-02-28", rev=[]))
    go(page, "ratiorodeo", "me")
    with page.expect_download() as event:
        btn(page, "Download review days (.ics)").click()
    first = event.value.path().read_bytes().decode("utf8")
    lines = unfold(first)
    assert lines[0] == "BEGIN:VCALENDAR" and lines[-1] == "END:VCALENDAR"
    uids = [x[4:] for x in lines if x.startswith("UID:")]
    dates = [x.split(":")[1] for x in lines if x.startswith("DTSTART")]
    assert len(uids) == 4 and len(set(uids)) == 4, uids
    assert dates == ["20280229", "20280302", "20280306", "20280320"], dates
    assert "\r\n" in first
    seed(page, lambda d: d.update(rev=[1]))
    go(page, "ratiorodeo", "me")
    again = unfold(download(page, "Download review days (.ics)"))
    assert [x[4:] for x in again if x.startswith("UID:")] == uids[1:]
    seed(page, lambda d: d.update(rev=[1, 3, 7, 21]))
    go(page, "ratiorodeo", "me")
    assert btn(page, "Download review days (.ics)").is_disabled()
    fits(page)


def tsv(text):
    body = "\n".join(x for x in text.split("\n") if not x.startswith("#"))
    return list(csv.reader(io.StringIO(body), delimiter="\t", quotechar='"'))


def test_kd_5(page):
    """E16: Anki files keep one row per card, even with tabs, quotes and a formula start."""
    with TemporaryDirectory() as folder:
        fixture = Path(folder) / "deck.html"
        src = source("ratiorodeo").read_text(encoding="utf8")
        match = re.search('<template data-kd="base">(.*?)</template>', src, re.S)
        base = json.loads(match[1])
        base["levels"][0]["chapters"][0]["check"][0]["q"] = '=SUM(A1)\tCaf\u00e9 "quoted"\nline two'
        fixture.write_text(src[:match.start(1)] + json.dumps(base).replace("<", "\\u003c")
                           + src[match.end(1):], encoding="utf8")
        page.goto(fixture.as_uri() + "#me")
        page.wait_for_function("!!document.querySelector('main h1')")
        text = download(page, "Download questions (TSV)")
        assert text.startswith("#separator:tab\n#html:false\n#tags column:3\n#guid column:4\n")
        rows = tsv(text)
        assert rows and all(len(r) == 4 for r in rows), [len(r) for r in rows][:5]
        assert len({r[3] for r in rows}) == len(rows)
        assert rows[0][0] == ' =SUM(A1)\tCaf\u00e9 "quoted"\nline two', rows[0][0]
        assert not [r for r in rows[1:] if r[0][:1] in "=+-@"]
        glossary = tsv(download(page, "Download glossary (TSV)"))
        assert glossary and all(len(r) == 4 for r in glossary)
        assert len({r[3] for r in glossary}) == len(glossary)
        fits(page)


def test_kd_6(page):
    """E17: the map lists each seen step once and shows nothing from unseen steps."""
    go(page, "widgetwhisperer", "a-scenario-battery")
    page.evaluate("localStorage.clear()")
    page.reload()
    page.wait_for_selector('[data-k="c0"]')
    assert page.locator("figure", has_text="Paths you have tried").count() == 0
    for _ in range(2):
        page.locator('[data-k="c0"]').click()
        page.locator('[data-k="c0"]').click()
        page.locator('[data-k="again"]').click()
    figure = page.locator("figure", has_text="Paths you have tried")
    assert figure.count() == 1
    text = figure.text_content()
    assert text.count("The tester says charge and retest") == 1
    assert "You may buy an unsuitable" not in text and "A new battery may drain" not in text
    assert figure.locator("svg").count() == 1 and figure.locator("button", has_text="Download SVG").count() == 1
    page.reload()
    page.wait_for_selector('[data-k="c0"]')
    assert page.locator("figure", has_text="Paths you have tried").count() == 1
    paths = json.loads(page.evaluate("localStorage.getItem(Object.keys(localStorage).find(k => k.endsWith('.progress')))"))["paths"]
    assert paths == {"scenario-battery": [["n1", "n2"], ["n2", "e2"]]}, paths
    fits(page)


def test_kd_7(page):
    """E18: a timed exam survives a reload, submits once when time runs out, and leaves practice open."""
    go(page, "ratiorodeo", "test")
    page.get_by_label("Time allowed (minutes)").select_option("10")
    page.get_by_label("Number of questions").select_option("10")
    btn(page, "Start timed exam").click()
    page.get_by_role("timer").wait_for()
    assert page.get_by_role("timer").inner_text().startswith("Time left: ")
    total = page.locator(".exam textarea").count()
    assert total >= 1 and page.get_by_role("list", name="Answer sheet").locator("li").count() == total
    page.locator(".exam textarea").first.fill("My answer caf\u00e9")
    page.locator('.exam button[aria-pressed]').first.click()
    page.wait_for_timeout(600)
    assert f"Answered 1 of {total}. Flagged 1." in page.inner_text(".exam")
    page.reload()
    page.get_by_role("timer").wait_for()
    assert page.locator(".exam textarea").first.input_value() == "My answer caf\u00e9"
    seed(page, lambda d: d["exam"].update(t0=d["exam"]["t0"] - 11 * 60000))
    page.get_by_role("heading", name="Exam result").wait_for()
    done = json.loads(page.evaluate("k => localStorage.getItem(k)", store_key(page)))["exam"]["done"]
    assert done > 0
    assert "My answer caf\u00e9" in page.inner_text(".exam") and "You flagged this question." in page.inner_text(".exam")
    page.reload()
    page.get_by_role("heading", name="Exam result").wait_for()
    again = json.loads(page.evaluate("k => localStorage.getItem(k)", store_key(page)))["exam"]["done"]
    assert again == done, (done, again)
    assert page.get_by_role("button", name="Show answer", exact=True).count() > 1
    btn(page, "I was right").first.click()
    assert "Marked right: 1 of" in page.inner_text(".exam")
    btn(page, "Start a new exam").click()
    btn(page, "Start timed exam").wait_for()
    fits(page)


def main():
    passed = total = 0
    only = [a for a in sys.argv[2:] if a != "-v"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height in [(390, 844), (1280, 800)]:
            for name, case in list(globals().items()):
                if not name.startswith("test_") or (only and name not in only):
                    continue
                page = browser.new_page(viewport={"width": width, "height": height})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.set_default_timeout(3000)
                total += 1
                try:
                    case(page)
                    assert not errors, errors
                    passed += 1
                    print("PASS", width, name)
                except Exception as error:
                    print("FAIL", width, name, str(error)[:400])
                    if "-v" in sys.argv:
                        traceback.print_exc()
                page.close()
        browser.close()
    print(f"{passed}/{total} PASS")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
