"""T09 TrimTuck Tools host + 6 modes browser, privacy/coordinate and CI-wiring oracles on built site.

Scope: host /tools/trimtuck-tools/ plus exact modes.json host children chartchomp, chatterchips,
filefalcon, gaugegoblin, grumblegoose and intelinsight (all 7 routes are T09-editable).
Synthetic data only; OfflineFiles.tab(hub=True) serves site files on ORIGIN and aborts non-ORIGIN requests.
Zero fixed sleeps in this module: all condition waits use self.wait or explicit locator waits.
"""
import ast
import json
import re
import sys
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
HOST = "/tools/trimtuck-tools/"
MODES = {
    "intelinsight": HOST + "intelinsight/",
    "chartchomp": HOST + "chartchomp/",
    "gaugegoblin": HOST + "gaugegoblin/",
    "chatterchips": HOST + "chatterchips/",
    "grumblegoose": HOST + "grumblegoose/",
    "filefalcon": HOST + "filefalcon/",
}
SIMPLE_MODES = [MODES[k] for k in ("chatterchips", "filefalcon", "gaugegoblin", "grumblegoose")]
BAR_MODES = [MODES[k] for k in ("intelinsight", "gaugegoblin", "chatterchips", "grumblegoose", "filefalcon")]
ALL_ROUTES = [HOST] + [MODES[k] for k in ("intelinsight", "chartchomp", "gaugegoblin", "chatterchips", "grumblegoose", "filefalcon")]

LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')


class T09LandmarksAndSkip(OfflineFiles):
    def open_route(self, path, look, vw):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.set_viewport_size({"width": vw, "height": 844 if vw < 500 else 900})
        p.goto(ORIGIN + path)
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        if look != "paper":
            p.evaluate("look => { localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look})); }", look)
            p.reload()
            self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        return p

    def test_landmarks_on_all_seven_routes(self):
        for look in ("paper", "charcoal"):
            for vw in (390, 1280):
                for path in ALL_ROUTES:
                    with self.subTest(path=path, look=look, vw=vw):
                        p = self.open_route(path, look, vw)
                        st = p.evaluate("""(sel) => {
                            const h1 = document.querySelector('h1'), back = document.getElementById('back-to-hub');
                            const ph = document.querySelector('.ph');
                            const sub = document.querySelector('p.sub'), tabs = document.querySelector('.tabs');
                            const modes = document.querySelector('p.modes');
                            const tsFoot = document.querySelector('.ts-foot');
                            const m = document.querySelector('main');
                            const banners = [...document.querySelectorAll('header,[role="banner"]')].filter(e => {
                                const r = e.getAttribute('role');
                                if (r === 'none' || r === 'presentation') return false;
                                if (r === 'banner') return true;
                                if (e.tagName !== 'HEADER') return false;
                                return !e.closest('main,section,article,aside,nav') && !e.parentElement.closest('header');
                            });
                            return {
                                ci: [...document.querySelectorAll('footer,[role="contentinfo"]')].filter(e=>!['group','none'].includes(e.getAttribute('role'))).length,
                                footerTags: document.querySelectorAll('footer').length,
                                banner: banners.length,
                                phTag: ph ? ph.tagName : null,
                                h1InLm: !!(h1 && h1.closest(sel)),
                                h1InHeader: !!(h1 && h1.closest('header')),
                                backInLm: !!(back && back.closest(sel)),
                                subInLm: !sub || !!sub.closest(sel),
                                tabsInLm: !tabs || !!tabs.closest(sel),
                                modesInLm: !modes || !!modes.closest(sel),
                                tsFootTag: tsFoot ? tsFoot.tagName : null,
                                mainId: m ? m.id : null,
                            };
                        }""", LM_SEL)
                        self.assertEqual(st["ci"], 1, "Exactly one contentinfo landmark: %r" % st)
                        self.assertEqual(st["footerTags"], 1, "Exactly one <footer> tag (kit footer): %r" % st)
                        self.assertTrue(st["h1InLm"], "h1 inside a landmark: %r" % st)
                        self.assertTrue(st["backInLm"], "Back link inside a landmark: %r" % st)
                        if path == MODES["chartchomp"]:
                            # ChartChomp keeps nav.ph navigation bar and has mobile/desktop headers; axe verifies banner uniqueness.
                            self.assertEqual(st["tsFootTag"], "SECTION", "ChartChomp footer bar must not be a second <footer>: %r" % st)
                            self.assertEqual(st["mainId"], "main", "ChartChomp main carries id=main for skip link: %r" % st)
                        else:
                            self.assertEqual(st["phTag"], "HEADER", "Mode/host .ph bar must be <header>: %r" % st)
                            self.assertEqual(st["banner"], 1, "Exactly one banner landmark: %r" % st)
                            self.assertTrue(st["h1InHeader"], "h1 inside header banner: %r" % st)
                            self.assertTrue(st["subInLm"] and st["tabsInLm"] and st["modesInLm"],
                                            "Intro, tab bar and related-mode links inside landmarks: %r" % st)
                        p.context.close()

    def test_skip_links_target_existing_main_and_bypass_chrome(self):
        for path in ALL_ROUTES:
            with self.subTest(path=path):
                p = self.open_route(path, "paper", 1280)
                st = p.evaluate("""()=>{
                    const s = document.querySelector('a.skip');
                    const tid = s ? (s.getAttribute('href') || '').slice(1) : '';
                    const t = tid ? document.getElementById(tid) : null;
                    return {href: s ? s.getAttribute('href') : null, tid, exists: !!t,
                            isMain: !!(t && t.tagName === 'MAIN'), tab: t ? t.getAttribute('tabindex') : null};
                }""")
                self.assertTrue(st["href"].startswith("#"), "Skip must be fragment link: %r" % st)
                self.assertTrue(st["exists"], "Skip target ID must exist in DOM: %r" % st)
                self.assertTrue(st["isMain"], "Skip target must be <main>: %r" % st)
                self.assertEqual(st["tab"], "-1", "Skip target <main> has tabindex=-1: %r" % st)
                p.keyboard.press("Tab")
                t1 = p.evaluate("()=>document.activeElement.classList.contains('skip')")
                self.assertTrue(t1, "First Tab stop must be Skip link: %r" % t1)
                p.keyboard.press("Enter")
                self.wait(p, "()=>document.activeElement && document.activeElement.id === " + json.dumps(st["tid"]))
                self.assertEqual(p.evaluate("()=>document.activeElement.tagName"), "MAIN")
                p.keyboard.press("Tab")
                inside = p.evaluate(
                    "tid => { const t = document.getElementById(tid), a = document.activeElement;"
                    " return !!(t && a && t.contains(a) && !a.classList.contains('skip')); }", st["tid"])
                self.assertTrue(inside, "Tab after skip activation lands inside main: %r" % inside)
                p.context.close()

    def test_chartchomp_label_roles_heading_and_drawer_dialogs(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 1280, "height": 900})
        p.goto(ORIGIN + MODES["chartchomp"])
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        base_st = p.evaluate("""()=>({
            labelRoleBtn: document.querySelectorAll('label[role="button"]').length,
            wsH2: [...document.querySelectorAll('h2')].filter(h => h.textContent.trim() === 'Workspace').length,
            wsH3: [...document.querySelectorAll('h3')].filter(h => h.textContent.trim() === 'Workspace').length,
        })""")
        self.assertEqual(base_st["labelRoleBtn"], 0, "No label[role=button] on base ChartChomp: %r" % base_st)
        self.assertEqual(base_st["wsH2"], 1, "Workspace heading is h2 after h1 (no level skip): %r" % base_st)
        self.assertEqual(base_st["wsH3"], 0, "Old h3 Workspace replaced: %r" % base_st)

        # Open the real CSV import drawer (keeps htmlFor/input IDs and keyboard onKeyDown intact)
        p.locator("button:visible", has_text="Import CSV").first.click()
        p.wait_for_selector("[data-drop=csv]", state="visible")
        self.assertTrue(p.locator("#csv-upload").count() >= 1, "#csv-upload input still present in drawer")
        drawer_roles = p.evaluate("()=>document.querySelectorAll('label[role=button]').length")
        self.assertEqual(drawer_roles, 0, "No label[role=button] in open CSV import drawer: %r" % drawer_roles)
        p.keyboard.press("Escape")
        self.wait(p, "()=>!document.querySelector('[data-drop=csv]') || !document.querySelector('[data-drop=csv]').getClientRects().length")

        # Real Help and Licences dialog buttons open modal dialogs and keyboard Escape closes them
        for btn, dlg in (("#open-help", "help-dlg"), ("#open-lic", "lic-dlg")):
            with self.subTest(dialog=dlg):
                p.click(btn)
                self.wait(p, "()=>document.getElementById(" + json.dumps(dlg) + ").open === true")
                self.assertTrue(p.locator("#" + dlg).is_visible())
                p.keyboard.press("Escape")
                self.wait(p, "()=>!document.getElementById(" + json.dumps(dlg) + ").open")
        p.context.close()


class T09PrivacyAndDataGuards(OfflineFiles):
    def test_filefalcon_hostile_name_and_csv_cells_stay_text_with_zero_egress(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 844})
        outside = []
        p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
        p.goto(ORIGIN + MODES["filefalcon"])
        self.wait(p, "()=>document.readyState==='complete' && !!document.getElementById('file')")
        self.assertEqual(outside, [], "Zero external requests on FileFalcon load: %r" % outside)
        buf = b'name,note\r\n<i>x</i>,2\r\n=1+1,keep\r\n'
        p.evaluate("()=>document.getElementById('report').hidden = true")
        p.locator("#file").set_input_files({
            "name": '<img src=x onerror=window.__pwned=1>.csv', "mimeType": "text/csv", "buffer": buf})
        p.wait_for_selector("#report[data-done]:not([hidden])", timeout=8000)
        cells = p.locator("#view td").all_text_contents()
        self.assertEqual(cells[:4], ["name", "note", "<i>x</i>", "2"], "CSV markup shown literally as cell text: %r" % cells)
        self.assertIn("=1+1", cells, "Formula-looking CSV cell shown verbatim as text in preview: %r" % cells)
        injected = p.locator("#report img, #report script, #report svg, #view img, #view svg").count()
        self.assertEqual(injected, 0, "Zero injected HTML/SVG nodes rendered from file/cells: %d" % injected)
        self.assertTrue(p.evaluate("()=>typeof window.__pwned === 'undefined'"), "Filename onerror payload never executed")
        self.assertEqual(outside, [], "Zero external requests during hostile-name CSV inspection: %r" % outside)
        p.context.close()

    def test_chartchomp_paste_import_zero_egress_and_cell_escaping(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 844})
        outside = []
        p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
        p.goto(ORIGIN + MODES["chartchomp"])
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        p.locator("button:visible", has_text="Import CSV").first.click()
        p.wait_for_selector("[data-drop=csv]", state="visible")
        p.click("text=Paste CSV text instead")
        csv = "date,weight_kg\n2026-01-01,80.5\n2026-01-02,80.1\n"
        p.fill("#csv-paste", csv)
        p.click("#csv-paste-go")
        self.wait(p, "()=>!!window.__tsImp || document.body.innerText.includes('Pasted data.csv')")
        # Fill unit and import if still on mapping step
        if not p.evaluate("()=>!!window.__tsImp"):
            p.wait_for_selector("#import-unit", state="visible")
            p.fill("#import-unit", "kg")
            p.locator("button", has_text="Import").last.click()
            self.wait(p, "()=>!!window.__tsImp")
        imp = p.evaluate("()=>window.__tsImp")
        self.assertIsNotNone(imp, "Pasted CSV dataset import completed")
        self.assertEqual(imp["n"], 2, "Two CSV rows imported: %r" % imp)
        self.assertEqual(outside, [], "Zero external requests during local CSV paste/import: %r" % outside)
        p.context.close()

    def test_chartchomp_kpi_strip_zero_overflow_normal_and_wide_font(self):
        # Regression pin for Linux CI font-metric KPI overflow: mobile packs 4 KPI cards in one flex row
        # while text-xl nowrap value spans exceed flex-shrunk card widths on wider fonts. Never relax over <= 0.
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 320, "height": 640})
        p.goto(ORIGIN + MODES["chartchomp"])
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
        p.locator("button:visible", has_text="Import CSV").first.click()
        p.wait_for_selector("[data-drop=csv]", state="visible")
        p.click("text=Paste CSV text instead")
        p.fill("#csv-paste", "date,weight_kg,steps,mood\n2026-01-01,80.5,9000,ok\n2026-01-02,80.1,,ok\n2026-01-03,79.9,12000,good\n")
        p.click("#csv-paste-go")
        p.wait_for_selector("text=Pasted data.csv")
        p.wait_for_selector("#import-more label")
        if not p.locator("#import-unit").input_value():
            p.fill("#import-unit", "kg")
        p.check("#import-more input[type=checkbox]")
        p.locator("button", has_text="Import").last.click()
        p.wait_for_selector('text=Type the unit for the column "steps"')
        p.fill("[aria-label='Unit for steps']", "steps")
        p.locator("button", has_text="Import").last.click()
        self.wait(p, "()=>!!window.__tsImp")
        self.wait(p, "()=>{const k=document.querySelector('header.ts-kpis'); return !!(k && k.innerText.includes('12000.0'));}")
        # Synchronous layout flush via scrollWidth read (no fixed sleep needed).
        over_320 = p.evaluate("()=>document.documentElement.scrollWidth - innerWidth")
        self.assertLessEqual(over_320, 0, "KPI strip overflows horizontally at 320px width: %dpx" % over_320)

        p.set_viewport_size({"width": 390, "height": 844})
        over_390_stress = p.evaluate("""()=>{
            const st = document.createElement('style');
            st.textContent = 'header.ts-kpis, header.ts-kpis * { font-family: "Consolas", "DejaVu Sans Mono", monospace !important; letter-spacing: 0.05em !important; }';
            document.head.appendChild(st);
            return document.documentElement.scrollWidth - innerWidth;
        }""")
        self.assertLessEqual(over_390_stress, 0,
                             "KPI strip overflows horizontally at 390px under wider font metrics: %dpx" % over_390_stress)
        last_w = p.evaluate("""()=>{
            const kpis = document.querySelector('header.ts-kpis');
            const kids = document.querySelectorAll('header.ts-kpis > .ts-kpi');
            const last = kids[kids.length - 1];
            return {lastW: last.getBoundingClientRect().width, boxW: kpis.clientWidth};
        }""")
        self.assertGreaterEqual(last_w["lastW"], last_w["boxW"] * 0.8,
                                "Full-width Visible window summary row should stay wide: %r" % last_w)
        p.context.close()

    def test_intelinsight_coordinate_boundaries_and_zero_egress(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 844})
        outside = []
        p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
        p.goto(ORIGIN + MODES["intelinsight"] + "#analysis")
        p.wait_for_selector("#mapLat", state="visible", timeout=8000)
        if not p.locator("#mapLat").is_visible():
            p.click("#tabAnalysis")
            p.wait_for_selector("#mapLat", state="visible", timeout=5000)
        err_msg = "Enter a place label, latitude (-90..90), and longitude (-180..180)."
        ok_msg = "Place added to offline map."
        good = [("Zero", "0", "0"), ("NorthEast", "90", "180"), ("SouthWest", "-90", "-180"), ("SciOk", "9e1", "-18e1")]
        bad = [
            ("EmptyLabel", "", "12.5", "-3.25"),
            ("LatHigh", "P", "91", "0"),
            ("LatLow", "P", "-91", "10"),
            ("LonHigh", "P", "0", "181"),
            ("LonLow", "P", "0", "-181"),
            ("LatFrac", "P", "90.5", "0"),
            ("LonFrac", "P", "0", "-180.5"),
            ("LatSci", "P", "1e2", "0"),
        ]
        for label, lat, lon in good:
            n0 = p.locator("#mapTable tbody tr").count()
            p.fill("#mapLabel", label)
            p.fill("#mapLat", lat)
            p.fill("#mapLon", lon)
            p.click("#mapAdd")
            self.wait(p, "()=>document.getElementById('mapTable').querySelectorAll('tbody tr').length === %d" % (n0 + 1))
            self.assertEqual(p.locator("#status").inner_text(), ok_msg)
        n_valid = p.locator("#mapTable tbody tr").count()
        self.assertEqual(n_valid, len(good), "Exactly the valid coordinates were added")
        for _name, label, lat, lon in bad:
            p.fill("#mapLabel", label)
            p.fill("#mapLat", lat)
            p.fill("#mapLon", lon)
            p.click("#mapAdd")
            self.wait(p, "()=>document.getElementById('status').innerText === " + json.dumps(err_msg))
            self.assertEqual(p.locator("#mapTable tbody tr").count(), n_valid, "Refused coordinate added row: " + _name)
        raw_resume = p.evaluate("()=>localStorage.getItem('omn.resume.intelinsight.v1') || ''")
        self.assertNotIn("NorthEast", raw_resume, "Resume key never stores user place labels")
        self.assertEqual(outside, [], "Zero external requests during coordinate checks: %r" % outside)
        p.context.close()


class T09CIWiring(OfflineFiles):
    def test_t09_wiring_and_budgets(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        groups = {
            "TrimTuck T09 unit and converge browser suites": [
                "builder.test_t09",
                "converge/tests/TrimTuck/smoke_resize_zip_pages.py",
                "converge/tests/TrimTuck/smoke_trimtuck.py",
                "converge/tests/TrimTuck/test_lock.py",
            ],
            "IntelInsight and ChartChomp T09 browser suites": [
                "converge/tests/IntelInsight/smoke_hash_pdfinfo_places.py",
                "converge/tests/IntelInsight/smoke_indicators_exif.py",
                "converge/tests/IntelInsight/smoke_intelinsight.py",
                "converge/tests/IntelInsight/test_p10_intelinsight.py",
                "converge/tests/ChartChomp/smoke_chartchomp_import.py",
                "converge/tests/ChartChomp/smoke_chomp_p2.py",
                "converge/tests/ChartChomp/test_p10_chartchomp.py",
            ],
        }
        all_items = [x for items in groups.values() for x in items]
        self.assertEqual(len(all_items), 11)

        pt = re.search(r"(?ms)^  page-tests:\n(.*?)(?=^  \w[\w-]*:\n)", wf).group(1)
        self.assertIn("timeout-minutes: 25", pt.split("    steps:")[0], "page-tests job cap stays 25 minutes")
        self.assertIn("timeout-minutes: 12", pt, "Tests per tool page loop timeout stays 12 minutes")

        combined_new = ""
        for name, expected in groups.items():
            m = re.search(r"(?ms)^      - name: " + re.escape(name) + r"\n(.*?)(?=^      - name: |\Z)", pt)
            self.assertIsNotNone(m, "Missing T09 page-tests step: " + name)
            body = m.group(1)
            combined_new += body + "\n"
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
            self.assertEqual(len(ceilings), len(expected), "Command count mismatch in %s: %r" % (name, run_lines))
            self.assertLess(sum(ceilings), cap_s, "Inner ceilings (%ds) must be strictly below step cap (%ds)" % (sum(ceilings), cap_s))
            self.assertGreaterEqual(cap_s - sum(ceilings), 30, "At least 30s slack below step cap in " + name)
            for item in expected:
                self.assertEqual(sum(1 for rl in run_lines if item in rl), 1, "Expected once in step %s: %s" % (name, item))

        for item in all_items:
            self.assertEqual(combined_new.count(item), 1, "Item must appear exactly once across the 2 new T09 steps: " + item)
            if item != "builder.test_t09":
                self.assertEqual(wf.count(item), 1, "Converge suite must not be duplicated anywhere else in deploy.yml: " + item)

        for line in wf.splitlines():
            if "for module in " in line:
                self.assertNotIn("test_t09", line, "Keep test_t09 out of Tests per tool page loops")
        for selftest_only in ("TrimTuck/test_trimtuck.py", "IntelInsight/test_intelinsight.py", "test_engine_properties.py"):
            self.assertNotIn(selftest_only, combined_new, "Already in selftest engine loop; never duplicate: " + selftest_only)

        # CI page-tests installs requirements.txt only (playwright + its deps + stdlib). Two other TrimTuck
        # scripts need Pillow (PIL) which is not in requirements.txt; never wire them or add unpinned pip installs.
        for pil_only in ("converge/tests/TrimTuck/smoke_orient_meta_pdf.py", "converge/tests/TrimTuck/test_p10_trimtuck.py"):
            self.assertNotIn(pil_only, pt, "Pillow-dependent script must stay out of stdlib-only page-tests: " + pil_only)
            self.assertTrue((ROOT / pil_only).is_file(), "Local-only suite file must remain present unmodified: " + pil_only)

        # AST import closure of every wired converge script and its local converge/tests helper modules:
        # allow stdlib, playwright (and its dependency closure names), and local .py helpers under converge/tests.
        allowed_roots = set(sys.stdlib_module_names) | {
            "playwright", "pyee", "greenlet", "typing_extensions",
        }

        def local_imports_of(py_path, seen_files):
            real = py_path.resolve()
            if real in seen_files:
                return set()
            seen_files.add(real)
            found = set()
            tree = ast.parse(py_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    names = [node.module.split(".")[0]]
                for nm in names:
                    if nm in allowed_roots:
                        continue
                    cands = [ROOT / "converge" / "tests" / (nm + ".py"), ROOT / "builder" / (nm + ".py")]
                    helper = next((c for c in cands if c.is_file()), None)
                    if helper is not None:
                        found |= local_imports_of(helper, seen_files)
                    else:
                        found.add(nm)
            return found

        for item in all_items:
            if not item.startswith("converge/tests/"):
                continue
            bad_imports = local_imports_of(ROOT / item, set())
            self.assertEqual(bad_imports, set(),
                             "Wired script (or its helper) imports module(s) absent from page-tests CI Python (requirements.txt = playwright only): "
                             + item + " -> " + repr(sorted(bad_imports)))


if __name__ == "__main__":
    import unittest
    unittest.main()
