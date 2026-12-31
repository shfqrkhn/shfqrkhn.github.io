"""BudgetBuffalo served as is: split sums, reply links, hostile links, backup, narrow screens. Synthetic data."""
import base64
import functools
import http.server
import json
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vendor_inline import expand_source  # noqa: E402  the shared kit style is put in by the build

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-BudgetBuffalo-v0.1.0.html"
STORE = "omn.apps.budgetbuffalo.v1"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def backup(names, expenses, **extra):
    """names: person ids; expenses: (payer, cents, {person: shares})."""
    data = {"app": "budgetbuffalo", "schema": 1, "gid": "g1",
            "people": [{"id": n, "name": n} for n in names],
            "expenses": [{"id": "e%d" % i, "what": "thing", "payer": p, "cents": c,
                          "parts": [{"id": k, "w": w} for k, w in parts.items()]}
                         for i, (p, c, parts) in enumerate(expenses)],
            "payments": [], "income": 0, "cats": []}
    data.update(extra)
    return data


def packed(obj):
    raw = obj if isinstance(obj, str) else json.dumps(obj)
    return "#g=" + base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


class BudgetBuffalo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        (Path(cls.tmp) / "index.html").write_text(expand_source(str(SOURCE)), "utf-8", newline="")
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=cls.tmp))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/index.html" % cls.server.server_address[1]
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.errors = []

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def open(self, fragment="", width=390, scheme="light"):
        ctx = self.browser.new_context(viewport={"width": width, "height": 800}, color_scheme=scheme,
                                       accept_downloads=True)
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        page.set_default_timeout(5000)
        page.on("console", lambda m: m.type in ("error", "warning") and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.dialogs, self.answer = [], True

        def dialog(d):
            self.dialogs.append(d.message)
            d.accept() if self.answer else d.dismiss()
        page.on("dialog", dialog)
        page.goto(self.url + fragment)
        return page

    def rows(self, page, selector):
        return [t.strip() for t in page.locator(selector + " li > span").all_inner_texts()]

    def restore(self, page, data):
        raw = data if isinstance(data, str) else json.dumps(data)
        page.set_input_files("#restore", {"name": "b.json", "mimeType": "application/json", "buffer": raw.encode()})
        page.wait_for_selector("#msg:not(:empty)")  # CSP forbids string predicates

    def people(self, page, *names):
        for name in names:
            page.fill("#person-name", name)
            page.click("#add-person")

    def expense(self, page, what, amount):
        page.fill("#what", what)
        page.fill("#amount", amount)
        page.click("#add-expense")

    def stored(self, page):
        return json.loads(page.evaluate("localStorage.getItem('%s') || 'null'" % STORE))

    def link(self, page):
        page.click("#share")
        value = page.input_value("#link")
        return value[value.index("#"):]

    def test_costs_progress_line(self):
        page = self.open()
        self.assertEqual(page.inner_text("#budgetProgress"), "No costs yet.")
        self.restore(page, backup(["amy", "bo"], [("amy", 1000, {"amy": 1, "bo": 1})]))
        self.assertEqual(page.inner_text("#budgetProgress"), "1 cost totalling 10.00.")

    def test_resume_restores_scroll_after_reload(self):
        page = self.open()
        page.set_viewport_size({"width": 390, "height": 400})
        page.evaluate("()=>window.scrollTo(0, 1000000000)")
        page.wait_for_timeout(450)
        before = page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.budgetbuffalo.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        page.reload()
        page.wait_for_timeout(400)
        restored = page.evaluate("()=>({y: window.scrollY, max: document.documentElement.scrollHeight - innerHeight})")
        self.assertGreater(restored["y"], 100)
        self.assertAlmostEqual(restored["y"], min(before, restored["max"]), delta=60)

    def test_equal_split_loses_no_cent(self):
        page = self.open()
        self.people(page, "Ant", "Bee", "Cat")
        self.expense(page, "Lunch", "10")
        self.assertEqual(self.rows(page, "#balances"), ["Ant is owed 6.66", "Bee owes 3.33", "Cat owes 3.33"])
        self.assertEqual(self.rows(page, "#transfers"), ["Bee pays Ant 3.33", "Cat pays Ant 3.33"])
        self.assertEqual(self.stored(page)["expenses"][0]["cents"], 1000)

    def test_shares_and_chosen_people(self):
        page = self.open()
        self.people(page, "Ant", "Bee", "Cat")
        page.get_by_label("Include Ant").uncheck()
        page.get_by_label("Shares for Bee").fill("2")
        self.expense(page, "Taxi", "0,10")
        self.assertEqual(self.rows(page, "#balances"), ["Ant is owed 0.10", "Bee owes 0.07", "Cat owes 0.03"])

    def test_bad_amounts_are_refused(self):
        page = self.open()
        self.people(page, "Ant", "Bee")
        for amount in ("", "0", "-1", "1.005", "1e3", "abc", "9999999999"):
            self.expense(page, "x", amount)
        self.assertEqual(self.stored(page)["expenses"], [])

    def test_fewest_transfers(self):
        page = self.open()
        self.restore(page, backup("ABCDE", [("A", 300, {"C": 1}), ("A", 200, {"D": 1}), ("B", 400, {"E": 1})]))
        self.assertEqual(sorted(self.rows(page, "#transfers")),
                         ["C pays A 3.00", "D pays A 2.00", "E pays B 4.00"])

    def test_reply_link_round_trip_without_duplicates(self):
        first = self.open()
        self.people(first, "Ant", "Bee")
        self.expense(first, "Lunch", "9.00")
        first.fill("#income", "5000")
        first.click("#save-income")
        sent = self.link(first)

        second = self.open(sent)
        self.assertIn("Lunch", second.inner_text("#preview"))
        self.assertIsNone(self.stored(second), "nothing is added before asking")
        second.click("#preview-add")
        self.assertEqual(self.rows(second, "#transfers"), ["Bee pays Ant 4.50"])
        self.assertEqual(self.stored(second)["income"], 0, "the budget never travels")
        self.assertEqual(second.evaluate("location.hash"), "")
        second.get_by_role("button", name="Mark paid").click()
        reply = self.link(second)

        for _ in range(2):
            first.goto(self.url + reply)
            first.click("#preview-add") if first.is_visible("#preview-add") else None
        saved = self.stored(first)
        self.assertEqual([len(saved[k]) for k in ("people", "expenses", "payments")], [2, 1, 1])
        self.assertEqual(self.rows(first, "#transfers"), [])
        self.assertEqual(saved["income"], 500000)

    def test_both_sides_marking_the_same_payment_count_once(self):
        first = self.open()
        self.people(first, "Ant", "Bee")
        self.expense(first, "Lunch", "9.00")
        second = self.open(self.link(first))
        second.click("#preview-add")
        first.get_by_role("button", name="Mark paid").click()
        second.get_by_role("button", name="Mark paid").click()
        first.goto(self.url + self.link(second))
        self.assertEqual(len(self.stored(first)["payments"]), 1)

    def test_saying_no_adds_nothing(self):
        page = self.open(packed(backup(["A"], [])))
        page.click("#preview-no")
        self.assertIsNone(self.stored(page))
        self.assertFalse(page.is_visible("#preview"))
        self.assertEqual(page.evaluate("location.hash"), "")

    def test_hostile_links(self):
        good = backup(["A", "B"], [("A", 100, {"B": 1})])
        bad = [
            "#g=!!!", packed("not json"), packed("[1]"), packed("null"), packed({"schema": 1}),
            "#g=" + "A" * 200001,
            packed(backup(["A"], [("Z", 100, {"A": 1})])),
            packed(backup(["A"], [("A", 100, {"Z": 1})])),
            packed(backup(["A"], [("A", -5, {"A": 1})])),
            packed(backup(["A"], [("A", 1.5, {"A": 1})])),
            packed(backup(["A"], [("A", 10 ** 15, {"A": 1})])),
            packed(backup(["A"], [("A", 5, {"A": 0})])),
            packed(backup(["A"], [("A", 5, {})])),
            packed(backup(["A", "A"], [])),
            packed(backup(["<b>"], [])),
            packed(dict(good, people=[{"id": "A", "name": "x" * 41}])),
            packed(backup([str(i) for i in range(31)], [])),
            packed(dict(good, payments=[{"id": "p", "from": "A", "to": "A", "cents": 1}])),
        ]
        page = self.open()
        for fragment in bad:
            page.goto("about:blank")
            page.goto(self.url + fragment)
            self.assertIn("not valid", page.inner_text("#msg"), fragment[:80])
            self.assertFalse(page.is_visible("#preview"))
            self.assertIsNone(self.stored(page))

    def test_names_are_only_text(self):
        data = backup(["A"], [])
        data["people"][0]["name"] = "<img src=x onerror=alert(1)>"
        page = self.open(packed(data))
        page.click("#preview-add")
        self.assertIn("<img", page.inner_text("#people"))
        self.assertEqual(page.locator("main img").count(), 0)
        self.assertEqual(self.dialogs, [])

    def test_save_restore_delete(self):
        page = self.open()
        self.people(page, "Ant", "Bee")
        self.expense(page, "Lunch", "9")
        with page.expect_download() as download:
            page.click("#export")
        copy = json.loads(download.value.path().read_text("utf8"))
        self.assertEqual(copy, dict(self.stored(page), app="budgetbuffalo"))

        self.answer = False
        page.click("#wipe")
        self.assertEqual(len(self.stored(page)["people"]), 2, "cancel keeps the data")
        self.answer = True
        page.click("#wipe")
        self.assertIsNone(self.stored(page))
        self.assertEqual(self.rows(page, "#people"), [])

        for wrong in ("nonsense", {"schema": 1}, dict(copy, app="other"), dict(copy, income=-1)):
            self.restore(page, wrong)
            self.assertIn("not valid", page.inner_text("#msg"))
            self.assertIsNone(self.stored(page))
        self.restore(page, copy)
        self.assertEqual(self.rows(page, "#people"), ["Ant", "Bee"])
        page.reload()
        self.assertEqual(self.rows(page, "#transfers"), ["Bee pays Ant 4.50"])

    def test_budget_flow(self):
        page = self.open()
        page.fill("#income", "100")
        page.click("#save-income")
        for name, amount in (("Rent", "60"), ("Food", "15.50")):
            page.fill("#cat-name", name)
            page.fill("#cat-amount", amount)
            page.click("#add-cat")
        table = page.inner_text("#flow-table")
        for text in ("100.00", "60.00", "15.50", "Left over", "24.50"):
            self.assertIn(text, table)
        drawn = page.locator("#flow svg").text_content()
        for text in ("Income 100.00", "Rent 60.00", "Food 15.50", "Left over 24.50"):
            self.assertIn(text, drawn)
        page.fill("#cat-name", "Trip")
        page.fill("#cat-amount", "50")
        page.click("#add-cat")
        self.assertIn("Over 25.50", page.locator("#flow svg").text_content())

    def test_narrow_screens_labels_and_targets(self):
        long = "W" * 40
        data = backup(["A", "B"], [("A", 99999999999, {"B": 1})], income=99999999999,
                      cats=[{"id": "c", "name": long, "cents": 99999999999}])
        data["people"] = [{"id": "A", "name": long}, {"id": "B", "name": long}]
        data["expenses"][0]["what"] = "W" * 60
        for scheme in ("light", "dark"):
            page = self.open(scheme=scheme)
            self.restore(page, data)
            page.click("#share")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
            small = page.evaluate("""[...document.querySelectorAll('button,input:not([type=file]),select,label.hit')]
                .filter(e => e.offsetParent && e.type !== 'checkbox')
                .filter(e => e.getBoundingClientRect().height < 43.5).map(e => e.outerHTML.slice(0,80))""")
            self.assertEqual(small, [])
            bare = page.evaluate("""[...document.querySelectorAll('input,select')]
                .filter(e => !e.labels.length).map(e => e.outerHTML)""")
            self.assertEqual(bare, [])
        self.assertEqual(SOURCE.read_text("utf8").count('href="../"'), 1)


if __name__ == "__main__":
    unittest.main()
