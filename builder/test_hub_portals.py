"""Portals (hub qqz item 79, hardened by item-80 review): hub-side dive then plain navigation;
Back/remount return restores panel, filter text and focus from Apps, Today and City; a real
Back during the dive cancels it (dummy history entry) and cleans state; reduced motion cuts
instantly; remote _blank tiles (PlanePeeper) keep native new-tab behaviour. Built site, Chromium."""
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

    def test_remote_blank_tile_keeps_new_tab_behaviour(self):
        page = self.page()
        result = page.evaluate("""()=>{
          const a=[...document.querySelectorAll('a.tile[href],a.wtile[href]')].find(t=>(t.getAttribute('href')||'').includes('planepeeper'));
          if(!a) return null;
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

    def test_city_tower_dive_and_return_restores_city_panel(self):
        page = self.page(fragment="#city")
        self.wait(page, "()=>document.querySelectorAll('.city-wall .wtile').length > 0 && !document.getElementById('panel-city').hidden")
        href = page.evaluate("()=>document.querySelector('.city-wall .wtile').getAttribute('href')")
        marker = page.evaluate("""()=>{
          const a=document.querySelector('.city-wall .wtile');
          a.click();
          return document.documentElement.dataset.portal;
        }""")
        self.assertEqual(marker, "dive")
        slug = href.strip("./").strip("/")
        page.wait_for_url("**" + slug + "/**")
        page.go_back()
        self.wait(page, "()=>document.documentElement.dataset.portal==='return' && !document.getElementById('panel-city').hidden")
        focused = page.evaluate("()=>document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute('href')")
        self.assertEqual(focused, href)

    def test_city_beam_moves_and_clears_on_blur(self):
        page = self.page(fragment="#city")
        self.wait(page, "()=>document.querySelectorAll('.city-wall .wtile').length > 1 && !document.getElementById('panel-city').hidden")
        page.evaluate("()=>document.querySelectorAll('.city-wall .wtile')[0].focus()")
        self.wait(page, "()=>document.querySelectorAll('.city-wall .wtile')[0].classList.contains('beam-on')")
        page.evaluate("()=>document.querySelectorAll('.city-wall .wtile')[1].focus()")
        self.wait(page, "()=>{const w=document.querySelectorAll('.city-wall .wtile'); return w[1].classList.contains('beam-on') && !w[0].classList.contains('beam-on')}")
        page.evaluate("()=>document.querySelectorAll('.city-wall .wtile')[1].blur()")
        self.wait(page, "()=>!document.querySelector('.city-wall .wtile.beam-on')")


if __name__ == "__main__":
    unittest.main()
