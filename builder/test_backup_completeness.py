"""An app's own back up must hold everything a person typed or collected there. Needs a built site/. Synthetic data only."""
import json
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles

CALC_SLOT = "pennyplanner.calc.v1"
CALC = {"loan": {"amount": "12345", "rate": "5.5"}}


class StashSenseiBackup(OfflineFiles):
    def page(self):
        p = self.tab(hub=True)
        p.set_default_timeout(20000)
        p.goto(ORIGIN + "/apps/stashsensei-budget/#/debug")
        p.get_by_role("tab", name="Data", exact=True).click()
        return p

    def stored(self, p):
        return json.loads(p.evaluate("k => localStorage.getItem(k)", CALC_SLOT) or "null")

    def test_back_up_holds_the_calculator_values_and_restore_brings_them_back(self):
        p = self.page()
        p.evaluate("([k, v]) => localStorage.setItem(k, v)", [CALC_SLOT, json.dumps(CALC)])
        with p.expect_download() as d:
            p.get_by_role("button", name="Back up").click()
        backup = json.loads(d.value.path().read_text("utf-8-sig"))
        self.assertEqual(backup.get("calculators"), CALC)

        p.evaluate("k => localStorage.removeItem(k)", CALC_SLOT)
        p.locator("input[type=file][accept*=json]").first.set_input_files(self.upload(backup))
        p.get_by_role("button", name="Restore backup").click()
        p.get_by_role("alertdialog").get_by_role("button").last.click()
        self.wait(p, "localStorage.getItem('%s') !== null" % CALC_SLOT)
        self.assertEqual(self.stored(p), CALC)


if __name__ == "__main__":
    unittest.main()
