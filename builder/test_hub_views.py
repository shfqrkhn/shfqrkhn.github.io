"""Owner rule: each page in an app has a URL. The hub's Today, Apps and Settings views, on the built site. Chromium."""
from builder.browser_harness import ORIGIN, OfflineFiles

OPEN = "()=>['today','apps','settings'].filter(n=>!document.getElementById('panel-'+n).hidden)"


class HubViews(OfflineFiles):
    def page(self, fragment="", width=390):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(ORIGIN + "/" + fragment)
        return page

    def click(self, page, name):
        page.locator('[data-omn-panel-target="%s"]:visible' % name).first.click()

    def test_each_address_opens_its_view(self):
        for width in (390, 1280):
            for fragment, view in (("", "today"), ("#apps", "apps"), ("#settings", "settings"), ("#nonsense", "today")):
                with self.subTest(width=width, fragment=fragment):
                    self.assertEqual(self.page(fragment, width).evaluate(OPEN), [view])

    def test_tabs_set_the_address_and_back_returns(self):
        page = self.page()
        self.click(page, "apps")
        self.assertEqual(page.url, ORIGIN + "/#apps")
        self.click(page, "settings")
        self.assertEqual(page.url, ORIGIN + "/#settings")
        self.click(page, "today")
        self.assertEqual(page.url, ORIGIN + "/")
        page.go_back()
        self.wait(page, "()=>!document.getElementById('panel-settings').hidden")
        page.go_back()
        self.wait(page, "()=>!document.getElementById('panel-apps').hidden")

    def test_typed_address_change_switches_the_view(self):
        page = self.page()
        page.evaluate("location.hash='settings'")
        self.wait(page, "()=>!document.getElementById('panel-settings').hidden")

    def test_desktop_header_menu_and_content_share_one_column(self):
        edges = """()=>{const r=e=>e.getBoundingClientRect();
          const head=[...document.querySelectorAll('header button')].filter(e=>r(e).width).map(e=>r(e).right);
          return {left:r(document.querySelector('.omn-nav')).left, right:r(document.getElementById('panel-today')).right,
                  head:Math.max(...head), width:document.documentElement.clientWidth}}"""
        for width in (1280, 1920):
            with self.subTest(width=width):
                e = self.page(width=width).evaluate(edges)
                self.assertLessEqual(abs(e["head"] - e["right"]), 8, e)
                self.assertLessEqual(abs(e["left"] - (e["width"] - e["right"])), 24, e)
