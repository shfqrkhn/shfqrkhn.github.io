"""Independent calculator checks. Run python converge/tests/PennyPlanner/test_calculators.py."""
import math
import sys
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _serve import expanded_copy  # noqa: E402  the source page as the build would ship it

SOURCE = Path(expanded_copy(str(next((Path(__file__).resolve().parents[3] / "sources/apps").glob("*-StashSensei-v*.html")))))


class CalculatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.page = self.browser.new_page(locale="en-US", viewport={"width": 320, "height": 720})
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(SOURCE.as_uri())
        self.page.set_default_timeout(4000)
        self.page.evaluate("localStorage.removeItem('pennyplanner.calc.v1')")

    def tearDown(self):
        self.page.close()
        self.assertFalse(self.errors, self.errors)

    def calc(self, slug, **fields):
        self.page.goto(SOURCE.as_uri() + "#calc/" + slug)
        self.page.wait_for_selector(".fc-form")
        for name, val in fields.items():
            el = self.page.locator(f"#i-{slug}-{name}")
            if isinstance(val, str):
                el.select_option(val)
            else:
                el.fill(str(val))
                el.dispatch_event("change")
        return self.page.locator(".fc-kv dd").all_text_contents()

    def test_all_routes_and_valid_examples(self):
        # "fire" has no form of its own: it opens the retirement planner, the one FIRE planner.
        self.page.goto(SOURCE.as_uri() + "#calc/fire")
        expect(self.page.locator("#ff-retire")).to_have_attribute("open", "")
        self.assertTrue(self.page.url.endswith("#calc/retirement-planner"))
        for slug in self.page.evaluate("ffCalc.list.filter(s => s !== 'fire')"):
            with self.subTest(slug=slug):
                self.assertTrue(self.calc(slug))
                self.assertFalse(self.page.locator(".fc-warn").count())
                self.assertFalse(self.page.evaluate("document.documentElement.scrollWidth > innerWidth"))
                self.page.reload()
                expect(self.page.locator(".fc-kv")).to_be_visible()
                self.assertTrue(self.page.url.endswith("#calc/" + slug))

    def test_price_as_hours_of_work(self):
        self.assertEqual(self.calc("price-in-hours", price=300, wage=24, day=8), ["12.5 hours", "1.6 work days"])

    def test_safe_to_spend_until_payday(self):
        self.assertEqual(self.calc("safe-to-spend", cash=1000, bills=350, save=100, days=11), ["50.00", "550.00"])
        v = self.calc("safe-to-spend", cash=100, bills=350, save=0, days=5)
        self.assertEqual(v, ["0.00", "-250.00"])
        self.assertIn("short by 250.00", self.page.locator(".fc-warn").inner_text())

    def test_canadian_reference(self):
        # Financial Consumer Agency of Canada, Interest on mortgages, Figure 1.
        # https://www.canada.ca/en/financial-consumer-agency/services/mortgages/interest-on-mortgages.html
        self.assertEqual(self.calc("mortgage", price=375000, rate=5)[2], "1,744.81")
        self.assertEqual(self.calc("mortgage", price=375000, rate=2.5)[2], "1,343.90")

    def test_cash_purchase_and_oversized_prepayment(self):
        v = self.calc("mortgage", down=100, extra=750)
        self.assertEqual(v[2:4], ["0.00", "433.33"])
        self.assertNotIn("n/a", self.page.locator(".fc-out").inner_text())
        v = self.calc("mortgage", price=1000, down=0, extra=3000, rate=0)
        self.assertEqual(v[3], "1,433.33")
        self.assertEqual(v[-1], "1 month")

    def test_loan_invariants(self):
        for apr, months, extra in [(0, 60, 0), (1e-10, 60, 0), (6.5, 60, 90), (100, 600, 0)]:
            r = self.page.evaluate("([apr,n,ex])=>ffCalc.engines.amort(25000,ffCalc.engines.mrate(apr,12),n,ex)", [apr, months, extra])
            schedule = r["rows"]
            self.assertAlmostEqual(sum(x["prin"] for x in schedule), 25000, places=5)
            self.assertAlmostEqual(sum(x["pay"] for x in schedule), r["paid"], places=5)
            self.assertEqual(schedule[-1]["bal"], 0)
            self.assertLessEqual(schedule[-1]["pay"], r["pay"] + extra + .00001)
            pv = sum(x["pay"] / (1 + apr / 1200) ** x["m"] for x in schedule)
            self.assertAlmostEqual(pv, 25000, places=5)
        self.assertEqual(self.calc("loan-payment")[0], "489.15")

    def test_growth_and_saving(self):
        balance = 2500
        for _ in range(60):
            balance = (balance + 350) * 1.005
        self.assertEqual(self.calc("compound-interest", principal=2500, rate=6, monthly=350, years=5, timing="start")[0], f"{balance:,.2f}")
        self.assertEqual(self.calc("compound-interest", principal=0, monthly=100, rate=1e-13, years=1)[0], "1,200.00")
        self.assertEqual(self.calc("savings-goal", goal=1000, have=0, years=1, rate=0)[0], "83.34")
        self.assertEqual(self.calc("savings-goal", have=1000, goal=2000, rate=-12, save=20)[-1], "never")
        self.assertEqual(self.calc("emergency-fund", have=0, save=2800)[-1], "6 months")
        self.assertEqual(self.calc("inflation", years=1, rate=10, ret=21)[-1], "10.00%")

    def test_debt_and_card(self):
        v = self.calc("credit-card-payoff", bal=1000, apr=0, pay=100, target=12)
        self.assertEqual(v, ["10 months", "0.00", "1,000.00", "83.34 a month"])
        self.assertEqual(self.calc("credit-card-payoff", bal=1000, apr=12, pay=10)[0], "never")
        self.assertEqual(self.calc("credit-card-payoff", bal=1000, apr=12, pay=2000)[2], "1,010.00")
        self.assertEqual(self.calc("credit-card-payoff", target=2.5), [])
        expect(self.page.locator("#i-credit-card-payoff-target")).to_have_attribute("aria-invalid", "true")
        self.assertEqual(self.calc("debt-payoff")[0], "3 years 1 month")

    def test_budget_net_worth_and_rent(self):
        self.assertEqual(self.calc("budget-50-30-20", inc=1000), ["500.00", "300.00", "200.00"])
        self.assertEqual(self.calc("budget-50-30-20", pn=55), [])
        self.assertEqual(self.calc("net-worth")[0], "159,500.00")
        v = self.calc("rent-vs-buy", rate=0, down=0, tax=0, maint=0, ins=0, appr=0, buycost=0, sellcost=0, rent=0, grow=0, inv=0, years=1)
        self.assertEqual(v[0], v[1])
        self.assertNotIn("better off", self.page.locator(".fc-out").inner_text())

    def test_loan_payment(self):
        v = self.calc("loan-payment", amount=25000, rate=6.5, years=5, comp="12", extra=0)
        self.assertEqual(v[:2], ["489.15", "4,349.22"])
        zero = self.calc("loan-payment", amount=12000, rate=0, years=2, comp="12", extra=0)
        self.assertEqual(zero[:2], ["500.00", "0.00"])

    def test_invalid_bookmarks_and_reset(self):
        for bad in ["constructor", "__proto__", "%E0%A4%A", "missing"]:
            self.page.goto(SOURCE.as_uri() + "#calc/" + bad)
            self.page.wait_for_timeout(100)
            self.assertEqual(self.page.evaluate("location.hash"), "")
        self.calc("budget-50-30-20", an=-1)
        self.page.locator("#i-budget-50-30-20-an").fill("")
        self.page.locator("#i-budget-50-30-20-an").dispatch_event("change")
        expect(self.page.locator(".fc-err:visible")).to_have_count(0)
        self.page.locator("#i-budget-50-30-20-inc").fill("2000")
        self.page.get_by_text("Reset to example values").click()
        self.page.wait_for_timeout(350)
        self.page.reload()
        expect(self.page.locator("#i-budget-50-30-20-inc")).to_have_value("4000")


if __name__ == "__main__":
    unittest.main()
