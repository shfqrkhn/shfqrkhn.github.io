"""DrillDingo source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import hashlib
import json
import re
import shutil
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-DrillDingo-v0.1.0.html"
STORE = "omn.references.drilldingo.v1"
NATO = ("Alfa Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliett Kilo Lima Mike November Oscar Papa "
        "Quebec Romeo Sierra Tango Uniform Victor Whiskey X-ray Yankee Zulu").split()


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class DrillDingo(unittest.TestCase):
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

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    tab = click

    def text(self, selector):
        return self.page.locator(selector).inner_text()

    def answer(self, field, value):
        self.page.fill(field, str(value))
        self.page.press(field, "Enter")

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def put(self, raw):
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, raw])
        self.page.reload()

    def unread(self):
        return self.page.evaluate("k => localStorage.getItem(k + '.unread')", STORE)

    def backup(self):
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return json.loads(Path(download.value.path()).read_text("utf8"))

    def restore(self, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})

    def add_pairs(self, text):
        self.tab("Yours")
        self.page.fill("#paste", text)
        self.click("Add pairs")

    def fact(self):
        a, b = re.findall("[0-9]+", self.text("#tQ"))
        return int(a), int(b)

    def test_page_rules(self):
        text = SOURCE.read_text("utf8").replace("\r\n", "\n")
        self.assertIn('id="back-to-hub" href="../"', text)
        self.assertIn("default-src 'none'", text)
        for tag in ("style", "script"):
            body = text.split("<%s>" % tag)[1].split("</%s>" % tag)[0]
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn("%s-src 'sha256-%s'" % (tag, digest), text)
        script = text.split("<script>")[1]
        self.assertNotIn("innerHTML", script)
        self.assertNotIn("http", script)
        self.assertNotRegex(script, r"\bKEY\b")
        at_rules = {"media", "keyframes"}
        self.assertLessEqual(set(re.findall("@([A-Za-z]+)", text)), at_rules)
        self.assertEqual(self.page.title(), "DrillDingo")

    def test_toddler_keys_shows_what_was_pressed_and_is_hard_to_leave_by_accident(self):
        self.tab("Keys")
        self.click("Start toddler keys")
        pad = self.page.locator("#koala")
        self.assertTrue(pad.is_visible())
        self.page.keyboard.press("a")
        self.assertEqual(self.text("#koalaKey"), "A")
        self.page.wait_for_timeout(400)
        self.page.keyboard.press("7")
        self.assertEqual(self.text("#koalaKey"), "7")
        self.page.keyboard.press("Escape")
        self.page.keyboard.press("Enter")
        self.page.locator("#koalaOut").click()
        self.assertTrue(pad.is_visible())
        self.page.keyboard.type("exit")
        self.assertFalse(pad.is_visible())
        self.click("Start toddler keys")
        self.page.locator("#koalaOut").hover()
        self.page.mouse.down()
        self.page.wait_for_timeout(2300)
        self.page.mouse.up()
        self.assertFalse(pad.is_visible())

    def test_times_tables(self):
        a, b = self.fact()
        self.answer("#tA", a * b)
        self.assertIn("Right", self.text("#tSay"))
        a, b = self.fact()
        self.answer("#tA", a * b + 1)
        self.assertIn(str(a * b), self.text("#tSay"))
        self.assertEqual(self.saved()["misses"], {"t:%dx%d" % (a, b): 2})

    def test_missed_facts_come_back_more_often(self):
        self.answer("#tA", 0)
        data = self.saved()
        data["tables"] = [7]
        data["misses"] = {"t:7x8": 9}
        self.put(json.dumps(data))
        seen = []
        for _ in range(60):
            seen.append(self.fact())
            self.click("Skip")
        self.assertEqual({a for a, _ in seen}, {7})
        self.assertGreater(seen.count((7, 8)), 14)  # about 5 if every fact were equal
        self.assertFalse(any(x == y for x, y in zip(seen, seen[1:])))

    def test_choosing_tables(self):
        self.page.get_by_text("Choose tables").click()
        for n in range(2, 13):
            self.page.locator("#tPick input[value='%d']" % n).set_checked(n == 3)
        for _ in range(10):
            self.assertEqual(self.fact()[0], 3)
            self.click("Skip")
        self.page.reload()
        self.assertEqual(self.saved()["tables"], [3])

    def test_alphabets(self):
        self.tab("Facts")
        letter = self.text("#fQ").strip()
        self.answer("#fA", NATO[ord(letter) - 65].lower())
        self.assertIn("Right", self.text("#fSay"))
        self.page.select_option("#set", "morse")
        self.assertFalse(self.page.locator("#sound").is_checked())
        self.assertTrue(self.page.locator("#play").is_disabled())
        self.page.locator("#sound").check()
        self.click("Play")
        self.answer("#fA", "x")
        self.assertRegex(self.text("#fSay"), r"[.\-]")
        self.page.locator("#ref summary").click()
        self.assertIn("S ...", self.text("#refList"))
        self.page.select_option("#set", "greek")
        self.assertIn("\u03a9 \u03c9 omega", self.text("#refList"))
        self.assertEqual(self.page.locator("#refList li").count(), 24)
        symbol = self.text("#fQ").split()[0]
        row = self.page.locator("#refList li", has_text=symbol).first.inner_text()
        self.answer("#fA", row.split()[-1])
        self.assertIn("Right", self.text("#fSay"))
        self.page.select_option("#set", "capitals")
        self.assertIn("Japan Tokyo", self.text("#refList"))
        self.page.select_option("#set", "nato")
        self.page.select_option("#way", "back")
        word = self.text("#fQ").strip()
        self.answer("#fA", word[0])
        self.assertIn("Right", self.text("#fSay"))

    def test_own_pairs(self):
        self.add_pairs("constructor | toString\nno separator here\n\n__proto__\t<b>x</b>")
        self.assertIn("2 added", self.text("#msg"))
        self.assertIn("1 skipped", self.text("#msg"))
        answers = {"constructor": "toString", "__proto__": "<b>x</b>"}
        for _ in range(3):
            question = self.text("#qQ").strip()
            self.answer("#qA", "  " + answers[question].upper() + " ")
            self.assertIn("Right", self.text("#qSay"))
        self.answer("#qA", "wrong")
        self.assertIn("Not quite", self.text("#qSay"))
        self.page.reload()
        self.tab("Yours")
        self.assertEqual(len(self.saved()["pairs"]), 2)
        self.click("Delete all pairs")
        self.assertEqual(self.saved()["pairs"], [])

    def test_accentric_aardvark_marks_each_character(self):
        self.tab("Accents")
        self.assertIn("AccentricAardvark", self.text("#tab-accents h2"))
        target = self.text("#xQ")
        self.answer("#xA", target)
        self.assertIn("All right", self.text("#xSay"))
        self.assertEqual(self.page.locator("#xMarks li.bad").count(), 0)
        self.assertEqual(self.page.locator("#xMarks li.ok").count(), len(target))
        self.answer("#xA", target.replace("\u00e8", "e", 1))
        self.assertIn("should be \u00e8", self.text("#xSay"))
        self.assertEqual(self.page.locator("#xMarks li.bad").count(), 1)
        self.answer("#xA", target[1:])  # one missing letter must not mark the rest wrong
        self.assertEqual(self.page.locator("#xMarks li.bad").count(), 1)
        self.answer("#xA", target + "x")
        self.assertEqual(self.page.locator("#xMarks li.bad").count(), 1)
        self.click("Next sentence")
        self.assertNotEqual(self.text("#xQ"), target)
        self.assertEqual(self.page.locator("#xMarks li").count(), 0)

    def test_accent_buttons_insert_at_the_cursor(self):
        self.tab("Accents")
        self.page.fill("#xA", "ab")
        self.page.evaluate("() => document.getElementById('xA').setSelectionRange(1, 1)")
        self.page.get_by_role("button", name="Insert \u00e9", exact=True).focus()
        self.page.keyboard.press("Enter")
        self.page.keyboard.type("c")
        self.assertEqual(self.page.input_value("#xA"), "a\u00e9cb")

    def test_own_sentences_are_saved_backed_up_and_wiped(self):
        self.tab("Accents")
        self.page.fill("#xPaste", "\n  L\u2019\u00e9t\u00e9 <b>ici</b>.  \n")
        self.click("Add my sentences")
        self.assertEqual(self.saved()["sentences"], ["L\u2019\u00e9t\u00e9 <b>ici</b>."])
        self.page.select_option("#xFrom", "own")
        self.assertEqual(self.text("#xQ"), "L\u2019\u00e9t\u00e9 <b>ici</b>.")
        self.answer("#xA", "L'e\u0301t\u00e9 <b>ici</b>.")  # straight apostrophe and a combining accent both count
        self.assertIn("All right", self.text("#xSay"))
        copy = self.backup()
        self.assertEqual(copy["sentences"], self.saved()["sentences"])
        self.click("Delete all")
        self.assertEqual(self.text("#xQ"), "Add a sentence below.")
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('restored')")
        self.assertEqual(self.saved(), copy)
        self.click("Delete my sentences")
        self.assertEqual(self.saved()["sentences"], [])
        old = self.saved()
        del old["sentences"]
        self.put(json.dumps(old))
        self.assertNotIn("could not be read", self.text("#msg"))

    def test_clock(self):
        self.tab("Clock")
        for step in ("60", "30", "15", "5"):
            self.page.select_option("#step", step)
            angle = lambda s: float(re.search(r"rotate\(([0-9.]+)", self.page.get_attribute(s, "transform")).group(1))
            minute = round(angle("#mHand") / 6) % 60
            hour = int(angle("#hHand") // 30) % 12 or 12
            self.assertEqual(minute % int(step), 0)
            self.answer("#cM", "")
            self.page.fill("#cH", str(hour))
            self.answer("#cM", minute)
            self.assertIn("Right", self.text("#cSay"), step)
        self.page.fill("#cH", "1")
        self.answer("#cM", "61")
        self.assertIn("It was", self.text("#cSay"))

    def test_countdown(self):
        self.page.clock.install()
        self.page.reload()
        self.tab("Timer")
        self.page.fill("#mins", "2")
        self.click("Start timer")
        full = self.page.get_attribute("#wedge", "d")
        self.page.clock.run_for(60000)
        self.assertIn("1:00", self.text("#left"))
        self.assertNotEqual(self.page.get_attribute("#wedge", "d"), full)
        self.page.clock.run_for(61000)
        self.assertIn("Time is up", self.text("#left"))
        self.assertEqual(self.page.get_attribute("#wedge", "d"), "")

    def test_sums_speed_drill(self):
        self.page.clock.install()
        self.page.reload()
        self.tab("Sums")
        self.page.select_option("#secs", "30")
        for op in ("add", "sub", "mul", "div", "mix"):
            self.page.select_option("#op", op)
            self.click("Start")
            for _ in range(5):
                x, sign, y = self.text("#sQ").split()
                x, y = int(x), int(y)
                right = {"+": x + y, "\u2212": x - y, "\u00d7": x * y, "\u00f7": x // y if y else 0}[sign]
                self.assertGreaterEqual(right, 0)
                self.answer("#sA", right)
            self.page.clock.run_for(31000)
            self.assertIn("5 right", self.text("#sSay"), op)
            self.assertTrue(self.page.locator("#sA").is_disabled())
        self.assertEqual(self.saved()["best"]["add-20-30"], 5)

    def test_backup_restore_delete(self):
        self.add_pairs("one | 1")
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('restored')")
        self.assertEqual(self.saved(), copy)
        for bad in ("not json", {"app": "other"}, {**copy, "best": {"constructor": 1}},
                    {**copy, "misses": {"__proto__x": 1}}, {**copy, "pairs": [{"q": 5, "a": "", "miss": 0}]},
                    {**copy, "set": "constructor"}, {**copy, "tables": []}):
            self.page.evaluate("() => document.getElementById('msg').textContent = ''")
            self.restore(bad)
            self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
            self.assertEqual(self.saved(), copy)

    def test_restore_asks_first(self):
        self.add_pairs("one | 1")
        copy = self.saved()
        self.page.evaluate("() => { window.confirm = () => false; }")
        self.restore({**copy, "pairs": []})
        self.page.wait_for_timeout(300)
        self.assertEqual(self.saved(), copy)

    def test_unreadable_data_is_kept_and_the_first_copy_stays(self):
        self.put("{not json")
        self.assertIn("could not be read", self.text("#msg"))
        self.add_pairs("one | 1")
        self.assertEqual(self.unread(), "{not json")
        self.put("{worse")
        self.add_pairs("two | 2")
        self.assertEqual(self.unread(), "{not json")
        self.assertEqual(self.page.evaluate("k => localStorage.getItem(k)", STORE), "{worse")
        self.click("Delete all")
        self.assertIsNone(self.unread())

    def test_a_refused_save_is_reported(self):
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.add_pairs("one | 1")
        self.assertIn("Could not save", self.text("#msg"))
        self.assertNotIn("added", self.text("#msg"))

    def test_second_tab_does_not_overwrite_newer_data(self):
        self.add_pairs("one | 1")
        other = self.saved()
        other["pairs"].append({"q": "newer", "a": "2", "miss": 0})
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(other)])
        self.add_pairs("three | 3")
        self.assertEqual(self.saved(), other)
        self.assertIn("another tab", self.text("#msg"))
        self.add_pairs("three | 3")
        self.assertEqual([p["q"] for p in self.saved()["pairs"]], ["one", "newer", "three"])

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.add_pairs("a long question " * 8 + "| " + "x" * 120)
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("Tables", "Facts", "Yours", "Clock", "Timer", "Sums", "Accents", "Memory"):
                self.tab(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea,.tick,summary')]
                    .filter(e => e.type !== 'checkbox' && e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)

    def test_a_refused_save_does_not_freeze_drills_or_remove_the_wrong_pair(self):
        self.add_pairs("one | 1\ntwo | 2\nthree | 3")
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.page.locator("#pairCount").click()
        self.click("Remove pair 1")
        self.assertEqual(self.page.locator("#pairList li").count(), 2)
        self.assertNotIn("one", self.text("#pairList"))
        self.click("Remove pair 1")
        self.assertEqual([p["q"] for p in self.backup()["pairs"]], ["three"])

    def test_morse_answer_with_typed_long_dash(self):
        self.tab("Facts")
        self.page.select_option("#set", "morse")
        for _ in range(60):
            want = self.page.evaluate("q => [...document.querySelectorAll('#refList li')].map(l => l.textContent.split(' ')).find(p => p[0] === q)[1]", self.text("#fQ"))
            if "--" in want:
                break
            self.page.locator("#fSkip").click()
        self.answer("#fA", want.replace("--", "\u2014"))
        self.assertIn("Right", self.text("#fSay"))


    def memory(self, kind):
        self.tab("Memory")
        self.page.select_option("#memKind", kind)

    def test_n_back_numbat_scores_matches_and_false_alarms(self):
        self.page.clock.install(time=0)
        self.page.clock.pause_at(1000)
        self.page.reload()
        self.memory("nback")
        self.assertIn("N-back Numbat", self.text("#memN h3"))
        self.page.select_option("#nBack", "2")
        self.assertTrue(self.page.locator("#nMatch").is_disabled())
        self.click("Start letters")
        seen, matches = [], 0
        for i in range(22):
            seen.append(self.text("#nQ").strip())
            self.assertRegex(seen[-1], "^[A-Z]$")
            if i >= 2 and seen[i] == seen[i - 2]:
                matches += 1
                self.click("Match")
            self.page.clock.run_for(2500)
        self.assertIn("Caught %d of %d matches. False alarms: 0." % (matches, matches), self.text("#nSay"))
        self.assertTrue(self.page.locator("#nMatch").is_disabled())
        self.click("Start letters")
        self.page.locator("body").press("m")  # first letter can never be a match
        self.page.clock.run_for(2500 * 22)
        self.assertIn("Caught 0 of", self.text("#nSay"))
        self.assertIn("False alarms: 1.", self.text("#nSay"))
        self.click("Start letters")
        self.tab("Tables")
        self.page.clock.run_for(2500 * 22)
        self.memory("nback")
        self.assertEqual(self.text("#nSay"), "")

    def study(self, selector):
        return [row.split(": ", 1) for row in self.page.locator(selector + " li").all_inner_texts()]

    def test_moniker_mongoose_names_and_lists(self):
        self.memory("names")
        self.page.select_option("#mSize", "4")
        self.page.select_option("#mMode", "jobs")
        self.click("Show names")
        pairs = self.study("#mStudy")
        self.assertEqual(len({name for name, _ in pairs}), 4)
        self.assertEqual(len({job for _, job in pairs}), 4)
        self.click("Hide and test")
        self.assertFalse(self.page.locator("#mStudy").is_visible())
        for n, (name, job) in enumerate(pairs):
            self.page.get_by_label("Who " + job + "?").fill("nobody" if n == 0 else " " + name.upper())
        self.click("Check names")
        self.assertIn("3 of 4 right.", self.text("#mSay"))
        self.assertIn(pairs[0][0], self.text("#mSay"))
        self.page.select_option("#mMode", "list")
        self.click("Show names")
        names = self.page.locator("#mStudy li").all_inner_texts()
        self.click("Hide and test")
        self.page.fill("#mList", "\n".join(n.lower() for n in reversed(names[1:])) + "\nnobody\n" + names[1])
        self.click("Check names")
        self.assertIn("3 of 4 right. 1 not on the list.", self.text("#mSay"))
        self.assertIn(names[0], self.text("#mSay"))

    def test_palace_platypus_keeps_your_places(self):
        self.memory("palace")
        self.page.fill("#pPlaces", "one\ntwo")
        self.click("Fill my palace")
        self.assertIn("3 to 12", self.text("#msg"))
        self.page.fill("#pPlaces", "Blue gate\n<b>Stairs</b>\n  Sink  \n")
        self.click("Fill my palace")
        self.assertEqual(self.saved()["palace"], ["Blue gate", "<b>Stairs</b>", "Sink"])
        things = self.study("#pStudy")
        self.assertEqual([place for place, _ in things], ["Blue gate", "<b>Stairs</b>", "Sink"])
        self.click("Walk it from memory")
        self.assertFalse(self.page.locator("#pStudy").is_visible())
        for place, thing in things:
            self.page.get_by_label("At " + place, exact=True).fill(thing)
        self.click("Check my walk")
        self.assertIn("3 of 3 right.", self.text("#pSay"))
        copy = self.backup()
        self.assertEqual(copy, self.saved())
        self.click("Delete all")
        self.assertNotIn("Blue gate", self.page.input_value("#pPlaces"))
        self.restore(copy)
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('restored')")
        self.assertEqual(self.page.input_value("#pPlaces"), "Blue gate\n<b>Stairs</b>\nSink")
        self.restore({**copy, "palace": [5]})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not restored')")
        self.assertEqual(self.saved(), copy)
        old = dict(copy)
        del old["palace"]
        self.put(json.dumps(old))
        self.assertNotIn("could not be read", self.text("#msg"))


    def test_lemonade_lab_works_out_sales_and_profit(self):
        self.tab("Stand")
        self.assertIn("Lemonade Lab", self.text("#tab-stand h2"))
        out = lambda: self.text("#lemOut")
        # mild day: 70 - 10 x 2 = 50 buyers, 40 cups made; 80 in, 40 x 0.5 + 10 = 30 out
        for part in ("Buyers: 50", "Cups sold: 40", "Turned away: 10", "Sales: 80", "Costs: 30",
                     "Profit: 50", "cover the costs: 15"):
            self.assertIn(part, out())
        self.page.fill("#lemPrice", "7")
        for part in ("Buyers: 0", "Cups sold: 0", "Left over: 40", "Loss: 30"):
            self.assertIn(part, out())
        self.page.select_option("#lemDay", "100")
        self.assertIn("Buyers: 30", out())
        self.page.fill("#lemPrice", "0")
        self.assertIn("cannot cover the costs", out())
        for bad in ("", "-1", "5000"):
            self.page.fill("#lemMade", bad)
            self.assertIn("from 0 to 1000", out())
            self.assertNotIn("NaN", out())
        self.assertIsNone(self.page.evaluate("k => localStorage.getItem(k)", STORE))
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.page.evaluate("""() => [...document.querySelectorAll('button,a,input,select,summary')]
            .filter(e => e.offsetParent && !e.classList.contains('skip') && !e.closest('p'))
            .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
            .map(e => e.outerHTML.slice(0, 80))"""), [])

    def test_capital_capybara_looks_up_and_quizzes_country_facts(self):
        self.tab("Facts")
        card = self.page.locator("#land")
        self.assertIn("CapitalCapybara", card.locator("h3").inner_text())
        self.assertGreater(self.page.locator("#landPick option").count(), 190)
        self.page.select_option("#landPick", label="Japan")
        for part in ("Tokyo", "Asia", "Japanese", "Yen (JPY)"):
            self.assertIn(part, self.text("#landOut"))
        self.page.select_option("#landPick", label="Bulgaria")
        self.assertIn("Euro (EUR)", self.text("#landOut"))
        self.click("Quiz me")
        self.assertFalse(self.page.locator("#landOut").is_visible())
        self.click("Show the facts")
        self.assertIn("Capital", self.text("#landOut"))
        note = card.inner_text()
        for part in ("GeoNames", "CC BY 4.0", "26 December 2026"):
            self.assertIn(part, note)
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertEqual(self.page.evaluate("""() => [...document.querySelectorAll('button,a,input,select,summary')]
            .filter(e => e.offsetParent && !e.classList.contains('skip') && !e.closest('p'))
            .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
            .map(e => e.outerHTML.slice(0, 80))"""), [])


if __name__ == "__main__":
    unittest.main()
