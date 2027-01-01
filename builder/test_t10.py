"""T10 RiffReady Music Practice + TuneTurtle browser, mic/privacy, contrast and CI-wiring oracles on built site.

Scope: host /apps/riffready-music-practice/ and its exact modes.json child
/apps/riffready-music-practice/tuneturtle/. Synthetic data only; microphone getUserMedia is
replaced by a deterministic recording stub that refuses permission (no real microphone hardware
is accessed and no audio is recorded or sent). Zero fixed sleeps in this module: condition waits
use self.wait from OfflineFiles or explicit Playwright locator waits.
"""
import ast
import json
import re
import sys
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
HOST = "/apps/riffready-music-practice/"
TUNE = HOST + "tuneturtle/"
ROUTES = [HOST, TUNE]

LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')


def rel_lum(rgb):
    vals = []
    for c in rgb:
        c = c / 255.0
        vals.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def parse_rgb(s):
    m = re.search(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)", s or "")
    if not m:
        return None
    return [float(m.group(1)), float(m.group(2)), float(m.group(3))]


def contrast_ratio(fg_s, bg_s):
    fg, bg = parse_rgb(fg_s), parse_rgb(bg_s)
    if fg is None or bg is None:
        return 0.0
    l1, l2 = rel_lum(fg), rel_lum(bg)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


class T10LandmarksAndSkip(OfflineFiles):
    def open_route(self, path, look="paper", vw=1280):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.set_viewport_size({"width": vw, "height": 844 if vw < 500 else 900})
        if look != "paper":
            p.goto(ORIGIN + "/")
            p.evaluate("look => localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look}))", look)
        p.goto(ORIGIN + path)
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        return p

    def test_landmarks_on_both_routes_across_looks_and_widths(self):
        for look in ("paper", "charcoal"):
            for vw in (390, 1280):
                for path in ROUTES:
                    with self.subTest(path=path, look=look, vw=vw):
                        p = self.open_route(path, look, vw)
                        st = p.evaluate("""(sel) => {
                            const h1 = document.querySelector('h1'), back = document.getElementById('back-to-hub');
                            const ph = document.querySelector('.ph');
                            const modes = document.querySelector('p.modes');
                            const notices = document.getElementById('notices');
                            const ciEls = [...document.querySelectorAll('footer,[role="contentinfo"]')].filter(e => {
                                const r = e.getAttribute('role');
                                if (r === 'none' || r === 'presentation') return false;
                                if (r === 'contentinfo') return true;
                                if (e.tagName !== 'FOOTER') return false;
                                return !e.closest('main,section,article,aside,nav');
                            });
                            const banners = [...document.querySelectorAll('header,[role="banner"]')].filter(e => {
                                const r = e.getAttribute('role');
                                if (r === 'none' || r === 'presentation') return false;
                                if (r === 'banner') return true;
                                if (e.tagName !== 'HEADER') return false;
                                return !e.closest('main,section,article,aside,nav') && !e.parentElement.closest('header');
                            });
                            return {
                                ciRole: ciEls.length,
                                kitFooter: document.querySelectorAll('footer.omn-frame-kit').length,
                                banner: banners.length,
                                phTag: ph ? ph.tagName : null,
                                h1InLm: !!(h1 && h1.closest(sel)),
                                h1InHeader: !!(h1 && h1.closest('header')),
                                backInLm: !!(back && back.closest(sel)),
                                modesInLm: !modes || !!modes.closest(sel),
                                noticesInLm: !notices || !!notices.closest(sel),
                            };
                        }""", LM_SEL)
                        self.assertEqual(st["ciRole"], 1, "Exactly one contentinfo landmark (role-aware): %r" % st)
                        self.assertEqual(st["kitFooter"], 1, "Kit footer present once: %r" % st)
                        self.assertEqual(st["banner"], 1, "Exactly one banner landmark: %r" % st)
                        self.assertEqual(st["phTag"], "HEADER", "Top bar .ph is a <header>: %r" % st)
                        self.assertTrue(st["h1InLm"] and st["h1InHeader"], "h1 inside header landmark: %r" % st)
                        self.assertTrue(st["backInLm"], "Back link inside landmark: %r" % st)
                        if path == HOST:
                            self.assertTrue(st["modesInLm"] and st["noticesInLm"],
                                            "RiffReady related-mode links and notices details inside landmarks: %r" % st)
                        p.context.close()

    def test_skip_bypass_and_keyboard_scroll_region_on_host(self):
        for path in ROUTES:
            with self.subTest(path=path):
                p = self.open_route(path, "paper", 390)
                st = p.evaluate("""()=>{
                    const s = document.querySelector('a.skip');
                    const tid = s ? (s.getAttribute('href') || '').slice(1) : '';
                    const t = tid ? document.getElementById(tid) : null;
                    return {tid, exists: !!t, isMain: !!(t && t.tagName === 'MAIN'), tab: t ? t.getAttribute('tabindex') : null};
                }""")
                self.assertEqual(st["tid"], "main")
                self.assertTrue(st["exists"] and st["isMain"] and st["tab"] == "-1", "Skip target main#main tabindex=-1: %r" % st)
                p.keyboard.press("Tab")
                self.assertTrue(p.evaluate("()=>document.activeElement.classList.contains('skip')"), "Tab 1 focuses skip link")
                p.keyboard.press("Enter")
                self.wait(p, "()=>document.activeElement && document.activeElement.id === 'main'")
                self.assertEqual(p.evaluate("()=>document.activeElement.tagName"), "MAIN")
                p.keyboard.press("Tab")
                inside = p.evaluate("()=>{const m=document.getElementById('main'); return !!(m && m.contains(document.activeElement));}")
                self.assertTrue(inside, "Tab after skip lands inside main")
                p.context.close()

        p = self.open_route(HOST, "paper", 320)
        sc = p.evaluate("""()=>{
            const w = document.querySelector('.score-wrap');
            if (!w) return {exists: false};
            w.focus();
            return {exists: true, tab: w.getAttribute('tabindex'), role: w.getAttribute('role'),
                    label: w.getAttribute('aria-label'), focused: document.activeElement === w};
        }""")
        self.assertTrue(sc.get("exists"), ".score-wrap exists")
        self.assertEqual(sc["tab"], "0", ".score-wrap scroll container keyboard focusable tabindex=0: %r" % sc)
        self.assertEqual(sc["role"], "region", ".score-wrap has region role for its label: %r" % sc)
        self.assertTrue(sc["label"] and len(sc["label"].strip()) > 0, ".score-wrap labelled: %r" % sc)
        self.assertTrue(sc["focused"], ".score-wrap can receive keyboard focus: %r" % sc)
        p.context.close()


class T10AriaLabelsAndContrast(OfflineFiles):
    def test_score_role_and_all_tone_button_label_in_name(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 1280, "height": 900})
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        self.wait(p, "()=>{const s=document.getElementById('score'); return !!(s && s.children.length > 0);}")
        sc = p.evaluate("""()=>{const s=document.getElementById('score'); return {role: s.getAttribute('role'), aria: s.getAttribute('aria-label')};}""")
        self.assertEqual(sc["role"], "group", "#score aria-label requires a valid ARIA role: %r" % sc)
        self.assertEqual(sc["aria"], "Score")

        p.click('button[data-panel="tools"]')
        self.wait(p, "()=>{const t=document.getElementById('panel-tools'); return !!(t && !t.hidden && t.getClientRects().length);}")
        tones = p.evaluate("""()=>[...document.querySelectorAll('#tone-grid button')].map(b=>({
            text: (b.textContent || '').trim(), aria: b.getAttribute('aria-label') || ''
        }))""")
        self.assertEqual(len(tones), 36, "36 reference tone buttons (3 octaves x 12 semitones): %d" % len(tones))
        bad = [t for t in tones if not t["aria"].lower().startswith(t["text"].lower())]
        self.assertEqual(bad, [], "Every tone button accessible name must start with its visible text label: bad count %d sample %r" % (len(bad), bad[:4]))
        c3 = next(t for t in tones if t["text"] == "C3")
        self.assertEqual(c3["aria"], "C3 (C octave 3)", "Exact descriptive accessible name keeps both visible C3 and octave wording: %r" % c3)
        p.context.close()

    def test_voice_style_api_unchanged_and_charcoal_chip_contrast(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 1280, "height": 900})
        p.goto(ORIGIN + "/")
        p.evaluate("()=>localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:'charcoal'}))")
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>document.readyState==='complete' && !!window.RiffReady")
        # Public voiceStyle API still returns distinct hex colours and distinct symbols (test_p10_riffready contract)
        vs = p.evaluate("()=>[RiffReady.voiceStyle(0), RiffReady.voiceStyle(1)]")
        self.assertNotEqual(vs[0]["symbol"], vs[1]["symbol"])
        self.assertNotEqual(vs[0]["colour"], vs[1]["colour"])
        self.assertTrue(str(vs[0]["colour"]).startswith("#"), "voiceStyle API keeps hex colour strings: %r" % vs[0])

        p.evaluate("()=>{ document.querySelectorAll('details').forEach(d => { if (d.querySelector('#voice-legend') || d.querySelector('.voice-chip')) d.open = true; }); }")
        self.wait(p, "()=>[...document.querySelectorAll('.voice-chip')].some(c => c.getClientRects().length)")
        chips = p.evaluate("""()=>[...document.querySelectorAll('.voice-chip')].filter(c => c.getClientRects().length).map(c => {
            let el = c, bg = 'rgb(255, 255, 255)';
            while (el) {
                const b = getComputedStyle(el).backgroundColor;
                if (b && b !== 'rgba(0, 0, 0, 0)' && b !== 'transparent') { bg = b; break; }
                el = el.parentElement;
            }
            return {voice: c.dataset.voice, color: getComputedStyle(c).color, bg};
        })""")
        self.assertGreaterEqual(len(chips), 2, "At least Voice 1 and Voice 2 chips visible: %r" % chips)
        expected = {"0": "rgb(96, 165, 250)", "1": "rgb(251, 146, 60)", "2": "rgb(74, 222, 128)", "3": "rgb(192, 132, 252)"}
        for c in chips:
            with self.subTest(voice=c["voice"]):
                self.assertEqual(c["color"], expected.get(c["voice"], c["color"]),
                                 "Charcoal voice chip uses accessible dark-look palette colour: %r" % c)
                ratio = contrast_ratio(c["color"], c["bg"])
                self.assertGreaterEqual(ratio, 4.5,
                                        "WCAG AA contrast for voice chip text in charcoal >= 4.5:1 (got %.2f): %r" % (ratio, c))
        p.context.close()


class T10MicAndPrivacy(OfflineFiles):
    def test_microphone_only_on_explicit_tap_audio_only_and_refusal_safe(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 844})
        outside = []
        p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
        perrs = []
        p.on("pageerror", lambda e: perrs.append(str(e)))
        # Deterministic spy installed on subsequent navigations (this page); no real mic hardware touched.
        p.add_init_script("""(function(){
            window.__gumCalls = [];
            var stub = {
                getUserMedia: function (opts) {
                    window.__gumCalls.push(opts || {});
                    return Promise.reject(new DOMException('Synthetic denial for test', 'NotAllowedError'));
                }
            };
            try {
                Object.defineProperty(navigator, 'mediaDevices', { value: stub, configurable: true });
            } catch (e) { navigator.mediaDevices.getUserMedia = stub.getUserMedia; }
        })();""")
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('button[data-panel=\"tools\"]')")

        # Switch Tools tab, start/stop metronome and reference-free controls: zero getUserMedia calls
        p.click('button[data-panel="tools"]')
        self.wait(p, "()=>{const t=document.getElementById('panel-tools'); return !!(t && !t.hidden);}")
        p.click("#metro-start")
        p.click("#metro-stop")
        gum0 = p.evaluate("()=>window.__gumCalls.length")
        self.assertEqual(gum0, 0, "Zero microphone requests on load, Tools switch or metronome use: %r" % gum0)

        # Explicit tuner microphone tap requests audio ONLY with exact video:false
        p.click("#tuner-mic")
        self.wait(p, "()=>window.__gumCalls.length === 1")
        c0 = p.evaluate("()=>window.__gumCalls[0]")
        self.assertEqual(c0.get("audio"), True, "Tuner getUserMedia audio:true")
        self.assertEqual(c0.get("video"), False, "Tuner getUserMedia must explicitly set video:false: %r" % c0)

        # Plinky Plummet (#plummet details in Tools) microphone (#pp-mic) also explicit tap only
        p.locator("#plummet summary").click()
        p.wait_for_selector("#pp-mic", state="visible")
        p.select_option("#pp-tune", "twinkle")
        p.click("#pp-start")
        gum_after_start = p.evaluate("()=>window.__gumCalls.length")
        self.assertEqual(gum_after_start, 1, "Starting Plummet game does not open microphone: %r" % gum_after_start)
        p.click("#pp-mic")
        self.wait(p, "()=>window.__gumCalls.length === 2")
        c1 = p.evaluate("()=>window.__gumCalls[1]")
        self.assertEqual(c1.get("audio"), True)
        self.assertEqual(c1.get("video"), False, "Plummet mic getUserMedia video:false: %r" % c1)

        # Permission denials handled cleanly without uncaught page errors; CSP forbids network exfiltration
        csp = p.evaluate("()=>{const m=document.querySelector('meta[http-equiv=\"Content-Security-Policy\"]'); return m ? m.content : '';}")
        self.assertIn("default-src 'none'", csp)
        conn = [part.strip().split() for part in csp.split(";") if part.strip().startswith("connect-src")]
        self.assertTrue(not conn or all(tok in ("'self'", "'none'") for tok in conn[0][1:]),
                        "connect-src permits only same-origin self/none so mic audio cannot leave site: " + csp)
        self.assertEqual(perrs, [], "Zero uncaught page errors after mic permission denial: %r" % perrs)
        self.assertEqual(outside, [], "Zero external network requests during mic attempts: %r" % outside)
        p.context.close()


class T10CIWiring(OfflineFiles):
    def test_t10_wiring_and_budgets_and_import_closure(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        name = "RiffReady and TuneTurtle T10 browser suites"
        expected = [
            "builder.test_t10",
            "converge/tests/RiffReady/smoke_practice_controls.py",
            "converge/tests/RiffReady/smoke_riffready_p2.py",
            "converge/tests/RiffReady/test_p10_riffready.py",
            "converge/tests/RiffReady/test_riffready_tuner_chords.py",
        ]
        pt = re.search(r"(?ms)^  page-tests:\n(.*?)(?=^  \w[\w-]*:\n)", wf).group(1)
        self.assertIn("timeout-minutes: 25", pt.split("    steps:")[0], "page-tests job cap stays 25 minutes")
        self.assertIn("timeout-minutes: 12", pt, "Tests per tool page loop timeout stays 12 minutes")

        m = re.search(r"(?ms)^      - name: " + re.escape(name) + r"\n(.*?)(?=^      - name: |\Z)", pt)
        self.assertIsNotNone(m, "Missing T10 page-tests step: " + name)
        body = m.group(1)
        self.assertIn("set -euo pipefail", body)
        self.assertIn("shell: bash", body)
        self.assertIn('PYTHONUNBUFFERED: "1"', body)
        cm = re.search(r"^\s+timeout-minutes:\s*(\d+)\s*$", body, re.M)
        self.assertIsNotNone(cm)
        cap_s = int(cm.group(1)) * 60
        run_lines = [l.strip() for l in body.splitlines() if " python " in " " + l.strip() and not l.strip().startswith("#")]
        ceilings = []
        for rl in run_lines:
            tm = re.match(r"^timeout --kill-after=10 (\d+) python ", rl)
            self.assertIsNotNone(tm, "Every python line must carry explicit inner timeout guard: " + rl)
            ceilings.append(int(tm.group(1)))
        self.assertEqual(len(ceilings), len(expected), "Command count mismatch in T10 step: %r" % run_lines)
        self.assertLess(sum(ceilings), cap_s, "Inner ceilings (%ds) must be strictly below step cap (%ds)" % (sum(ceilings), cap_s))
        self.assertGreaterEqual(cap_s - sum(ceilings), 30, "At least 30s slack below step cap in T10 step")
        for item in expected:
            self.assertEqual(sum(1 for rl in run_lines if item in rl), 1, "Expected once in T10 step: " + item)
        for item in expected[1:]:
            self.assertEqual(wf.count(item), 1, "Converge suite must not be duplicated elsewhere in deploy.yml: " + item)
        for line in wf.splitlines():
            if "for module in " in line:
                self.assertNotIn("test_t10", line, "Keep test_t10 out of Tests per tool page loops")

        # AST import closure across local helpers in script dir, converge/tests/ and builder/
        allowed_roots = set(sys.stdlib_module_names) | {"playwright", "pyee", "greenlet", "typing_extensions"}

        def ext_imports(py_path, seen_files):
            real = py_path.resolve()
            if real in seen_files:
                return set()
            seen_files.add(real)
            found = set()
            for node in ast.walk(ast.parse(py_path.read_text(encoding="utf-8"))):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    names = [node.module.split(".")[0]]
                for nm in names:
                    if nm in allowed_roots:
                        continue
                    cands = [py_path.parent / (nm + ".py"), ROOT / "converge" / "tests" / (nm + ".py"), ROOT / "builder" / (nm + ".py")]
                    helper = next((c for c in cands if c.is_file()), None)
                    if helper is not None:
                        found |= ext_imports(helper, seen_files)
                    else:
                        found.add(nm)
            return found

        for item in expected[1:]:
            bad_imports = ext_imports(ROOT / item, set())
            self.assertEqual(bad_imports, set(),
                             "Wired script imports modules absent from stdlib+playwright CI page-tests: " + item + " -> " + repr(sorted(bad_imports)))


if __name__ == "__main__":
    import unittest
    unittest.main()
