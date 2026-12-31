"""Portals (hub qqz item 79, hardened by item-80 review): hub-side dive then plain navigation;
Back/remount return restores panel, filter text and focus from Apps and Today; a real
Back during the dive cancels it (dummy history entry) and cleans state; reduced motion cuts
instantly; remote _blank tiles keep native new-tab behaviour. Built site, Chromium."""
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

    def click_trimtuck(self, page):
        return page.evaluate("""()=>{
          const a=[...document.querySelectorAll('#panel-apps a.tile')].find(t=>t.textContent.toLowerCase().includes('trimtuck'));
          a.click();
          return [document.documentElement.dataset.portal, document.body.classList.contains('portal-dive')];
        }""")

    def test_dive_then_plain_navigation_and_return_restores(self):
        page = self.page()
        self.filter_trimtuck(page)
        marker, diving = self.click_trimtuck(page)
        self.assertEqual(marker, "dive")
        self.assertTrue(diving)
        page.wait_for_url("**trimtuck-tools/**")
        page.go_back()
        self.wait(page, "()=>document.documentElement.dataset.portal==='return'")
        self.assertEqual(page.evaluate("()=>document.getElementById('appFilter').value"), "trimtuck")
        self.assertFalse(page.evaluate("()=>document.getElementById('panel-apps').hidden"))
        href = page.evaluate("()=>document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute('href')")
        self.assertIn("trimtuck-tools", href or "")
        self.assertTrue(page.evaluate("()=>document.activeElement.classList.contains('beam-on')"))

    def test_real_back_during_dive_cancels_and_cleans_state(self):
        page = self.page()
        self.filter_trimtuck(page)
        marker, _ = self.click_trimtuck(page)
        self.assertEqual(marker, "dive")
        page.go_back()
        page.wait_for_timeout(950)
        self.assertIn(ORIGIN + "/#apps", page.url)
        self.assertFalse(page.evaluate("()=>document.body.classList.contains('portal-dive')"))
        self.assertIsNone(page.evaluate("()=>document.documentElement.dataset.portal"))
        self.assertIsNone(page.evaluate("()=>sessionStorage.getItem('hub.portal.v1')"))

    def test_reduced_motion_dive_is_immediate_without_dive_class(self):
        page = self.page()
        page.emulate_media(reduced_motion="reduce")
        self.filter_trimtuck(page)
        marker, diving = self.click_trimtuck(page)
        self.assertEqual(marker, "dive")
        self.assertFalse(diving)
        page.wait_for_url("**trimtuck-tools/**", timeout=4000)

    def test_ink_look_dive_is_immediate_without_dive_class(self):
        page = self.page()
        page.evaluate("()=>localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:'ink'}))")
        page.reload()
        self.wait(page, "()=>document.documentElement.getAttribute('data-look')==='ink'")
        self.filter_trimtuck(page)
        marker, diving = self.click_trimtuck(page)
        self.assertEqual(marker, "dive")
        self.assertFalse(diving)
        page.wait_for_url("**trimtuck-tools/**", timeout=4000)

    def test_remote_blank_tile_keeps_new_tab_behaviour(self):
        page = self.page()
        result = page.evaluate("""()=>{
          const a=document.createElement('a');
          a.className='tile ext';
          a.href='/test-remote-tile/';
          a.target='_blank';
          document.body.appendChild(a);
          const target=a.target;
          a.click();
          return [target, document.documentElement.dataset.portal || null, sessionStorage.getItem('hub.portal.v1')];
        }""")
        self.assertIsNotNone(result)
        target, marker, stored = result
        self.assertEqual(target, "_blank")
        self.assertIsNone(marker)
        self.assertIsNone(stored)
        page.wait_for_timeout(300)
        self.assertIn(ORIGIN, page.url)

if __name__ == "__main__":
    unittest.main()
