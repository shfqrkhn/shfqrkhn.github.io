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
            for fragment, view in (("", "today"), ("#apps", "apps"), ("#city", "today"), ("#settings", "settings"), ("#nonsense", "today")):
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

    def test_front_door_filter_focus_stays_on_today_until_typing(self):
        page = self.page()
        self.assertTrue(page.locator("#todayFilter").is_visible())
        page.focus("#todayFilter")
        page.wait_for_timeout(120)
        self.assertEqual(page.evaluate("()=>document.activeElement.id"), "todayFilter")
        self.assertEqual(page.evaluate(OPEN), ["today"])
        page.keyboard.type("tri")
        self.wait(page, "()=>!document.getElementById('panel-apps').hidden")
        self.assertEqual(page.evaluate("()=>document.getElementById('appFilter').value"), "tri")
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

    def test_quick_find_matches_slug_and_escape_restores_filter(self):
        page = self.page("#apps")
        page.keyboard.press("Control+k")
        self.wait(page, "()=>document.activeElement.id==='palInput'")
        page.keyboard.type("drizzlediva-weather")
        self.wait(page, "()=>[...document.querySelectorAll('#palList button')].some(b=>b.textContent.toLowerCase().includes('drizzle') || b.textContent.toLowerCase().includes('weather'))")
        page.keyboard.press("Escape")
        self.wait(page, "()=>document.getElementById('omnPalette').hidden")
        self.assertEqual(page.evaluate("()=>document.getElementById('appFilter').value"), "")
        page.fill("#appFilter", "abc")
        page.keyboard.press("Control+k")
        self.wait(page, "()=>document.activeElement.id==='palInput' && document.getElementById('palInput').value==='abc'")
        page.keyboard.press("Control+a")
        page.keyboard.type("x")
        page.keyboard.press("Escape")
        self.assertEqual(page.evaluate("()=>document.getElementById('appFilter').value"), "abc")

    def test_hub_shell_size_budget(self):
        from pathlib import Path
        size = (Path(__file__).resolve().parents[1] / "site" / "index.html").stat().st_size
        self.assertLessEqual(size, 150_000, f"hub shell is {size} bytes; budget 150000 (see hub plan Task 8)")

    def test_group_chips_jump_to_sections(self):
        page = self.page("#apps")
        chips = page.locator(".omn-chips a")
        self.assertGreaterEqual(chips.count(), 4)
        page.locator(".omn-chips a", has_text="Health and Habits").click()
        self.wait(page, "()=>{const s=document.querySelector('.groups details[data-s=\"health-habits\"]'); if(!s) return false; const r=s.getBoundingClientRect(); return r.top >= -2 && r.top < innerHeight && !s.hidden}")

    def test_pinned_app_ranks_first_in_quick_find(self):
        page = self.page()
        page.evaluate("()=>localStorage.setItem('hub.yours.v1', JSON.stringify({schemaVersion:1,pins:['trimtuck-tools'],recent:[]}))")
        page.keyboard.press("Control+k")
        self.wait(page, "()=>!document.getElementById('omnPalette').hidden")
        page.keyboard.type("t")
        self.wait(page, "()=>document.querySelectorAll('#palList button').length > 1")
        first = page.locator("#palList button").first.inner_text()
        self.assertIn("trimtuck", first.lower())

    def test_keyboard_journey_320px_restores_search_and_focus(self):
        page = self.page(width=320)
        page.keyboard.press("Control+k")
        self.wait(page, "()=>document.activeElement.id==='palInput'")
        page.keyboard.type("trimtuck")
        self.wait(page, "()=>[...document.querySelectorAll('#palList button')].some(b=>b.textContent.toLowerCase().includes('trimtuck'))")
        page.keyboard.press("Enter")
        page.wait_for_url("**trimtuck-tools/**")
        page.go_back()
        self.wait(page, "()=>!document.getElementById('panel-apps').hidden && document.getElementById('appFilter').value==='trimtuck'")
        self.wait(page, "()=>document.activeElement && document.activeElement.getAttribute && (document.activeElement.getAttribute('href')||'').includes('trimtuck-tools')")
        href = page.evaluate("()=>document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute('href')")
        self.assertIn("trimtuck-tools", href or "")
        page.evaluate("()=>{document.documentElement.style.fontSize='32px'}")
        page.wait_for_timeout(150)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320)

    def test_hub_makes_no_external_requests(self):
        page = self.tab(hub=True)
        seen = []
        page.on("request", lambda r: seen.append(r.url))
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(ORIGIN + "/")
        self.wait(page, "()=>!!document.getElementById('appFilter')")
        page.keyboard.press("Control+k")
        page.keyboard.type("tri")
        self.wait(page, "()=>document.querySelectorAll('#palList button').length > 0")
        bad = [u for u in seen if not u.startswith(ORIGIN) and not u.startswith(("data:", "blob:"))]
        self.assertEqual(bad, [])

    def test_palette_journey_uses_no_pointer_clicks(self):
        page = self.page()
        page.evaluate("()=>{window.__clicks=0; document.addEventListener('mousedown',()=>window.__clicks++,true)}")
        page.keyboard.press("Control+k")
        page.keyboard.type("trimtuck")
        self.wait(page, "()=>[...document.querySelectorAll('#palList button')].some(b=>b.textContent.toLowerCase().includes('trimtuck'))")
        self.assertEqual(page.evaluate("()=>window.__clicks"), 0)

    def test_dead_recents_pruned_and_corrupt_yours_repaired_on_open(self):
        page = self.page()
        page.evaluate("()=>localStorage.setItem('hub.yours.v1', JSON.stringify({schemaVersion:1,pins:['no-such-app'],recent:[{id:'no-such-app',at:'2026-01-01T00:00:00Z'},{id:'drizzlediva-weather',at:'2026-12-30T00:00:00Z'}]}))")
        page.reload()
        self.wait(page, "()=>!!document.querySelector('#yoursRows')")
        kept = page.evaluate("()=>{const s=JSON.parse(localStorage.getItem('hub.yours.v1')); return {pins:s.pins, recent:s.recent.map(r=>r.id)}}")
        self.assertEqual(kept["pins"], [])
        self.assertEqual(kept["recent"], ["drizzlediva-weather"])
        page.evaluate("()=>localStorage.setItem('hub.yours.v1', '{not json')")
        page.reload()
        self.wait(page, "()=>!!document.querySelector('#yoursRows')")
        repaired = page.evaluate("()=>JSON.parse(localStorage.getItem('hub.yours.v1'))")
        self.assertEqual(repaired, {"schemaVersion": 1, "pins": [], "recent": []})

    def test_morning_context_ranks_weather_first(self):
        page = self.page()
        page.clock.install(time="2026-12-30T08:00:00")
        page.keyboard.press("Control+k")
        self.wait(page, "()=>!document.getElementById('omnPalette').hidden")
        page.keyboard.type("t")
        self.wait(page, "()=>document.querySelectorAll('#palList button').length > 3")
        labels = [b.inner_text().lower() for b in page.locator("#palList button").all()]
        weather = next(i for i, t in enumerate(labels) if "drizzlediva" in t)
        flexx = next(i for i, t in enumerate(labels) if "flexxfiles" in t)
        self.assertLess(weather, flexx)

    def test_idle_flag_after_30s_and_clears_on_input(self):
        page = self.page()
        page.clock.install(time="2026-12-30T08:00:00")
        page.keyboard.press("a")  # re-arms the idle timer under the mocked clock
        page.clock.fast_forward(31000)
        self.assertEqual(page.evaluate("()=>document.body.dataset.idle || ''"), "true")
        page.keyboard.press("b")
        self.wait(page, "()=>!document.body.dataset.idle")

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
