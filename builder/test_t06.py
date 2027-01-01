"""DrizzleDiva Weather T06 browser and CI-wiring oracles on built site.

Uses builder.browser_harness OfflineFiles (real Chromium, built site/, no repo writes) plus the tracked
DrizzleDiva smoke Mock fixtures for invented weather service answers (all external service requests
intercepted and answered locally; zero real third-party egress). Synthetic data only.
"""
import functools
import http.server
import importlib.util
import json
import re
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from builder.browser_harness import SITE, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
ROUTE = "/apps/drizzlediva-weather/"
LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')


def _load_smoke():
    spec = importlib.util.spec_from_file_location(
        "dd_smoke_fixtures_t06", str(ROOT / "converge/tests/DrizzleDiva/smoke_drizzlediva.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class DrizzleT06(OfflineFiles):
    def setUp(self):
        super().setUp()
        self.smoke = _load_smoke()
        self.httpd = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(_QuietHandler, directory=str(SITE)))
        self.port = self.httpd.server_address[1]
        self.addCleanup(self.httpd.server_close)
        t = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        t.start()
        self.addCleanup(self.httpd.shutdown)
        self.base = "http://127.0.0.1:%d" % self.port

    def open_app(self, look="paper", vw=390, vh=844, geo=False):
        m = self.smoke.Mock()
        kw = dict(viewport={"width": vw, "height": vh}, service_workers="block",
                  color_scheme=("dark" if look == "charcoal" else "light"), locale="en-CA",
                  timezone_id="America/Toronto")
        if geo:
            kw["geolocation"] = {"latitude": 45.41117, "longitude": -75.69812}
        ctx = self.browser.new_context(**kw)
        self.addCleanup(ctx.close)
        ctx.add_init_script(
            "localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:%s}));" % json.dumps(look))
        if geo:
            ctx.add_init_script("""(function(){
                window.__geoCalls = 0;
                const orig = navigator.geolocation && navigator.geolocation.getCurrentPosition;
                if (orig) navigator.geolocation.getCurrentPosition = function(ok, no, opts) {
                    window.__geoCalls++;
                    return orig.call(navigator.geolocation, ok, no, opts);
                };
            })();""")
        ctx.route("**/*", m.handle)
        p = ctx.new_page()
        p.set_default_timeout(8000)
        p.on("dialog", lambda d: d.accept())
        errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(self.base + ROUTE)
        self.wait(p, "()=>!!document.getElementById('q') && document.readyState==='complete'")
        self._t06_errs = errs
        self._t06_mock = m
        return p, m

    def add_place(self, p, name="Ottawa"):
        p.evaluate("()=>{const d=document.getElementById('places'); if(d && d.open) d.close();}")
        if not p.locator("#q").is_visible():
            p.click("#place")
        p.fill("#q", name)
        p.press("#q", "Enter")
        self.wait(p, "()=>document.querySelectorAll('#results button').length > 0")
        p.locator("#results button").first.click()
        self.wait_idle(p)

    def wait_idle(self, p):
        self.wait(p, "()=>document.documentElement.dataset.busy === '0'")

    def test_landmarks_one_contentinfo_one_banner_buttons_in_landmarks(self):
        for look in ("paper", "charcoal"):
            for vw, vh in ((390, 844), (1280, 900)):
                with self.subTest(look=look, viewport=(vw, vh)):
                    p, m = self.open_app(look=look, vw=vw, vh=vh)
                    self.add_place(p, "Ottawa")
                    self.assertEqual(self._t06_errs, [], "No page errors on load/add place")

                    def lm_check(label):
                        st = p.evaluate("""sel => {
                            const h1 = document.querySelector('h1');
                            const back = document.getElementById('back-to-hub');
                            const footBtns = [...document.querySelectorAll('.foot button')].filter(b=>b.getClientRects().length);
                            return {
                                ci: [...document.querySelectorAll('footer,[role="contentinfo"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                                banner: [...document.querySelectorAll('header,[role="banner"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                                h1c: document.querySelectorAll('h1').length,
                                h1InHeader: !!(h1 && h1.closest('header')),
                                backInLm: !!(back && back.closest(sel)),
                                footerTags: document.querySelectorAll('footer').length,
                                footTag: (()=>{const el=document.querySelector('.foot'); return el ? el.tagName : null;})(),
                                footAria: (()=>{const el=document.querySelector('.foot'); return el ? (el.getAttribute('aria-label')||'') : '';})(),
                                footInLm: !!(document.querySelector('.foot') && document.querySelector('.foot').closest(sel)),
                                allFootBtnsInLm: footBtns.length >= 3 && footBtns.every(b=>!!b.closest(sel)),
                            };
                        }""", LM_SEL)
                        self.assertEqual(st["ci"], 1, "[%s] exactly one contentinfo: %r" % (label, st))
                        self.assertEqual(st["banner"], 1, "[%s] exactly one banner: %r" % (label, st))
                        self.assertEqual(st["footerTags"], 1, "[%s] exactly one <footer> element: %r" % (label, st))
                        self.assertEqual(st["h1c"], 1, "[%s] one h1: %r" % (label, st))
                        self.assertTrue(st["h1InHeader"] and st["backInLm"], "[%s] h1/back in landmarks: %r" % (label, st))
                        self.assertTrue(st["footInLm"] and st["allFootBtnsInLm"], "[%s] Demo/About/Reset buttons inside landmark: %r" % (label, st))
                        self.assertTrue(st["footAria"].strip(), "[%s] .foot labelled: %r" % (label, st))

                    lm_check("weather")
                    # top nav buttons Weather / Nearby / Country / World / Skies
                    for lbl in ("Nearby", "Country", "World", "Skies", "Weather"):
                        ok = p.evaluate("l=>{const b=[...document.querySelectorAll('nav button')].find(x=>x.textContent.trim()===l && x.getClientRects().length); if(!b) return false; b.click(); return true;}", lbl)
                        self.assertTrue(ok, "Nav button present and clickable: " + lbl)
                        self.wait_idle(p)
                        lm_check("nav:" + lbl)
                    p.context.close()

    def test_skip_link_focuses_main_and_dialogs_return_focus_on_escape(self):
        p, _ = self.open_app()
        st = p.evaluate("()=>{const s=document.querySelector('a.skip'), m=document.getElementById('main'); return {href:s.getAttribute('href'), mTab:m.getAttribute('tabindex'), beforeMain: !!(s.compareDocumentPosition(m) & Node.DOCUMENT_POSITION_FOLLOWING)};}")
        self.assertEqual(st["href"], "#main")
        self.assertEqual(st["mTab"], "-1")
        self.assertTrue(st["beforeMain"])
        p.evaluate("()=>document.querySelector('a.skip').focus()")
        p.keyboard.press("Enter")
        self.wait(p, "()=>document.activeElement && document.activeElement.id === 'main'")

        self.add_place(p, "Ottawa")
        p.click("#place")
        self.wait(p, "()=>document.getElementById('places').open")
        p.keyboard.press("Escape")
        self.wait(p, "()=>!document.getElementById('places').open && document.activeElement && document.activeElement.id === 'place'")

        self.wait(p, "()=>{const b=document.getElementById('help'); return !!(b && b.getClientRects().length);}")
        p.click("#help")
        self.wait(p, "()=>document.getElementById('help-box').open")
        p.keyboard.press("Escape")
        self.wait(p, "()=>!document.getElementById('help-box').open && document.activeElement && document.activeElement.id === 'help'")
        self.assertEqual(self._t06_errs, [])
        p.context.close()

    def test_units_celsius_fahrenheit_roundtrip(self):
        p, _ = self.open_app()
        self.add_place(p, "Ottawa")
        now_c = p.inner_text("#now")
        self.assertIn("-3°", now_c)
        p.click("#units-f")
        self.wait(p, "()=>document.getElementById('now').textContent.indexOf('27°') >= 0")
        self.assertEqual(p.evaluate("()=>JSON.parse(localStorage.getItem('omn.apps.drizzlediva-weather.v1')).units"), "f")
        p.click("#units-c")
        self.wait(p, "()=>document.getElementById('now').textContent.indexOf('-3°') >= 0")
        self.assertEqual(p.evaluate("()=>JSON.parse(localStorage.getItem('omn.apps.drizzlediva-weather.v1')).units"), "c")
        p.context.close()

    def test_birthday_barometer_consent_rounded_single_day_and_no_storage(self):
        p, m = self.open_app()
        self.add_place(p, "Ottawa")
        p.locator("summary", has_text="Birthday Barometer").first.click()
        self.wait(p, "()=>{const b=document.getElementById('bb-born'), d=b && b.closest('details'); return !!(d && d.open && b.getClientRects().length);}")
        copy_text = p.evaluate("()=>{const b=document.getElementById('bb-born'), det=b.closest('details'); return det ? det.innerText : '';}")
        self.assertIn("date of birth", copy_text.lower(), "Visible copy names date of birth leaving device")
        self.assertIn("Open-Meteo", copy_text, "Visible copy names Open-Meteo recipient")

        p.fill("#bb-born", "2000-06-01")
        past_calls_pre = [u for s, u in m.calls if s == "past"]
        self.assertEqual(past_calls_pre, [], "No archive birthday requests before Look back tap")

        p.click("#bb-go")
        self.wait(p, "()=>document.getElementById('bb-out').textContent.indexOf('1 Jun 2000') >= 0")
        past_calls = [u for s, u in m.calls if s == "past"]
        self.assertGreaterEqual(len(past_calls), 2, "Birth date plus recent birthdays fetched: %d" % len(past_calls))
        self.assertLessEqual(len(past_calls), 11, "At most birth date + 10 recent birthdays requested: %d" % len(past_calls))
        dates_seen = []
        for u in past_calls:
            q = parse_qs(urlsplit(u).query)
            sd, ed = q["start_date"][0], q["end_date"][0]
            self.assertEqual(sd, ed, "Each birthday query is a single day")
            dates_seen.append(sd)
            for k in ("latitude", "longitude"):
                val = float(q[k][0])
                self.assertAlmostEqual(val * 100, round(val * 100), places=6, msg="Coordinates rounded to 2 decimals: " + q[k][0])
        self.assertIn("2000-06-01", dates_seen, "Original birth date included in requested dates")
        stored = p.evaluate("()=>localStorage.getItem('omn.apps.drizzlediva-weather.v1') || ''")
        self.assertNotIn("2000-06-01", stored, "Birth date never persisted to localStorage")
        self.assertEqual(m.stray, [], "Zero unmocked/stray external URLs requested: %r" % m.stray[:3])
        p.context.close()

    def test_tap_budget_and_geolocation_only_on_explicit_tap(self):
        p, m = self.open_app(geo=True)
        self.assertEqual(p.evaluate("()=>window.__geoCalls"), 0, "Geolocation never requested on load")
        self.assertEqual(m.calls, [], "Zero external service calls on load before user action")

        # First-run screen exposes #locate directly; one tap triggers exactly one geolocation request.
        p.click("#locate")
        self.wait(p, "()=>window.__geoCalls === 1")
        self.wait_idle(p)
        self.assertEqual(p.evaluate("()=>window.__geoCalls"), 1, "Exactly one geolocation call per locate tap")
        m.calls.clear()

        g0 = p.evaluate("()=>window.__geoCalls")
        p.fill("#q", "Ottawa")
        self.wait(p, "()=>document.getElementById('q').value === 'Ottawa'")
        self.assertEqual(m.calls, [], "Typing alone sends no requests")

        p.press("#q", "Enter")
        self.wait(p, "()=>document.querySelectorAll('#results button').length > 0")
        self.assertEqual(p.evaluate("()=>window.__geoCalls"), g0, "Search does not trigger geolocation")

        p.evaluate("()=>{window.__taps = 0; document.addEventListener('pointerdown', ()=>window.__taps++, {capture:true});}")
        p.locator("#results button").first.click()
        self.wait_idle(p)
        self.wait(p, "()=>document.getElementById('place') && document.getElementById('place').textContent.indexOf('Ottawa') >= 0")
        taps_select = p.evaluate("()=>window.__taps")
        self.assertEqual(taps_select, 1, "Selecting a place from search results takes exactly 1 tap: %d" % taps_select)
        self.assertEqual(p.evaluate("()=>window.__geoCalls"), g0, "Selecting search result never calls geolocation")

        p.evaluate("()=>{window.__taps = 0;}")
        p.click("#refresh")
        self.wait_idle(p)
        self.wait(p, "()=>!document.getElementById('refresh').disabled")
        taps_refresh = p.evaluate("()=>window.__taps")
        self.assertEqual(taps_refresh, 1, "Manual refresh takes exactly 1 tap: %d" % taps_refresh)
        self.assertEqual(p.evaluate("()=>document.activeElement && document.activeElement.id"), "refresh", "Refresh keeps focus on refresh button")
        self.assertEqual(p.evaluate("()=>window.__geoCalls"), g0, "Refresh never calls geolocation")
        self.assertEqual(m.stray, [], "Zero stray unmocked URLs requested: %r" % m.stray[:3])
        self.assertEqual(self._t06_errs, [], "No page errors in tap/geolocation flows")
        p.context.close()

    def test_hub_cached_weather_tower_reads_local_storage_only(self):
        # Seed a fresh cache with controlled taken timestamps and verify hub #wx and zero external calls.
        now_ms = 1768461600000  # 2026-01-15 10:00:00 UTC (matches smoke NOW ~15:00Z)
        fc = {"taken": None, "d": {"tz": "UTC", "current": {"temp": -2.7}, "days": []}}
        day_iso = "2026-01-15"
        fc["d"]["days"] = [{"date": day_iso, "hi": 2.4, "lo": -8.1}]
        st = {"places": [{"id": "p1", "name": "Ottawa", "lat": 45.41, "lon": -75.69}], "activeId": "p1", "units": "c",
              "cache": {"p1": {"fc": fc}}}
        # Compute fresh timestamp relative to page clock in-page so clock skew never flakes
        ext = []
        ctx = self.browser.new_context(viewport={"width": 1280, "height": 900}, service_workers="block")
        self.addCleanup(ctx.close)
        hp = ctx.new_page()
        hp.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.base + "/") else (ext.append(r.request.url), r.abort())[1])
        hp.goto(self.base + "/", wait_until="domcontentloaded")
        now_real = hp.evaluate("()=>Date.now()")
        today_iso = hp.evaluate("()=>{const d=new Date(); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');}")
        fc["d"]["days"] = [{"date": today_iso, "hi": 2.4, "lo": -8.1}]
        fc["taken"] = now_real
        hp.evaluate("v=>localStorage.setItem('omn.apps.drizzlediva-weather.v1', v)", json.dumps(st))
        hp.reload(wait_until="domcontentloaded")
        self.wait(hp, "()=>{const w=document.getElementById('wx'); return w && !w.hidden && w.textContent.indexOf('when last checked') >= 0;}")
        fresh = hp.evaluate("()=>({text:document.getElementById('wx').textContent.trim(), href:document.querySelector('#wx a').getAttribute('href')})")
        self.assertIn("Ottawa:", fresh["text"])
        self.assertTrue(fresh["href"].endswith("apps/drizzlediva-weather/"), "Hub weather line links to weather app: %r" % fresh)

        st["units"] = "f"
        hp.evaluate("v=>localStorage.setItem('omn.apps.drizzlediva-weather.v1', v)", json.dumps(st))
        hp.reload(wait_until="domcontentloaded")
        self.wait(hp, "()=>{const w=document.getElementById('wx'); return w && !w.hidden && w.textContent.indexOf('27°') >= 0;}")

        st["cache"]["p1"]["fc"]["taken"] = now_real - 4 * 3600 * 1000
        hp.evaluate("v=>localStorage.setItem('omn.apps.drizzlediva-weather.v1', v)", json.dumps(st))
        hp.reload(wait_until="domcontentloaded")
        self.wait(hp, "()=>document.readyState==='complete' && !!document.getElementById('wx')")
        self.assertTrue(hp.evaluate("()=>document.getElementById('wx').hidden"), "Stale >3h cached weather is not presented as current")
        self.assertEqual(ext, [], "Hub weather tower makes zero external requests: %r" % ext[:3])
        ctx.close()


class T06CIWiring(OfflineFiles):
    def test_t06_module_wired_in_new_step_with_coherent_budget(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        pt = re.search(r"(?ms)^  page-tests:\n(.*?)(?=^  \w[\w-]*:\n)", wf).group(1)
        self.assertIn("timeout-minutes: 25", pt.split("    steps:")[0])
        self.assertIn("timeout-minutes: 12", pt)
        self.assertNotIn("test_t06", next(l for l in wf.splitlines() if "for module in " in l))

        m = re.search(r"(?ms)^      - name: DrizzleDiva T06 browser suites\n(.*?)(?=^      - name: |\Z)", pt)
        self.assertIsNotNone(m, "Expected new page-tests step 'DrizzleDiva T06 browser suites'")
        body = m.group(1)
        cm = re.search(r"^\s+timeout-minutes:\s*(\d+)\s*$", body, re.M)
        self.assertIsNotNone(cm)
        cap_s = int(cm.group(1)) * 60
        ceilings = [int(x) for x in re.findall(r"timeout --kill-after=10 (\d+) python ", body)]
        self.assertEqual(len(ceilings), 1, "Expected one timeout-guarded python command: %r" % body)
        self.assertIn("builder.test_t06", body)
        self.assertLess(sum(ceilings) + 30, cap_s, "Inner ceiling sum plus slack must stay under step cap")
        self.assertEqual(pt.count("builder.test_t06"), 1)
