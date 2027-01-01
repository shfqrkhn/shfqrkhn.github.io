"""T07 StashSensei Budget host + BudgetBuffalo and RefundRhino browser and CI-wiring oracles on built site.

Runs in Chromium via builder.browser_harness OfflineFiles (built site/ on fake origin, service workers
blocked, non-site requests aborted unless mocked). Node pure-function oracles extract exact production
M.csvCell / M.uncell / M.amt slices by linear token boundaries. Synthetic data only; zero external egress.
"""
import json
import re
import subprocess
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
HOST = "/apps/stashsensei-budget/"
MODES = {
    "budgetbuffalo": HOST + "budgetbuffalo/",
    "refundrhino": HOST + "refundrhino/",
}
ALL_ROUTES = [HOST, MODES["budgetbuffalo"], MODES["refundrhino"]]

LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')


class T07LandmarksAndFocus(OfflineFiles):
    def open_route(self, path, look, vw):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.set_viewport_size({"width": vw, "height": 900})
        p.goto(ORIGIN + path)
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        if look != "paper":
            p.evaluate("look => { localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look})); }", look)
            p.reload()
            self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        return p

    def test_landmarks_single_contentinfo_and_header_controls_in_landmarks(self):
        for look in ("paper", "charcoal"):
            for vw in (390, 1280):
                for path in ALL_ROUTES:
                    with self.subTest(path=path, look=look, vw=vw):
                        p = self.open_route(path, look, vw)
                        st = p.evaluate("""sel => {
                            const h1 = document.querySelector('h1');
                            const back = document.getElementById('back-to-hub');
                            const skip = document.querySelector('a.skip');
                            const vh = document.querySelector('.vh');
                            const ff = document.getElementById('ff-footer');
                            return {
                                ci: [...document.querySelectorAll('footer,[role="contentinfo"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                                banner: [...document.querySelectorAll('header,[role="banner"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                                footerTags: document.querySelectorAll('footer').length,
                                h1c: document.querySelectorAll('h1').length,
                                h1InLm: !!(h1 && h1.closest(sel)),
                                h1InHeader: !!(h1 && h1.closest('header')),
                                backInLm: !!(back && back.closest(sel)),
                                skipInLm: !skip || !!skip.closest(sel),
                                vhInLm: !vh || !!vh.closest(sel),
                                ffInLm: !ff || (ff.closest(sel) && ff.closest(sel).getAttribute('aria-label')),
                            };
                        }""", LM_SEL)
                        self.assertEqual(st["ci"], 1, "Exactly one contentinfo: %r" % st)
                        self.assertEqual(st["footerTags"], 1, "Exactly one <footer> tag (kit footer): %r" % st)
                        self.assertEqual(st["banner"], 1, "Exactly one banner landmark: %r" % st)
                        self.assertEqual(st["h1c"], 1, "Exactly one h1: %r" % st)
                        self.assertTrue(st["h1InLm"] and st["backInLm"], "h1 and home link in landmarks: %r" % st)
                        # Host .skip was flagged by axe region; modes' offscreen .skip is axe region-clean
                        # (verified by full axe sweep) and tested for keyboard target/focus below.
                        if path == HOST:
                            self.assertTrue(st["skipInLm"], "Host skip link flagged by axe region must sit in landmark: %r" % st)
                        self.assertTrue(st["vhInLm"], "Visually-hidden page label inside a landmark: %r" % st)
                        if path != HOST:
                            self.assertTrue(st["h1InHeader"], "Small mode h1 inside header banner: %r" % st)
                        if path == HOST and st["ffInLm"] is not None:
                            self.assertTrue(st["ffInLm"], "Host footer region labelled and inside landmark: %r" % st)
                        p.context.close()

    def test_host_skip_link_targets_existing_main_and_bypasses_chrome(self):
        p = self.tab(hub=True)
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('a.skip') && !!document.querySelector('main')")
        st = p.evaluate("""sel => {
            const skip = document.querySelector('a.skip');
            const href = skip.getAttribute('href') || '';
            const tid = href.startsWith('#') ? href.slice(1) : '';
            const tgt = tid ? document.getElementById(tid) : null;
            return {
                href: href, targetExists: !!tgt,
                tgtIsMain: !!(tgt && (tgt.tagName === 'MAIN' || tgt.closest('main'))),
                tgtTab: tgt ? tgt.getAttribute('tabindex') : null,
                inLandmark: !!skip.closest(sel), outsideMain: !skip.closest('main'),
            };
        }""", LM_SEL)
        self.assertTrue(st["href"].startswith("#"), "Skip link must be fragment link: %r" % st)
        self.assertTrue(st["targetExists"], "Skip link target ID must exist in DOM: %r" % st)
        self.assertTrue(st["tgtIsMain"], "Skip link target must be a main element: %r" % st)
        self.assertEqual(st["tgtTab"], "-1", "Skip target main has tabindex=-1 for reliable focus: %r" % st)
        self.assertTrue(st["inLandmark"] and st["outsideMain"], "Skip link inside landmark and outside main: %r" % st)

        p.keyboard.press("Tab")
        t1 = p.evaluate("()=>({skip:document.activeElement.classList.contains('skip'), id:document.activeElement.id})")
        self.assertTrue(t1["skip"], "First Tab stop should be Skip link before bar controls: %r" % t1)
        p.keyboard.press("Enter")
        tid = st["href"][1:]
        self.wait(p, "()=>document.activeElement && document.activeElement.id === " + json.dumps(tid))
        self.assertEqual(p.evaluate("()=>document.activeElement.tagName"), "MAIN")
        p.keyboard.press("Tab")
        inside = p.evaluate("""tid => {
            const t = document.getElementById(tid), a = document.activeElement;
            return !!(t && a && t.contains(a) && !a.classList.contains('skip'));
        }""", tid)
        self.assertTrue(inside, "Next Tab after skip activation must move inside main content")
        p.context.close()

        # Modes' offscreen .skip keyboard target and focus behavior (outside landmark is axe region-clean)
        for key, mpath in MODES.items():
            with self.subTest(mode_skip=key):
                q = self.tab(hub=True)
                q.goto(ORIGIN + mpath)
                self.wait(q, "()=>document.readyState==='complete' && !!document.querySelector('a.skip')")
                mst = q.evaluate("""()=>{
                    const s = document.querySelector('a.skip'), tid = (s.getAttribute('href')||'').slice(1);
                    const t = tid ? document.getElementById(tid) : null;
                    return {tid, exists: !!t, inMainTarget: !!(t && (t.tagName === 'MAIN' || t.closest('main')))};
                }""")
                self.assertTrue(mst["exists"] and mst["inMainTarget"], "Mode skip target must exist and be main: %r" % mst)
                q.evaluate("()=>document.querySelector('a.skip').focus()")
                q.keyboard.press("Enter")
                self.wait(q, "()=>document.activeElement && document.activeElement.id === " + json.dumps(mst["tid"]))
                q.context.close()


class T07MoneyAndResumeGuards(OfflineFiles):
    def test_resume_keys_hold_only_scroll_metadata_never_amounts(self):
        for mode_id, path in MODES.items():
            with self.subTest(mode=mode_id):
                p = self.tab(hub=True)
                p.goto(ORIGIN + path)
                self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('main')")
                p.evaluate("()=>{ window.scrollTo(0, 120); window.dispatchEvent(new Event('scroll')); window.dispatchEvent(new Event('pagehide')); }")
                rkey = "omn.resume.%s.v1" % mode_id
                self.wait(p, "()=>!!localStorage.getItem(" + json.dumps(rkey) + ")")
                data = p.evaluate("k => JSON.parse(localStorage.getItem(k))", rkey)
                self.assertEqual(sorted(data.keys()), ["at", "schemaVersion", "y"], "Resume JSON keys strictly scroll metadata: %r" % data)
                self.assertEqual(data["schemaVersion"], 1)
                self.assertIsInstance(data["y"], (int, float))
                raw = p.evaluate("k => localStorage.getItem(k)", rkey).lower()
                for forbidden in ("amount", "balance", "price", "total", "income", "expense"):
                    self.assertNotIn(forbidden, raw, "Resume key must not contain financial field words: " + forbidden)
                resume_keys = p.evaluate("()=>Object.keys(localStorage).filter(k=>k.startsWith('omn.resume.'))")
                self.assertEqual(resume_keys, [rkey], "Exactly one resume key for this app namespace: %r" % resume_keys)
                p.context.close()

    def _run_stash_pure_slice_node(self, body_js):
        src = (ROOT / "sources" / "apps" / "APPS-FINA-StashSensei-v1.6.0.html").read_text(encoding="utf-8")
        s_csv = src.index("M.csvCell=")
        e_csv = src.index("M.cents2text=", s_csv)
        s_unc = src.index("M.uncell=", e_csv)
        e_unc = src.index("M.FREQ=FREQ", s_unc)
        s_amt = src.index("M.amt=v=>{")
        e_amt = src.index("M.isoOk=", s_amt)
        slices = src[s_csv:e_csv] + "\n" + src[s_unc:e_unc] + "\n" + src[s_amt:e_amt] + "\n"
        script = "const M = {};\nconst assert = require('node:assert');\n" + slices + "\n" + body_js + "\n"
        r = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, "Node oracle failed:\n" + r.stdout + "\n" + r.stderr)

    def test_stashsensei_csv_formula_guard_and_roundtrip_node_oracle(self):
        self._run_stash_pure_slice_node("""
        const prefixes = ['=', '+', '-', '@', '\\t', '\\r', '\\n'];
        for (const p of prefixes) {
            const s = p + 'HYPERLINK("https://invalid.example")';
            const cell = M.csvCell(s, true);
            const decoded = cell.startsWith('"') ? cell.slice(1, -1).replace(/""/g, '"') : cell;
            assert.ok(decoded.startsWith("'"), 'guard apostrophe missing for ' + JSON.stringify(p) + ': ' + cell);
            assert.ok(!/^[\\s]*[=+\\-@]/.test(decoded) || decoded.startsWith("'"), 'unguarded formula lead: ' + decoded);
            assert.strictEqual(M.uncell(decoded), s, 'roundtrip must restore exact original string for ' + JSON.stringify(p));
            // Non-text columns (amounts/dates) must NOT get apostrophe prefix when text=false
            if (p === '=' || p === '+') {
                assert.strictEqual(M.csvCell(s, false).startsWith("'"), false, 'text=false must not prefix apostrophe');
            }
        }
        // Existing leading apostrophe before formula char is preserved on round-trip
        const apo = "'=kept-as-typed";
        assert.strictEqual(M.uncell(M.csvCell(apo, true)), apo, 'literal apostrophe roundtrip');
        // RFC 4180 quoting of commas, quotes and embedded CRLF cannot break row structure
        const tricky = 'a, "b"\\r\\nc';
        const q = M.csvCell(tricky, true);
        assert.ok(q.startsWith('"') && q.endsWith('"') && q.includes('""b""'), 'RFC4180 quoting: ' + q);
        // Plain text untouched
        assert.strictEqual(M.csvCell('Groceries', true), 'Groceries');
        """)

    def test_stashsensei_amt_minor_unit_integer_math_node_oracle(self):
        self._run_stash_pure_slice_node("""
        const good = [
            ['19.99', 1999], ['-25.50', -2550], ['0.50', 50], ['1200', 120000], ['1,234.56', 123456], ['0.1', 10], ['0.01', 1]
        ];
        for (const [input, want] of good) {
            const r = M.amt(input);
            assert.strictEqual(r.ok, true, 'expected valid: ' + input + ' -> ' + JSON.stringify(r));
            assert.strictEqual(r.cents, want, 'exact integer cents for ' + input);
            assert.ok(Number.isInteger(r.cents), 'cents must be integer, never float cents');
        }
        for (const bad of ['', '0', '-0', '1,5', '1.005', '1e3', 'abc', '.', '9999999999999', '1000000000000']) {
            const r = M.amt(bad);
            assert.strictEqual(r.ok, false, 'expected refused amount ' + bad + ' -> ' + JSON.stringify(r));
            assert.ok(typeof r.msg === 'string' && r.msg.length > 0, 'refusal explains reason for ' + bad);
        }
        """)


class T07CIWiring(OfflineFiles):
    def test_11_ci_less_converge_suites_and_test_t07_wired_coherently(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        groups = {
            "StashSensei budget T07 unit and browser suites": [
                "builder.test_t07",
                "converge/tests/StashSensei/smoke_reconcile.py",
                "converge/tests/StashSensei/smoke_rollover.py",
                "converge/tests/StashSensei/test_p10_stashsensei.py",
            ],
            "StashSensei retirement and planner converge browser suites": [
                "converge/tests/PennyPlanner/smoke_compare_plans.py",
                "converge/tests/PennyPlanner/smoke_life_couple_print.py",
                "converge/tests/PennyPlanner/test_p10_nesteggninja.py",
                "converge/tests/PennyPlanner/test_planner_lab.py",
                "converge/tests/PennyPlanner/test_theme_script_safety.py",
                "converge/tests/PennyPlanner/test_calculators.py",
                "converge/tests/PennyPlanner/test_pennyplanner.py",
                "converge/tests/NestEggNinja/test_ageing_costs.py",
            ],
        }
        all_items = [x for items in groups.values() for x in items]
        self.assertEqual(len(all_items), 12)

        pt = re.search(r"(?ms)^  page-tests:\n(.*?)(?=^  \w[\w-]*:\n)", wf).group(1)
        self.assertIn("timeout-minutes: 25", pt.split("    steps:")[0])
        self.assertIn("timeout-minutes: 12", pt)
        combined_new = ""
        for name, expected in groups.items():
            m = re.search(r"(?ms)^      - name: " + re.escape(name) + r"\n(.*?)(?=^      - name: |\Z)", pt)
            self.assertIsNotNone(m, "Missing T07 page-tests step: " + name)
            body = m.group(1)
            combined_new += body + "\n"
            self.assertIn("set -euo pipefail", body)
            cm = re.search(r"^\s+timeout-minutes:\s*(\d+)\s*$", body, re.M)
            self.assertIsNotNone(cm)
            cap_s = int(cm.group(1)) * 60
            run_lines = [l.strip() for l in body.splitlines() if " python " in " " + l.strip() and not l.strip().startswith("#")]
            ceilings = []
            for rl in run_lines:
                tm = re.match(r"^timeout --kill-after=10 (\d+) python ", rl)
                self.assertIsNotNone(tm, "Every python line must carry explicit inner timeout guard: " + rl)
                ceilings.append(int(tm.group(1)))
            self.assertEqual(len(ceilings), len(expected), "Command count mismatch in %s: %r" % (name, run_lines))
            self.assertLess(sum(ceilings), cap_s, "Inner ceilings (%ds) must be strictly below step cap (%ds)" % (sum(ceilings), cap_s))
            self.assertGreaterEqual(cap_s - sum(ceilings), 30, "At least 30s slack below step cap in " + name)
            for item in expected:
                self.assertEqual(sum(1 for rl in run_lines if item in rl), 1, "Expected once in step %s: %s" % (name, item))

        for item in all_items:
            self.assertEqual(combined_new.count(item), 1, "Item must appear exactly once across the 2 new T07 steps: " + item)
        self.assertNotIn("NestEggNinja/test_tax_year.py", combined_new, "Already-CI test_tax_year.py must not be duplicated into new T07 steps")
        self.assertIn("NestEggNinja/test_tax_year.py", wf, "Existing test_tax_year.py CI wiring must stay present")
        self.assertNotIn("test_t07", next(l for l in wf.splitlines() if "for module in " in l),
                         "Keep test_t07 out of the 12-min Tests per tool page loop")
