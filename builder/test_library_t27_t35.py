"""Library T27-T35 (8 Library modes + shelves, aliases, agents.txt, CI wiring) browser and contract oracles.

Scope: all 8 modes with host == "library" in builder/modes.json plus /library/, 6 shelf sample routes,
/404.html Library redirect entries, and site/library/free-apps/agents.txt.
Zero fixed sleeps; always arrow functions in wait_for_function; synthetic inputs only.
"""
import ast
import json
import re
import sys
import unittest
from pathlib import Path

from builder.browser_harness import ORIGIN, SITE, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]

LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')

LIBRARY_MODES = [
    ("library/ballotbadger", "main"),
    ("library/cook", "index-list"),
    ("library/drilldingo", "main"),
    ("library/free-apps", "main"),
    ("library/gizmogecko", "main"),
    ("library/pageparrot", "main"),
    ("library/promptpantry", "main"),
    ("library/watch-and-learn", "channel-list-container"),
]

SHELF_SAMPLES = [
    "/library/",
    "/library/guides/camera-care/",
    "/library/bookmarklets/hide-common-ads/",
    "/library/userscripts/copy-selected-links-as-markdown/",
    "/library/notes/improve-writing-prompt/",
    "/library/quizzes/camera-care-check/",
    "/library/tables/canada-frost-dates/",
]

WIRED_CONVERGE = [
    "converge/tests/SpoonSpool/smoke_spoonspool.py",
    "converge/tests/SpoonSpool/smoke_spoonspool_p2.py",
    "converge/tests/SpoonSpool/test_dough.py",
    "converge/tests/PlaylistProf/smoke_playlistprof_p2.py",
    "converge/tests/PlaylistProf/test_p10_playlistprof.py",
]


class LibraryT27T35ModesAndEngine(OfflineFiles):
    def _open_ctx(self, look, vw, vh):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        p.set_viewport_size({"width": vw, "height": vh})
        if look != "paper":
            p.goto(ORIGIN + "/")
            p.evaluate("look => localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look}))", look)
        return p

    def test_library_modes_landmarks_skip_and_layout(self):
        modes_data = json.loads((ROOT / "builder" / "modes.json").read_text(encoding="utf-8"))
        lib_keys = sorted(k for k, v in modes_data.items() if isinstance(v, dict) and v.get("host") == "library")
        self.assertEqual(lib_keys, sorted(m for m, _ in LIBRARY_MODES), "Expected exact 8 Library modes")
        for look in ("paper", "charcoal"):
            for vw, vh in ((390, 844), (1280, 800)):
                p = self._open_ctx(look, vw, vh)
                perrs = []
                outside = []
                p.on("pageerror", lambda e: perrs.append(str(e)))
                p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
                try:
                    for route, _ in LIBRARY_MODES:
                        path = f"/{route}/"
                        with self.subTest(path=path, look=look, vw=vw):
                            p.goto(ORIGIN + path)
                            self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
                            st = p.evaluate("""(sel) => {
                                const h1 = document.querySelector('h1');
                                const back = document.getElementById('back-to-hub');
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
                                    ci: ciEls.length,
                                    kitFooter: document.querySelectorAll('footer.omn-frame-kit').length,
                                    ban: banners.length,
                                    h1InLm: !!(h1 && h1.closest(sel)),
                                    backInLm: !!(back && back.closest(sel)),
                                    ovf: document.documentElement.scrollWidth > innerWidth,
                                    sw: document.documentElement.scrollWidth,
                                    iw: innerWidth,
                                };
                            }""", LM_SEL)
                            self.assertEqual(st["ci"], 1, "Single contentinfo landmark on %s: %r" % (path, st))
                            self.assertEqual(st["kitFooter"], 1, "Single kit footer on %s: %r" % (path, st))
                            self.assertEqual(st["ban"], 1, "Single banner landmark on %s: %r" % (path, st))
                            self.assertTrue(st["h1InLm"], "h1 inside landmark on %s: %r" % (path, st))
                            self.assertTrue(st["backInLm"], "#back-to-hub inside landmark on %s: %r" % (path, st))
                            self.assertFalse(st["ovf"], "Horizontal overflow on %s (%d > %d)" % (path, st["sw"], st["iw"]))
                    self.assertEqual(perrs, [], "Page errors on %s %d: %r" % (look, vw, perrs))
                    self.assertEqual(outside, [], "External requests on %s %d: %r" % (look, vw, outside))
                finally:
                    p.context.close()

        # Skip-link keyboard bypass on all 7 editable Library modes
        for route, target_id in LIBRARY_MODES:
            if route == "library/promptpantry":
                continue
            path = f"/{route}/"
            with self.subTest(skip_keyboard=path, target_id=target_id):
                p = self._open_ctx("paper", 390, 844)
                try:
                    p.goto(ORIGIN + path)
                    self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('a.skip')")
                    if route == "library/cook":
                        # First-run help dialog may open automatically on SpoonSpool
                        if p.locator("#help[open]").count():
                            p.keyboard.press("Escape")
                            self.wait(p, "()=>!document.querySelector('#help[open]')")
                    p.keyboard.press("Tab")
                    self.assertTrue(p.evaluate("()=>document.activeElement && document.activeElement.classList.contains('skip')"),
                                    "First Tab must land on skip link on %s" % path)
                    p.keyboard.press("Enter")
                    p.wait_for_function("tid => document.activeElement && document.activeElement.id === tid", arg=target_id)
                finally:
                    p.context.close()

    def test_sourcesifter_headings_scroll_links_and_single_export(self):
        p = self._open_ctx("paper", 1280, 800)
        try:
            p.goto(ORIGIN + "/library/free-apps/")
            self.wait(p, "()=>document.readyState==='complete' && document.querySelectorAll('#shelfBrowse .shelf-box').length > 0")

            h_check = p.evaluate("""() => ({
                mainTabindex: document.getElementById('main').getAttribute('tabindex'),
                shelfH2: document.querySelectorAll('#shelfBrowse h2').length,
                shelfH3: document.querySelectorAll('#shelfBrowse h3').length,
            })""")
            self.assertEqual(h_check["mainTabindex"], "-1", "#main needs tabindex='-1' for skip bypass")
            self.assertGreaterEqual(h_check["shelfH2"], 2, "Expected >=2 #shelfBrowse h2 headings")
            self.assertEqual(h_check["shelfH3"], 0, "Expected 0 #shelfBrowse h3 headings")

            # Open #moreBox and #whereToFind and check headings, scroll regions, and link underlines
            p.locator("#moreBox > summary").click()
            self.wait(p, "()=>document.getElementById('moreBox').open")
            p.locator("#whereToFind > summary").click()
            self.wait(p, "()=>document.getElementById('whereToFind').open")

            def heading_jumps():
                return p.evaluate("""() => {
                    const hs = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')]
                        .filter(el => el.offsetParent !== null || el.getClientRects().length > 0)
                        .map(el => Number(el.tagName[1]));
                    const skips = [];
                    for (let i = 1; i < hs.length; i++) {
                        if (hs[i] > hs[i - 1] + 1) skips.push([hs[i - 1], hs[i]]);
                    }
                    return {hs, skips};
                }""")

            hj_vis = heading_jumps()
            self.assertEqual(hj_vis["skips"], [], "Heading level skip with #libraryView visible: %r" % hj_vis)

            details = p.evaluate("""() => {
                const wtfH2 = document.querySelectorAll('#whereToFind h2').length;
                const wtfH4 = document.querySelectorAll('#whereToFind h4').length;
                const regions = {};
                for (const id of ['sourceDetail', 'legacyGuide', 'historyGuide']) {
                    const el = document.getElementById(id);
                    regions[id] = {
                        tabindex: el ? el.getAttribute('tabindex') : null,
                        role: el ? el.getAttribute('role') : null,
                        label: el ? (el.getAttribute('aria-label') || '').trim() : '',
                    };
                }
                const unUnderlined = [...document.querySelectorAll('#moreBox a')]
                    .filter(a => a.getClientRects().length > 0)
                    .filter(a => !getComputedStyle(a).textDecorationLine.includes('underline'))
                    .map(a => a.textContent.trim());
                return {wtfH2, wtfH4, regions, unUnderlined};
            }""")
            self.assertEqual(details["wtfH2"], 1, "Expected 1 h2 inside #whereToFind")
            self.assertEqual(details["wtfH4"], 0, "Expected 0 h4 inside #whereToFind")
            for rid, meta in details["regions"].items():
                self.assertEqual(meta["tabindex"], "0", "%s needs tabindex='0'" % rid)
                self.assertEqual(meta["role"], "region", "%s needs role='region'" % rid)
                self.assertTrue(bool(meta["label"]), "%s needs non-empty aria-label" % rid)
            self.assertEqual(details["unUnderlined"], [], "Links in #moreBox must be underlined: %r" % details["unUnderlined"])

            # Verify zero heading-order skip while searching (#libraryView hidden)
            p.locator("#search").fill("python")
            self.wait(p, "()=>document.getElementById('libraryView').hidden === true")
            hj_hid = heading_jumps()
            self.assertEqual(hj_hid["skips"], [], "Heading level skip with #libraryView hidden: %r" % hj_hid)

            # Intercept anchor click so we count exact download events fired by #downloadJson
            p.evaluate("""() => {
                window.__dlNames = [];
                const orig = HTMLAnchorElement.prototype.click;
                HTMLAnchorElement.prototype.click = function () {
                    if (this.hasAttribute('download')) {
                        window.__dlNames.push(this.getAttribute('download'));
                        return;
                    }
                    return orig.call(this);
                };
            }""")
            p.locator("#downloadJson").click()
            self.wait(p, "()=>window.__dlNames.length >= 1")
            dl_names = p.evaluate("()=>window.__dlNames")
            self.assertEqual(len(dl_names), 1, "#downloadJson must trigger exactly 1 download, got %r" % dl_names)
        finally:
            p.context.close()

    def test_promptpantry_xss_safe_preview_and_zero_egress(self):
        p = self._open_ctx("paper", 1280, 800)
        outside = []
        p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
        try:
            p.goto(ORIGIN + "/library/promptpantry/")
            self.wait(p, "()=>document.readyState==='complete' && !!document.getElementById('pp-new')")
            p.locator("#pp-new").click()
            self.wait(p, "()=>!document.getElementById('pp-v-edit').hidden")
            p.locator("#pp-e-title").fill("XSS check prompt")
            body_field = p.locator("#pp-e-fields textarea, #pp-e-fields input[type='text']").first
            xss_body = '<img src=x onerror="window.__pp_xss=1"> Hello {{target}}'
            body_field.fill(xss_body)
            p.locator("#pp-e-save").click()
            self.wait(p, "()=>!document.getElementById('pp-v-use').hidden")
            slot_input = p.locator("#pp-u-form input, #pp-u-form textarea").first
            if slot_input.count():
                slot_input.fill('<script>window.__pp_xss=2</script>')
            pv = p.evaluate("""() => {
                const el = document.getElementById('pp-pv');
                return {
                    xss: window.__pp_xss,
                    text: el ? el.textContent : '',
                    childTags: el ? [...el.querySelectorAll('*')].map(c => c.tagName) : [],
                };
            }""")
            self.assertIsNone(pv["xss"], "XSS payload must never execute: %r" % pv)
            self.assertIn('<img src=x onerror="window.__pp_xss=1">', pv["text"])
            self.assertEqual(pv["childTags"], [], "Preview must render literal text, no HTML elements: %r" % pv)
            self.assertEqual(outside, [], "Zero external requests in PromptPantry: %r" % outside)
        finally:
            p.context.close()

    def test_library_shelves_aliases_and_agents_txt(self):
        p = self._open_ctx("paper", 390, 844)
        outside = []
        p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
        try:
            for path in SHELF_SAMPLES:
                with self.subTest(shelf_path=path):
                    resp = p.goto(ORIGIN + path)
                    self.assertEqual(resp.status, 200, "Expected HTTP 200 on %s" % path)
                    self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('h1')")
                    ovf = p.evaluate("()=>document.documentElement.scrollWidth > innerWidth")
                    self.assertFalse(ovf, "Horizontal overflow on %s" % path)
            self.assertEqual(outside, [], "Zero external requests on Library shelves: %r" % outside)
        finally:
            p.context.close()

        h404 = (SITE / "404.html").read_text(encoding="utf-8")
        for old_path, new_path in (
            ("recipes/spoonspool-recipes", "library/cook"),
            ("references/sourcesifter-github-catalogue", "library/free-apps"),
            ("tools/yapyard-ai-chat", "library/promptpantry"),
            ("references/playlistprof-youtube-channels", "library/watch-and-learn"),
        ):
            self.assertIn(f'"{old_path}":{{"to":"{new_path}"', h404, "Missing 404 Library redirect: %s -> %s" % (old_path, new_path))

        agents = SITE / "library" / "free-apps" / "agents.txt"
        self.assertTrue(agents.is_file(), "Missing built agents.txt")
        lines = [l for l in agents.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertGreaterEqual(len(lines), 10, "Expected header and project entries in agents.txt")
        self.assertTrue("SourceSifter" in lines[0] or "catalogue" in lines[0].lower(),
                        "Unexpected agents.txt header line: %r" % lines[0])


class LibraryT27T35CIWiring(unittest.TestCase):
    def test_library_ci_wiring_and_import_closure(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        name = "Library T27-T35 browser and converge suites"
        expected = ["builder.test_library_t27_t35"] + WIRED_CONVERGE
        pt = re.search(r"(?ms)^  page-tests:\n(.*?)(?=^  \w[\w-]*:\n)", wf).group(1)
        self.assertIn("timeout-minutes: 25", pt.split("    steps:")[0], "page-tests job cap stays 25 minutes")
        self.assertIn("timeout-minutes: 12", pt, "Tests per tool page loop timeout stays 12 minutes")
        self.assertNotIn("test_p10_spoonspool.py", pt, "test_p10_spoonspool.py already runs in browser (0)")

        m = re.search(r"(?ms)^      - name: " + re.escape(name) + r"\n(.*?)(?=^      - name: |\Z)", pt)
        self.assertIsNotNone(m, "Missing Wave 2 page-tests step: " + name)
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
        self.assertLessEqual(sum(ceilings), 240, "Inner ceilings (%ds) exceed 240s budget" % sum(ceilings))
        self.assertLess(sum(ceilings), cap_s, "Inner ceilings (%ds) must be strictly below step cap (%ds)" % (sum(ceilings), cap_s))
        self.assertGreaterEqual(cap_s - sum(ceilings), 60, "At least 60s slack below step cap")
        for item in expected:
            self.assertEqual(sum(1 for rl in run_lines if item in rl), 1, "Expected once in step: " + item)
        for item in WIRED_CONVERGE:
            self.assertEqual(wf.count(item), 1, "Converge suite must not be duplicated elsewhere in deploy.yml: " + item)
        for line in wf.splitlines():
            if "for module in " in line:
                self.assertNotIn("test_library_t27_t35", line, "Keep test_library_t27_t35 out of Tests per tool page loops")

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

        for item in WIRED_CONVERGE:
            bad_imports = ext_imports(ROOT / item, set())
            self.assertEqual(bad_imports, set(),
                             "Wired script imports modules absent from stdlib+playwright CI page-tests: " + item + " -> " + repr(sorted(bad_imports)))


if __name__ == "__main__":
    unittest.main()
