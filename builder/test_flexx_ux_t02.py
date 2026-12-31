"""FlexxFiles host + SquatSquirrel mode T02 UX/a11y/autonomy oracles on the built site (Chromium, offline route harness).

Synthetic data only; Open Food Facts requests are intercepted in-test and counted. All assertions describe
user journeys and accessibility contracts on the built pages served by builder.browser_harness.OfflineFiles.
"""
import datetime
import re
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles

HOST = "/apps/flexxfiles-workout-log/"
MODE = "/apps/flexxfiles-workout-log/squatsquirrel/"


def strong_csv(n=120):
    lines = ["Date,Workout Name,Exercise Name,Set Order,Weight,Reps,Notes,RPE"]
    base = datetime.date(2026, 1, 1)
    for i in range(n):
        d = (base + datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        lines.append("%s 09:00:00,Synthetic %d,Squat,1,60,5,,8" % (d, i))
        lines.append("%s 09:00:00,Synthetic %d,Squat,2,60,5,,8" % (d, i))
    return ("\n".join(lines) + "\n").encode("utf-8")


class FlexxHostUx(OfflineFiles):
    def page(self, fragment=""):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 1280, "height": 900})
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + HOST + fragment)
        self.wait(p, "()=>document.body.classList.contains('ready')")
        return p

    def test_imported_history_more_paginates_without_collapsing(self):
        p = self.page()
        p.evaluate("()=>navTo('data')")
        p.select_option("#csv-unit", "kg")
        p.locator("#lift-csv").set_input_files(
            {"name": "strong120.csv", "mimeType": "text/csv", "buffer": strong_csv(120)})
        p.wait_for_selector("#modal.show")
        if p.is_visible('[data-action="lift-map-go"]'):
            p.click('[data-action="lift-map-go"]')
            p.wait_for_selector('[data-action="confirm-yes"]')
        p.click('[data-action="confirm-yes"]')
        self.wait(p, "()=>!document.getElementById('view-log').classList.contains('hidden')")

        counts = [p.evaluate("""()=>{
            const s = [...document.querySelectorAll('#view-log section.card')]
                .find(x => (x.querySelector('h2')||{}).textContent === 'Imported lift history');
            return s ? s.querySelectorAll('details.log-item').length : -1;
        }""")]
        for _ in range(2):
            p.evaluate("""()=>{
                const s = [...document.querySelectorAll('#view-log section.card')]
                    .find(x => (x.querySelector('h2')||{}).textContent === 'Imported lift history');
                const b = s && s.querySelector('[data-action="log-more"],[data-action="import-log-more"]');
                if (!b) throw new Error('imported More button missing');
                b.click();
            }""")
            p.wait_for_timeout(120)
            counts.append(p.evaluate("""()=>{
                const s = [...document.querySelectorAll('#view-log section.card')]
                    .find(x => (x.querySelector('h2')||{}).textContent === 'Imported lift history');
                return s ? s.querySelectorAll('details.log-item').length : -1;
            }"""))
        self.assertEqual(counts, [50, 100, 120],
                         "Imported pagination must grow 50 -> 100 -> 120, never collapse on click: %r" % counts)
        btn_left = p.evaluate("""()=>{
            const s = [...document.querySelectorAll('#view-log section.card')]
                .find(x => (x.querySelector('h2')||{}).textContent === 'Imported lift history');
            return !!(s && s.querySelector('[data-action="log-more"],[data-action="import-log-more"]'));
        }""")
        self.assertFalse(btn_left, "More button must disappear once all 120 imported rows are shown")

    def test_modal_focus_trap_covers_summary_and_outside_focus(self):
        p = self.page()
        p.locator("button[data-action='show-help']:visible").first.click()
        p.wait_for_selector("#modal.show")
        p.wait_for_timeout(120)
        p.evaluate("()=>document.querySelector('#modal summary').focus()")
        p.keyboard.press("Shift+Tab")
        inside_after_shift = p.evaluate("()=>document.getElementById('modal').contains(document.activeElement)")
        self.assertTrue(inside_after_shift, "Shift+Tab from summary must stay inside modal")

        # Programmatic focus landing outside modal (screen reader/AT or script) must re-enter on Tab.
        p.evaluate("()=>document.querySelector('.nav button').focus()")
        p.keyboard.press("Tab")
        inside_after_tab = p.evaluate("()=>document.getElementById('modal').contains(document.activeElement)")
        self.assertTrue(inside_after_tab, "Tab when focus is outside modal must bring focus back inside modal")

    def test_confirm_modal_initial_focus_is_cancel(self):
        p = self.page()
        p.evaluate("()=>confirmModal('Discard current draft?', 'All entries in progress are removed.', function(){})")
        p.wait_for_selector("#modal.show")
        p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        p.wait_for_timeout(80)
        action = p.evaluate("()=>document.activeElement && document.activeElement.getAttribute('data-action')")
        self.assertEqual(action, "close-modal", "Destructive confirm must initially focus Cancel, not Confirm")
        p.keyboard.press("Escape")
        p.evaluate("()=>confirmModal('Reset app data?', 'Erases all data.', function(){}, 'RESET')")
        p.wait_for_selector("#modal.show")
        p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        p.wait_for_timeout(80)
        word_focus = p.evaluate("()=>document.activeElement && document.activeElement.id")
        self.assertEqual(word_focus, "confirm-word", "Typed-word confirm must keep initial focus on the word input (no extra tap to type)")

    def test_toggle_clock_label_in_name_matches_visible_text(self):
        p = self.page()
        p.click('button[data-action="start-workout"]')
        p.wait_for_selector('button[data-action="toggle-clock"]')
        for phase in ("initial", "after-updateWorkoutClocks"):
            if phase == "after-updateWorkoutClocks":
                p.evaluate("()=>updateWorkoutClocks()")
            st = p.evaluate("""()=>{
                const b = document.querySelector('button[data-action="toggle-clock"]');
                return {text: b.textContent.replace(/\\s+/g,' ').trim().toLowerCase(),
                        aria: (b.getAttribute('aria-label')||'').replace(/\\s+/g,' ').trim().toLowerCase()};
            }""")
            self.assertTrue(st["text"] and st["text"] in st["aria"],
                            "Label in name (%s): visible %r must be inside accessible name %r" % (phase, st["text"], st["aria"]))

    def test_calendar_links_label_in_name_and_host_landmarks(self):
        p = self.page("#log")
        links = p.evaluate("""()=>[...document.querySelectorAll('#view-log a[href^="#log/"]')].map(a=>({
            text: a.textContent.replace(/\\s+/g,' ').trim(), aria: a.getAttribute('aria-label') || ''}))""")
        self.assertGreaterEqual(len(links), 30)
        for l in links:
            txt, aria = l["text"], l["aria"]
            if txt.lower().startswith("prev"):
                self.assertRegex(aria.lower(), r"\bprev\b", "Prev link accessible name must keep visible token: %r" % l)
            elif txt.lower().startswith("next"):
                self.assertRegex(aria.lower(), r"\bnext\b", "Next link accessible name must keep visible token: %r" % l)
            elif txt.isdigit():
                self.assertRegex(aria, r"(?<!\d)" + txt + r"(?!\d)",
                                 "Day link %r must contain day number token %s in accessible name: %r" % (txt, txt, aria))
        lm = p.evaluate("""()=>{
            const lmSel = 'header,main,nav,footer,aside,[role="banner"],[role="main"],[role="navigation"],[role="region"],[role="contentinfo"]';
            return {
                h1InLandmark: !!document.querySelector('h1').closest(lmSel),
                backInLandmark: !!document.getElementById('back-to-hub').closest(lmSel),
                bannerCount: [...document.querySelectorAll('header,[role="banner"]')]
                    .filter(e => !e.closest('main,article,section,aside,nav,[role="banner"]') || e.getAttribute('role') === 'banner').length,
                contentinfoCount: [...document.querySelectorAll('footer,[role="contentinfo"]')]
                    .filter(e => !['group','none'].includes(e.getAttribute('role'))).length,
            };
        }""")
        self.assertTrue(lm["h1InLandmark"] and lm["backInLandmark"], "header title and home link must sit inside landmarks: %r" % lm)
        self.assertEqual(lm["bannerCount"], 1, "document must have exactly one banner landmark: %r" % lm)
        self.assertEqual(lm["contentinfoCount"], 1, "document must have exactly one contentinfo landmark: %r" % lm)


class SquatSquirrelModeUx(OfflineFiles):
    def page(self, fragment=""):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 844})
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + MODE + fragment)
        self.wait(p, "()=>!!document.getElementById('mealAdd') && typeof OmnevumResume === 'object'")
        return p

    def test_recall_fills_empty_fields_but_never_overwrites_typed_values(self):
        p = self.page()
        p.click('button[data-tab="food"]')
        p.fill("#barcode", "12345678")
        p.fill("#mealName", "Oat bar")
        p.fill("#kcal", "190")
        p.fill("#protein", "4")
        p.click("#mealAdd")

        # User typed custom name/macros first, barcode second: must not be overwritten.
        p.fill("#mealName", "My custom recipe")
        p.fill("#kcal", "555")
        p.fill("#protein", "30")
        p.fill("#barcode", "12345678")
        vals = [p.input_value("#" + i) for i in ("mealName", "kcal", "protein")]
        self.assertEqual(vals, ["My custom recipe", "555", "30"],
                         "Recall must never clobber fields the user already filled: %r" % vals)

        # Fields left empty still auto-fill from own earlier entry (existing behavior preserved).
        for i in ("mealName", "kcal", "protein", "barcode"):
            p.fill("#" + i, "")
        p.fill("#barcode", "12345678")
        vals2 = [p.input_value("#" + i) for i in ("mealName", "kcal", "protein")]
        self.assertEqual(vals2, ["Oat bar", "190", "4"])

    def test_barcode_fetch_copy_is_truthful(self):
        p = self.page()
        calls = []

        def off_answer(route):
            calls.append(route.request.url)
            route.fulfill(status=200, content_type="application/json",
                          body='{"status":1,"product":{"product_name":"Synthetic Bar","brands":"Acme","nutriments":{"energy-kcal_100g":200}}}')

        p.route("https://world.openfoodfacts.org/**", off_answer)
        p.click('button[data-tab="food"]')
        note = p.evaluate("()=>document.getElementById('offFound').nextElementSibling.textContent")
        self.assertNotIn("fetches nothing", note, "Copy must not deny in-page fetch that the button performs: %r" % note)
        self.assertIn("Look it up here", note)
        p.fill("#barcode", "12345678")
        p.wait_for_timeout(150)
        self.assertEqual(calls, [], "No Open Food Facts request before tapping lookup")
        p.click("#offAsk")
        self.wait(p, "()=>document.getElementById('offFound').textContent.includes('Synthetic Bar')")
        self.assertEqual(len(calls), 1)

    def test_active_tab_survives_reload_and_hash_deeplinks(self):
        p = self.page("#food")
        self.assertFalse(p.evaluate("()=>document.getElementById('tab-food').hidden"), "#food must open Food tab directly")
        self.assertTrue(p.evaluate("()=>document.getElementById('tab-run').hidden"))

        p.click('button[data-tab="health"]')
        self.assertEqual(p.evaluate("()=>location.hash"), "#health")
        p.reload()
        self.wait(p, "()=>!document.getElementById('tab-health').hidden")
        self.assertFalse(p.evaluate("()=>document.getElementById('tab-food').hidden === false"))

        p.click('button[data-tab="food"]')
        self.assertEqual(p.evaluate("()=>location.hash"), "#food")
        p.reload()
        self.wait(p, "()=>!document.getElementById('tab-food').hidden")
        self.assertTrue(p.evaluate("()=>document.getElementById('tab-run').hidden"),
                        "Reload on Food tab must keep Food tab selected")

        p.click('button[data-tab="run"]')
        self.assertEqual(p.evaluate("()=>location.hash"), "")
        p.reload()
        self.wait(p, "()=>!document.getElementById('tab-run').hidden")
        self.assertTrue(p.evaluate("()=>document.getElementById('tab-food').hidden"))

    def test_remove_meal_and_health_keeps_keyboard_focus(self):
        p = self.page()
        p.click('button[data-tab="food"]')
        for name in ("Meal one", "Meal two"):
            p.fill("#mealName", name)
            p.click("#mealAdd")
        p.locator("#meals li > button").first.focus()
        p.keyboard.press("Enter")
        self.wait(p, "()=>document.querySelectorAll('#meals li').length===1")
        self.assertTrue(p.evaluate("()=>document.getElementById('meals').contains(document.activeElement)"),
                        "After removing one of two meals focus must stay on a meal row control, not body")
        p.locator("#meals li > button").first.focus()
        p.keyboard.press("Enter")
        self.wait(p, "()=>document.querySelectorAll('#meals li').length===0")
        self.assertEqual(p.evaluate("()=>document.activeElement.id"), "mealName",
                         "After removing last meal focus must land on visible meal name input")

        p.click('button[data-tab="health"]')
        for val in ("70", "71"):
            p.fill("#hName", "Weight")
            p.fill("#hValue", val)
            p.click("#hAdd")
        p.locator("#entries li > button").first.focus()
        p.keyboard.press("Enter")
        self.wait(p, "()=>document.querySelectorAll('#entries li').length===1")
        self.assertTrue(p.evaluate("()=>document.getElementById('entries').contains(document.activeElement)"),
                        "After removing one health entry focus must stay inside entries list")
        p.locator("#entries li > button").first.focus()
        p.keyboard.press("Enter")
        self.wait(p, "()=>document.querySelectorAll('#entries li').length===0")
        self.assertEqual(p.evaluate("()=>document.activeElement.id"), "hName")

    def test_mode_header_is_banner_landmark_and_back_targets_host(self):
        p = self.page()
        st = p.evaluate("""()=>({
            h1InHeader: !!document.querySelector('h1').closest('header,[role="banner"]'),
            backInHeader: !!document.getElementById('back-to-hub').closest('header,[role="banner"]'),
            backAbs: document.getElementById('back-to-hub').href,
            backLabel: document.getElementById('back-to-hub').getAttribute('aria-label'),
        })""")
        self.assertTrue(st["h1InHeader"] and st["backInHeader"], "mode header must be a banner landmark: %r" % st)
        self.assertTrue(st["backAbs"].endswith("/apps/flexxfiles-workout-log/"), "Back must target host FlexxFiles: %r" % st)
        self.assertEqual(st["backLabel"], "Back to FlexxFiles")


if __name__ == "__main__":
    unittest.main()
