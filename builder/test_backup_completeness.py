"""An app's own back up must hold everything a person typed or collected there. Needs a built site/. Synthetic data only."""
import datetime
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


class DrizzleDivaCopy(OfflineFiles):
    SLOT = "omn.apps.drizzlediva-weather.v1"

    def test_a_copy_holds_the_full_forecast_log_and_restore_brings_it_back(self):
        # the largest log the app keeps: 8 places, 366 days each
        days = [(datetime.date(2025, 1, 1) + datetime.timedelta(i)).isoformat() for i in range(366)]
        places = [{"id": "g%d" % n, "name": "Town %d" % n, "region": "", "country": "", "cc": "CA",
                   "lat": 40 + n, "lon": -80, "tz": None} for n in range(8)]
        log = {x["id"]: [[d, -10.5, -20.5, 12.5, 3.5] for d in days] for x in places}
        state = {"schema": 1, "places": places, "activeId": "g0", "units": "c", "warmth": 0, "cache": {}, "log": log}
        p = self.tab(hub=True)
        p.evaluate("([k, v]) => localStorage.setItem(k, v)", [self.SLOT, json.dumps(state)])
        p.goto(ORIGIN + "/apps/drizzlediva-weather/")
        with p.expect_download() as d:
            p.locator("#export").evaluate("el => el.click()")
        data = d.value.path().read_bytes()
        self.assertEqual(json.loads(data).get("log"), log)

        p.evaluate("k => localStorage.removeItem(k)", self.SLOT)
        p.reload()
        p.set_input_files("#restore", {"name": "copy.json", "mimeType": "application/json", "buffer": data})
        self.wait(p, "localStorage.getItem('%s') !== null" % self.SLOT)
        self.assertEqual(json.loads(p.evaluate("k => localStorage.getItem(k)", self.SLOT))["log"], log)


if __name__ == "__main__":
    unittest.main()
