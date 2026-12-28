"""Wiggle-Room Week (TickleTodo), Hammy Hourglass (FlexxFiles) and Bill Butcher (StashSensei).

Source pages with the vendor markers expanded, served over a local port so their own CSP applies.
No build needed. Synthetic data."""
import functools
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402

APPS = Path(__file__).resolve().parents[1] / "sources/apps"

AUDIO_STUB = """
window.__beeps = 0;
window.AudioContext = class { constructor(){this.destination={}} createOscillator(){return {connect(){},frequency:{},
start(){window.__beeps++},stop(){}}} createGain(){return {connect(){},gain:{}}} close(){} };
"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Page(unittest.TestCase):
    PATTERN = ""
    INIT = ""

    @classmethod
    def setUpClass(cls):
        temp = tempfile.mkdtemp(prefix="wtb_")
        cls.addClassCleanup(shutil.rmtree, temp, True)
        source = next(APPS.glob(cls.PATTERN))
        (Path(temp) / "index.html").write_text(expand_source(str(source)), encoding="utf-8", newline="")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=temp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, locale="en-US",
                                       service_workers="block")
        self.addCleanup(ctx.close)
        self.errors = []
        self.page = page = ctx.new_page()
        page.set_default_timeout(4000)
        if self.INIT:
            page.add_init_script(self.INIT)
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and "Content Security Policy" in m.text
                and self.errors.append(m.text))
        self.start()

    def start(self):
        self.page.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def assert_fits_phone(self, scope):
        self.assertFalse(self.page.evaluate("document.documentElement.scrollWidth > innerWidth"))
        small = self.page.evaluate(
            """s => [...document.querySelectorAll(s + ' input, ' + s + ' textarea, ' + s + ' button, '
            + s + ' select, ' + s + ' summary')].filter(e => e.offsetParent)
            .map(e => [e.id || e.textContent.trim(), Math.round(e.getBoundingClientRect().height)])
            .filter(x => x[1] < 44)""", scope)
        self.assertEqual(small, [])


class DeadlineDachshund(Page):
    PATTERN = "*-TickleTodo-v*.html"

    def start(self):
        self.page.clock.set_fixed_time("2026-03-01T12:00:00")
        self.page.goto(self.url)

    def saved(self):
        return self.page.evaluate("() => DoneDepot.api.DataManager.getCounts().all")

    def test_dates_are_found_and_added_only_after_confirming(self):
        self.page.locator("#tools summary").click()
        self.page.click("#findDatesBtn")
        self.page.fill("#dateText", "Course outline\n- Essay 1 due March 14, 2026\nMidterm: 2 April\n"
                       "Lab report 2026-05-01 <b>x</b>\nNo date here\nFinal exam\nDecember 9th\nPage 12 of 40\nQuiz due 4/13")
        self.page.click("#dateFindBtn")
        titles = [i.input_value() for i in self.page.locator("#dateList input[type=text]").all()]
        dates = [i.input_value() for i in self.page.locator("#dateList input[type=date]").all()]
        self.assertEqual(titles, ["Essay 1 due", "Midterm", "Lab report <b>x</b>", "Final exam", "Quiz due"])
        self.assertEqual(dates, ["2026-03-14", "2026-04-02", "2026-05-01", "2026-12-09", "2026-04-13"])
        self.assertIn("year was guessed", self.page.inner_text("#dateList"))
        self.assertEqual(self.saved(), 0)
        self.assert_fits_phone("#dateModal")
        self.page.locator("#dateList input[type=checkbox]").nth(1).uncheck()
        self.page.locator("#dateList input[type=text]").first.fill("First essay")
        self.assertEqual(self.page.inner_text("#dateAddBtn"), "Add 4 tasks")
        self.page.click("#dateAddBtn")
        self.assertEqual(self.saved(), 4)
        self.page.reload()
        self.assertEqual(self.saved(), 4)
        self.assertIn("First essay", self.page.inner_text("#checklist"))

    def test_text_file_and_no_dates(self):
        self.page.locator("#tools summary").click()
        self.page.click("#findDatesBtn")
        self.page.click("#dateFindBtn")
        self.assertIn("No dates", self.page.inner_text("#dateReport"))
        self.assertTrue(self.page.locator("#dateAddBtn").is_disabled())
        self.page.set_input_files("#dateFile", files=[{"name": "o.txt", "mimeType": "text/plain", "buffer": b"Hand in form 2026-06-30"}])
        self.page.wait_for_selector("#dateList input[type=date]")
        self.assertEqual(self.page.locator("#dateList input[type=date]").input_value(), "2026-06-30")


class WiggleRoomWeek(Page):
    PATTERN = "*-TickleTodo-v*.html"

    def start(self):
        self.page.goto(self.url)
        self.page.evaluate("""() => {
            const a = DoneDepot.api, day = n => { const d = new Date(); d.setDate(d.getDate() + n);
              return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
            a.DataManager.commitImport(a.parseImport({checklistName: 'Test', items: [
              {id: 'r', text: 'Write report', dueDate: day(1)}, {id: 't', text: 'Sort forms', dueDate: day(3)},
              {id: 'x', text: 'Far away', dueDate: day(10)}, {id: 'o', text: 'Late one', dueDate: day(-2)}]}));
        }""")
        self.page.reload()

    def open_week(self):
        box = self.page.locator("#wiggleWeek")
        if not box.evaluate("e => e.open"):
            box.locator("summary").click()
        return self.page.locator("#ww-verdict")

    def test_verdict_uses_only_typed_hours_and_due_order(self):
        verdict = self.open_week()
        expect(self.page.locator("#wiggleWeek")).to_contain_text("Wiggle-Room Week")
        expect(verdict).to_contain_text("Type your free hours")
        names = self.page.locator(".ww-task label").all_text_contents()
        self.assertEqual(len(names), 2, names)
        self.assertEqual(self.page.get_by_label("Hours for Write report").input_value(), "")
        self.page.locator("#ww-free-0").fill("1")
        self.page.locator("#ww-free-1").fill("1")
        expect(verdict).to_contain_text("2 tasks have no estimate")
        self.page.get_by_label("Hours for Write report").fill("3")
        self.page.get_by_label("Hours for Sort forms").fill("4")
        expect(verdict).to_contain_text("Does not fit")
        expect(verdict).to_contain_text("you need 3 h and have 2 h")
        expect(verdict).to_contain_text("1 overdue task is not counted")
        self.page.locator("#ww-free-2").fill("6")
        expect(verdict).to_contain_text("you need 3 h and have 2 h")  # hours after the due day do not help
        self.page.locator("#ww-free-0").fill("2")
        expect(verdict).to_contain_text("Fits: 7 h of tasks, 9 h free")
        self.assertEqual(verdict.get_attribute("role"), "status")
        self.assert_fits_phone("#wiggleWeek")
        self.page.reload()
        expect(self.open_week()).to_contain_text("Fits: 7 h of tasks, 9 h free")

    def test_week_travels_in_the_backup_and_old_backups_still_load(self):
        self.open_week()
        self.page.locator("#ww-free-0").fill("5")
        self.page.get_by_label("Hours for Write report").fill("2")
        got = self.page.evaluate("""() => {
            const a = DoneDepot.api, env = a.DataManager.getEnvelope(), saved = JSON.stringify(env.data.week);
            localStorage.removeItem('Done-Depot_week_v1');
            a.DataManager.commitImport(a.parseImport(env));
            const back = localStorage.getItem('Done-Depot_week_v1');
            const old = JSON.parse(JSON.stringify(env)); delete old.data.week;
            a.DataManager.commitImport(a.parseImport(old));
            const kept = localStorage.getItem('Done-Depot_week_v1');
            const bad = a.parseImport({items: [], week: null});
            const dirty = JSON.parse(JSON.stringify(env)); dirty.data.week = {free: {0: -4, 1: 'x', 2: 3, 9: 1}, est: {r: 1e9, t: 2}};
            return {saved: JSON.parse(saved), back: JSON.parse(back), kept: JSON.parse(kept),
                    cleaned: a.parseImport(dirty).week, count: bad.count};
        }""")
        self.assertEqual(sorted(got["saved"]["est"].items()), [("r", 2)])
        self.assertEqual(got["back"], got["saved"])
        self.assertEqual(got["kept"], got["saved"])
        self.assertEqual(got["cleaned"], {"free": {"2": 3}, "est": {"t": 2}})


class HammyHourglass(Page):
    PATTERN = "*-FlexxFiles-v*.html"
    INIT = AUDIO_STUB

    def start(self):
        self.page.clock.install()
        self.page.goto(self.url)
        expect(self.page.locator("body.ready")).to_have_count(1)

    def make(self, name="Legs", steps="Work 2\nDeep stretch 3", repeats="2"):
        card = self.page.locator("#interval-card")
        card.locator("#iv-name").fill(name)
        card.locator("#iv-steps").fill(steps)
        card.locator("#iv-repeats").fill(repeats)
        card.get_by_role("button", name="Save sequence").click()

    def test_runs_named_steps_with_skip_pause_and_beeps(self):
        expect(self.page.locator("#interval-card")).to_contain_text("Hammy Hourglass")
        self.make()
        expect(self.page.locator("#interval-card")).to_contain_text("Legs")
        self.page.get_by_role("button", name="Start Legs").click()
        timer = self.page.locator("#timer")
        expect(timer).to_contain_text("Work 1/4")
        self.assert_fits_phone("#timer")
        timer.get_by_role("button", name="Skip").click()
        expect(timer).to_contain_text("Deep stretch 2/4")
        timer.get_by_role("button", name="Pause").click()
        self.page.clock.run_for(10000)
        expect(timer).to_contain_text("Deep stretch 2/4")
        timer.get_by_role("button", name="Resume").click()
        before = self.page.evaluate("__beeps")
        self.page.clock.run_for(3600)
        expect(timer).to_contain_text("Work 3/4")
        self.assertEqual(self.page.evaluate("__beeps"), before + 1)
        self.page.clock.run_for(6000)
        expect(self.page.locator("#timer.show")).to_have_count(0)
        expect(self.page.locator("#toast")).to_contain_text("Legs complete")

    def test_saved_and_running_sequence_survive_reload_and_backup_filter(self):
        self.make(steps="Hold 60", repeats="3")
        self.page.get_by_role("button", name="Start Legs").click()
        expect(self.page.locator("#timer")).to_contain_text("Hold 1/3")
        self.page.reload()
        expect(self.page.locator("#timer")).to_contain_text("Hold 1/3")
        expect(self.page.locator("#timer").get_by_role("button", name="Skip")).to_be_visible()
        expect(self.page.locator("#interval-card")).to_contain_text("Legs")
        kept = self.page.evaluate("""() => {
            const full = stripUnknown(clone(db)), old = clone(db); delete old.prefs.intervals;
            const bad = clone(db); bad.prefs.intervals[0].steps[0].secs = -1;
            return [full.prefs.intervals[0].name, validateDB(old), validateDB(bad),
                    recoveryExtras(db).extra.intervals.length, hasRecoveryData(db)];
        }""")
        self.assertEqual(kept, ["Legs", True, False, 1, True])

    def test_rest_timer_has_no_skip_and_bad_lines_are_explained(self):
        self.make(steps="no seconds here")
        expect(self.page.locator("#iv-error")).to_contain_text("Line 1")
        self.page.evaluate("startTimer(30,'Rest')")
        expect(self.page.locator("#timer")).to_contain_text("Rest")
        expect(self.page.locator("#timer").get_by_role("button", name="Skip")).to_have_count(0)
        self.assert_fits_phone("#interval-card")


class BillButcher(Page):
    PATTERN = "*-StashSensei-v*.html"

    def start(self):
        self.page.goto(self.url + "#calc/bill-butcher")
        self.page.wait_for_selector(".fc-form")

    def amounts(self):
        return self.page.locator(".fc-out tbody td:last-child").all_text_contents()

    def fill(self, total, mode, shares):
        self.page.locator("#i-bill-butcher-total").fill(str(total))
        self.page.locator("#i-bill-butcher-mode").select_option(mode)
        rows = self.page.locator(".fc-row")
        while rows.count() < len(shares):
            self.page.get_by_role("button", name="Add category").click()
        while rows.count() > len(shares):
            self.page.get_by_role("button", name="Remove category %d" % rows.count()).click()
        for k, (name, value) in enumerate(shares):
            rows.nth(k).get_by_label("Category name").fill(name)
            rows.nth(k).get_by_label("Share").fill(str(value))
        rows.nth(0).get_by_label("Share").dispatch_event("change")

    def test_percent_shares_add_up_to_the_cent(self):
        expect(self.page.locator("#ff-calc-h")).to_contain_text("Bill Butcher")
        self.fill(10, "percent", [("A", 33.3333), ("B", 33.3333), ("C", 33.3334)])
        self.assertEqual(self.amounts(), ["3.33", "3.33", "3.34"])
        expect(self.page.locator(".fc-out")).to_contain_text("add up")
        expect(self.page.locator(".fc-warn")).to_have_count(0)
        self.assert_fits_phone("#ff-calc")

    def test_gaps_and_overshoots_are_said_plainly(self):
        self.fill(200, "percent", [("Power", 50), ("Water", 30)])
        self.assertEqual(self.amounts(), ["100.00", "60.00"])
        expect(self.page.locator(".fc-warn")).to_contain_text("40.00 is not assigned")
        self.fill(200, "amount", [("Power", 150), ("Water", 80)])
        expect(self.page.locator(".fc-warn")).to_contain_text("30.00 more than the total")
        self.page.reload()
        expect(self.page.locator("#i-bill-butcher-total")).to_have_value("200")
        saved = self.page.evaluate("JSON.parse(localStorage.getItem('pennyplanner.calc.v1'))['bill-butcher']")
        self.assertEqual([r["name"] for r in saved["shares"]], ["Power", "Water"])


if __name__ == "__main__":
    unittest.main()
