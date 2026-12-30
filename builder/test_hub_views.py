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

    def test_front_door_filter_focus_switches_to_apps(self):
        page = self.page()
        self.assertTrue(page.locator("#todayFilter").is_visible())
        page.focus("#todayFilter")
        self.wait(page, "()=>!document.getElementById('panel-apps').hidden")
        self.assertEqual(page.evaluate("()=>document.activeElement.id"), "appFilter")

    def test_slash_key_opens_filter_from_today(self):
        page = self.page()
        page.keyboard.press("/")
        self.wait(page, "()=>document.activeElement.id==='appFilter'")
        self.assertEqual(page.evaluate(OPEN), ["apps"])

    def test_slash_inside_filter_stays_filtering(self):
        page = self.page("#apps")
        page.focus("#appFilter")
        page.keyboard.type("/")
        self.assertEqual(page.input_value("#appFilter"), "/")
        self.assertEqual(page.evaluate(OPEN), ["apps"])

    def test_front_door_typing_filters_apps(self):
        page = self.page()
        page.focus("#todayFilter")
        page.keyboard.type("trimtuck")
        self.wait(page, "()=>{const a=[...document.querySelectorAll('#panel-apps a.tile')].find(t=>t.textContent.toLowerCase().includes('trimtuck')); return a && !a.closest('li').hidden}")
        hidden = page.evaluate("()=>[...document.querySelectorAll('#panel-apps li.launch')].filter(li=>li.hidden).length")
        self.assertGreater(hidden, 0)

    def test_ctrl_k_opens_quick_find_and_enter_opens_the_app(self):
        page = self.page()
        page.keyboard.press("Control+k")
        self.wait(page, "()=>!document.getElementById('omnPalette').hidden")
        page.keyboard.type("trimtuck")
        self.wait(page, "()=>[...document.querySelectorAll('#palList button')].some(b=>b.textContent.toLowerCase().includes('trimtuck'))")
        page.keyboard.press("Enter")
        page.wait_for_url("**trimtuck-tools/**")

    def test_quick_find_escape_returns_focus(self):
        page = self.page()
        page.locator('[data-omn-panel-target="apps"]:visible').first.focus()
        page.keyboard.press("Control+k")
        self.wait(page, "()=>document.activeElement.id==='palInput'")
        page.keyboard.press("Escape")
        self.wait(page, "()=>document.getElementById('omnPalette').hidden")
        self.assertEqual(page.evaluate("()=>document.activeElement.getAttribute('data-omn-panel-target')"), "apps")

    def test_hub_shell_size_budget(self):
        from pathlib import Path
        size = (Path(__file__).resolve().parents[1] / "site" / "index.html").stat().st_size
        self.assertLessEqual(size, 150_000, f"hub shell is {size} bytes; budget 150000 (see hub plan Task 8)")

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
