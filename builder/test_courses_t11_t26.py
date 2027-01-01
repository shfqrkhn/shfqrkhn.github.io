"""Courses T11-T26 (15 KD courses + shared KD engine + ProjectPopQuiz) browser, math, alias and CI-wiring oracles.

Scope: all 16 courses in builder/registry.json (kind == "courses"):
  - 15 KD-engine readers sharing sources/engine/ENGN-KD-App-1.6.0.js
  - 1 WORK-shell exam course: /courses/projectpopquiz-exams/
Zero fixed sleeps: uses OfflineFiles.wait or Playwright locator waits. Synthetic inputs only.
"""
import ast
import json
import re
import sys
import unittest
from pathlib import Path

from builder.browser_harness import ORIGIN, SITE, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
PPQ = "/courses/projectpopquiz-exams/"
AMP = "/courses/ampauditor-energy-audit/"

LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')


def course_entries():
    reg = json.loads((ROOT / "builder" / "registry.json").read_text(encoding="utf-8"))["pages"]
    return [p for p in reg if p.get("kind") == "courses"]


def kd_routes():
    return [f"/courses/{p['slug']}/" for p in course_entries() if p["slug"] != "projectpopquiz-exams"]


def all_routes():
    return [f"/courses/{p['slug']}/" for p in course_entries()]


class CoursesT11T26LandmarksAndEngine(OfflineFiles):
    def _open_ctx(self, look, vw, vh):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.set_viewport_size({"width": vw, "height": vh})
        if look != "paper":
            p.goto(ORIGIN + "/")
            p.evaluate("look => localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look}))", look)
        return p

    def test_all_16_courses_landmarks_skip_and_overflow(self):
        routes = all_routes()
        self.assertEqual(len(routes), 16, "Expected 16 registered courses")
        for look in ("paper", "charcoal"):
            for vw, vh in ((390, 844), (1280, 900)):
                p = self._open_ctx(look, vw, vh)
                perrs = []
                outside = []
                p.on("pageerror", lambda e: perrs.append(str(e)))
                p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
                try:
                    for path in routes:
                        with self.subTest(path=path, look=look, vw=vw):
                            p.goto(ORIGIN + path)
                            self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
                            st = p.evaluate("""(sel) => {
                                const h1 = document.querySelector('h1');
                                const s = document.querySelector('a.skip');
                                const tid = s ? (s.getAttribute('href') || '').slice(1) : '';
                                const t = tid ? document.getElementById(tid) : null;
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
                                    h1InLm: !!(h1 && h1.closest(sel)),
                                    skipHref: s ? s.getAttribute('href') : null,
                                    skipTargetIsMain: !!(t && t.tagName === 'MAIN'),
                                    ovf: document.documentElement.scrollWidth > innerWidth,
                                    sw: document.documentElement.scrollWidth,
                                    iw: innerWidth,
                                };
                            }""", LM_SEL)
                            self.assertEqual(st["ciRole"], 1, "Single contentinfo landmark: %r" % st)
                            self.assertEqual(st["kitFooter"], 1, "Kit footer present once: %r" % st)
                            self.assertEqual(st["banner"], 1, "Single banner landmark: %r" % st)
                            self.assertTrue(st["h1InLm"], "h1 inside landmark: %r" % st)
                            self.assertEqual(st["skipHref"], "#main", "Skip link targets #main: %r" % st)
                            self.assertTrue(st["skipTargetIsMain"], "Skip target is MAIN: %r" % st)
                            self.assertFalse(st["ovf"], "No horizontal overflow (%d > %d)" % (st["sw"], st["iw"]))
                    self.assertEqual(perrs, [], "Zero page errors on %s %d: %r" % (look, vw, perrs))
                    self.assertEqual(outside, [], "Zero external requests on %s %d: %r" % (look, vw, outside))
                finally:
                    p.context.close()

        # Keyboard skip bypass check on representative KD course and ProjectPopQuiz
        for path in (AMP, PPQ):
            with self.subTest(skip_keyboard=path):
                p = self._open_ctx("paper", 390, 844)
                try:
                    p.goto(ORIGIN + path)
                    self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('a.skip')")
                    p.keyboard.press("Tab")
                    self.assertTrue(p.evaluate("()=>document.activeElement.classList.contains('skip')"))
                    p.keyboard.press("Enter")
                    self.wait(p, "()=>document.activeElement && document.activeElement.id === 'main'")
                    self.assertEqual(p.evaluate("()=>document.activeElement.tagName"), "MAIN")
                finally:
                    p.context.close()

    def test_kd_shared_engine_joy_chip_and_progress_landmarks(self):
        routes = kd_routes()
        self.assertEqual(len(routes), 15, "Expected 15 KD courses")
        p = self._open_ctx("paper", 390, 844)
        try:
            for path in routes:
                with self.subTest(kd=path):
                    p.goto(ORIGIN + path)
                    self.wait(p, "()=>document.readyState==='complete' && !!document.getElementById('readProgress') && !!document.getElementById('joy')")
                    st = p.evaluate("""(sel) => {
                        const pm = document.getElementById('readProgress');
                        const jt = document.getElementById('joyt');
                        const joy = document.getElementById('joy');
                        const sr = joy ? [...joy.querySelectorAll('.sr')].map(e => e.textContent) : [];
                        return {
                            pmInLm: !!(pm && pm.closest(sel)),
                            pmInHeader: !!(pm && pm.closest('header')),
                            jtInLm: !!(jt && jt.closest(sel)),
                            joyHasAriaLabel: joy ? joy.hasAttribute('aria-label') : null,
                            joyText: joy ? joy.textContent : '',
                            joySrCount: sr.length,
                        };
                    }""", LM_SEL)
                    self.assertTrue(st["pmInLm"] and st["pmInHeader"], "#readProgress inside header landmark: %r" % st)
                    self.assertTrue(st["jtInLm"], "#joyt inside landmark: %r" % st)
                    self.assertFalse(st["joyHasAriaLabel"], "#joy must use DOM .sr text instead of overriding aria-label: %r" % st)
                    self.assertIn("Day streak 0", st["joyText"], "#joy accessible text includes streak: %r" % st)
                    self.assertIn("points 0", st["joyText"], "#joy accessible text includes points: %r" % st)
                    self.assertIn("Open My Progress", st["joyText"], "#joy accessible text includes action: %r" % st)
                    self.assertTrue(p.locator("#readProgress").is_visible())
                    info = p.get_by_role("region", name="Course information")
                    self.assertEqual(info.count(), 1, "Course information region present once")
                    self.assertTrue(info.locator('a[href="#help"]').is_visible())
                    self.assertTrue(info.locator("#ftL").is_visible())

            # Scroll progress moves 0 -> >=99 without altering header height on AmpAuditor
            p.goto(ORIGIN + AMP)
            self.wait(p, "()=>document.readyState==='complete' && !!document.getElementById('readProgress')")
            hh_before = p.evaluate("()=>document.querySelector('header').offsetHeight")
            p.evaluate("()=>window.scrollTo(0, document.documentElement.scrollHeight)")
            self.wait(p, "()=>document.getElementById('readProgress').value >= 99")
            hh_after = p.evaluate("()=>document.querySelector('header').offsetHeight")
            self.assertGreaterEqual(p.evaluate("()=>document.getElementById('readProgress').value"), 99)
            self.assertEqual(hh_before, hh_after, "Moving #readProgress into header must not change header layout height")
        finally:
            p.context.close()


class CoursesT11T26DomainAndAliases(OfflineFiles):
    def test_course_domain_oracles_and_aliases(self):
        # Independent Python payback formulas: kwh = savedkw*hours; annual = kwh*rate; payback = cost/annual
        savedkw, hours, cost, rate = 5, 2000, 6000, 0.1
        exp_kwh = savedkw * hours
        exp_annual = exp_kwh * rate
        exp_payback = cost / exp_annual

        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 844})
        try:
            p.goto(ORIGIN + AMP + "#a-simple-payback")
            self.wait(p, "()=>location.hash === '#a-simple-payback' && !!document.querySelector('main h1')")
            skip = p.get_by_role("button", name="Skip the guess")
            if skip.count():
                skip.first.click()
            p.get_by_label("Power avoided", exact=True).fill(str(savedkw))
            p.get_by_label("Hours saved yearly", exact=True).fill(str(hours))
            p.get_by_label("Installed cost", exact=True).fill(str(cost))
            p.get_by_label("Electricity rate", exact=True).fill(str(rate))

            def dd_val(label):
                txt = p.locator("dt", has_text=re.compile("^" + re.escape(label) + "$")).locator("xpath=following-sibling::dd[1]").first.inner_text()
                m = re.search(r"-?\d+(?:\.\d+)?", txt.replace(",", ""))
                self.assertIsNotNone(m, "Numeric output missing for %s: %r" % (label, txt))
                return float(m.group(0)), txt

            kwh_got, kwh_txt = dd_val("Electricity avoided")
            ann_got, ann_txt = dd_val("Annual energy savings")
            pay_got, pay_txt = dd_val("Simple payback")
            self.assertAlmostEqual(kwh_got, exp_kwh, places=2)
            self.assertAlmostEqual(ann_got, exp_annual, places=2)
            self.assertAlmostEqual(pay_got, exp_payback, places=2)
            self.assertIn("kWh", kwh_txt)
            self.assertIn("$", ann_txt)
            self.assertIn("year", pay_txt.lower())

            for h in ("help", "licences"):
                p.goto(ORIGIN + AMP + "#" + h)
                self.wait(p, f"()=>location.hash==='#'+{json.dumps(h)} && !!document.querySelector('main h1')")
                self.assertTrue(p.locator("main h1").is_visible())

            # T22 ProjectPopQuiz footer region and dialog Escape close
            p.goto(ORIGIN + PPQ)
            self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
            ppq_reg = p.get_by_role("region", name="Version, content and licences")
            self.assertEqual(ppq_reg.count(), 1, "ProjectPopQuiz footer wrapped in labelled region")
            for btn_sel, dlg_id in (('[data-open-dlg="helpDlg"]', "helpDlg"), ('[data-open-dlg="licDlg"]', "licDlg")):
                p.locator(btn_sel).first.click()
                self.wait(p, f"()=>document.getElementById({json.dumps(dlg_id)}).open")
                p.keyboard.press("Escape")
                self.wait(p, f"()=>!document.getElementById({json.dumps(dlg_id)}).open")
        finally:
            p.context.close()

        # Verify built 404 alias redirect mappings
        h404 = (SITE / "404.html").read_text(encoding="utf-8")
        for old_path, new_path in (
            ("courses/wattwatcher-energy", "courses/ampauditor-energy-audit"),
            ("courses/auctionacademy-game", "courses/diagramduel-systems-design"),
            ("games/auctionacademy-game", "courses/diagramduel-systems-design"),
            ("courses/pmquiz", "courses/projectpopquiz-exams"),
            ("debtdial-capital", "courses/debtdial-capital"),
        ):
            self.assertIn(f'"{old_path}":"{new_path}"', h404, "Missing 404 redirect mapping: %s -> %s" % (old_path, new_path))


class CoursesT11T26CIWiring(unittest.TestCase):
    def test_t11_t26_ci_wiring_and_import_closure(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        name = "Courses T11-T26 browser and converge suites"
        expected = [
            "builder.test_courses_t11_t26",
            "converge/tests/KD/test_p10_courses.py",
            "converge/tests/KD-App/smoke_kd_grades.py",
            "converge/tests/KD-App/smoke_kd_p2.py",
            "converge/tests/DebtDial/test_amortization_oracle.py",
            "converge/tests/ProjectPopQuiz/smoke_projectpopquiz_p2.py",
            "converge/tests/ProjectPopQuiz/smoke_text_import_retention.py",
        ]
        pt = re.search(r"(?ms)^  page-tests:\n(.*?)(?=^  \w[\w-]*:\n)", wf).group(1)
        self.assertIn("timeout-minutes: 25", pt.split("    steps:")[0], "page-tests job cap stays 25 minutes")
        self.assertIn("timeout-minutes: 12", pt, "Tests per tool page loop timeout stays 12 minutes")

        m = re.search(r"(?ms)^      - name: " + re.escape(name) + r"\n(.*?)(?=^      - name: |\Z)", pt)
        self.assertIsNotNone(m, "Missing Wave 1 page-tests step: " + name)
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
        self.assertEqual(len(ceilings), len(expected), "Command count mismatch: %r" % run_lines)
        self.assertLess(sum(ceilings), cap_s, "Inner ceilings (%ds) must be strictly below step cap (%ds)" % (sum(ceilings), cap_s))
        self.assertGreaterEqual(cap_s - sum(ceilings), 60, "At least 60s slack below step cap")
        for item in expected:
            self.assertEqual(sum(1 for rl in run_lines if item in rl), 1, "Expected once in step: " + item)
        for item in expected[1:]:
            self.assertEqual(wf.count(item), 1, "Converge suite must not be duplicated elsewhere in deploy.yml: " + item)
        for line in wf.splitlines():
            if "for module in " in line:
                self.assertNotIn("test_courses_t11_t26", line, "Keep test_courses_t11_t26 out of Tests per tool page loops")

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
    unittest.main()
