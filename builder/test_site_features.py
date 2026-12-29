"""Home-page extras on the built site: holiday calendar files, reminder files, easier reading, action links,
the big screen and the ready-made starters. Synthetic data. Chromium only."""
import json
import re
from pathlib import Path

from builder.browser_harness import ORIGIN, SITE, OfflineFiles

HOLIDAYS = json.loads((Path(__file__).parent / "holidays.json").read_text("utf-8"))
NARROW = "()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth"
PREFS = "()=>JSON.parse(localStorage.getItem('hub.prefs.v1')||'{}')"


class SiteFeatures(OfflineFiles):
    def page(self, fragment="", width=390):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(ORIGIN + "/" + fragment)
        return page

    def text_of(self, page, action):
        with page.expect_download() as download:
            action()
        return download.value.suggested_filename, download.value.path().read_bytes().decode("utf-8")

    def pinned(self, *ids):
        page = self.page()
        page.evaluate("ids=>localStorage.setItem('hub.yours.v1',JSON.stringify({schemaVersion:1,pins:ids,recent:[]}))", list(ids))
        page.reload()
        return page

    def test_reorder_buttons_show_arrows_at_full_touch_size(self):
        page = self.pinned("dicedigest-board-game-guides", "drizzlediva-weather")
        moves = page.locator("#yoursRows li").first.locator(".yours-move")
        self.assertEqual(moves.all_inner_texts(), ["\u2191", "\u2193"])
        for box in (moves.nth(0).bounding_box(), moves.nth(1).bounding_box()):
            self.assertGreaterEqual(min(box["width"], box["height"]), 44)
        self.assertTrue(page.evaluate(NARROW))

    def test_one_pin_has_nothing_to_reorder(self):
        page = self.pinned("dicedigest-board-game-guides")
        self.assertEqual(page.locator("#yoursRows li").count(), 1)
        self.assertEqual(page.locator("#yoursRows .yours-move").count(), 0)

    def test_every_app_row_has_a_pin_as_tall_as_its_card(self):
        page = self.page("#apps")
        rows = page.evaluate("()=>[...document.querySelectorAll('#panel-apps .groups li.launch')].filter(l=>l.offsetParent).map(l=>{"
                             "const t=l.querySelector('.tile'),p=l.querySelector('button.pin');"
                             "return [t.dataset.id,Math.round(t.getBoundingClientRect().height),p&&Math.round(p.getBoundingClientRect().height),"
                             "getComputedStyle(t).boxShadow,p&&getComputedStyle(p).boxShadow]})")
        self.assertTrue(rows)
        for app, card, pin, card_shadow, pin_shadow in rows:
            with self.subTest(app=app):
                self.assertEqual(pin, card)
                self.assertEqual(pin_shadow, card_shadow)

    def test_a_pinned_row_and_its_pin_look_alike(self):
        page = self.pinned("dicedigest-board-game-guides")
        card, pin = page.evaluate("()=>['a.tile','button.pin'].map(q=>{const n=document.querySelector('#yoursRows '+q);"
                                  "return [Math.round(n.getBoundingClientRect().height),getComputedStyle(n).boxShadow]})")
        self.assertEqual(pin, card)

    def test_an_outside_app_can_be_pinned_and_still_opens_outside(self):
        page = self.page("#apps")
        page.locator('#panel-apps details[data-s="archive"] > summary').click()
        page.locator('#panel-apps button.pin[data-id="planepeeper-flight-map"]').click()
        link = page.locator('#yoursRows a.tile[data-id="planepeeper-flight-map"]')
        self.assertEqual(link.get_attribute("target"), "_blank")

    def test_today_has_one_rule_between_blocks(self):
        page = self.pinned("dicedigest-board-game-guides")
        rules = page.evaluate("()=>['#today','#yours'].map(q=>{const s=getComputedStyle(document.querySelector(q));return [s.borderTopWidth,s.borderBottomWidth]})")
        self.assertEqual([rules[0], rules[1][1]], [["0px", "0px"], "0px"])
        self.assertNotEqual(rules[1][0], "0px")

    def test_each_calendar_keeps_its_two_buttons_together(self):
        page = self.page("#settings")
        for cal in HOLIDAYS["calendars"]:
            with self.subTest(cal=cal["id"]):
                links = page.locator('#omnCalendars a[href$="/%s.ics"]' % cal["id"])
                self.assertEqual(links.nth(0).bounding_box()["y"], links.nth(1).bounding_box()["y"])

    def test_controls_on_other_pages_are_full_touch_size(self):
        cases = (("library/quizzes/camera-care-check/", ".item summary"), ("library/tables/canada-frost-dates/", ".item th button, .item td button"),
                 ("library/cook/", "#recipe-search"), ("library/promptpantry/", "button.tag, button.lnk"))
        for path, selector in cases:
            with self.subTest(path=path):
                page = self.page(path)
                page.locator(selector).first.wait_for()
                sizes = page.eval_on_selector_all(selector, "all=>all.filter(e=>e.checkVisibility()).map(e=>{const r=e.getBoundingClientRect();"
                                                  "return [Math.round(r.width),Math.round(r.height)]})")
                self.assertTrue(sizes)
                self.assertEqual([s for s in sizes if min(s) < 44], [])
                self.assertTrue(page.evaluate(NARROW))

    def test_holiday_files_hold_every_listed_day_with_its_source(self):
        for cal in HOLIDAYS["calendars"]:
            with self.subTest(cal=cal["id"]):
                raw = (SITE / "library" / "calendars" / (cal["id"] + ".ics")).read_bytes()
                self.assertTrue(raw.startswith(b"BEGIN:VCALENDAR\r\n") and raw.endswith(b"END:VCALENDAR\r\n"))
                self.assertTrue(all(len(line) <= 75 for line in raw.split(b"\r\n")))
                text = raw.decode("utf-8").replace("\r\n ", "")
                self.assertEqual(re.findall(r"DTSTART;VALUE=DATE:(\d{8})", text), [d.replace("-", "") for d, _ in cal["days"]])
                self.assertIn(cal["url"], text)

    def test_settings_offers_each_calendar_with_its_source(self):
        page = self.page("#settings")
        box = page.locator("#omnCalendars")
        for cal in HOLIDAYS["calendars"]:
            self.assertEqual(box.locator('a[href="./library/calendars/%s.ics"]' % cal["id"]).count(), 1)
            self.assertEqual(box.locator('a[href="webcal://shfqrkhn.github.io/library/calendars/%s.ics"]' % cal["id"]).count(), 1)
            self.assertGreaterEqual(box.locator('a[href="%s"]' % cal["url"]).count(), 1)
        self.assertTrue(page.evaluate(NARROW))

    def test_reminder_file_carries_an_alarm(self):
        page = self.page("#settings")
        page.locator("#remindForm button").click()
        self.assertIn("Fill in", page.locator("#remindNote").inner_text())
        page.fill("#remindWhat", "Water the plants, please")
        page.fill("#remindDate", "2027-03-04")
        page.fill("#remindAt", "08:30")
        page.select_option("#remindBefore", "10")
        page.select_option("#remindRepeat", "WEEKLY")
        name, text = self.text_of(page, lambda: page.locator("#remindForm button").click())
        self.assertEqual(name, "reminder-2027-03-04.ics")
        for part in ("BEGIN:VALARM", "TRIGGER:-PT10M", "RRULE:FREQ=WEEKLY", "DTSTART:20270304T083000", "SUMMARY:Water the plants\\, please"):
            self.assertIn(part, text)

    def test_easier_reading_applies_on_hub_app_and_group_pages_and_is_remembered(self):
        page = self.page("#settings")
        page.evaluate("()=>localStorage.setItem('hub.prefs.v1',JSON.stringify({schemaVersion:1,kept:'x'}))")
        size = "()=>parseFloat(getComputedStyle(document.documentElement).fontSize)"
        before = page.evaluate(size)
        page.check("#easyOn")
        self.assertEqual(page.evaluate(PREFS)["easy"], True)
        self.assertEqual(page.evaluate(PREFS)["kept"], "x")
        self.assertGreater(page.evaluate(size), before * 1.1)
        self.assertTrue(page.evaluate(NARROW))
        apps = sorted(p.parent.name for p in (SITE / "apps").glob("*/index.html"))
        groups = sorted(p.parent.name for p in (SITE / "library").glob("*/index.html"))
        for path in ["apps/" + apps[0] + "/", "apps/" + apps[-1] + "/", "library/"] + ["library/" + g + "/" for g in groups[:1]]:
            with self.subTest(path=path):
                page.goto(ORIGIN + "/" + path)
                self.wait(page, "()=>document.documentElement.hasAttribute('data-easy')")
        page.set_viewport_size({"width": 360, "height": 740})
        for path in ("apps/flexxfiles-workout-log/", "apps/stashsensei-budget/"):
            with self.subTest("button captions fit", path=path):
                page.goto(ORIGIN + "/" + path)
                self.wait(page, "()=>!!document.querySelector('.ib[data-omn-cap]')")
                # fonts differ by system, so the captions must also fit in a wide one
                page.add_style_tag(content="html[data-easy][data-easy] button.ib[data-omn-cap]{font-family:Verdana,'DejaVu Sans',sans-serif!important;letter-spacing:.1em!important}")
                cut = page.evaluate("()=>[...document.querySelectorAll('.ib[data-omn-cap]')].filter(b=>b.offsetParent&&b.scrollWidth>b.clientWidth+2).map(b=>b.dataset.omnCap)")
                self.assertEqual(cut, [])
                self.assertTrue(page.evaluate(NARROW))
        page.goto(ORIGIN + "/#settings")
        self.assertTrue(page.is_checked("#easyOn"))
        page.uncheck("#easyOn")
        self.assertFalse(page.evaluate("()=>document.documentElement.hasAttribute('data-easy')"))

    def test_action_links_fill_in_but_never_act(self):
        page = self.tab(hub=True)
        downloads = []
        page.on("download", lambda d: downloads.append(d))
        page.goto(ORIGIN + "/#do=remind&title=Call%20%3Cb%3E&date=2027-01-02&time=09:00&before=60&repeat=nonsense")
        self.wait(page, "()=>!document.getElementById('panel-settings').hidden")
        self.assertEqual(page.input_value("#remindWhat"), "Call <b>")
        self.assertEqual(page.input_value("#remindDate"), "2027-01-02")
        self.assertEqual(page.input_value("#remindBefore"), "60")
        self.assertEqual(page.input_value("#remindRepeat"), "")
        page.evaluate("location.hash='do=find&q=weather'")
        self.wait(page, "()=>!document.getElementById('panel-apps').hidden")
        self.assertEqual(page.input_value("#appFilter"), "weather")
        page.evaluate("location.hash='do=easy'")
        self.wait(page, "()=>!document.getElementById('panel-settings').hidden")
        self.assertFalse(page.is_checked("#easyOn"))
        page.evaluate("location.hash='do=try'")
        self.wait(page, "()=>document.getElementById('omnTray').open&&!document.getElementById('panel-apps').hidden")
        self.assertEqual(downloads, [])

    def test_action_links_and_word_matching_are_named_on_screen(self):
        self.assertIn("Action Antelope", self.page("#settings").inner_text("#omnActions"))
        self.assertIn("Synonym Sniffer", self.page("library/").inner_text("main"))

    def test_llms_txt_lists_the_action_links_and_calendars(self):
        text = (SITE / "llms.txt").read_text("utf-8")
        for part in ("## Action links", "/#do=remind&", "## Holiday calendars", "/library/calendars/scotland.ics"):
            self.assertIn(part, text)

    def test_big_screen_shows_only_what_is_switched_on(self):
        page = self.page("#settings")
        self.assertEqual(page.locator("#omnWall input:checked").count(), 0)
        page.click("#wallOpen")
        self.assertIn("Nothing is switched on", page.locator("#wallBoard p").first.get_attribute("aria-label"))
        page.click("#wallClose")
        page.check('[data-wall="facts"]')
        page.select_option("#wallHoliday", "france")
        page.click("#wallOpen")
        said = page.eval_on_selector_all("#wallBoard p", "all=>all.map(e=>e.getAttribute('aria-label'))")
        self.assertEqual(len(said), 2, said)
        self.assertRegex(said[0], r"^Day \d+ of 36[56], week \d+, \d+ days left$")
        self.assertRegex(said[1], r"(Next holiday|Today): .*\(Etalab, calendrier\.api\.gouv\.fr\)$")
        self.assertTrue(page.evaluate("()=>{const d=document.getElementById('wallDlg');return d.scrollWidth<=d.clientWidth}"))
        page.keyboard.press("Escape")
        self.assertFalse(page.evaluate("()=>document.getElementById('wallDlg').open"))
        self.assertEqual(page.evaluate(PREFS)["wall"], {"holiday": "france", "time": False, "date": False, "facts": True, "history": False, "quote": False})

    def test_big_screen_shows_that_days_history_only_when_asked(self):
        asked = []
        page = self.page("#settings")
        page.on("request", lambda r: "/onthisday/" in r.url and asked.append(r.url))
        page.click("#wallOpen")
        page.click("#wallClose")
        self.assertEqual(asked, [])
        page.check('[data-wall="history"]')
        page.clock.set_fixed_time("2026-07-20T12:00:00")
        page.click("#wallOpen")
        self.wait(page, "()=>[...document.querySelectorAll('#wallBoard p')].some(p=>/Wikipedia, CC BY-SA 4.0/.test(p.getAttribute('aria-label')))")
        said = page.eval_on_selector_all("#wallBoard p", "all=>all.map(e=>e.getAttribute('aria-label'))")
        self.assertRegex(said[0], r"^\d{3,4}: .+")
        self.assertIn("Wikipedia, CC BY-SA 4.0", said[-1])
        self.assertEqual(len(asked), 1, asked)
        self.assertTrue(asked[0].startswith(ORIGIN) and asked[0].endswith("/library/onthisday/07.json"), asked)
        self.assertTrue(page.evaluate("()=>{const d=document.getElementById('wallDlg');return d.scrollWidth<=d.clientWidth}"))

    def test_history_data_covers_every_day_and_skips_grim_entries(self):
        grim = re.compile(r"(?i)\b(massacre|killed|killing|kills|murder\w*|assassinat\w*|bomb\w*|attacks?|shooting|execut\w*|died|dead|deaths?|war|genocide|crash\w*|disaster)\b")
        days = 0
        for month in range(1, 13):
            data = json.loads((SITE / "library" / "onthisday" / ("%02d.json" % month)).read_text("utf-8"))
            for day, events in data.items():
                days += 1
                self.assertTrue(1 <= len(events) <= 3, (month, day))
                for year, words in events:
                    self.assertIsNone(grim.search(words), words)
                    self.assertLessEqual(len(words), 160)
        self.assertEqual(days, 366)

    def test_big_screen_ignores_bad_saved_choices(self):
        page = self.page("#settings")
        page.evaluate("()=>localStorage.setItem('hub.prefs.v1',JSON.stringify({wall:{time:'yes',holiday:'<img>'}}))")
        page.reload()
        self.assertEqual(page.locator("#omnWall input:checked").count(), 0)
        self.assertEqual(page.input_value("#wallHoliday"), "")

    def test_starters_edit_show_download_and_save_nothing(self):
        page = self.page("#apps")
        # The platform's own migration marker may appear at any time; nothing else may.
        keys = "()=>Object.keys(localStorage).filter(k=>k!=='omnevum.vault.migrated.v1').sort()"
        stored = page.evaluate(keys)
        page.click("#omnTray summary")
        page.get_by_role("button", name="Try it: Three-slide talk").click()
        self.assertIn("My topic", page.locator("#trayOut").inner_text())
        page.click("#trayNext")
        self.assertIn("The main point", page.locator("#trayOut").inner_text())
        page.fill("#trayText", "<img src=x onerror=alert(1)>")
        self.assertEqual(page.locator("#trayOut img").count(), 0)
        name, text = self.text_of(page, lambda: page.click("#traySave"))
        self.assertEqual((name, text), ("talk.txt", "<img src=x onerror=alert(1)>"))
        self.assertTrue(page.evaluate(NARROW))
        page.click("#trayClose")
        page.get_by_role("button", name="Try it: Timeline").click()
        self.assertEqual(page.locator("#trayOut li").count(), 4)
        page.click("#trayClose")
        self.assertEqual(page.evaluate(keys), stored)

    def test_body_atlas_starter_names_parts_by_region(self):
        page = self.page("#apps")
        page.click("#omnTray summary")
        page.get_by_role("button", name="Try it: Body atlas").click()
        shown = page.locator("#trayOut").inner_text()
        for word in ("Skull", "Femur", "Biceps", "Liver"):
            self.assertIn(word, shown)
        self.assertIn("not medical advice", page.locator("#trayHint").inner_text())
        self.assertTrue(page.evaluate(NARROW))

    def test_search_finds_a_page_by_a_related_word(self):
        page = self.page("#apps")
        found = page.evaluate("""async()=>{
          const s=document.createElement('script');s.src='/library/search.js';
          await new Promise((ok,no)=>{s.onload=ok;s.onerror=no;document.head.appendChild(s)});
          const entries=[['Fitness log','a'],['Poetry','b']].map(([title,href])=>OmnevumSearch.prepare({title,href,type:'apps',subjects:[]}));
          return OmnevumSearch.find(entries,'gym',{}).shown.map(e=>e.title)}""")
        self.assertEqual(found, ["Fitness log"])
