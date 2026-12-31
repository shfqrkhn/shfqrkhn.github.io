"""Portals (hub qqz item 79): hub-side dive then plain navigation; Back/remount return restores
panel, filter text and focus; Back during the dive cancels it; reduced motion cuts instantly;
remote (PlanePeeper) tiles take the same plain-navigation path. Built site, Chromium."""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles


class HubPortals(OfflineFiles):
    def page(self, fragment="#apps", width=390):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(ORIGIN + "/" + fragment)
        self.wait(page, "()=>!!document.getElementById('appFilter')")
        return page

    def filter_trimtuck(self, page):
        page.fill("#appFilter", "trimtuck")
        self.wait(page, "()=>{const a=[...document.querySelectorAll('#panel-apps a.tile')].find(t=>t.textContent.toLowerCase().includes('trimtuck')); return a && !a.closest('li').hidden}")

    def test_dive_then_plain_navigation_and_return_restores(self):
        page = self.page()
        self.filter_trimtuck(page)
        marker = page.evaluate("""()=>{
          const a=[...document.querySelectorAll('#panel-apps a.tile')].find(t=>t.textContent.toLowerCase().includes('trimtuck'));
          a.click();
          return document.documentElement.dataset.portal;
        }""")
        self.assertEqual(marker, "dive")
        page.wait_for_url("**trimtuck-tools/**")
        page.go_back()
        self.wait(page, "()=>document.documentElement.dataset.portal==='return'")
        self.assertEqual(page.evaluate("()=>document.getElementById('appFilter').value"), "trimtuck")
        self.assertFalse(page.evaluate("()=>document.getElementById('panel-apps').hidden"))
        href = page.evaluate("()=>document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute('href')")
        self.assertIn("trimtuck-tools", href or "")

    def test_back_during_dive_cancels_navigation(self):
        page = self.page()
        self.filter_trimtuck(page)
        page.evaluate("""()=>{
          const a=[...document.querySelectorAll('#panel-apps a.tile')].find(t=>t.textContent.toLowerCase().includes('trimtuck'));
          a.click();
          window.dispatchEvent(new PopStateEvent('popstate'));
        }""")
        page.wait_for_timeout(800)
        self.assertIn(ORIGIN, page.url)
        self.assertTrue(page.evaluate("()=>!document.body.classList.contains('portal-dive')"))
        self.assertEqual(page.evaluate("()=>document.documentElement.dataset.portal"), "dive")

    def test_reduced_motion_dive_navigates_without_wait(self):
        page = self.page()
        page.emulate_media(reduced_motion="reduce")
        self.filter_trimtuck(page)
        marker = page.evaluate("""()=>{
          const a=[...document.querySelectorAll('#panel-apps a.tile')].find(t=>t.textContent.toLowerCase().includes('trimtuck'));
          a.click();
          return document.documentElement.dataset.portal;
        }""")
        self.assertEqual(marker, "dive")
        page.wait_for_url("**trimtuck-tools/**", timeout=4000)

    def test_remote_planepeeper_tile_takes_dive_path(self):
        page = self.page()
        marker = page.evaluate("""()=>{
          const a=[...document.querySelectorAll('a.tile[href]')].find(t=>(t.getAttribute('href')||'').includes('planepeeper'));
          if(!a) return null;
          a.click();
          window.dispatchEvent(new PopStateEvent('popstate'));
          return document.documentElement.dataset.portal;
        }""")
        self.assertEqual(marker, "dive")
        page.wait_for_timeout(700)
        self.assertIn(ORIGIN, page.url)

    def test_city_tile_focus_shows_selection_beam(self):
        page = self.page(fragment="#city")
        self.wait(page, "()=>document.querySelectorAll('.city-wall .wtile').length > 0 && !document.getElementById('panel-city').hidden")
        page.focus(".city-wall .wtile")
        self.wait(page, "()=>document.querySelector('.city-wall .wtile').classList.contains('beam-on')")


if __name__ == "__main__":
    unittest.main()
