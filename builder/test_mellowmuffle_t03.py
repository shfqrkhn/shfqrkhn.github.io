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


    def test_csp_attribution_and_watch_poster_fallbacks(self):
        p = self.page("#/watch")
        p.wait_for_function("() => document.querySelectorAll('#grid .card button.face').length > 0")
        info = p.evaluate("""() => {
            const cspEl = document.querySelector('meta[http-equiv="Content-Security-Policy"]');
            const csp = cspEl ? cspEl.getAttribute('content') || '' : '';
            const credits = (document.getElementById('about-credits') || {}).innerText || '';
            const cards = [...document.querySelectorAll('#grid .card button.face')];
            const badImgs = [...document.querySelectorAll('#grid img')].filter(el => el.complete && el.naturalWidth === 0).length;
            const plainFaceTiles = document.querySelectorAll('#grid .face-tile').length;
            const posterTiles = [...document.querySelectorAll('#grid .poster-tile')];
            const validTiles = posterTiles.filter(el =>
                el.hasAttribute('data-tint') &&
                !!el.querySelector('.poster-pill') &&
                !!el.querySelector('.poster-name') &&
                /^Movie|TV$/.test((el.querySelector('.poster-pill').textContent || '').trim())
            ).length;
            return {
                csp,
                credits,
                cards: cards.length,
                imgs: document.querySelectorAll('#grid img').length,
                badImgs,
                plainFaceTiles,
                posterTiles: posterTiles.length,
                validTiles,
            };
        }""")
        for host in (
            "https://commons.wikimedia.org",
            "https://upload.wikimedia.org",
            "https://thumb.wikimedia.org",
            "https://static.tvmaze.com",
        ):
            self.assertIn(host, info["csp"], "CSP img-src missing " + host)
        for credit in ("Wikidata", "CC0", "Wikimedia Commons", "TVmaze", "CC BY-SA 4.0"):
            self.assertIn(credit, info["credits"], "#about-credits missing " + credit)
        self.assertGreater(info["cards"], 0)
        self.assertEqual(info["badImgs"], 0, "Broken <img> must be replaced by fallback tile")
        self.assertEqual(info["plainFaceTiles"], 0, "Title cards must use .poster-tile, not .face-tile")
        self.assertEqual(info["validTiles"], info["posterTiles"])
        self.assertEqual(info["imgs"] + info["posterTiles"], info["cards"])

    def test_soft_fail_already_failed_and_async_images_keep_row_box(self):
        settle_js = """() => {
            if (document.querySelectorAll('#main img[data-soft-fail]').length > 0) return null;
            const imgs = [...document.querySelectorAll('#main img')];
            const broken = imgs.filter(el => el.complete && el.naturalWidth === 0).length;
            const pendingVisible = imgs.filter(el => el.getBoundingClientRect().top < window.innerHeight && el.naturalWidth === 0).length;
            if (broken > 0 || pendingVisible > 0) return null;
            const tiles = [...document.querySelectorAll('.row .face-tile, .row .poster-tile')];
            const bad = tiles.map(el => {
                const r = el.getBoundingClientRect();
                const inline = el.getAttribute('style') || '';
                return {
                    cls: el.className,
                    w: Math.round(r.width * 100) / 100,
                    h: Math.round(r.height * 100) / 100,
                    inline,
                };
            }).filter(x => x.w !== 48 || x.h !== 48 || x.inline.includes('2/3'));
            return { total: tiles.length, bad, broken };
        }"""

        p = self.page("#/people")
        p.wait_for_function("() => document.querySelectorAll('#grid .card button.face').length > 0")
        p.wait_for_function(
            "() => document.querySelectorAll('#grid img[data-soft-fail]').length === 0 && [...document.querySelectorAll('#grid img')].every(el => el.naturalWidth > 0 || el.getBoundingClientRect().top >= window.innerHeight)"
        )
        p.evaluate("() => { document.querySelector('#grid .card button.face').click(); }")
        p.wait_for_function("() => !!document.getElementById('titles') && !!document.getElementById('shared')")
        person_rows = p.wait_for_function(settle_js).json_value()
        self.assertGreater(person_rows["total"], 0)
        self.assertEqual(person_rows["bad"], [], "Row fallback tiles must be exact 48x48 with no 2/3 inline style")
        self.assertEqual(person_rows["broken"], 0)

        for route, ready in (
            ("#/graph", "() => document.querySelectorAll('#gnames .row').length > 0"),
            ("#/overlap/0/1", "() => !!document.getElementById('ores')"),
            ("#/title/0", "() => !!document.getElementById('list')"),
        ):
            p.evaluate("r => { location.hash = r; }", route)
            p.wait_for_function(ready)
            res = p.wait_for_function(settle_js).json_value()
            self.assertEqual(res["bad"], [], "Row tile size mismatch on " + route)
            self.assertEqual(res["broken"], 0, "Unreplaced broken img on " + route)

    def test_wire_contract_logo_portrait_and_photo_credit_styles(self):
        p = self.page("#/people")
        p.wait_for_function("() => document.querySelectorAll('#grid .card button.face').length > 0")
        probe = p.evaluate("""() => {
            const img = document.createElement('img');
            img.className = 'poster-logo';
            const card = document.createElement('article');
            card.className = 'card';
            card.style.position = 'absolute';
            card.style.left = '-9999px';
            card.style.width = '160px';
            const portrait = document.createElement('img');
            card.appendChild(portrait);
            card.appendChild(img);
            document.getElementById('main').appendChild(card);
            const ps = getComputedStyle(portrait);
            const ls = getComputedStyle(img);
            const chip = document.createElement('span');
            chip.className = 'chip';
            card.appendChild(chip);
            const out = {
                portraitFit: ps.objectFit,
                portraitPos: ps.objectPosition,
                logoFit: ls.objectFit,
                logoPad: ls.paddingTop,
                logoBg: ls.backgroundColor,
                chipBg: getComputedStyle(chip).backgroundColor,
            };
            card.remove();
            return out;
        }""")
        self.assertEqual(probe["portraitFit"], "cover")
        self.assertEqual(probe["portraitPos"], "50% 20%")
        self.assertEqual(probe["logoFit"], "contain")
        self.assertEqual(probe["logoPad"], "12px")
        self.assertEqual(probe["logoBg"], probe["chipBg"])

        # Confirm Photo credit link resolves properly on a person page that has a Wikimedia image
        p.evaluate("() => { document.querySelector('#grid .card button.face').click(); }")
        p.wait_for_function("() => !!document.getElementById('titles')")
        credit_href = p.evaluate("""() => {
            const a = [...document.querySelectorAll('.links a')].find(el => el.textContent.trim() === 'Photo credit');
            return a ? a.getAttribute('href') : null;
        }""")
        if credit_href is not None:
            self.assertTrue(
                credit_href.startswith("https://commons.wikimedia.org/wiki/File:") or credit_href == "https://www.tvmaze.com/",
                "Unexpected Photo credit href: " + str(credit_href),
            )

    def test_four_looks_viewports_and_graph_contrast(self):
        p = self.page("#/watch")
        p.wait_for_function("() => document.querySelectorAll('#grid .card button.face').length > 0")
        errors = []
        p.on("pageerror", lambda err: errors.append("pageerror: " + str(err)))
        p.on("console", lambda msg: errors.append("csp: " + msg.text) if "Content Security Policy" in msg.text else None)

        ratio_js = """() => {
            const parse = c => {
                const s = String(c);
                let m = s.match(/rgba?\\((\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?)/);
                if (m) return [+m[1], +m[2], +m[3]];
                m = s.match(/color\\(srgb\\s+([\\d.]+)\\s+([\\d.]+)\\s+([\\d.]+)/);
                if (m) return [+m[1] * 255, +m[2] * 255, +m[3] * 255];
                return null;
            };
            const lum = rgb => {
                const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2]);
            };
            const cr = (a, b) => {
                const l1 = lum(a), l2 = lum(b);
                return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
            };
            const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
            const out = { overflow, minPoster: 99, checkedPoster: 0, minSvg: 99, checkedSvg: 0, ringVisible: true };
            for (const el of document.querySelectorAll('.poster-tile')) {
                const bg = parse(getComputedStyle(el).backgroundColor);
                for (const t of el.querySelectorAll('.poster-name, .poster-year, .poster-pill')) {
                    const tb = t.classList.contains('poster-pill') ? parse(getComputedStyle(t).backgroundColor) : bg;
                    const fg = parse(getComputedStyle(t).color);
                    if (fg && tb) {
                        out.checkedPoster++;
                        out.minPoster = Math.min(out.minPoster, cr(fg, tb));
                    }
                }
            }
            const svg = document.getElementById('svg');
            if (svg) {
                const sb = parse(getComputedStyle(svg).backgroundColor);
                const ring = svg.querySelector('.ring');
                if (ring) {
                    const rs = parse(getComputedStyle(ring).stroke);
                    out.ringVisible = !!(rs && sb && (Math.abs(rs[0] - sb[0]) > 1 || Math.abs(rs[1] - sb[1]) > 1 || Math.abs(rs[2] - sb[2]) > 1));
                }
                for (const t of svg.querySelectorAll('text')) {
                    const fg = parse(getComputedStyle(t).fill);
                    if (fg && sb) {
                        out.checkedSvg++;
                        out.minSvg = Math.min(out.minSvg, cr(fg, sb));
                    }
                }
            }
            return out;
        }"""

        for look in ("paper", "charcoal", "black", "ink"):
            p.evaluate("l => { document.documentElement.setAttribute('data-look', l); }", look)
            for w in (320, 390, 1280):
                p.set_viewport_size({"width": w, "height": 844})
                for route, ready in (
                    ("#/watch", "() => document.querySelectorAll('#grid .card').length > 0"),
                    ("#/graph", "() => document.querySelectorAll('#svg text').length > 0"),
                ):
                    p.evaluate("r => { location.hash = r; }", route)
                    p.wait_for_function(ready)
                    m = p.evaluate(ratio_js)
                    self.assertFalse(m["overflow"], f"Horizontal overflow on {look} {w}px {route}")
                    if route == "#/watch":
                        self.assertGreater(m["checkedPoster"], 0, f"No .poster-tile color pairs parsed on {look} {w}px")
                        self.assertGreaterEqual(m["minPoster"], 4.5, f"Low .poster-tile contrast on {look} {w}px: {m}")
                    else:
                        self.assertTrue(m["ringVisible"], f"SVG ring invisible on {look} {w}px")
                        self.assertGreater(m["checkedSvg"], 0, f"No #svg text color pairs parsed on {look} {w}px")
                        self.assertGreaterEqual(m["minSvg"], 4.5, f"Low SVG text contrast on {look} {w}px: {m}")
        self.assertEqual(errors, [])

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
