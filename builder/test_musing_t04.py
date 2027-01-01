"""MusingMug Journal host + BreatheBear and MemoirMarmot modes T04 oracles on built site.

Chromium via builder.browser_harness OfflineFiles route harness (serves built site/ on fake origin; all other
requests aborted; service workers blocked). Synthetic data only, zero network egress, fake MediaRecorder stub.
"""
import json
import re
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
MM_PATH = "/apps/musingmug-journal/"
BB_PATH = "/apps/musingmug-journal/breathebear/"
MMR_PATH = "/apps/musingmug-journal/memoirmarmot/"

LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')

FAKE_MEDIA = r"""
(() => {
  navigator.mediaDevices = navigator.mediaDevices || {};
  navigator.mediaDevices.getUserMedia = () => Promise.resolve({
    getTracks: () => [{ stop() {} }]
  });
  class StubRecorder {
    constructor(stream) { this.stream = stream; this.state = "inactive"; this.mimeType = "audio/webm"; }
    start() { this.state = "recording"; }
    stop() {
      this.state = "inactive";
      const blob = new Blob([new Uint8Array([26, 69, 223, 163, 31, 43, 3, 0])], { type: "audio/webm" });
      if (this.ondataavailable) this.ondataavailable({ data: blob });
      setTimeout(() => { if (this.onstop) this.onstop(); }, 0);
    }
  }
  window.MediaRecorder = StubRecorder;
})();
"""


class MusingHostT04(OfflineFiles):
    def open_host(self, fragment=""):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + MM_PATH + fragment)
        self.wait(p, "()=>document.getElementById('app-root') && document.getElementById('app-root').innerText.indexOf('Loading')<0 && document.querySelector('#nn-today-dt, h1') !== null")
        return p

    def test_musing_footer_is_single_contentinfo_and_keeps_mode_links(self):
        p = self.open_host()
        for route in ("", "#assessments", "#journal", "#journal/entries", "#journal/calendar", "#journal/data", "#backup", "#licences"):
            with self.subTest(route=route):
                p.evaluate(f"()=>{{location.hash={json.dumps(route)}; window.dispatchEvent(new HashChangeEvent('hashchange'));}}")
                p.wait_for_timeout(150)
                st = p.evaluate("""()=>({
                    contentinfo: [...document.querySelectorAll('footer,[role="contentinfo"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                    footTag: document.querySelector('.nn-footer').tagName,
                    footLabel: document.querySelector('.nn-footer').getAttribute('aria-label'),
                })""")
                self.assertEqual(st["contentinfo"], 1, "Host must have exactly one contentinfo landmark: %r" % st)
                self.assertEqual(st["footTag"], "SECTION", "App info footer must be a labelled section, not a 2nd contentinfo")
                self.assertTrue(st["footLabel"])
        links = p.evaluate("""()=>[...document.querySelectorAll('.nn-footer a')].map(a=>({href:a.href, text:a.textContent.trim()}))""")
        hrefs = [x["href"] for x in links]
        self.assertTrue(any(h.endswith("/apps/musingmug-journal/breathebear/") for h in hrefs), "BreatheBear link preserved: %r" % hrefs)
        self.assertTrue(any(h.endswith("/apps/musingmug-journal/memoirmarmot/") for h in hrefs), "MemoirMarmot link preserved: %r" % hrefs)

    def test_musing_nav_to_today_focuses_level1_heading(self):
        p = self.open_host()
        p.click('.nn-nav [data-nav="assessments"]')
        p.wait_for_timeout(150)
        p.click('.nn-nav [data-nav="dashboard"]')
        p.wait_for_timeout(150)
        st = p.evaluate("""()=>({
            id: document.activeElement.id,
            roleH1: document.querySelectorAll('h1,[role="heading"][aria-level="1"]').length,
            text: document.activeElement.textContent.trim(),
        })""")
        self.assertEqual(st["id"], "nn-today-dt", "Today nav must focus top level-1 date heading, not lower Core Profile h2: %r" % st)
        self.assertEqual(st["roleH1"], 1, "Exactly one level-1 heading must remain on Today")
        for nav in ("assessments", "journal", "settings"):
            p.click(f'.nn-nav [data-nav="{nav}"]')
            p.wait_for_timeout(120)
            cnt = p.evaluate("()=>document.querySelectorAll('h1,[role=heading][aria-level=\"1\"]').length")
            self.assertEqual(cnt, 1, "Exactly one level-1 heading on %s" % nav)

    def test_musing_day_paging_keeps_focus_off_body(self):
        p = self.open_host()
        before = p.inner_text("#nn-today-dt")
        p.evaluate("()=>{const b=document.querySelector('button[data-action=\"prev-day\"]'); b.focus(); b.click();}")
        self.wait(p, f"()=>document.getElementById('nn-today-dt').textContent !== {json.dumps(before)}")
        st_prev = p.evaluate("()=>({action: document.activeElement.getAttribute('data-action'), tag: document.activeElement.tagName})")
        self.assertEqual(st_prev, {"action": "prev-day", "tag": "BUTTON"}, "Prev day click must keep focus on Prev day button: %r" % st_prev)

        # Clicking Next from yesterday lands on Today where Next becomes disabled -> focus must not drop to BODY or disabled btn.
        p.evaluate("()=>{const b=document.querySelector('button[data-action=\"next-day\"]'); b.focus(); b.click();}")
        self.wait(p, f"()=>document.getElementById('nn-today-dt').textContent === {json.dumps(before)}")
        st_next = p.evaluate("()=>({tag: document.activeElement.tagName, disabled: !!document.activeElement.disabled, action: document.activeElement.getAttribute('data-action')})")
        self.assertEqual(st_next["tag"], "BUTTON", "Next day to Today must keep focus on a button, not BODY: %r" % st_next)
        self.assertFalse(st_next["disabled"], "Focus must never rest on a disabled button")
        self.assertEqual(st_next["action"], "prev-day", "When Next is disabled on Today, focus falls back to enabled Prev day")

        # Return-to-today button disappears once on Today -> focus lands on visible level-1 date heading, not BODY.
        p.evaluate("()=>{const b=document.querySelector('button[data-action=\"prev-day\"]'); b.click();}")
        self.wait(p, f"()=>document.getElementById('nn-today-dt').textContent !== {json.dumps(before)}")
        self.wait(p, "()=>!!document.querySelector('button[data-action=\"today\"]')")
        p.evaluate("()=>{const b=document.querySelector('button[data-action=\"today\"]'); b.focus(); b.click();}")
        self.wait(p, f"()=>document.getElementById('nn-today-dt').textContent === {json.dumps(before)}")
        st_today = p.evaluate("()=>({id: document.activeElement.id, tag: document.activeElement.tagName})")
        self.assertEqual(st_today["id"], "nn-today-dt", "Return-to-today must focus visible level-1 date heading: %r" % st_today)

    def test_musing_toast_container_not_live_wrapper_and_keeps_inner_roles(self):
        p = self.open_host()
        p.evaluate("()=>{ NoodleNudge.UI.showToast('Saved probe note', 'success'); NoodleNudge.UI.showToast('Careful probe', 'danger'); }")
        self.wait(p, "()=>document.querySelectorAll('#toast-container .toast.show').length>=2 || document.querySelectorAll('#toast-container .toast').length>=2")
        st = p.evaluate("""()=>({
            role: document.getElementById('toast-container').getAttribute('role'),
            live: document.getElementById('toast-container').getAttribute('aria-live'),
            label: document.getElementById('toast-container').getAttribute('aria-label'),
            nestedInLive: document.querySelectorAll('#toast-container[role="status"] [role="status"], #toast-container[role="status"] [role="alert"], #toast-container[aria-live] [role="alert"]').length,
            successRole: document.querySelector('#toast-container .toast-success') && document.querySelector('#toast-container .toast-success').getAttribute('role'),
            dangerRole: document.querySelector('#toast-container .toast-danger') && document.querySelector('#toast-container .toast-danger').getAttribute('role'),
        })""")
        self.assertEqual(st["role"], "region", "Toast wrapper should be a non-live labelled region, not a live status wrapping live toasts")
        self.assertIsNone(st["live"])
        self.assertTrue(st["label"])
        self.assertEqual(st["nestedInLive"], 0, "No live regions nested inside another live region")
        self.assertEqual(st["successRole"], "status")
        self.assertEqual(st["dangerRole"], "alert")


class ModesT04(OfflineFiles):
    def test_about_and_factory_dialogs_label_and_contrast_across_looks(self):
        def ratio(fg, bg):
            def lin(v):
                v = v / 255.0
                return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            def lum(s):
                nums = [float(x) for x in re.findall(r"[\d.]+", s)[:3]]
                return 0.2126 * lin(nums[0]) + 0.7152 * lin(nums[1]) + 0.0722 * lin(nums[2])
            a, b = lum(fg), lum(bg)
            return (max(a, b) + 0.05) / (min(a, b) + 0.05)

        for path in (MM_PATH, BB_PATH, MMR_PATH):
            for look in ("paper", "charcoal"):
                with self.subTest(path=path, look=look):
                    p = self.tab(hub=True)
                    p.evaluate(f"()=>localStorage.setItem('hub.prefs.v1', JSON.stringify({{schemaVersion:1, look:{json.dumps(look)}}}))")
                    p.goto(ORIGIN + path)
                    p.wait_for_selector("[data-omnevum-about]")
                    self.wait(p, "()=>document.documentElement.getAttribute('data-look')===" + json.dumps(look))
                    p.click("[data-omnevum-about]")
                    p.wait_for_selector("#omnAbout[open]")
                    about = p.evaluate("""()=>{
                        const b = document.querySelector('#omnAbout .omn-about-actions .danger');
                        const cs = getComputedStyle(b);
                        return {color: cs.color, bg: cs.backgroundColor};
                    }""")
                    r_a = ratio(about["color"], about["bg"])
                    self.assertGreaterEqual(r_a, 4.5, "About danger button text contrast %.2f:1 < 4.5 (%s %s)" % (r_a, path, look))
                    p.keyboard.press("Escape")
                    self.wait(p, "()=>!document.getElementById('omnAbout').open")

                    p.click("#factory-reset")
                    p.wait_for_selector("#omnFactoryReset[open]")
                    fac = p.evaluate("""()=>{
                        const d = document.getElementById('omnFactoryReset');
                        const i = document.getElementById('omnFactoryResetPhrase');
                        const e = d.querySelector('.omn-factory-err');
                        return {
                            labels: i.labels ? i.labels.length : 0,
                            labelFor: d.querySelector('label').getAttribute('for'),
                            errColor: getComputedStyle(e).color,
                            dlgBg: getComputedStyle(d).backgroundColor,
                        };
                    }""")
                    self.assertEqual(fac["labels"], 1, "Factory reset phrase input must have exactly 1 associated label: %r" % fac)
                    self.assertEqual(fac["labelFor"], "omnFactoryResetPhrase")
                    r_f = ratio(fac["errColor"], fac["dlgBg"])
                    self.assertGreaterEqual(r_f, 4.5, "Factory reset error text contrast %.2f:1 < 4.5 (%s %s)" % (r_f, path, look))
                    p.context.close()

    def test_mode_headers_are_banner_landmarks_and_one_contentinfo(self):
        for path in (BB_PATH, MMR_PATH):
            with self.subTest(path=path):
                p = self.tab(hub=True)
                p.goto(ORIGIN + path)
                self.wait(p, "()=>!!document.getElementById('back-to-hub') && !!document.querySelector('main')")
                lm = p.evaluate("""sel => ({
                    headerPh: document.querySelectorAll('header.ph').length,
                    h1InHeader: !!(document.querySelector('h1') && document.querySelector('h1').closest('header')),
                    h1InLm: !!document.querySelector('h1').closest(sel),
                    backInLm: !!document.getElementById('back-to-hub').closest(sel),
                    contentinfo: [...document.querySelectorAll('footer,[role="contentinfo"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                    backLabel: document.getElementById('back-to-hub').getAttribute('aria-label'),
                    backHref: document.getElementById('back-to-hub').href,
                })""", LM_SEL)
                self.assertEqual(lm["headerPh"], 1, "Mode header wrapper must be native <header class=ph>")
                self.assertTrue(lm["h1InHeader"] and lm["h1InLm"] and lm["backInLm"], "h1 and back link inside landmarks: %r" % lm)
                self.assertEqual(lm["contentinfo"], 1)
                self.assertEqual(lm["backLabel"], "Back to MusingMug")
                self.assertTrue(lm["backHref"].endswith("/apps/musingmug-journal/"), "Back link points to host mode parent: %s" % lm["backHref"])

    def test_breathebear_log_cap_copy_states_showing_latest_10(self):
        p = self.tab(hub=True)
        p.goto(ORIGIN + BB_PATH)
        p.evaluate("""() => {
            const mk = n => ({at: 1700000000000 + n * 60000, pattern: 'box', seconds: 60, done: true});
            const log = Array.from({length: 12}, (_, i) => mk(i + 1));
            localStorage.setItem('omn.apps.breathebear.v1', JSON.stringify({
                app: 'breathebear', schema: 1,
                settings: {pattern: 'box', custom: {in: 4, hold: 2, out: 6, hold2: 0}, minutes: 5, tone: false, buzz: false},
                log
            }));
        }""")
        p.reload()
        self.wait(p, "()=>document.querySelectorAll('#log li').length===10")
        total12 = p.inner_text("#total")
        self.assertIn("Showing latest 10", total12, "Summary must state only latest 10 are shown when 12 saved: %r" % total12)
        # Reduce to 3 and verify normal label unchanged
        p.evaluate("""()=>{
            const d = JSON.parse(localStorage.getItem('omn.apps.breathebear.v1'));
            d.log = d.log.slice(0, 3);
            localStorage.setItem('omn.apps.breathebear.v1', JSON.stringify(d));
        }""")
        p.reload()
        self.wait(p, "()=>document.querySelectorAll('#log li').length===3")
        self.assertIn("Latest first", p.inner_text("#total"))

    def test_memoir_record_and_show_buttons_label_contains_visible_text(self):
        p = self.tab(hub=True)
        p.goto(ORIGIN + MMR_PATH)
        self.wait(p, "()=>!!document.getElementById('addPerson')")
        p.fill("#newName", "Ada")
        p.click("#addPerson")
        self.wait(p, "()=>document.querySelectorAll('#questions, #tab-people').length>=1")

        def check_buttons(label, selector):
            arr = p.evaluate("""sel => [...document.querySelectorAll(sel)].filter(b => b.offsetParent !== null).map(b => ({
                text: b.textContent.trim(), aria: b.getAttribute('aria-label') || ''
            }))""", selector)
            self.assertGreater(len(arr), 0, "Expected visible buttons for %s" % label)
            for item in arr:
                self.assertTrue(item["text"], "Visible label non-empty for %s" % label)
                self.assertIn(item["text"].lower(), item["aria"].lower(),
                              "Label-in-name: aria-label %r must contain visible text %r (%s)" % (item["aria"], item["text"], label))

        p.evaluate("()=>document.querySelector('[data-tab=\"stories\"]').click()")
        self.wait(p, "()=>document.querySelectorAll('#questions [data-rec]').length>0")
        check_buttons("Stories record", "#questions [data-rec]")

        p.evaluate("()=>document.querySelector('[data-tab=\"daily\"]').click()")
        check_buttons("Daily record", '#tab-daily [data-rec="daily"]')

        p.evaluate("()=>document.querySelector('[data-tab=\"faces\"]').click()")
        p.fill("#faceName", "Sam")
        p.click("#addFace")
        self.wait(p, "()=>document.getElementById('msg').textContent==='Face added.'")
        check_buttons("Face record", "#faces [data-rec]")
        check_buttons("Face show large", '#faces button[id^="show-"]')
        # Context (person name) must still be in accessible name of Show large
        show_aria = p.evaluate("()=>document.querySelector('#faces button[id^=\"show-\"]').getAttribute('aria-label')")
        self.assertIn("Sam", show_aria, "Show large accessible name keeps person context")

    def test_memoir_delete_recording_focus_returns_to_control(self):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.add_init_script(FAKE_MEDIA)
        p.goto(ORIGIN + MMR_PATH)
        self.wait(p, "()=>!!document.getElementById('addPerson')")
        p.fill("#newName", "Ada")
        p.click("#addPerson")
        p.evaluate("()=>document.querySelector('[data-tab=\"stories\"]').click()")
        self.wait(p, "()=>document.querySelectorAll('#questions [data-rec]').length>0")

        # Record first interview answer with deterministic stub recorder
        p.evaluate("()=>{ document.querySelector('#questions [data-rec]').click(); }")
        self.wait(p, "()=>!!document.querySelector('#questions [data-rec]').textContent.includes('Stop recording')")
        p.evaluate("()=>{ document.querySelector('#questions [data-rec]').click(); }")
        self.wait(p, "()=>document.getElementById('msg').textContent==='Recording saved.'")
        self.wait(p, "()=>[...document.querySelectorAll('#questions button')].some(b=>b.textContent==='Delete recording')")

        # Delete recording -> focus must stay on a visible control, not BODY
        p.evaluate("""()=>{
            const b = [...document.querySelectorAll('#questions button')].find(b => b.textContent === 'Delete recording');
            b.focus(); b.click();
        }""")
        self.wait(p, "()=>![...document.querySelectorAll('#questions button')].some(b=>b.textContent==='Delete recording')")
        after_a = p.evaluate("""()=>({
            tag: document.activeElement.tagName,
            inStories: document.getElementById('tab-stories').contains(document.activeElement),
            visible: !!(document.activeElement && document.activeElement.getClientRects().length),
        })""")
        self.assertEqual(after_a["tag"], "BUTTON", "After deleting recording focus must be on a button, not BODY: %r" % after_a)
        self.assertTrue(after_a["inStories"] and after_a["visible"])

        # Faces: add face and record two voice notes, delete one -> focus still on visible control
        p.evaluate("()=>document.querySelector('[data-tab=\"faces\"]').click()")
        p.fill("#faceName", "Sam")
        p.click("#addFace")
        self.wait(p, "()=>document.getElementById('msg').textContent==='Face added.'")
        for _ in range(2):
            before_n = p.evaluate("()=>[...document.querySelectorAll('#faces button')].filter(b=>b.textContent==='Delete recording').length")
            p.evaluate("()=>{ const b = document.querySelector('#faces [data-rec^=\"face\"]'); b.click(); }")
            self.wait(p, "()=>document.querySelector('#faces [data-rec^=\"face\"]').textContent.includes('Stop recording')")
            p.evaluate("()=>{ const b = document.querySelector('#faces [data-rec^=\"face\"]'); b.click(); }")
            self.wait(p, f"()=>[...document.querySelectorAll('#faces button')].filter(b=>b.textContent==='Delete recording').length === {before_n + 1}")

        p.evaluate("""()=>{
            const b = [...document.querySelectorAll('#faces button')].find(b => b.textContent === 'Delete recording');
            b.focus(); b.click();
        }""")
        self.wait(p, "()=>[...document.querySelectorAll('#faces button')].filter(b=>b.textContent==='Delete recording').length===1")
        after_f = p.evaluate("""()=>({
            tag: document.activeElement.tagName,
            inFaces: document.getElementById('tab-faces').contains(document.activeElement),
            visible: !!(document.activeElement && document.activeElement.getClientRects().length),
        })""")
        self.assertEqual(after_f["tag"], "BUTTON", "After deleting face voice note focus must stay on a button: %r" % after_f)
        self.assertTrue(after_f["inFaces"] and after_f["visible"])


class T04CIWiringT04(OfflineFiles):
    def test_t04_converge_suites_and_module_wired_into_ci(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        for needle in (
            "test_musing_t04",
            "converge/tests/MusingMug/smoke_musingmug_p2.py",
            "converge/tests/MusingMug/test_p10_musingmug.py",
            "converge/tests/NoodleNudge/test_noodlenudge.py",
        ):
            self.assertIn(needle, wf, "T04 suite must be wired into deploy.yml CI: " + needle)
