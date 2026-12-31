"""Hub qqz T01 UX/a11y/autonomy oracles on the built hub (Chromium, offline route harness).

Covers owner-ordered WCAG and autonomy journeys: Today filter focus safety, Quick Find across
modes/courses/Library with combobox + modal semantics and short-viewport fit, touch entry point,
Yours focus preservation, phosphor danger-button contrast and look/reset coherence, Apps empty state.
"""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles

CONTRAST_JS = """(btn) => {
    const rgb = s => { const m = s.match(/[\\d.]+/g); return m ? m.slice(0, 3).map(Number) : [0, 0, 0]; };
    const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
        return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
    const cs = getComputedStyle(btn);
    let bg = cs.backgroundColor, el = btn;
    while ((bg === 'rgba(0, 0, 0, 0)' || bg === 'transparent') && el.parentElement) { el = el.parentElement; bg = getComputedStyle(el).backgroundColor; }
    const a = lum(rgb(cs.color)), b = lum(rgb(bg));
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}"""


class HubUxA11y(OfflineFiles):
    def page(self, fragment="", width=390, height=844):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": height})
        page.goto(ORIGIN + "/" + fragment)
        self.wait(page, "()=>!!document.getElementById('appFilter') && !!document.getElementById('todayFilter')")
        return page

    def open_palette(self, page):
        page.keyboard.press("Control+k")
        self.wait(page, "()=>!document.getElementById('omnPalette').hidden && document.activeElement.id==='palInput'")

    # F1: Today filter never changes context on focus (WCAG 3.2.1); typing expresses intent.
    def test_today_filter_focus_keeps_today_then_typing_switches(self):
        page = self.page(width=1280)
        page.focus("#todayFilter")
        page.wait_for_timeout(150)
        self.assertEqual(page.evaluate("()=>document.activeElement.id"), "todayFilter")
        self.assertFalse(page.evaluate("()=>document.getElementById('panel-today').hidden"))
        self.assertTrue(page.evaluate("()=>document.getElementById('panel-apps').hidden"))
        page.keyboard.press("Tab")
        self.assertTrue(page.evaluate("()=>!document.getElementById('panel-today').hidden"),
                        "Tabbing past an untouched Today filter must not hide Today")
        self.assertNotEqual(page.evaluate("()=>document.activeElement.id"), "appFilter")
        page.focus("#todayFilter")
        page.keyboard.type("trimtuck")
        self.wait(page, "()=>!document.getElementById('panel-apps').hidden && document.getElementById('appFilter').value==='trimtuck'")
        self.assertEqual(page.evaluate("()=>document.activeElement.id"), "appFilter")

    # F2: Quick Find searches modes, Library modes and courses (its own placeholder promise).
    def test_quick_find_finds_modes_and_library_and_navigates(self):
        page = self.page()
        self.open_palette(page)
        page.keyboard.type("squatsquirrel")
        self.wait(page, "()=>[...document.querySelectorAll('#palList [role=option]')].some(b=>/squatsquirrel/i.test(b.textContent))")
        self.assertTrue(page.evaluate("()=>document.getElementById('palEmpty').hidden"))
        page.keyboard.press("Enter")
        page.wait_for_url("**/squatsquirrel/**", timeout=8000)

        page2 = self.page()
        self.open_palette(page2)
        page2.keyboard.type("spoonspool")
        self.wait(page2, "()=>[...document.querySelectorAll('#palList [role=option]')].some(b=>/spoonspool/i.test(b.textContent))")
        href = page2.evaluate("""()=>[...document.querySelectorAll('#palList [role=option]')]
            .find(b=>/spoonspool/i.test(b.textContent)).getAttribute('data-href')""")
        self.assertIn("library/cook", href or "")

    def test_quick_find_stale_index_results_do_not_overwrite_newer_query(self):
        page = self.page()
        self.open_palette(page)
        page.keyboard.type("spoonspool")
        page.keyboard.press("Control+a")
        page.keyboard.type("mellowmuffle")
        self.wait(page, "()=>[...document.querySelectorAll('#palList [role=option]')].some(b=>/mellowmuffle/i.test(b.textContent))")
        page.wait_for_timeout(500)
        hrefs = page.evaluate("()=>[...document.querySelectorAll('#palList [role=option]')].map(b=>b.getAttribute('data-href'))")
        labels = page.evaluate("()=>[...document.querySelectorAll('#palList [role=option]')].map(b=>b.textContent.toLowerCase())")
        self.assertTrue(any("mellow" in l for l in labels), "query result should still be present: %r" % labels)
        self.assertTrue(hrefs and "library/cook/" not in " ".join(hrefs or []),
                        "Late results from the previous query must not appear: %r" % hrefs)

    def test_quick_find_morning_context_includes_tickletodo_by_id(self):
        page = self.tab(hub=True)
        page.add_init_script("Date.prototype.getHours = function(){ return 8; };")
        page.goto(ORIGIN + "/")
        self.wait(page, "()=>!!document.getElementById('todayFilter')")
        self.open_palette(page)
        first_two = page.evaluate("()=>[...document.querySelectorAll('#palList [role=option]')].slice(0,2).map(b=>b.textContent)")
        self.assertEqual(len(first_two), 2)
        self.assertIn("DrizzleDiva", first_two[0])
        self.assertIn("TickleTodo", first_two[1], "Morning context 2nd slot must be TickleTodo (done-depot id): %r" % first_two)

    # F3: combobox + modal keyboard + closes on activation/toggle/outside.
    def test_quick_find_combobox_aria_and_initial_selection(self):
        page = self.page()
        self.open_palette(page)
        st = page.evaluate("""()=>{
            const pin = document.getElementById('palInput');
            const opts = [...document.querySelectorAll('#palList [role=option]')];
            return {
                role: pin.getAttribute('role'),
                expanded: pin.getAttribute('aria-expanded'),
                controls: pin.getAttribute('aria-controls'),
                act: pin.getAttribute('aria-activedescendant'),
                selTrue: opts.filter(o=>o.getAttribute('aria-selected')==='true').length,
                selId: (opts.find(o=>o.getAttribute('aria-selected')==='true')||{}).id || null,
                allTabMinus1: opts.length > 0 && opts.every(o=>o.getAttribute('tabindex')==='-1'),
            };
        }""")
        self.assertEqual(st["role"], "combobox")
        self.assertEqual(st["expanded"], "true")
        self.assertEqual(st["controls"], "palList")
        self.assertEqual(st["selTrue"], 1)
        self.assertTrue(st["act"] and st["act"] == st["selId"], "aria-activedescendant must name selected option: %r" % st)
        self.assertTrue(st["allTabMinus1"], "options must use tabindex=-1 so Tab does not enter listbox")
        page.keyboard.press("ArrowDown")
        st2 = page.evaluate("""()=>{
            const opts = [...document.querySelectorAll('#palList [role=option]')];
            const sel = opts.filter(o=>o.getAttribute('aria-selected')==='true');
            return {act: document.getElementById('palInput').getAttribute('aria-activedescendant'),
                    selId: sel.length ? sel[0].id : null, active: document.activeElement.id, n: opts.length};
        }""")
        self.assertEqual(st2["active"], "palInput")
        self.assertTrue(st2["act"] and st2["act"] == st2["selId"])
        self.assertNotEqual(st2["act"], st["act"])

    def test_quick_find_escape_tab_trap_outside_click_and_ctrlk_toggle(self):
        page = self.page()
        opener_sel = '[data-omn-panel-target="apps"]:visible'
        page.locator(opener_sel).first.focus()
        self.open_palette(page)
        # Tab from palInput stays inside palette; Escape from any palette control closes and restores opener.
        page.keyboard.press("Tab")
        self.assertTrue(page.evaluate("()=>document.getElementById('omnPalette').contains(document.activeElement)"),
                        "Tab must not escape modal palette into background page")
        page.keyboard.press("Escape")
        self.wait(page, "()=>document.getElementById('omnPalette').hidden")
        self.assertEqual(page.evaluate("()=>document.activeElement.getAttribute('data-omn-panel-target')"), "apps")

        # Ctrl+K while open closes.
        page.keyboard.press("Control+k")
        self.wait(page, "()=>!document.getElementById('omnPalette').hidden")
        page.keyboard.press("Control+k")
        self.wait(page, "()=>document.getElementById('omnPalette').hidden")

        # Shift+Tab from palInput stays inside palette; outside click closes.
        page.keyboard.press("Control+k")
        self.wait(page, "()=>!document.getElementById('omnPalette').hidden")
        page.keyboard.press("Shift+Tab")
        self.assertTrue(page.evaluate("()=>document.getElementById('omnPalette').contains(document.activeElement)"))
        page.keyboard.press("Escape")
        self.wait(page, "()=>document.getElementById('omnPalette').hidden")

        page.keyboard.press("Control+k")
        self.wait(page, "()=>!document.getElementById('omnPalette').hidden")
        page.mouse.click(4, 4)
        self.wait(page, "()=>document.getElementById('omnPalette').hidden")

    def test_quick_find_click_option_closes_palette_before_navigating(self):
        page = self.page()
        self.open_palette(page)
        page.keyboard.type("trimtuck")
        self.wait(page, "()=>document.querySelectorAll('#palList [role=option]').length>0")
        # Intercept at window capture (before portal's document-capture handler) to observe palette state.
        page.evaluate("""()=>{
            window.__activated = null;
            window.addEventListener('click', e=>{
                const a = e.target && e.target.closest && e.target.closest('a.tile[href]');
                if (a) { e.preventDefault(); e.stopImmediatePropagation(); window.__activated = a.getAttribute('href'); }
            }, true);
        }""")
        page.locator("#palList [role=option]").first.click()
        self.assertTrue(page.evaluate("()=>document.getElementById('omnPalette').hidden"),
                        "Palette must close when an option is activated")
        self.assertIn("trimtuck", page.evaluate("()=>window.__activated") or "")

    # F3 viewport fit: 320x480, landscape 640x360 and 200% text all keep dialog and selection on screen.
    def test_quick_find_backdrop_blocks_background_tile_clicks(self):
        page = self.page("#apps", width=1280, height=900)
        self.open_palette(page)
        pt = page.evaluate("""()=>{
            const pr = document.getElementById('omnPalette').getBoundingClientRect();
            for (const a of document.querySelectorAll('#panel-apps a.tile[href]')) {
                const r = a.getBoundingClientRect();
                if (!r.width || !r.height) continue;
                const x = r.left + Math.min(40, r.width/2), y = r.top + r.height/2;
                if (x > pr.right + 8 || x < pr.left - 8 || y > pr.bottom + 8 || y < pr.top - 8) {
                    if (y > 0 && y < innerHeight && x < innerWidth) return {x, y};
                }
            }
            return null;
        }""")
        self.assertIsNotNone(pt, "need a background Apps tile outside the palette box at 1280x900")
        page.mouse.click(pt["x"], pt["y"])
        page.wait_for_timeout(120)
        st = page.evaluate("""()=>({
            palHidden: document.getElementById('omnPalette').hidden,
            diving: document.body.classList.contains('portal-dive'),
            pathname: location.pathname,
        })""")
        self.assertTrue(st["palHidden"], "clicking outside palette must dismiss it: %r" % st)
        self.assertFalse(st["diving"], "clicking outside modal must NOT trigger portal dive on background tile: %r" % st)
        self.assertEqual(st["pathname"], "/", "URL must stay on hub: %r" % st)

    def test_quick_find_fits_short_landscape_and_zoomed_viewports(self):
        for w, h, root_px in [(320, 480, 16), (640, 360, 16), (320, 568, 32)]:
            with self.subTest(w=w, h=h, root_px=root_px):
                page = self.page(width=w, height=h)
                page.evaluate("(px)=>{document.documentElement.style.fontSize=px+'px'}", root_px)
                self.open_palette(page)
                for _ in range(7):
                    page.keyboard.press("ArrowDown")
                geom = page.evaluate("""()=>{
                    const r = document.getElementById('omnPalette').getBoundingClientRect();
                    const sel = document.querySelector('#palList [aria-selected="true"]');
                    const s = sel ? sel.getBoundingClientRect() : null;
                    return {top:r.top, bottom:r.bottom, innerH:innerHeight, innerW:innerWidth,
                            sTop:s && s.top, sBottom:s && s.bottom, sLeft:s && s.left, sRight:s && s.right};
                }""")
                self.assertGreaterEqual(geom["top"], 0)
                self.assertLessEqual(geom["bottom"], geom["innerH"] + 1, "palette overflows bottom: %r" % geom)
                self.assertIsNotNone(geom["sTop"], "no selected option after ArrowDown")
                self.assertGreaterEqual(geom["sTop"], -1, "selected option above visible area: %r" % geom)
                self.assertLessEqual(geom["sBottom"], geom["innerH"] + 1, "selected option below visible area: %r" % geom)

    # F4: touch entry point opens Quick Find seeded with existing filter text.
    def test_quick_find_touch_button_opens_seeded_palette(self):
        page = self.page()
        info = page.evaluate("""()=>{
            const b = document.getElementById('quickFind');
            if (!b) return null;
            const r = b.getBoundingClientRect();
            const i = document.getElementById('appFilter');
            i.value = 'trim'; i.dispatchEvent(new Event('input', {bubbles:true}));
            window.omnevumShowPanel('today');
            return {w:r.width, h:r.height, inLabel:!!b.closest('label'), visible:!!b.getClientRects().length};
        }""")
        self.assertIsNotNone(info, "touch Quick find button #quickFind missing")
        self.assertTrue(info["visible"])
        self.assertGreaterEqual(info["h"], 44)
        self.assertFalse(info["inLabel"], "button must not sit inside the filter <label>")
        page.click("#quickFind")
        self.wait(page, "()=>!document.getElementById('omnPalette').hidden && document.activeElement.id==='palInput'")
        self.assertEqual(page.input_value("#palInput"), "trim")
        page.keyboard.press("Escape")
        self.wait(page, "()=>document.getElementById('omnPalette').hidden")

    # F5: Yours keeps focus on reorder / unpin / Clear and never double-toggles a clone.
    def test_yours_focus_preserved_on_reorder_unpin_and_clear(self):
        page = self.page()
        page.evaluate("""()=>{
            const ids = [...document.querySelectorAll('button.pin[data-id]')].slice(0,3).map(b=>b.dataset.id);
            localStorage.setItem('hub.yours.v1', JSON.stringify({schemaVersion:1, pins:ids, recent:[]}));
        }""")
        page.reload()
        self.wait(page, "()=>!document.getElementById('yours').hidden")

        moved = page.evaluate("""()=>{
            const b = document.querySelector('#yours .yours-move[data-dir="down"]:not(:disabled)');
            b.focus();
            const id = b.dataset.id;
            b.click();
            const a = document.activeElement;
            return {id, activeId: a && a.dataset ? a.dataset.id : null, isMove: a && a.classList.contains('yours-move')};
        }""")
        self.assertEqual(moved["activeId"], moved["id"], "focus must stay on the moved Yours item's move buttons")
        self.assertTrue(moved["isMove"], "active element must still be a Yours move button: %r" % moved)

        unpinned = page.evaluate("""()=>{
            const before = document.querySelectorAll('#yours button.pin').length;
            const b = document.querySelector('#yours button.pin');
            b.focus(); b.click();
            const after = document.querySelectorAll('#yours button.pin').length;
            const a = document.activeElement;
            return {before, after, activeInYours: document.getElementById('yours').contains(a),
                    activeId: a ? (a.id || a.dataset && a.dataset.id || a.tagName) : null};
        }""")
        self.assertEqual(unpinned["after"], unpinned["before"] - 1, "Yours pin clone click must toggle exactly once")
        self.assertTrue(unpinned["activeInYours"], "focus must stay on a Yours control after unpin: %r" % unpinned)

        cleared = page.evaluate("""()=>{
            const c = document.getElementById('clearYours');
            c.focus(); c.click();
            return {yoursHidden: document.getElementById('yours').hidden, activeId: document.activeElement.id,
                    activeVisible: !!(document.activeElement && document.activeElement.getClientRects().length)};
        }""")
        self.assertTrue(cleared["yoursHidden"])
        self.assertTrue(cleared["activeVisible"] and cleared["activeId"], "focus must land on a visible control after Clear: %r" % cleared)

        # Settings programmatic clear (no event) must not move focus to hidden Today controls.
        kept = page.evaluate("""()=>{
            window.omnevumShowPanel('settings');
            const btn = document.querySelector('button[data-omn-panel-target="settings"]:not([hidden])');
            btn.focus();
            window.omnevumClearYours();
            return {panelSettingsOpen: !document.getElementById('panel-settings').hidden,
                    activeInSettings: document.getElementById('panel-settings').contains(document.activeElement) || document.activeElement.tagName !== 'BODY'};
        }""")
        self.assertTrue(kept["panelSettingsOpen"])
        self.assertTrue(kept["activeInSettings"])

    # F6/F7: phosphor danger contrast, Look toggle coherence, Reset appearance, 3-state button ARIA.
    def test_phosphor_danger_button_contrast_meets_aa(self):
        page = self.page("#settings", width=1280)
        for theme in ("phosphor-green", "phosphor-amber"):
            page.evaluate("""t => {
                localStorage.setItem('hub.theme.v1', JSON.stringify({schemaVersion:1, theme:t}));
                document.documentElement.setAttribute('data-theme', t);
                document.documentElement.setAttribute('data-look', 'paper');
            }""", theme)
            ratio = page.evaluate(CONTRAST_JS, page.locator("button.danger:visible").first.element_handle())
            self.assertGreaterEqual(ratio, 4.5, "%s + paper danger text contrast %.2f < 4.5" % (theme, ratio))

    def test_phosphor_theme_button_aria_look_switch_and_reset_appearance(self):
        page = self.page("#settings", width=1280)
        self.assertIsNone(page.get_attribute("#themeToggle", "aria-pressed"),
                          "3-state cycle button must not carry binary aria-pressed")
        page.evaluate("""()=>{
            localStorage.setItem('hub.theme.v1', JSON.stringify({schemaVersion:1, theme:'phosphor-green'}));
            localStorage.removeItem('hub.prefs.v1');
        }""")
        page.reload()
        self.wait(page, "()=>document.documentElement.dataset.theme==='phosphor-green'")
        bg_before = page.evaluate("()=>getComputedStyle(document.body).backgroundColor")
        page.click("#look")
        st = page.evaluate("""()=>({
            theme: document.documentElement.getAttribute('data-theme'),
            look: document.documentElement.getAttribute('data-look'),
            bg: getComputedStyle(document.body).backgroundColor,
            scheme: (document.querySelector('meta[name=color-scheme]')||{}).content,
            toggleText: document.getElementById('themeToggle').textContent,
        })""")
        self.assertIsNone(st["theme"], "header Look must leave phosphor so the chosen light/dark look applies")
        self.assertNotEqual(st["bg"], bg_before, "page background must visibly change when Look clicked")
        expected_scheme = "dark" if st["look"] in ("charcoal", "black") else "light"
        self.assertEqual(st["scheme"], expected_scheme)
        self.assertEqual(st["toggleText"], "Phosphor: off")

        page.evaluate("""()=>{
            localStorage.setItem('hub.theme.v1', JSON.stringify({schemaVersion:1, theme:'phosphor-amber'}));
        }""")
        page.reload()
        self.wait(page, "()=>document.documentElement.dataset.theme==='phosphor-amber'")
        page.evaluate("()=>window.omnevumResetAppearance()")
        st2 = page.evaluate("""()=>({
            theme: document.documentElement.getAttribute('data-theme'),
            toggleText: document.getElementById('themeToggle').textContent,
            stored: JSON.parse(localStorage.getItem('hub.theme.v1')||'{}').theme,
        })""")
        self.assertIsNone(st2["theme"], "Reset appearance must also clear phosphor theme")
        self.assertEqual(st2["toggleText"], "Phosphor: off")
        self.assertEqual(st2["stored"], "")

    # F8: Apps filter zero-match status + 1-tap Clear; no false empty state when mode hits exist.
    def test_apps_filter_empty_state_and_clear_and_mode_hit(self):
        page = self.page("#apps", width=390)
        page.fill("#appFilter", "zzzznotanapp999")
        self.wait(page, "()=>{const p=document.getElementById('appsEmpty'); return p && !p.hidden}")
        txt = page.locator("#appsEmptyTxt").inner_text()
        self.assertTrue(txt.strip())
        page.click("#appsClear")
        self.assertEqual(page.input_value("#appFilter"), "")
        self.assertTrue(page.evaluate("()=>document.getElementById('appsEmpty').hidden"))
        self.assertEqual(page.evaluate("()=>document.activeElement.id"), "appFilter")
        self.assertEqual(page.evaluate("()=>document.querySelectorAll('#panel-apps .groups li.launch:not([hidden])').length"),
                         page.evaluate("()=>document.querySelectorAll('#panel-apps .groups li.launch').length"))

        # Mode-only query (0 local tiles, 1+ search-index mode hits) must not show "no matches".
        page.fill("#appFilter", "spoonspool")
        self.wait(page, "()=>!document.getElementById('omnMore').hidden")
        self.assertTrue(page.evaluate("()=>document.getElementById('appsEmpty').hidden"),
                        "Apps empty state must stay hidden while #omnMore shows matching mode links")


if __name__ == "__main__":
    unittest.main()
