"""B4: the contracts in docs/rebuild/INTERFACES.md, checked on the built platform scripts. Synthetic data."""
import json
import unittest

from builder import browser_harness as base
from builder.browser_harness import ORIGIN

SNAPSHOT = {"format": "omnevum-app-export", "appId": "musingmug-journal",
            "localStorage": {"nn.look": "dark"}}
IMPORT = "async([text,answer])=>(await OmnevumReset.importData(text,()=>answer))"


class Interfaces(base.OfflineFiles):

    def keys(self, page):
        return page.evaluate("()=>Object.fromEntries(Object.entries(localStorage))")

    def test_a_public_link_carries_no_private_data(self):
        page = self.tab(hub=True)
        page.evaluate("()=>localStorage.setItem('nn.look','synthetic-private')")
        page.goto(ORIGIN + "/recipes/spoonspool-recipes/#recipe/eggspress-egg-salad")
        page.wait_for_load_state("load")
        self.assertIn("Egg Salad", page.title() + page.locator("body").inner_text())
        self.assertNotIn("synthetic-private", page.url)
        self.assertEqual(self.keys(page)["nn.look"], "synthetic-private")

    def test_a_cancelled_copy_writes_nothing(self):
        page = self.tab()
        result = page.evaluate(IMPORT, [json.dumps(SNAPSHOT), False])
        self.assertEqual(result["result"], "cancelled")
        self.assertEqual(self.keys(page), {})

    def test_one_app_file_cannot_write_another_owners_data_or_a_secret(self):
        page = self.tab()
        crossing = dict(SNAPSHOT, localStorage={"strengthtracker.look": "x", "geminiApiKey": "x", "unmapped.key": "x"})
        result = page.evaluate(IMPORT, [json.dumps(crossing), True])
        self.assertEqual(result["result"], "empty")
        self.assertEqual(self.keys(page), {})

    def test_a_blocked_store_is_reported_and_keeps_what_was_there(self):
        page = self.tab()
        page.evaluate("""()=>{localStorage.setItem('nn.look','light');
            Storage.prototype.setItem=function(){throw new DOMException('full','QuotaExceededError')};}""")
        result = page.evaluate(IMPORT, [json.dumps(SNAPSHOT), True])
        self.assertEqual(result["result"], "partial")
        self.assertEqual(self.keys(page)["nn.look"], "light")

    def test_reset_is_scoped_to_one_owner(self):
        page = self.tab()
        page.evaluate("()=>{localStorage.setItem('nn.look','a');localStorage.setItem('strengthtracker.look','b');}")
        page.evaluate("()=>OmnevumReset.resetApp('musingmug-journal')")
        self.assertEqual(self.keys(page), {"strengthtracker.look": "b"})


if __name__ == "__main__":
    unittest.main()
