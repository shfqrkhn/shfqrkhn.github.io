"""Ageing costs engine smoke tests. Run: python converge/tests/NestEggNinja/test_ageing_costs.py"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ENGINE = ROOT / "sources/nesteggninja/src/ageing-costs-engine.js"
STASH = next((ROOT / "sources/apps").glob("*-StashSensei-v*.html"))


def load_engine_js():
    return ENGINE.read_text(encoding="utf-8")


class AgeingEngineTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    try:
      from playwright.sync_api import sync_playwright
    except ImportError:
      raise unittest.SkipTest("playwright not installed")
    cls.pw = sync_playwright().start()
    cls.browser = cls.pw.chromium.launch()

  @classmethod
  def tearDownClass(cls):
    cls.browser.close()
    cls.pw.stop()

  def _page_with_engine(self, html_body):
    page = self.browser.new_page()
    page.on("pageerror", lambda e: setattr(self, "_err", str(e)))
    self._err = None
    page.set_content(
      f'<!doctype html><meta charset="utf-8"><script>{load_engine_js()}</script>'
      f"<script>{html_body}</script>"
    )
    return page

  def test_modest_single_on_totals(self):
    page = self._page_with_engine(
      "document.title=JSON.stringify(nfAgeingCosts.estimate({"
      'household:1,province:"ON",health:"good",homeCare:"none",standard:"modest"}).chosen.total)'
    )
    total = int(page.title())
    self.assertEqual(total, 37800)
    page.close()

  def test_stashsensei_calculator_route(self):
    page = self.browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(STASH.as_uri() + "#calc/ageing-costs")
    page.wait_for_selector(".fc-form")
    page.wait_for_selector(".fc-kv dd")
    kv = page.locator(".fc-kv dd").all_text_contents()
    self.assertTrue(kv[0].replace(",", "").replace(".", "").isdigit() or kv[0][0] in "$")
    self.assertIn("48,000.00", kv[0])  # moderate ON single default (money())
    # Raw sources use pre-build CSP hashes; file:// trips CSP / parse noise. Built pages are gated separately.
    real = [
        e
        for e in errors
        if "Content Security Policy" not in e and e != "Invalid or unexpected token"
    ]
    self.assertFalse(real, real)
    page.close()


if __name__ == "__main__":
  unittest.main()