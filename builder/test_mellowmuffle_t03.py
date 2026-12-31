"""MellowMuffle Radio host + CastCrumbs Atlas and RetroReindeer modes T03 oracles on built site.

Chromium, OfflineFiles route harness (all non-hub external URLs aborted except explicit in-test Radio Browser
JSON fixtures). Synthetic data only; never contacts Radio Browser, Wikimedia or stream hosts.
"""
import json
import re
import unittest
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
MM_PATH = "/apps/mellowmuffle-radio/"
CC_PATH = "/apps/mellowmuffle-radio/castcrumbs/"
RR_PATH = "/apps/mellowmuffle-radio/retroreindeer/"

STATIONS = [
    {
        "stationuuid": "00000000-0000-4000-8000-%012d" % (i + 1),
        "name": "Synth Station %d" % i,
        "url_resolved": "https://streams.example.test/s%d.mp3" % i,
        "url": "https://streams.example.test/s%d.mp3" % i,
        "homepage": "",
        "tags": "lofi,jazz",
        "countrycode": "DE",
        "language": "english",
        "codec": "MP3",
        "bitrate": 128,
        "hls": 0,
        "votes": 100 - i,
        "clickcount": 50 - i,
    }
    for i in range(6)
]

LM_SELECTOR = ('header,main,nav,footer,aside,[role="banner"],[role="main"],[role="navigation"],'
               '[role="region"],[role="contentinfo"]')


class T03Base(OfflineFiles):
    def mock_directory(self, page):
        def handler(route):
            u = route.request.url
            if "radio-browser.info/json/stations/" in u:
                return route.fulfill(status=200, content_type="application/json", body=json.dumps(STATIONS))
            if "radio-browser.info/json/servers" in u or "all.api.radio-browser.info" in u:
                return route.fulfill(status=200, content_type="application/json",
                                     body='[{"name":"de1.api.radio-browser.info"}]')
            return route.fulfill(status=200, content_type="application/json", body='{"ok":true}')

        page.route(re.compile(r"https://[^/]*radio-browser\.info/.*"), handler)


class MellowMuffleHostT03(T03Base):
    def page(self, fragment="", reduced=False):
        p = self.tab(hub=True)
        self.mock_directory(p)
        if reduced:
            p.emulate_media(reduced_motion="reduce")
        p.on("dialog", lambda d: d.accept())
        p.goto(ORIGIN + MM_PATH + fragment)
        self.wait(p, "()=>document.documentElement.dataset.ready==='1'")
        return p

    def test_focus_chime_plays_under_reduced_motion_and_ink_look(self):
        for label, reduced, ink in (("reduced-motion", True, False), ("ink-look", False, True)):
            with self.subTest(mode=label):
                p = self.page(reduced=reduced)
                if ink:
                    p.evaluate("()=>localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:'ink'}))")
                p.evaluate("""async ()=>{
                    const s = window.MellowMuffle.state();
                    s.settings.chime = true;
                    await window.MellowMuffle.writeStore('state', s);
                    await window.MellowMuffle.writeStore('timers', {
                        focus: {startedAt: Date.now() - 59500, work: 1, brk: 1, sessions: 1, chime: true},
                        sleep: null
                    });
                }""")
                p.reload()
                self.wait(p, "()=>document.documentElement.dataset.ready==='1'")
                self.wait(p, "()=>document.getElementById('focus-msg').textContent.includes('Finished')")
                chimes = p.evaluate("()=>window.MellowMuffle.chimes()")
                self.assertGreaterEqual(chimes, 1,
                                        "User-enabled audio chime must sound at timer end under %s (chimes=%s)" % (label, chimes))

    def test_favorites_details_button_shows_info_and_aria_state(self):
        p = self.page()
        self.wait(p, "()=>document.querySelectorAll('#focus-list button[aria-label^=\"Save \"]').length>0")
        p.locator('#focus-list button[aria-label^="Save "]').first.click()
        self.wait(p, "()=>window.MellowMuffle.state().favorites.length===1")
        p.evaluate("()=>{location.hash='#library'}")
        self.wait(p, "()=>!document.getElementById('tab-library').hidden && document.querySelectorAll('#fav-list button[aria-label^=\"Details for\"]').length===1")
        st = p.evaluate("""()=>{
            const b = document.querySelector('#fav-list button[aria-label^="Details for"]');
            b.click();
            return {
                listText: document.getElementById('fav-list').innerText,
                expanded: b.getAttribute('aria-expanded'),
            };
        }""")
        self.assertIn("Codec:", st["listText"], "Details button on favorite must display codec/bitrate info in DOM")
        self.assertEqual(st["expanded"], "true")
        p.evaluate("()=>{document.querySelector('#fav-list button[aria-label^=\"Details for\"]').click()}")
        st2 = p.evaluate("""()=>({
            expanded: document.querySelector('#fav-list button[aria-label^="Details for"]').getAttribute('aria-expanded'),
            anyVisibleCodec: [...document.querySelectorAll('#fav-list p')].some(p=>!p.hidden && p.textContent.includes('Codec:')),
        })""")
        self.assertEqual(st2["expanded"], "false")
        self.assertFalse(st2["anyVisibleCodec"])

    def test_save_and_remove_keep_keyboard_focus(self):
        p = self.page()
        self.wait(p, "()=>document.querySelectorAll('#focus-list button[aria-label^=\"Save \"]').length>0")
        p.locator('#focus-list button[aria-label^="Save "]').first.click()
        self.wait(p, "()=>window.MellowMuffle.state().favorites.length===1")
        p.wait_for_timeout(150)
        after_save = p.evaluate("""()=>({
            tag: document.activeElement.tagName,
            inFocusList: document.getElementById('focus-list').contains(document.activeElement),
        })""")
        self.assertTrue(after_save["inFocusList"] and after_save["tag"] == "BUTTON",
                        "Focus must stay on Save/Saved button in list after toggling favorite: %r" % after_save)

        # Add a second favorite, then remove first from Favorites -> focus stays in list on a control.
        p.evaluate("()=>{location.hash='#focus'}")
        self.wait(p, "()=>!document.getElementById('tab-focus').hidden")
        p.locator('#focus-list button[aria-label^="Save "]').nth(1).click()
        self.wait(p, "()=>window.MellowMuffle.state().favorites.length===2")
        p.evaluate("()=>{location.hash='#library'}")
        self.wait(p, "()=>document.querySelectorAll('#fav-list button[aria-label^=\"Remove \"]').length===2")
        p.evaluate("()=>{const b=document.querySelectorAll('#fav-list button[aria-label^=\"Remove \"]')[0]; b.focus(); b.click()}")
        self.wait(p, "()=>window.MellowMuffle.state().favorites.length===1")
        after_rm = p.evaluate("""()=>({
            tag: document.activeElement.tagName,
            inFav: document.getElementById('fav-list').contains(document.activeElement),
        })""")
        self.assertTrue(after_rm["inFav"] and after_rm["tag"] == "BUTTON",
                        "After removing a favorite focus must stay on a favorite row button: %r" % after_rm)

        # Custom stream removal (confirm dialog) with last custom -> focus on visible section heading/control, not body.
        p.evaluate("""async ()=>{
            const s = window.MellowMuffle.state();
            s.customStations.push({id:'c1', name:'Custom 1', url:'https://streams.example.test/custom.mp3'});
            await window.MellowMuffle.writeStore('state', s);
        }""")
        p.reload()
        self.wait(p, "()=>document.documentElement.dataset.ready==='1'")
        p.evaluate("()=>{location.hash='#library'}")
        self.wait(p, "()=>document.querySelectorAll('#custom-list button[aria-label^=\"Remove \"]').length===1")
        p.evaluate("()=>{const b=document.querySelector('#custom-list button[aria-label^=\"Remove \"]'); b.focus(); b.click()}")
        self.wait(p, "()=>document.getElementById('dlg-confirm').open")
        p.click("#confirm-ok")
        self.wait(p, "()=>window.MellowMuffle.state().customStations.length===0")
        after_c = p.evaluate("""()=>({tag: document.activeElement.tagName, id: document.activeElement.id,
                                      inCustom: document.getElementById('custom-list').contains(document.activeElement),
                                      visible: !!(document.activeElement && document.activeElement.getClientRects().length)})""")
        self.assertTrue(after_c["visible"] and (after_c["inCustom"] or after_c["id"] in ("s-my-streams", "h-library")),
                        "After removing last custom stream focus must land on a visible library control, not body: %r" % after_c)


class CastCrumbsT03(T03Base):
    def page(self, route="#/watch"):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 1280, "height": 900})
        p.goto(ORIGIN + CC_PATH + route)
        self.wait(p, "()=>document.querySelectorAll('#main h2, #main input, #main select, #main button').length>0")
        self.wait(p, "()=>document.getElementById('main').innerText.indexOf('Loading episodes')<0")
        return p

    def test_movie_filter_sorts_by_rank_and_keeps_select_and_pager_focus(self):
        p = self.page()
        self.wait(p, "()=>document.querySelectorAll('#grid .card button.face').length>0")
        st = p.evaluate("""()=>{
            const s = document.getElementById('kind');
            s.focus(); s.value = 'movie';
            s.dispatchEvent(new Event('change', {bubbles:true}));
            const ranks = [...document.querySelectorAll('#grid .card .muted')].slice(0, 15).map(e => {
                const m = e.textContent.match(/#(\\d+)/); return m ? +m[1] : null;
            });
            return {activeId: document.activeElement.id, ranks};
        }""")
        self.assertEqual(st["activeId"], "kind", "Type select must retain focus after filter render")
        ranks = [r for r in st["ranks"] if r is not None]
        self.assertGreaterEqual(len(ranks), 10)
        self.assertEqual(ranks, sorted(ranks), "Movies filter must be ordered by rank ascending: %r" % ranks)

        p.evaluate("()=>{const s=document.getElementById('kind'); s.value='all'; s.dispatchEvent(new Event('change',{bubbles:true}))}")
        self.wait(p, "()=>!document.getElementById('next').disabled")
        p.evaluate("()=>{const b=document.getElementById('next'); b.focus(); b.click()}")
        p.wait_for_timeout(120)
        self.assertEqual(p.evaluate("()=>document.activeElement.id"), "next", "Next pager button must keep focus after paging")

    def test_search_mid_string_caret_stays_at_insertion_point(self):
        p = self.page()
        self.wait(p, "()=>document.getElementById('q')")
        p.evaluate("()=>{const q=document.getElementById('q'); q.value='star'; q.dispatchEvent(new Event('input',{bubbles:true}))}")
        self.wait(p, "()=>document.getElementById('q') && document.getElementById('q').value==='star'")
        p.evaluate("()=>{const q=document.getElementById('q'); q.focus(); q.setSelectionRange(2,2)}")
        p.keyboard.type("x")
        st1 = p.evaluate("()=>({v:document.getElementById('q').value, s:document.getElementById('q').selectionStart})")
        self.assertEqual(st1, {"v": "stxar", "s": 3}, "Caret must stay right after inserted character, not jump to end")
        p.keyboard.type("y")
        st2 = p.evaluate("()=>({v:document.getElementById('q').value, s:document.getElementById('q').selectionStart})")
        self.assertEqual(st2, {"v": "stxyar", "s": 4}, "Next typed character must continue at the same caret position")

        # People search too
        p.evaluate("()=>{location.hash='#/people'}")
        self.wait(p, "()=>location.hash==='#/people' && document.getElementById('q')")
        p.wait_for_timeout(100)
        p.evaluate("()=>{const q=document.getElementById('q'); q.value='smith'; q.dispatchEvent(new Event('input',{bubbles:true}))}")
        self.wait(p, "()=>document.getElementById('q').value==='smith'")
        p.evaluate("()=>{const q=document.getElementById('q'); q.focus(); q.setSelectionRange(1,1)}")
        p.keyboard.type("o")
        st3 = p.evaluate("()=>({v:document.getElementById('q').value, s:document.getElementById('q').selectionStart})")
        self.assertEqual(st3, {"v": "somith", "s": 2})

    def test_scope_graph_select_svg_node_and_season_chip_focus(self):
        p = self.page("#/people")
        self.wait(p, "()=>document.getElementById('scope')")
        p.evaluate("()=>{const s=document.getElementById('scope'); s.focus(); s.value='all'; s.dispatchEvent(new Event('change',{bubbles:true}))}")
        self.assertEqual(p.evaluate("()=>document.activeElement.id"), "scope", "People Show select must keep focus")

        p.evaluate("()=>{location.hash='#/graph'}")
        self.wait(p, "()=>location.hash==='#/graph' && document.getElementById('g-mode')")
        p.wait_for_timeout(100)
        p.evaluate("()=>{const s=document.getElementById('g-mode'); s.focus(); s.value='titles'; s.dispatchEvent(new Event('change',{bubbles:true}))}")
        self.assertEqual(p.evaluate("()=>document.activeElement.id"), "g-mode", "Graph Mode select must keep focus")

        # Person node keyboard activation in degrees mode moves focus to #focus select (not body)
        p.evaluate("()=>{const s=document.getElementById('g-mode'); s.value='degrees'; s.dispatchEvent(new Event('change',{bubbles:true}))}")
        p.wait_for_timeout(120)
        svg_res = p.evaluate("""()=>{
            const n = document.querySelector('#svg [data-p][role="button"]');
            if (!n) return {found:false};
            n.focus();
            n.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', bubbles:true}));
            return {found:true, activeId: document.activeElement && document.activeElement.id};
        }""")
        self.assertTrue(svg_res["found"])
        self.assertEqual(svg_res["activeId"], "focus", "Graph node Enter must move focus to Focus person select, not body")

        # Season chip focus on a show with seasons
        chip_res = p.evaluate("""async () => {
            location.hash = '#/watch';
            await new Promise(r => setTimeout(r, 200));
            const s = document.getElementById('kind');
            s.value = 'tv'; s.dispatchEvent(new Event('change', {bubbles:true}));
            await new Promise(r => setTimeout(r, 200));
            for (let tries = 0; tries < 15; tries++) {
                const cards = [...document.querySelectorAll('#grid .card button.face')];
                if (!cards[tries]) break;
                cards[tries].click();
                for (let k = 0; k < 40; k++) {
                    await new Promise(r => setTimeout(r, 100));
                    if (document.getElementById('sSel') || !document.getElementById('main').innerText.includes('Loading episodes')) break;
                }
                const sel = document.getElementById('sSel');
                if (sel && sel.querySelectorAll('button').length >= 2) {
                    const b = sel.querySelectorAll('button')[1];
                    b.focus();
                    const ds = b.getAttribute('data-s');
                    b.click();
                    await new Promise(r => setTimeout(r, 100));
                    const a = document.activeElement;
                    return {found: true, clickedDataS: ds, activeSame: a && a.getAttribute('data-s') === ds && a.getAttribute('aria-pressed') === 'true'};
                }
                location.hash = '#/watch';
                await new Promise(r => setTimeout(r, 150));
                const s2 = document.getElementById('kind');
                if (s2) { s2.value = 'tv'; s2.dispatchEvent(new Event('change', {bubbles:true})); }
                await new Promise(r => setTimeout(r, 100));
            }
            return {found: false};
        }""")
        self.assertTrue(chip_res["found"], "fixture corpus should contain at least one TV show with season chips")
        self.assertTrue(chip_res["activeSame"], "Season chip click/Enter must keep focus on the selected chip")


class T03PlatformAndLandmarks(T03Base):
    def test_landmarks_clean_on_all_three_t03_pages(self):
        cases = [(MM_PATH, "#focus"), (CC_PATH, "#/watch"), (RR_PATH, "")]
        for path, frag in cases:
            with self.subTest(page=path):
                p = self.tab(hub=True)
                self.mock_directory(p)
                p.goto(ORIGIN + path + frag)
                if path == CC_PATH:
                    self.wait(p, "()=>document.querySelectorAll('#grid .card button.face').length>0")
                elif path == MM_PATH:
                    self.wait(p, "()=>document.documentElement.dataset.ready==='1'")
                else:
                    self.wait(p, "()=>!!document.getElementById('pstart')")
                lm = p.evaluate("""sel => ({
                    contentinfo: [...document.querySelectorAll('footer,[role="contentinfo"]')]
                        .filter(e => !['group','none'].includes(e.getAttribute('role'))).length,
                    h1InLm: !!document.querySelector('h1').closest(sel),
                    backInLm: !!document.getElementById('back-to-hub').closest(sel),
                })""", LM_SELECTOR)
                self.assertEqual(lm["contentinfo"], 1, "%s must have exactly one contentinfo landmark: %r" % (path, lm))
                self.assertTrue(lm["h1InLm"] and lm["backInLm"], "%s header content must sit inside landmarks: %r" % (path, lm))
                if path == MM_PATH:
                    tf = p.evaluate("()=>getComputedStyle(document.querySelector('.foot')).textTransform")
                    self.assertEqual(tf, "uppercase", "MellowMuffle footer visual style must stay unchanged")

    def test_toast_with_undo_sits_inside_landmark(self):
        p = self.tab(hub=True)
        self.mock_directory(p)
        p.goto(ORIGIN + MM_PATH)
        self.wait(p, "()=>document.documentElement.dataset.ready==='1'")
        self.wait(p, "()=>document.querySelectorAll('#focus-list button[aria-label^=\"Save \"]').length>0")
        p.locator('#focus-list button[aria-label^="Save "]').first.click()
        self.wait(p, "()=>window.MellowMuffle.state().favorites.length===1")
        p.evaluate("()=>{location.hash='#library'}")
        self.wait(p, "()=>document.querySelectorAll('#fav-list button[aria-label^=\"Remove \"]').length===1")
        p.locator('#fav-list button[aria-label^="Remove "]').first.click()
        self.wait(p, "()=>!document.getElementById('toast').hidden && !document.getElementById('toast-undo').hidden")
        res = p.evaluate("""sel => ({
            inLm: !!document.getElementById('toast').closest(sel),
            role: document.getElementById('toast').getAttribute('role'),
            labelled: !!document.getElementById('toast').getAttribute('aria-label'),
        })""", LM_SELECTOR)
        self.assertTrue(res["inLm"], "Visible Undo toast must sit inside a landmark (axe region): %r" % res)
        self.assertEqual(res["role"], "region", "Toast uses labelled region, not live role (live text already goes to #live)")
        self.assertTrue(res["labelled"])

    def test_retro_header_is_native_banner_landmark(self):
        p = self.tab(hub=True)
        p.goto(ORIGIN + RR_PATH)
        self.wait(p, "()=>!!document.getElementById('pstart')")
        self.assertTrue(p.evaluate("()=>!!document.querySelector('h1').closest('header')"))

    def test_unread_rescue_keys_follow_base_namespace_in_reset_and_map(self):
        p = self.tab(hub=True)
        self.mock_directory(p)
        self.wait(p, "()=>typeof window.OmnevumReset !== 'undefined'")
        res = p.evaluate("""async ()=>{
            const map = await window.OmnevumReset.loadMap();
            const nRetroBase = window.OmnevumReset.nsForKey(map, 'omn.apps.retroreindeer.v1');
            const nRetroUnread = window.OmnevumReset.nsForKey(map, 'omn.apps.retroreindeer.v1.unread');
            const nSquatUnread = window.OmnevumReset.nsForKey(map, 'omn.apps.squatsquirrel.v1.unread');
            const nUnknown = window.OmnevumReset.nsForKey(map, 'totally-unrelated-key.unread');
            localStorage.setItem('omn.apps.retroreindeer.v1', '{"app":"retroreindeer","schema":1}');
            localStorage.setItem('omn.apps.retroreindeer.v1.unread', '{corrupt-before-reset');
            await window.OmnevumReset.resetApp('retroreindeer');
            return {
                nRetroBase, nRetroUnread, nSquatUnread, nUnknown,
                afterBase: localStorage.getItem('omn.apps.retroreindeer.v1'),
                afterUnread: localStorage.getItem('omn.apps.retroreindeer.v1.unread'),
            };
        }""")
        self.assertEqual(res["nRetroUnread"], res["nRetroBase"])
        self.assertEqual(res["nRetroUnread"], "retroreindeer")
        self.assertEqual(res["nSquatUnread"], "squatsquirrel")
        self.assertIsNone(res["nUnknown"])
        self.assertIsNone(res["afterBase"])
        self.assertIsNone(res["afterUnread"], "Per-app reset must remove .unread rescue key so stale copy cannot lock later saves")

    def test_mellowmuffle_suites_wired_into_ci_workflow(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        for needle in ("sources/mellowmuffle/tests/run_tests.py",
                       "converge/tests/MellowMuffle/test_p10_mellowmuffle.py",
                       "converge/tests/MellowMuffle/smoke_mellowmuffle_p2.py",
                       "test_mellowmuffle_t03"):
            self.assertIn(needle, wf, "MellowMuffle browser suite must run in CI deploy.yml: " + needle)


if __name__ == "__main__":
    unittest.main()
