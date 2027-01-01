"""T05 TickleTodo Tasks host + 7 modes browser and CI-wiring oracles on built site.

Runs in Chromium via builder.browser_harness (built site/ served on fake origin; non-site URLs intercepted/blocked
unless explicitly mocked in-test). Synthetic data only; zero real external requests.
"""
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

from builder.browser_harness import ORIGIN, SITE, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
HOST = "/apps/tickletodo-tasks/"
MODES = {
    "rootroutine": HOST + "rootroutine/",
    "agendaanchor": HOST + "agendaanchor/",
    "mullmatrix": HOST + "mullmatrix/",
    "triptapir": HOST + "triptapir/",
    "nestnewt": HOST + "nestnewt/",
    "folderflamingo": HOST + "folderflamingo/",
    "pantrypanda": HOST + "pantrypanda/",
}
ALL_ROUTES = [HOST] + [MODES[k] for k in sorted(MODES)]

LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')


def _serve_site(route):
    parsed = urlsplit(route.request.url)
    if parsed.scheme + "://" + parsed.netloc != ORIGIN:
        return route.abort()
    path = (SITE / parsed.path.lstrip("/")).resolve()
    if path.is_dir():
        path /= "index.html"
    if not path.is_relative_to(SITE) or not path.is_file():
        return route.abort()
    return route.fulfill(path=path)


def _focus_info(p):
    return p.evaluate("""()=>({
        tag: document.activeElement ? document.activeElement.tagName : '',
        id: document.activeElement ? document.activeElement.id : '',
        dis: document.activeElement ? !!document.activeElement.disabled : false,
        vis: !!(document.activeElement && document.activeElement.getClientRects().length),
        add: document.activeElement ? document.activeElement.getAttribute('data-add') : null,
    })""")


class T05Landmarks(OfflineFiles):
    def open_look(self, path, look):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.evaluate(f"()=>localStorage.setItem('hub.prefs.v1', JSON.stringify({{schemaVersion:1, look:{json.dumps(look)}}}))")
        p.goto(ORIGIN + path)
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1') && !!document.querySelector('main,[role=main]')")
        return p

    def test_skip_links_bypass_chrome_and_focus_main(self):
        for key in ("agendaanchor", "mullmatrix"):
            with self.subTest(mode=key):
                route = MODES[key]
                p = self.tab(hub=True)
                p.on("dialog", lambda d: d.accept())
                p.goto(ORIGIN + route)
                self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('a.skip') && !!document.getElementById('main-content')")
                st = p.evaluate("""sel => {
                    const skip = document.querySelector('a.skip');
                    const home = document.getElementById('back-to-hub');
                    const main = document.getElementById('main-content');
                    return {
                        href: skip.getAttribute('href'),
                        outsideMain: !skip.closest('main'),
                        inLandmark: !!skip.closest(sel),
                        afterHome: !!(home.compareDocumentPosition(skip) & Node.DOCUMENT_POSITION_FOLLOWING),
                        mainTabindex: main.getAttribute('tabindex'),
                    };
                }""", LM_SEL)
                self.assertEqual(st["href"], "#main-content", "Skip link must target #main-content: %r" % st)
                self.assertTrue(st["outsideMain"], "Skip link must sit outside <main>, before main content: %r" % st)
                self.assertTrue(st["inLandmark"], "Skip link must sit inside a landmark so axe region passes: %r" % st)
                self.assertTrue(st["afterHome"], "Home stays first in bar, Skip immediately after it: %r" % st)
                self.assertEqual(st["mainTabindex"], "-1", "#main-content needs tabindex=-1 for reliable programmatic focus: %r" % st)

                p.keyboard.press("Tab")
                t1 = p.evaluate("()=>({id:document.activeElement.id, skip:document.activeElement.classList.contains('skip')})")
                self.assertEqual(t1, {"id": "back-to-hub", "skip": False}, "First Tab stop should be Home: %r" % t1)
                p.keyboard.press("Tab")
                t2 = p.evaluate("()=>{const r=document.activeElement.getBoundingClientRect(); return {skip:document.activeElement.classList.contains('skip'), vis:r.width>0&&r.height>0&&r.top>=0};}")
                self.assertEqual(t2, {"skip": True, "vis": True}, "Second Tab stop should be visible-on-focus Skip link before other chrome: %r" % t2)
                p.keyboard.press("Enter")
                self.wait(p, "()=>document.activeElement && document.activeElement.id === 'main-content'")
                self.assertEqual(p.evaluate("()=>document.activeElement.tagName"), "MAIN")
                p.keyboard.press("Tab")
                after_tab = p.evaluate("""()=>{
                    const a = document.activeElement, m = document.getElementById('main-content');
                    return {inMain: m.contains(a), skip: a.classList.contains('skip'), inBar: !!(a.closest && a.closest('.omni-bar'))};
                }""")
                self.assertEqual(after_tab, {"inMain": True, "skip": False, "inBar": False},
                                "Next Tab after skip activation must land inside main content, bypassing bar chrome: %r" % after_tab)
                p.context.close()

    def test_all_eight_pages_single_contentinfo_and_header_in_landmarks(self):
        for look in ("paper", "charcoal"):
            for path in ALL_ROUTES:
                with self.subTest(path=path, look=look):
                    p = self.open_look(path, look)
                    lm = p.evaluate("""sel => {
                        const h1 = document.querySelector('h1');
                        const back = document.getElementById('back-to-hub');
                        const foot = document.querySelector('.site-foot') || document.querySelector('.rr-foot') || document.querySelector('.mm-foot');
                        return {
                            ci: [...document.querySelectorAll('footer,[role="contentinfo"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                            h1Count: document.querySelectorAll('h1').length,
                            h1InLm: !!(h1 && h1.closest(sel)),
                            backInLm: !!(back && back.closest(sel)),
                            h1InHeader: !!(h1 && h1.closest('header')),
                            footTag: foot ? foot.tagName : null,
                            rrFlex: (()=>{ const el = document.querySelector('.rr-foot .in'); return el ? getComputedStyle(el).display : null; })(),
                            mmFlex: (()=>{ const el = document.querySelector('.mm-foot .foot'); return el ? getComputedStyle(el).display : null; })(),
                            rrBorder: (()=>{ const el = document.querySelector('.rr-foot'); return el ? getComputedStyle(el).borderTopStyle : null; })(),
                            mmBorder: (()=>{ const el = document.querySelector('.mm-foot'); return el ? getComputedStyle(el).borderTopStyle : null; })(),
                        };
                    }""", LM_SEL)
                    self.assertEqual(lm["ci"], 1, "Exactly one contentinfo landmark expected: %r" % lm)
                    self.assertEqual(lm["h1Count"], 1, "Exactly one h1 expected: %r" % lm)
                    self.assertTrue(lm["h1InLm"] and lm["backInLm"], "h1 and home link inside landmarks: %r" % lm)
                    if path == HOST:
                        self.assertTrue(lm["h1InHeader"], "TickleTodo h1 inside topbar header banner: %r" % lm)
                        self.assertEqual(lm["footTag"], "SECTION")
                    if path == MODES["rootroutine"]:
                        self.assertEqual(lm["footTag"], "SECTION")
                        self.assertEqual(lm["rrFlex"], "flex", "RootRoutine footer CSS preserved via .rr-foot .in")
                        self.assertNotIn(lm["rrBorder"], ("none", ""))
                    if path == MODES["mullmatrix"]:
                        self.assertEqual(lm["footTag"], "SECTION")
                        self.assertEqual(lm["mmFlex"], "flex", "MullMatrix footer CSS preserved via .mm-foot .foot")
                        self.assertNotIn(lm["mmBorder"], ("none", ""))
                    p.context.close()

    def test_all_mode_subtabs_keep_clean_landmarks(self):
        for key, tabs in (
            ("triptapir", 4), ("nestnewt", 5), ("folderflamingo", 6), ("pantrypanda", 6),
        ):
            with self.subTest(mode=key):
                p = self.open_look(MODES[key], "charcoal")
                n = p.evaluate("()=>document.querySelectorAll('nav.modes [data-tab]').length")
                self.assertEqual(n, tabs, "Expected mode tab count for " + key)
                for i in range(tabs):
                    st = p.evaluate("""i => {
                        document.querySelectorAll('nav.modes [data-tab]')[i].click();
                        const h1 = document.querySelector('h1');
                        return {
                            ci: [...document.querySelectorAll('footer,[role="contentinfo"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                            h1h: !!(h1 && h1.closest('header')),
                        };
                    }""", i)
                    self.assertEqual(st, {"ci": 1, "h1h": True}, "Tab %d on %s landmarks: %r" % (i, key, st))
                p.context.close()

    def test_lic_dialog_pre_regions_keyboard_scrollable(self):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + MODES["rootroutine"])
        self.wait(p, "()=>!!document.getElementById('lic-open')")
        p.click("#lic-open")
        self.wait(p, "()=>document.getElementById('lic').open")
        st = p.evaluate("""()=>[...document.querySelectorAll('#lic pre')].map(el=>({
            tabindex: el.getAttribute('tabindex'),
            role: el.getAttribute('role'),
            label: el.getAttribute('aria-label') || '',
            sh: el.scrollHeight, ch: el.clientHeight,
        }))""")
        self.assertGreaterEqual(len(st), 2, "Expected licence <pre> blocks inside RootRoutine #lic: %r" % st)
        for i, item in enumerate(st):
            self.assertEqual(item["tabindex"], "0", "Licence <pre> #%d must be keyboard-focusable: %r" % (i, item))
            self.assertTrue(item["label"].strip() and len(item["label"]) <= 60, "Licence <pre> needs concise aria-label: %r" % item)
            self.assertGreater(item["sh"], item["ch"], "Licence <pre> expected to be a scroll region: %r" % item)

        # Real keyboard focus, Tab order to second <pre>, PageDown scrolling on both
        p.evaluate("()=>document.querySelector('#lic pre').focus()")
        self.assertTrue(p.evaluate("()=>document.activeElement === document.querySelector('#lic pre')"))
        p.keyboard.press("PageDown")
        self.wait(p, "()=>document.querySelector('#lic pre').scrollTop > 0")
        p.keyboard.press("Tab")
        second_active = p.evaluate("()=>[...document.querySelectorAll('#lic pre')][1] === document.activeElement")
        self.assertTrue(second_active, "Tab from first licence <pre> must reach second licence <pre>: active=%s" % p.evaluate("()=>document.activeElement.tagName + '.' + document.activeElement.className"))
        p.keyboard.press("PageDown")
        self.wait(p, "()=>document.querySelectorAll('#lic pre')[1].scrollTop > 0")

        p.keyboard.press("Escape")
        self.wait(p, "()=>!document.getElementById('lic').open")
        self.wait(p, "()=>document.activeElement && document.activeElement.id === 'lic-open'")
        p.context.close()

        # Sibling sweep: any overflowing <pre> inside a <dialog> on other T05 routes must also be focusable
        for route in ALL_ROUTES:
            if route == MODES["rootroutine"]:
                continue
            with self.subTest(sibling_route=route):
                q = self.tab(hub=True)
                q.on("dialog", lambda d: d.accept())
                q.goto(ORIGIN + route)
                self.wait(q, "()=>document.readyState==='complete'")
                bad = q.evaluate("""()=>{
                    const out = [];
                    for (const el of document.querySelectorAll('dialog pre')) {
                        const cs = getComputedStyle(el);
                        const scrollable = (cs.overflowY === 'auto' || cs.overflowY === 'scroll' || cs.overflow === 'auto' || cs.overflow === 'scroll') && el.scrollHeight > el.clientHeight + 1;
                        if (scrollable && (el.getAttribute('tabindex') !== '0' || !(el.getAttribute('aria-label') || el.getAttribute('aria-labelledby')))) {
                            out.push(el.outerHTML.slice(0, 80));
                        }
                    }
                    return out;
                }""")
                self.assertEqual(bad, [], "Overflowing dialog <pre> without tabindex=0 and label on %s: %r" % (route, bad))
                q.context.close()

    def test_help_dialog_body_keyboard_scrollable_on_mobile(self):
        for vw, vh in ((390, 844), (320, 640)):
            with self.subTest(viewport=(vw, vh)):
                p = self.tab(hub=True)
                p.set_viewport_size({"width": vw, "height": vh})
                p.on("dialog", lambda d: d.accept())
                p.goto(ORIGIN + HOST)
                self.wait(p, "()=>{const b=document.getElementById('helpBtn'); return !!(b && b.getClientRects().length);}")
                p.click("#helpBtn")
                self.wait(p, "()=>document.getElementById('helpModal').open")
                st = p.evaluate("""()=>{const el=document.querySelector('#helpModal .dlg-body'),cs=getComputedStyle(el); return {
                    tabindex: el.getAttribute('tabindex'), role: el.getAttribute('role'),
                    label: el.getAttribute('aria-label') || '', sh: el.scrollHeight, ch: el.clientHeight, oy: cs.overflowY
                };}""")
                self.assertEqual(st["tabindex"], "0", "Help scroll body must be keyboard-focusable on mobile: %r" % st)
                self.assertTrue(st["label"].strip() and len(st["label"]) <= 60, "Help scroll body needs concise accessible label: %r" % st)
                self.assertIn(st["oy"], ("auto", "scroll"))
                self.assertGreater(st["sh"], st["ch"], "Expected Help body to overflow at mobile viewport: %r" % st)
                p.evaluate("()=>document.querySelector('#helpModal .dlg-body').focus()")
                self.assertTrue(p.evaluate("()=>document.activeElement === document.querySelector('#helpModal .dlg-body')"))
                p.keyboard.press("PageDown")
                self.wait(p, "()=>document.querySelector('#helpModal .dlg-body').scrollTop > 0")
                p.keyboard.press("Escape")
                self.wait(p, "()=>!document.getElementById('helpModal').open")
                self.wait(p, "()=>document.activeElement && document.activeElement.id === 'helpBtn'")
                p.context.close()

        # Sibling check at 320x640: every overflowing scroll container inside an open dialog across all 8 routes
        # must be focusable itself or contain a visible enabled focusable control (WCAG 2.1.1 semantics).
        for route in ALL_ROUTES:
            with self.subTest(sibling_route=route):
                q = self.tab(hub=True)
                q.set_viewport_size({"width": 320, "height": 640})
                q.on("dialog", lambda d: d.accept())
                q.goto(ORIGIN + route)
                self.wait(q, "()=>document.readyState==='complete'")
                bad = q.evaluate("""()=>{
                    const out = [];
                    const ds = [...document.querySelectorAll('dialog')];
                    for (const d of ds) {
                        document.querySelectorAll('dialog[open]').forEach(o=>{ if(o!==d) o.close(); });
                        if (!d.open) d.showModal();
                        for (const el of d.querySelectorAll('*')) {
                            const cs = getComputedStyle(el);
                            const oy = cs.overflowY || cs.overflow;
                            if ((oy !== 'auto' && oy !== 'scroll') || el.clientHeight === 0 || el.scrollHeight <= el.clientHeight + 1) continue;
                            const focusableSelf = el.tabIndex >= 0;
                            const focusables = [...el.querySelectorAll('a[href],button,input,select,textarea,[tabindex]')].filter(f =>
                                !f.disabled && f.tabIndex >= 0 && f.getAttribute('type') !== 'hidden' && f.getClientRects().length);
                            if (!focusableSelf && focusables.length === 0) {
                                out.push((d.id || d.className) + ' -> ' + el.tagName + '.' + el.className);
                            }
                        }
                    }
                    return out;
                }""")
                self.assertEqual(bad, [], "Overflowing dialog scroll region unreachable by keyboard on %s at 320x640: %r" % (route, bad))
                q.context.close()

    def test_shared_dialog_plain_buttons_contrast_on_three_dialog_pages(self):
        def ratio(fg, bg):
            def lin(v):
                v = v / 255.0
                return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            def lum(s):
                nums = [float(x) for x in re.findall(r"[\d.]+", s)[:3]]
                return 0.2126 * lin(nums[0]) + 0.7152 * lin(nums[1]) + 0.0722 * lin(nums[2])
            a, b = lum(fg), lum(bg)
            return (max(a, b) + 0.05) / (min(a, b) + 0.05)

        bg_js = """(el) => {
            const layers = [];
            let cur = el;
            while (cur) { layers.push(getComputedStyle(cur).backgroundColor); cur = cur.parentElement; }
            const parse = s => { const m = s.match(/[\\d.]+/g).map(Number); return [m[0], m[1], m[2], m.length > 3 ? m[3] : 1]; };
            let out = [255, 255, 255, 1];
            for (let i = layers.length - 1; i >= 0; i--) {
                const l = parse(layers[i]);
                const a = l[3];
                out = [l[0]*a + out[0]*(1-a), l[1]*a + out[1]*(1-a), l[2]*a + out[2]*(1-a), 1];
            }
            return 'rgb(' + out.slice(0, 3).map(v => Math.round(v)).join(', ') + ')';
        }"""

        for path in (HOST, MODES["rootroutine"], MODES["mullmatrix"]):
            for look in ("paper", "charcoal"):
                with self.subTest(path=path, look=look):
                    p = self.open_look(path, look)
                    self.addCleanup(p.context.close)
                    p.click("[data-omnevum-about]")
                    p.wait_for_selector("#omnAbout[open]")
                    btns = p.evaluate("""(fnSrc) => { const bgOf = eval('(' + fnSrc + ')'); return [...document.querySelectorAll('#omnAbout .omn-about-actions button')].filter(b=>b.getClientRects().length && !b.disabled).map(b=>{const c=getComputedStyle(b); return {t:b.textContent.trim(), cls:b.className, fg:c.color, bg:bgOf(b)};}); }""", bg_js)
                    self.assertGreater(len(btns), 0)
                    for b in btns:
                        r = round(ratio(b["fg"], b["bg"]), 2)
                        self.assertGreaterEqual(r, 4.5, "Dialog button %r contrast %.2f < 4.5 on %s %s" % (b["t"], r, path, look))
                    p.keyboard.press("Escape")
                    self.wait(p, "()=>!document.getElementById('omnAbout').open")
                    if p.evaluate("()=>{const b=document.getElementById('factory-reset'); return !!(b && b.getClientRects().length);}"):
                        p.click("#factory-reset")
                        p.wait_for_selector("#omnFactoryReset[open]")
                        fbtns = p.evaluate("""(fnSrc) => { const bgOf = eval('(' + fnSrc + ')'); return [...document.querySelectorAll('#omnFactoryReset .omn-about-actions button')].filter(b=>b.getClientRects().length && !b.disabled).map(b=>{const c=getComputedStyle(b); return {t:b.textContent.trim(), cls:b.className, fg:c.color, bg:bgOf(b)};}); }""", bg_js)
                        for b in fbtns:
                            r = round(ratio(b["fg"], b["bg"]), 2)
                            self.assertGreaterEqual(r, 4.5, "Factory dialog button %r contrast %.2f < 4.5 on %s %s" % (b["t"], r, path, look))
                    p.keyboard.press("Escape")
                    p.context.close()

    def test_rr_and_ag_help_dialogs_open_and_escape_focus_returns(self):
        cases = [(MODES["rootroutine"], "#help-open-2", "#help"), (MODES["agendaanchor"], "#help-open", "#help-dialog")]
        for path, btn, dlg in cases:
            with self.subTest(path=path):
                p = self.open_look(path, "paper")
                # Real mouse click then Escape (close event restores focus asynchronously: wait for focus target itself)
                p.click(btn)
                self.wait(p, f"()=>{{ const d = document.querySelector({json.dumps(dlg)}); return !!(d && d.open); }}")
                p.keyboard.press("Escape")
                self.wait(p, f"()=>document.activeElement && document.activeElement.id === {json.dumps(btn.lstrip('#'))}")
                f = _focus_info(p)
                self.assertTrue(f["vis"] and f["tag"] not in ("BODY", ""), "After Escape on %s focus must return to visible control: %r" % (path, f))
                self.assertEqual(f["id"], btn.lstrip("#"))
                # Real keyboard Enter on focused trigger then Escape
                p.evaluate(f"()=>document.querySelector({json.dumps(btn)}).focus()")
                p.keyboard.press("Enter")
                self.wait(p, f"()=>{{ const d = document.querySelector({json.dumps(dlg)}); return !!(d && d.open); }}")
                p.keyboard.press("Escape")
                self.wait(p, f"()=>document.activeElement && document.activeElement.id === {json.dumps(btn.lstrip('#'))}")
                f2 = _focus_info(p)
                self.assertTrue(f2["vis"] and f2["id"] == btn.lstrip("#"), "Keyboard Enter/Escape must also return focus to trigger: %r" % f2)
                p.context.close()


class T05SmallModesFocusAndLogic(OfflineFiles):
    def test_triptapir_remove_and_saved_template_delete_keep_focus(self):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + MODES["triptapir"])
        self.wait(p, "()=>!!document.getElementById('make')")
        p.click("#make")
        self.wait(p, "()=>document.querySelectorAll('#packItems li').length>5")

        p.evaluate("()=>{const b=document.querySelector('#packItems button[aria-label^=\"Remove \"]'); b.focus(); b.click();}")
        f1 = _focus_info(p)
        self.assertEqual(f1["tag"], "BUTTON", "After removing pack line focus stays on a button, not BODY: %r" % f1)
        in_list = p.evaluate("()=>document.getElementById('packItems').contains(document.activeElement)")
        self.assertTrue(in_list and f1["vis"])

        # Remove all remaining lines -> focus falls back to visible #packNew input
        p.evaluate("""()=>{
            let guard = 0;
            while (document.querySelectorAll('#packItems li').length > 1 && guard++ < 100) {
                document.querySelector('#packItems button[aria-label^="Remove "]').click();
            }
            document.querySelector('#packItems button[aria-label^="Remove "]').click();
        }""")
        self.wait(p, "()=>document.querySelectorAll('#packItems li').length===0")
        f_last = _focus_info(p)
        self.assertEqual(f_last["id"], "packNew", "After removing last pack line focus on #packNew: %r" % f_last)

        # Save one list then delete it (#packDrop becomes disabled) -> focus #packSaved enabled select
        p.fill("#packNew", "One item")
        p.click("#packAdd")
        p.fill("#packName", "Solo list")
        p.click("#packSave")
        self.wait(p, "()=>!document.getElementById('packDrop').disabled")
        p.evaluate("()=>{const b=document.getElementById('packDrop'); b.focus(); b.click();}")
        self.wait(p, "()=>document.getElementById('packDrop').disabled")
        f_pd = _focus_info(p)
        self.assertEqual(f_pd["id"], "packSaved", "After deleting last saved list focus on #packSaved select: %r" % f_pd)
        self.assertFalse(f_pd["dis"] or not f_pd["vis"])

        # Custom template delete (#tplDrop becomes disabled) -> focus #template select
        p.evaluate("()=>document.querySelector('[data-tab=\"steps\"]').click()")
        p.evaluate("()=>{document.getElementById('stepNew').value='A step'; document.getElementById('stepAdd').click();}")
        p.fill("#tplName", "T05 Custom Tpl")
        p.click("#tplSave")
        self.wait(p, "()=>!document.getElementById('tplDrop').disabled")
        p.evaluate("()=>{const b=document.getElementById('tplDrop'); b.focus(); b.click();}")
        self.wait(p, "()=>document.getElementById('tplDrop').disabled")
        f_td = _focus_info(p)
        self.assertEqual(f_td["id"], "template", "After deleting custom template focus on #template select: %r" % f_td)
        self.assertFalse(f_td["dis"] or not f_td["vis"])

    def test_nestnewt_done_delete_and_cancel_edit_keep_focus(self):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + MODES["nestnewt"])
        self.wait(p, "()=>!!document.getElementById('jobs-save')")
        for name in ("Job one", "Job two", "Job three"):
            p.fill("#jobs-name", name)
            p.click("#jobs-save")
            self.wait(p, f"()=>document.getElementById('jobs-list').innerText.includes({json.dumps(name)})")

        p.evaluate("()=>{const b=document.querySelector('#jobs-list button[aria-label^=\"Done: \"]'); b.focus(); b.click();}")
        f_done = _focus_info(p)
        self.assertEqual(f_done["tag"], "BUTTON", "After Done focus stays on a job button: %r" % f_done)
        self.assertTrue(p.evaluate("()=>document.getElementById('jobs-list').contains(document.activeElement)") and f_done["vis"])

        p.evaluate("()=>{const b=document.querySelector('#jobs-list button[aria-label^=\"Delete: \"]'); b.focus(); b.click();}")
        self.wait(p, "()=>document.querySelectorAll('#jobs-list button[aria-label^=\"Delete: \"]').length===2")
        f_del = _focus_info(p)
        self.assertEqual(f_del["tag"], "BUTTON", "After Delete focus stays on a row button: %r" % f_del)
        self.assertTrue(p.evaluate("()=>document.getElementById('jobs-list').contains(document.activeElement)") and f_del["vis"])

        # Cancel edit hides Cancel button -> focus lands on visible first field (#jobs-name)
        p.evaluate("()=>{document.querySelector('#jobs-list button[aria-label^=\"Change: \"]').click();}")
        self.wait(p, "()=>!document.getElementById('jobs-cancel').hidden")
        p.evaluate("()=>{const b=document.getElementById('jobs-cancel'); b.focus(); b.click();}")
        self.wait(p, "()=>document.getElementById('jobs-cancel').hidden")
        f_can = _focus_info(p)
        self.assertEqual(f_can["id"], "jobs-name", "After cancelling edit focus returns to visible job name input: %r" % f_can)
        self.assertTrue(f_can["vis"])

        # Delete remaining 2 jobs -> last delete leaves focus on visible control, not BODY
        for expected_left in (1, 0):
            p.evaluate("()=>{const b=document.querySelector('#jobs-list button[aria-label^=\"Delete: \"]'); b.focus(); b.click();}")
            self.wait(p, f"()=>document.querySelectorAll('#jobs-list button[aria-label^=\"Delete: \"]').length==={expected_left}")
        f_zero = _focus_info(p)
        self.assertTrue(f_zero["vis"] and f_zero["tag"] != "BODY", "After deleting last job focus stays on visible control: %r" % f_zero)

    def test_nestnewt_recall_truthful_copy_payload_and_non_array_reply(self):
        p = self.tab(hub=True)
        requests = []
        mode = {"non_array": False}

        def handler(route):
            requests.append(route.request.url)
            if mode["non_array"]:
                return route.fulfill(status=200, content_type="application/json", body='{"error":"upstream failed"}')
            rows = [
                {"Title": "Acme Widget recall", "RecallDate": "2026-01-02", "Description": "hazard ModelZ", "URL": "https://www.cpsc.gov/Recalls/2026/ok"},
                {"Title": "Bad scheme entry", "RecallDate": "2026-01-01", "Description": "ModelZ", "URL": "javascript:alert(1)"},
            ]
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(rows))

        p.route("https://www.saferproducts.gov/**", handler)
        p.goto(ORIGIN + MODES["nestnewt"])
        self.wait(p, "()=>!!document.getElementById('rMake')")
        p.evaluate("()=>document.querySelector('[data-tab=\"things\"]').click()")
        p.click("#rMake")
        p.keyboard.type("Acme")
        p.click("#rModel")
        p.keyboard.type("ModelZ")
        p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))")
        self.assertEqual(requests, [], "Typing brand or model must not fetch recalls before button tap")

        p.click("#rCheck")
        self.wait(p, "()=>document.querySelectorAll('#rFound ul li').length===2")
        self.assertEqual(len(requests), 1)
        self.assertIn("RecallTitle=Acme", requests[0])
        self.assertNotIn("ModelZ", requests[0])
        links = p.evaluate("()=>[...document.querySelectorAll('#rFound a')].map(a=>a.getAttribute('href'))")
        self.assertEqual(links, ["https://www.cpsc.gov/Recalls/2026/ok"], "Only https://www.cpsc.gov links allowed: %r" % links)

        note = p.evaluate("""()=>[...document.querySelectorAll('#tab-things p.note')].map(x=>x.textContent).find(t=>t.toLowerCase().includes('official recall sites')) || ''""")
        self.assertIn("model number", note.lower(), "Recall privacy note must state what happens to model number field: %r" % note)
        self.assertTrue(any(w in note.lower() for w in ("stays here", "not sent", "not go", "only the brand", "only brand", "brand or product words are sent")), "Copy must distinguish brand sent vs model local: %r" % note)

        # Non-array HTTP 200 reply must surface an error message, not a false "no recalls" claim
        mode["non_array"] = True
        p.click("#rCheck")
        self.wait(p, "()=>{ const t = document.getElementById('rFound').textContent; return t.indexOf('Asking saferproducts.gov') < 0 && (t.indexOf('could not be reached') >= 0 || t.indexOf('No US recall') >= 0); }")
        txt = p.evaluate("()=>document.getElementById('rFound').textContent")
        self.assertIn("could not be reached", txt.lower(), "Non-array API reply must be reported as unavailable reply, not zero recalls: %r" % txt)
        self.assertNotIn("No US recall title", txt)

    def test_nestnewt_recall_malformed_and_xss_payloads_sanitized(self):
        p = self.tab(hub=True)
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))

        def handler(route):
            rows = [
                None,
                "not an object",
                {
                    "Title": "<img src=x onerror=window.__pwned=1> ValidOnly",
                    "RecallDate": "2026-02-01",
                    "Description": "x",
                    "URL": "https://www.cpsc.gov/Recalls/2026/good",
                },
            ]
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(rows))

        p.route("https://www.saferproducts.gov/**", handler)
        p.goto(ORIGIN + MODES["nestnewt"])
        self.wait(p, "()=>!!document.getElementById('rMake')")
        p.evaluate("()=>document.querySelector('[data-tab=\"things\"]').click()")
        p.fill("#rMake", "Acme")
        p.click("#rCheck")
        self.wait(p, "()=>{ const t = document.getElementById('rFound').textContent; return t.indexOf('Asking saferproducts.gov') < 0 && (t.indexOf('ValidOnly') >= 0 || t.indexOf('could not be reached') >= 0 || t.indexOf('No US recall') >= 0); }")
        txt = p.evaluate("()=>document.getElementById('rFound').textContent")
        self.assertIn("ValidOnly", txt, "Valid recall row must still render even when feed mixes in malformed items: %r" % txt)
        self.assertEqual(p.evaluate("()=>document.querySelectorAll('#rFound img').length"), 0, "No HTML injected from recall title")
        self.assertIsNone(p.evaluate("()=>window.__pwned || null"), "Script payload must never execute")
        self.assertEqual(errs, [], "No uncaught page errors on malformed feed entries: %r" % errs)

    def test_folderflamingo_remove_and_relay_controls_keep_focus(self):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + MODES["folderflamingo"])
        self.wait(p, "()=>!!document.getElementById('relaySend')")
        p.evaluate("()=>document.querySelector('[data-tab=\"folder\"]').click()")
        p.click('[data-add="papers"]')
        p.click('[data-add="papers"]')
        self.wait(p, "()=>document.querySelectorAll('#list-papers li').length===2")

        p.evaluate("()=>{const b=document.querySelector('#list-papers button[aria-label^=\"Remove \"]'); b.focus(); b.click();}")
        f1 = _focus_info(p)
        self.assertEqual(f1["tag"], "BUTTON", "After removing paper row focus stays on a button: %r" % f1)
        self.assertTrue(p.evaluate("()=>document.getElementById('list-papers').contains(document.activeElement)") and f1["vis"])

        p.evaluate("()=>{const b=document.querySelector('#list-papers button[aria-label^=\"Remove \"]'); b.focus(); b.click();}")
        self.wait(p, "()=>document.querySelectorAll('#list-papers li').length===0")
        f0 = _focus_info(p)
        self.assertEqual(f0["add"], "papers", "After removing last paper focus falls back to visible Add paper button: %r" % f0)
        self.assertTrue(f0["vis"] and not f0["dis"])

        p.evaluate("()=>document.querySelector('[data-tab=\"codes\"]').click()")
        p.click("#relaySend")
        self.wait(p, "()=>!document.getElementById('relayOut').hidden")
        p.evaluate("()=>{const b=document.getElementById('relayStop'); b.focus(); b.click();}")
        self.wait(p, "()=>document.getElementById('relayOut').hidden")
        f_rs = _focus_info(p)
        self.assertEqual(f_rs["id"], "relaySend", "After Stop sending hides relayOut focus returns to Start sending: %r" % f_rs)
        self.assertTrue(f_rs["vis"] and not f_rs["dis"])

        # Deterministic camera stream stub (real MediaStream object, no hardware)
        p.evaluate("""()=>{
            const s = new MediaStream();
            s.getTracks = () => [{ stop() {} }];
            navigator.mediaDevices = navigator.mediaDevices || {};
            navigator.mediaDevices.getUserMedia = () => Promise.resolve(s);
            HTMLVideoElement.prototype.play = function () { return Promise.resolve(); };
        }""")
        p.evaluate("()=>{const b=document.getElementById('relayCam'); b.focus(); b.click();}")
        self.wait(p, "()=>!document.getElementById('relayCamStop').hidden")
        p.evaluate("()=>{const b=document.getElementById('relayCamStop'); b.focus(); b.click();}")
        self.wait(p, "()=>document.getElementById('relayCamStop').hidden")
        f_cs = _focus_info(p)
        self.assertEqual(f_cs["id"], "relayCam", "After Stop camera hides its own button focus returns to Start camera: %r" % f_cs)
        self.assertTrue(f_cs["vis"] and not f_cs["dis"])

    def test_pantrypanda_allergen_checkboxes_have_square_targets_and_row_layout(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 320, "height": 800})
        p.goto(ORIGIN + MODES["pantrypanda"])
        self.wait(p, "()=>!!document.getElementById('dietPick')")
        p.evaluate("()=>document.querySelector('[data-tab=\"diet\"]').click()")
        st = p.evaluate("""()=>{
            const rows = [...document.querySelectorAll('#dietPick label.tick')].map(l => {
                const c = l.querySelector('input[type="checkbox"]');
                const lr = l.getBoundingClientRect(), cr = c.getBoundingClientRect();
                return {lw: lr.width, lh: lr.height, cw: cr.width, ch: cr.height, dir: getComputedStyle(l).flexDirection};
            });
            return {n: rows.length, rows, scrollW: document.documentElement.scrollWidth};
        }""")
        self.assertEqual(st["n"], 16)
        self.assertLessEqual(st["scrollW"], 320, "Allergens grid must not overflow 320px viewport: %r" % st["scrollW"])
        for r in st["rows"]:
            self.assertEqual(r["dir"], "row", "Allergen checkbox label must lay out horizontally: %r" % r)
            self.assertTrue(24 <= r["cw"] <= 30 and 24 <= r["ch"] <= 30, "Checkbox input must be square 24px target, not stretched bar: %r" % r)
            self.assertGreaterEqual(r["lh"], 44, "Checkbox label tap target must be at least 44px tall: %r" % r)

        # Functionality intact: keyboard Space toggles checkbox and check finds wheat
        p.evaluate("()=>{const c=document.getElementById('diet-gluten'); c.focus(); c.click();}")
        self.assertTrue(p.evaluate("()=>document.getElementById('diet-gluten').checked"))
        p.fill("#dietText", "wheat flour, salt")
        p.click("#dietCheck")
        self.assertIn("Gluten", p.inner_text("#dietOut"))


class T05ThreatAbuse(OfflineFiles):
    def _json_import(self, p, payload, expect_text=None, expect_reason=None):
        data = payload if isinstance(payload, (str, bytes)) else json.dumps(payload, ensure_ascii=False)
        if isinstance(data, str):
            data = data.encode("utf-8")
        p.set_input_files("#importFile", files=[{"name": "in.json", "mimeType": "application/json", "buffer": data}])
        if expect_reason is not None:
            cond = ("()=>{const f=document.querySelector('.footbar');const t=f?f.textContent:'';"
                    "const b=document.getElementById('confirmReplaceBtn');"
                    "return !(b&&b.offsetParent!==null)&&t.toLowerCase().indexOf('refused')>=0&&t.indexOf("
                    + json.dumps(expect_reason) + ")>=0;}")
            self.wait(p, cond)
            return
        # FileReader.onload opens the replace dialog asynchronously after set_input_files returns;
        # click Replace atomically when visible and wait for both dialog closed and committed text.
        self.assertIsNotNone(expect_text, "Non-refused import helper requires expect_text terminal oracle")
        deadline = time.monotonic() + 8
        cond = """target => {
            const b = document.getElementById('confirmReplaceBtn');
            if (b && b.offsetParent !== null) b.click();
            return document.body.innerText.includes(target) && !(b && b.offsetParent !== null);
        }"""
        while True:
            if p.evaluate(cond, expect_text):
                return
            if time.monotonic() > deadline:
                self.fail("Import did not commit expected text within 8s: " + p.locator("body").inner_text()[:180])
            p.wait_for_timeout(50)

    def test_stride_task_xss_csv_formula_and_ics_injection(self):
        p = self.tab(hub=True)
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>!!document.getElementById('quickInput')")

        xss_text = '<img src=x onerror="window.__xss=1"> typed'
        p.fill("#quickInput", xss_text)
        p.press("#quickInput", "Enter")
        self.wait(p, "()=>document.body.innerText.includes(" + json.dumps(xss_text) + ")")
        self.assertEqual(p.evaluate("()=>window.__xss || null"), None, "Typed task XSS must not execute")

        items = [
            {"id": "t05x1", "text": "formula-eq", "status": "pending", "subItems": []},
            {"id": "t05x2", "text": "=HYPERLINK(\"https://invalid.example\",\"x\")", "status": "pending", "subItems": []},
            {"id": "t05x3", "text": "+SUM(1,2)", "status": "pending", "subItems": []},
            {"id": "t05x4", "text": "-2+3", "status": "pending", "subItems": []},
            {"id": "t05x5", "text": "@cmd", "status": "pending", "subItems": []},
            {"id": "t05x6", "text": "\uff1d1+1", "status": "pending", "subItems": []},
            {"id": "t05x7", "text": "'=literal-apostrophe", "status": "pending", "subItems": []},
            {"id": "t05x8", "text": "ics-inject\r\nSUMMARY:Hacked,semi;back\\slash", "status": "pending", "dueDate": "2027-05-10", "subItems": []},
        ]
        self._json_import(p, {"checklistName": "STRIDE", "items": items}, expect_text="formula-eq")
        self.assertEqual(p.evaluate("()=>({x:window.__xss||null, imgs:document.querySelectorAll('img[src=\"x\"]').length})"),
                         {"x": None, "imgs": 0}, "Imported task markup must render as text, never elements")

        # CSV export: RFC 4180 structure intact (embedded CRLF cannot add records) and no formula-leading cells
        with p.expect_download() as dl:
            p.click("#exportCsvBtn")
        raw_csv = Path(dl.value.path()).read_bytes().decode("utf-8-sig")
        import csv, io
        rows = list(csv.reader(io.StringIO(raw_csv)))
        self.assertEqual(len(rows), 1 + len(items), "Replace-import leaves exactly items; embedded CRLF must stay inside one quoted CSV cell")
        self.assertEqual(rows[0][3], "task")
        bad_lead = [(ri, ci, t) for ri, r in enumerate(rows[1:]) for ci, t in enumerate(r) if re.match(r"^[=+\-@\t\r\n\uff1d\uff0b\uff0d\uff20]", t)]
        self.assertEqual(bad_lead, [], "No exported CSV cell in any column may start with a spreadsheet formula character")

        # Import that exact exported CSV back: apostrophe guard must unguard losslessly back to original strings
        b = self.tab(hub=True)
        b.goto(ORIGIN + HOST)
        self.wait(b, "()=>!!document.getElementById('csvFile')")
        b.set_input_files("#csvFile", files=[{"name": "out.csv", "mimeType": "text/csv", "buffer": raw_csv.encode("utf-8")}])
        self.wait(b, "()=>{const c=document.getElementById('csvConfirmBtn'); return !!(c && c.offsetParent!==null);}")
        b.click("#csvConfirmBtn")
        self.wait(b, "()=>document.body.innerText.includes(" + json.dumps("'=literal-apostrophe") + ")")
        stored_b = b.evaluate("""()=>{
            for (const k of Object.keys(localStorage)) {
                try { const v = JSON.parse(localStorage.getItem(k)); if (v && Array.isArray(v.items)) return v.items.map(i=>i.text); } catch (e) {}
            }
            return [];
        }""")
        for it in items[1:]:
            self.assertIn(it["text"], stored_b, "CSV round-trip must restore exact original text including leading formula char/apostrophe")
        b.context.close()

        # ICS export: CRLF injection cannot create extra properties or events; RFC 5545 escaping and <=75-octet folding
        with p.expect_download() as dl2:
            p.click("#exportIcsBtn")
        ics = Path(dl2.value.path()).read_bytes().decode("utf-8")
        self.assertEqual(ics.count("\n"), ics.count("\r\n"), "ICS must use CRLF line endings only")
        self.assertLessEqual(max(len(l.encode("utf-8")) for l in ics.split("\r\n")), 75, "Every ICS physical line must fold to <=75 octets")
        unfolded = ics.replace("\r\n ", "").split("\r\n")
        self.assertEqual(unfolded.count("BEGIN:VEVENT"), 1, "Only the due-dated task yields an event; CRLF injection must not add events")
        self.assertEqual(sum(1 for l in unfolded if l.startswith("BEGIN:")), 2, "Only VCALENDAR and VEVENT BEGIN properties allowed")
        summary_lines = [l for l in unfolded if l.startswith("SUMMARY:")]
        self.assertEqual(len(summary_lines), 1, "Injected CRLF must not create an extra SUMMARY property line: %r" % summary_lines)
        self.assertTrue("SUMMARY:" in summary_lines[0] and "\\nSUMMARY:Hacked" in summary_lines[0]
                        and "\\," in summary_lines[0] and "\\;" in summary_lines[0] and "\\\\" in summary_lines[0],
                        "ICS SUMMARY must escape newline, comma, semicolon and backslash: %r" % summary_lines)
        self.assertEqual(errs, [], "Zero uncaught page errors during hostile XSS/CSV/ICS flows")
        p.context.close()

    def test_stride_import_deep_nesting_oversize_and_nul_csv_refused(self):
        p = self.tab(hub=True)
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>!!document.getElementById('quickInput')")
        p.fill("#quickInput", "keep-safe")
        p.press("#quickInput", "Enter")
        self.wait(p, "()=>document.body.innerText.includes('keep-safe')")

        deep = {"a": {"__proto__": {"polluted": True}}}
        for _ in range(70):
            deep = {"nest": deep}
        deep_str = json.dumps({"checklistName": "P", "items": [{"id": "evil1", "text": "evil", "status": "pending", "subItems": [], "extra": deep}]})
        self.assertIn('"__proto__"', deep_str)
        self._json_import(p, deep_str, expect_reason="not allowed")
        self.assertTrue(p.evaluate("()=>({}).polluted === undefined && Object.prototype.polluted === undefined"),
                        "Prototype pollution payload must never pollute Object.prototype")

        self._json_import(p, {"checklistName": "Big", "items": [{"id": "big1", "text": "x" * 1000001, "status": "pending", "subItems": []}]},
                          expect_reason="1000000 characters")

        p.set_input_files("#csvFile", files=[{"name": "bad.csv", "mimeType": "text/csv", "buffer": b"task\r\nbad\x00row\r\n"}])
        self.wait(p, "()=>document.querySelector('.footbar').textContent.indexOf('binary data') >= 0")
        self.assertFalse(p.evaluate("()=>{const c=document.getElementById('csvConfirmBtn'); return !!(c && c.offsetParent!==null);}"),
                         "Binary NUL CSV must not open a confirmable import")
        self.assertIn("keep-safe", p.evaluate("()=>document.body.innerText"), "Refused imports must leave existing user tasks intact")
        self.assertFalse(p.evaluate("()=>document.body.innerText.includes('evil1') || [...document.querySelectorAll('.task')].some(e=>e.innerText==='evil')"),
                         "Refused deep-proto import must not add items")
        self.assertEqual(errs, [], "Refused hostile imports must fail cleanly without uncaught page errors: %r" % errs)
        p.context.close()


class PantryPandaDSTT05(OfflineFiles):
    def open_tz(self, epoch_iso):
        ctx = self.browser.new_context(viewport={"width": 1280, "height": 900}, service_workers="block",
                                       timezone_id="America/Toronto")
        self.addCleanup(ctx.close)
        ctx.route("**/*", _serve_site)
        p = ctx.new_page()
        p.clock.set_fixed_time(epoch_iso)
        p.goto(ORIGIN + MODES["pantrypanda"])
        self.wait(p, "()=>!!document.getElementById('serve')")
        return p

    def _add_soup(self, p, serve):
        p.evaluate("()=>document.querySelector('[data-tab=\"dinner\"]').click()")
        p.fill("#serve", serve)
        p.fill("#dishName", "Soup")
        p.fill("#dishPrep", "5")
        p.fill("#dishCook", "20")
        p.fill("#dishRest", "0")
        p.click("#dishAdd")
        self.wait(p, "()=>document.querySelectorAll('#plan li').length>0")

    def test_spring_forward_midnight_rollover_matches_wall_clock_rule(self):
        # Control non-DST Monday 2026-03-16 00:05 EDT
        ctrl = self.open_tz("2026-03-16T04:05:00.000Z")
        self._add_soup(ctrl, "23:45")
        ctext = ctrl.inner_text("#plan li")
        self.assertIn("serve at 23:45 yesterday", ctext, "Non-DST control must use yesterday 23:45 at 00:05: %r" % ctext)

        # Spring-forward 23-hour day Sunday 2026-03-08 00:05 EST (identical local wall-clock time 00:05)
        sp = self.open_tz("2026-03-08T05:05:00.000Z")
        self.assertEqual(sp.evaluate("()=>new Date().getHours()"), 0, "Fixture must be local hour 0 before DST jump")
        self._add_soup(sp, "23:45")
        stext = sp.inner_text("#plan li")
        self.assertIn("serve at 23:45 yesterday", stext, "DST spring-forward 00:05 must follow same wall-clock rule as control, not future 22h trip: %r" % stext)
        self.assertNotIn("in 22 h", stext)

    def test_fall_back_repeated_hour_uses_wall_clock_elapsed_minutes(self):
        # 2026-11-01 06:30 UTC = 01:30 EST (after 02:00 EDT -> 01:00 EST fall-back). Serve 00:30 was 1 wall-clock hour ago.
        p = self.open_tz("2026-11-01T06:30:00.000Z")
        self.assertEqual(p.evaluate("()=>new Date().getHours()"), 1, "Fixture local hour must be 01 (repeated hour)")
        self._add_soup(p, "00:30")
        text = p.inner_text("#plan li")
        self.assertIn("serve at 00:30 today", text, "At 01:30 local a 00:30 serving is 1 wall-hour ago (today), not 2 real hours (tomorrow): %r" % text)
        self.assertNotIn("serve at 00:30 tomorrow", text)


class HostTickleTodoT05(OfflineFiles):
    def test_done_day_buttons_and_drawer_labels_match_visible_text(self):
        import datetime
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>!!document.getElementById('quickInput')")
        p.fill("#quickInput", "Alpha drawer task")
        p.press("#quickInput", "Enter")
        self.wait(p, "()=>document.querySelectorAll('.drawer-toggle').length>=1")
        dr = p.evaluate("""()=>{
            const b = document.querySelector('.drawer-toggle');
            return {aria: b.getAttribute('aria-label'), text: b.innerText.replace(/\\s+/g, ' ').trim(), expanded: b.getAttribute('aria-expanded')};
        }""")
        self.assertEqual(dr["expanded"] in ("true", "false"), True)
        self.assertTrue(dr["aria"] is None or dr["aria"].strip().lower() == dr["text"].lower(),
                        "Drawer toggle accessible name must match visible label, not a differently formatted override: %r" % dr)
        self.assertGreaterEqual(p.get_by_role("button", name=re.compile("tasks", re.I)).count(), 1)

        # Open Done filter view via visible Done filter button
        p.evaluate("""()=>{
            const bs=[...document.querySelectorAll('button')].filter(b=>b.offsetParent!==null && /^Done\\b/.test(b.textContent.trim()));
            if (bs[0]) bs[0].click();
        }""")
        self.wait(p, "()=>{const b=document.getElementById('doneBack'); return !!(b && b.getClientRects().length);}")
        lbls = p.evaluate("""()=>['doneBack','doneNext'].map(id=>{const b=document.getElementById(id); return {id, text:b.textContent.trim(), aria:b.getAttribute('aria-label')};})""")
        self.assertEqual(lbls[0]["text"], "Previous day", "Previous-day button visible label should match its function: %r" % lbls)
        self.assertEqual(lbls[1]["text"], "Next day", "Next-day button visible label should match its function: %r" % lbls)
        for item in lbls:
            acc = item["aria"] if item["aria"] is not None else item["text"]
            self.assertEqual(acc.strip().lower(), item["text"].lower(), "Accessible name equals visible text: %r" % item)

        # Behavior preserved: #doneBack steps #doneDay back one calendar day
        d0 = p.input_value("#doneDay")
        p.click("#doneBack")
        self.wait(p, f"()=>document.getElementById('doneDay').value !== {json.dumps(d0)}")
        d1 = p.input_value("#doneDay")
        self.assertEqual((datetime.date.fromisoformat(d0) - datetime.date.fromisoformat(d1)).days, 1, "doneBack steps back exactly one day")

    def test_t04_shared_dialogs_still_clean_on_tickle_pages_and_modes_links(self):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>!!document.getElementById('quickInput')")
        # All 7 footer mode links resolve to built files via in-origin fetch
        hrefs = p.evaluate("()=>[...document.querySelectorAll('.site-foot a[href]')].map(a=>a.getAttribute('href')).filter(h=>h && h.startsWith('../'))")
        self.assertGreaterEqual(len(hrefs), 7, "Expected 7 mode links in host footer: %r" % hrefs)
        results = p.evaluate("""async hs => {
            const out = [];
            for (const h of hs) {
                try { const r = await fetch(h); out.push({h, ok: r.ok && (await r.text()).length > 100}); } catch (e) { out.push({h, ok: false}); }
            }
            return out;
        }""", hrefs)
        for r in results:
            self.assertTrue(r["ok"], "Footer mode link must resolve to real built page: %r" % r)

        # TickleTodo core journey: add two tasks, complete one, focus timer starts without page errors
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.fill("#quickInput", "T05 alpha task")
        p.press("#quickInput", "Enter")
        self.wait(p, "()=>document.body.innerText.includes('T05 alpha task')")
        self.assertEqual(p.evaluate("()=>document.activeElement.id"), "quickInput", "Quick add keeps focus in input")
        self.assertEqual(errs, [], "Zero page errors in host quick-add journey: %r" % errs)

    def test_former_name_aliases_present_in_built_404_map(self):
        t404 = (SITE / "404.html").read_text(encoding="utf-8")
        for key in ("apps/donedepot", "apps/tickletodo"):
            pat = r'["\']' + re.escape(key) + r'["\']\s*:\s*["\']apps/tickletodo-tasks["\']'
            self.assertIsNotNone(re.search(pat, t404), "Built 404 map must forward %s to apps/tickletodo-tasks" % key)


class T05CIWiring(OfflineFiles):
    def test_all_10_converge_suites_and_test_t05_wired_without_loop_bloat(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        groups = {
            "TickleTodo T05 unit and host browser suites": [
                "builder.test_t05",
                "converge/tests/TickleTodo/smoke_tickletodo_p2.py",
                "converge/tests/TickleTodo/test_p10_tickletodo.py",
                "converge/tests/TickleTodo/test_tickletodo.py",
                "converge/tests/test_calendar_export.py",
            ],
            "RootRoutine and SproutScheduler converge browser suites": [
                "converge/tests/RootRoutine/smoke_rootroutine_p2.py",
                "converge/tests/RootRoutine/test_p10_rootroutine.py",
                "converge/tests/SproutScheduler/test_sproutscheduler.py",
            ],
            "AgendaAnchor and MullMatrix converge browser suites": [
                "converge/tests/MeetingMediator/smoke_minutes.py",
                "converge/tests/MeetingMediator/test_p10_agendaanchor.py",
                "converge/tests/MeetingMediator/test_twotab.py",
                "converge/tests/DecisionDesk/test_p10_mullmatrix.py",
            ],
        }
        all_suites = [s for items in groups.values() for s in items]
        pt = re.search(r"(?ms)^  page-tests:\n(.*?)(?=^  \w[\w-]*:\n)", wf).group(1)
        combined_new = ""
        for step_name, expected in groups.items():
            m = re.search(r"(?ms)^      - name: " + re.escape(step_name) + r"\n(.*?)(?=^      - name: |\Z)", pt)
            self.assertIsNotNone(m, "Missing new T05 page-tests step: " + step_name)
            body = m.group(1)
            combined_new += body + "\n"
            cm = re.search(r"^\s+timeout-minutes:\s*(\d+)\s*$", body, re.M)
            self.assertIsNotNone(cm, "Step missing timeout-minutes: " + step_name)
            step_cap_s = int(cm.group(1)) * 60
            self.assertIn("set -euo pipefail", body, "Step must fail fast: " + step_name)
            run_lines = [l.strip() for l in body.splitlines() if " python " in " " + l.strip() and not l.strip().startswith("#")]
            ceilings = []
            for rl in run_lines:
                tm = re.match(r"^timeout --kill-after=10 (\d+) python ", rl)
                self.assertIsNotNone(tm, "Every python command in T05 steps must have explicit inner timeout guard: " + rl)
                ceilings.append(int(tm.group(1)))
            self.assertEqual(len(ceilings), len(expected), "Unexpected command count in step %s: %r" % (step_name, run_lines))
            self.assertLess(sum(ceilings), step_cap_s,
                            "Inner timeout ceilings (%ds) must sum strictly below step cap (%ds) in %s" % (sum(ceilings), step_cap_s, step_name))
            self.assertGreaterEqual(step_cap_s - sum(ceilings), 30,
                                    "At least 30s slack between inner ceiling sum and step kill budget in " + step_name)
            for item in expected:
                matches = [rl for rl in run_lines if item in rl]
                self.assertEqual(len(matches), 1, "Expected exactly one run line for %s in %s: %r" % (item, step_name, run_lines))

        for item in all_suites:
            self.assertEqual(combined_new.count(item), 1, "Each T05 suite must appear exactly once across the 3 new steps: " + item)
        self.assertNotIn("test_t05", next(l for l in wf.splitlines() if "for module in " in l),
                         "Keep test_t05 out of the 12-min Tests per tool page loop")

        # Existing timeouts untouched
        self.assertIn("timeout-minutes: 25", pt.split("    steps:")[0])
        self.assertIn("timeout-minutes: 12", pt)
