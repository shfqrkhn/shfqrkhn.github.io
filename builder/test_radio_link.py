"""R17: FlexxFiles offers one link to the radio's workout tab, and asks for nothing until it is followed. Needs site/."""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles

LINK = 'a[href="../mellowmuffle-radio/#workout"]'


class RadioLink(OfflineFiles):
    def test_link_opens_the_workout_tab_and_fetches_nothing_before(self):
        p = self.tab()
        seen = []
        p.on("request", lambda r: seen.append(r.url))
        p.goto(ORIGIN + "/apps/flexxfiles-workout-log/")
        p.locator(LINK).wait_for()
        self.assertEqual([u for u in seen if "mellowmuffle" in u or not u.startswith(ORIGIN)], [])
        p.locator(LINK).click()
        p.wait_for_url(ORIGIN + "/apps/mellowmuffle-radio/#workout")


if __name__ == "__main__":
    unittest.main()
