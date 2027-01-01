"""T08 DiceDigest Board Game Guides host + modes browser, privacy and CI-wiring oracles on built site.

Scope: host /games/dicedigest-board-game-guides/ plus exact modes.json children buzzerbeaver,
cluecaboodle, doodledandy, puzzleplatypus and yarnyeti. ElementalEon is owned by its own lane and is
READ-ONLY here: only route load and back-link integrity are asserted on it (landmark and
label-content-name findings are handed off, never asserted as patched in T08).
Synthetic data only; service workers blocked and non-ORIGIN requests aborted by OfflineFiles.
"""
import json
import re
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
HOST = "/games/dicedigest-board-game-guides/"
MODES = {
    "buzzerbeaver": HOST + "buzzerbeaver/",
    "cluecaboodle": HOST + "cluecaboodle/",
    "doodledandy": HOST + "doodledandy/",
    "puzzleplatypus": HOST + "puzzleplatypus/",
    "yarnyeti": HOST + "yarnyeti/",
}
EDITABLE_ROUTES = [HOST] + [MODES[k] for k in ("buzzerbeaver", "cluecaboodle", "doodledandy", "puzzleplatypus", "yarnyeti")]
EE_ROUTE = HOST + "elementaleon/"
WIKI = "https://en.wiktionary.org/w/api.php"

LM_SEL = ('header,main,nav,footer,aside,section,[role="banner"],[role="main"],[role="navigation"],'
          '[role="region"],[role="contentinfo"]')


class T08LandmarksAndSkip(OfflineFiles):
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

    def test_landmarks_on_six_editable_routes(self):
        for look in ("paper", "charcoal"):
            for vw in (390, 1280):
                for path in EDITABLE_ROUTES:
                    with self.subTest(path=path, look=look, vw=vw):
                        p = self.open_route(path, look, vw)
                        st = p.evaluate("""(sel) => {
                            const h1 = document.querySelector('h1');
                            const back = document.getElementById('back-to-hub');
                            const bodyH2Outside = [...document.querySelectorAll('body > h2')].filter(e => !e.closest(sel)).length;
                            const ph = document.querySelector('.ph');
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
                                h1c: document.querySelectorAll('h1').length,
                                h1InLm: !!(h1 && h1.closest(sel)),
                                h1InHeader: !!(h1 && h1.closest('header')),
                                backInLm: !!(back && back.closest(sel)),
                                bodyH2Outside,
                                phTag: ph ? ph.tagName : null,
                            };
                        }""", LM_SEL)
                        self.assertEqual(st["ci"], 1, "Exactly one contentinfo landmark: %r" % st)
                        self.assertEqual(st["footerTags"], 1, "Exactly one <footer> tag (kit footer): %r" % st)
                        self.assertEqual(st["banner"], 1, "Exactly one banner landmark: %r" % st)
                        self.assertEqual(st["h1c"], 1, "Exactly one h1: %r" % st)
                        self.assertTrue(st["h1InLm"], "h1 inside a landmark: %r" % st)
                        self.assertTrue(st["backInLm"], "Back/home link inside a landmark: %r" % st)
                        self.assertEqual(st["bodyH2Outside"], 0, "No body-direct h2 outside landmarks: %r" % st)
                        if path != HOST:
                            self.assertEqual(st["phTag"], "HEADER", "Mode .ph bar is a <header>: %r" % st)
                            self.assertTrue(st["h1InHeader"], "Mode h1 inside header banner: %r" % st)
                        p.context.close()

    def test_skip_links_bypass_chrome_on_six_editable_routes(self):
        for path in EDITABLE_ROUTES:
            with self.subTest(path=path):
                p = self.open_route(path, "paper", 390)
                expected_id = "root" if path == HOST else "main"
                st = p.evaluate("""()=>{
                    const s = document.querySelector('a.skip');
                    const tid = s ? (s.getAttribute('href') || '').slice(1) : '';
                    const t = tid ? document.getElementById(tid) : null;
                    return {href: s ? s.getAttribute('href') : null, tid, exists: !!t,
                            isMain: !!(t && t.tagName === 'MAIN'), tab: t ? t.getAttribute('tabindex') : null};
                }""")
                self.assertEqual(st["tid"], expected_id, "Skip fragment target id: %r" % st)
                self.assertTrue(st["exists"] and st["isMain"], "Skip target exists and is <main>: %r" % st)
                self.assertEqual(st["tab"], "-1", "Skip target main has tabindex=-1: %r" % st)
                p.keyboard.press("Tab")
                t1 = p.evaluate("()=>({cls:document.activeElement.className, tag:document.activeElement.tagName})")
                self.assertEqual(t1["cls"], "skip", "First Tab stop is Skip link: %r" % t1)
                p.keyboard.press("Enter")
                self.wait(p, "()=>document.activeElement && document.activeElement.id === " + json.dumps(expected_id))
                self.assertEqual(p.evaluate("()=>document.activeElement.tagName"), "MAIN")
                p.keyboard.press("Tab")
                inside = p.evaluate(
                    "tid => { const t = document.getElementById(tid), a = document.activeElement;"
                    " return !!(t && a && t.contains(a) && !a.classList.contains('skip')); }", expected_id)
                self.assertTrue(inside, "Tab after skip activation lands inside main: %r" % inside)
                p.context.close()

    def test_elementaleon_route_loads_read_only_scope_guard(self):
        # ElementalEon source is owned by another lane and untouched by T08. Only assert the
        # route still loads cleanly and offers its DiceDigest back link (no landmark claims here).
        p = self.open_route(EE_ROUTE, "paper", 390)
        st = p.evaluate("""()=>{
            const h1 = document.querySelector('h1');
            const back = document.getElementById('back-to-hub');
            return {h1: h1 ? h1.textContent.trim() : '', backHref: back ? back.getAttribute('href') : null,
                    backLabel: back ? back.getAttribute('aria-label') : null};
        }""")
        self.assertEqual(st["h1"], "ElementalEon")
        self.assertEqual(st["backHref"], "../")
        self.assertIn("DiceDigest", st["backLabel"] or "")
        p.context.close()


class T08PrivacyAndJourneys(OfflineFiles):
    def test_cluecaboodle_wiktionary_only_after_explicit_origin_tap(self):
        # Detail 84/85 B1 boundary and test_cluecaboodle guard: zero outside requests on load or
        # rhyme search; exactly one mocked Wiktionary API request on explicit origin button tap.
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 844})
        outside = []
        p.on("request", lambda r: outside.append(r.url) if not r.url.startswith((ORIGIN, "data:", "blob:")) else None)
        p.goto(ORIGIN + MODES["cluecaboodle"])
        self.wait(p, "()=>document.readyState==='complete' && !!document.getElementById('roll')")
        p.get_by_role("button", name="Rhyme", exact=True).click()
        p.get_by_label("Word to rhyme").fill("cat")
        p.get_by_role("button", name="Find rhymes", exact=True).click()
        p.locator("#ww-out h3", has_text="cat").wait_for()
        self.assertEqual(outside, [], "No outside request during load or offline rhyme search: %r" % outside)
        self.assertNotIn("Clipping of catalogue", p.locator("#ww-origin").inner_text(), "Origin text hidden before tap")

        api_seen = []
        def answer(route):
            api_seen.append(route.request.url)
            route.fulfill(
                json={"query": {"pages": [{"title": "cat", "extract":
                     "== English ==\n=== Etymology 1 ===\nFrom Middle English <b>cat</b>.\n=== Etymology 2 ===\nClipping of catalogue."}]}},
                headers={"access-control-allow-origin": "*"})
        # Registered after tab() routes so Playwright LIFO runs this mock before the abort route.
        p.route(WIKI + "?*", answer)
        p.get_by_role("button", name="Show the origin of cat here (asks Wiktionary)", exact=True).click()
        self.wait(p, "()=>document.getElementById('ww-origin') && document.getElementById('ww-origin').innerText.includes('Clipping of catalogue.')")
        self.assertEqual(len(api_seen), 1, "Exactly one Wiktionary API call after tap: %r" % api_seen)
        self.assertIn("titles=cat", api_seen[0])
        self.assertEqual(len(outside), 1, "Only the Wiktionary API call left ORIGIN: %r" % outside)
        self.assertEqual(p.locator("#ww-origin b").count(), 0, "Wiktionary HTML tags rendered as text, never HTML")
        p.context.close()

    def test_dicedigest_scorepad_leader_and_persistence(self):
        p = self.tab(hub=True)
        p.set_viewport_size({"width": 390, "height": 844})
        p.goto(ORIGIN + HOST)
        self.wait(p, "()=>document.readyState==='complete' && !!document.querySelector('details.picker summary')")
        p.click("details.picker summary")
        p.select_option("#pk-p", "2")
        p.click("text=Pick one for me")
        p.click(".pick-one button")
        self.wait(p, "()=>!!document.querySelector('#ch-score .pad')")
        self.assertIn("#game/", p.url)
        cells = p.locator(".pad tbody td input")
        cells.nth(0).fill("7")
        cells.nth(1).fill("3")
        p.locator(".pad").get_by_text("Add row", exact=True).click()
        p.locator(".pad tbody tr").nth(1).locator("td input").nth(1).fill("9")
        # Pin exact product split: leader summary <p> vs separate Tally Telegram #tallyMsg live region.
        st = p.locator(".pad [role=status]:not(#tallyMsg)").inner_text()
        self.assertEqual(st, "Leading: Player 2 with 12.")
        self.assertEqual(p.locator(".pad #tallyMsg[role=status]").count(), 1)
        p.reload()
        self.wait(p, "()=>!!document.querySelector('#ch-score .pad')")
        st2 = p.locator(".pad [role=status]:not(#tallyMsg)").inner_text()
        self.assertEqual(st2, "Leading: Player 2 with 12.")
        p.context.close()

    def test_buzzerbeaver_bracket_guard_and_yarnyeti_line_journeys(self):
        b = self.tab(hub=True)
        b.set_viewport_size({"width": 390, "height": 844})
        b.goto(ORIGIN + MODES["buzzerbeaver"])
        self.wait(b, "()=>document.readyState==='complete' && !!document.getElementById('make')")
        b.click("#make")
        b.locator("[role=status]").filter(has_text="Give 2 to 64 names, one per line.").first.wait_for()
        b.fill("#entrants", "Ant\nBee\nCat\nDog")
        b.click("#make")
        self.wait(b, "()=>{const m=document.querySelector('main').innerText; return m.includes('Ant') && m.includes('Dog') && !m.includes('0 names.');}")
        b.context.close()

        y = self.tab(hub=True)
        y.set_viewport_size({"width": 390, "height": 844})
        y.goto(ORIGIN + MODES["yarnyeti"])
        self.wait(y, "()=>document.readyState==='complete' && !!document.getElementById('lineAdd')")
        y.fill("#line", "The red panda found a brass key.")
        y.click("#lineAdd")
        y.locator("text=Line added. Pass it on.").first.wait_for()
        saved = y.evaluate("()=>JSON.stringify(Object.keys(localStorage).map(k=>[k, localStorage.getItem(k)]))")
        self.assertIn("The red panda found a brass key.", saved)
        y.context.close()


class T08CIWiring(OfflineFiles):
    def test_dicedigest_converge_and_test_t08_wired_coherently(self):
        wf = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        name = "DiceDigest T08 browser and converge suites"
        expected = [
            "builder.test_t08",
            "converge/tests/DiceDigest/smoke_dicedigest.py",
            "converge/tests/DiceDigest/smoke_dicedigest_p2.py",
            "converge/tests/DiceDigest/test_p10_dicedigest.py",
        ]
        pt = re.search(r"(?ms)^  page-tests:\n(.*?)(?=^  \w[\w-]*:\n)", wf).group(1)
        self.assertIn("timeout-minutes: 25", pt.split("    steps:")[0], "page-tests job cap stays 25 minutes")
        self.assertIn("timeout-minutes: 12", pt, "Tests per tool page loop timeout unchanged")

        m = re.search(r"(?ms)^      - name: " + re.escape(name) + r"\n(.*?)(?=^      - name: |\Z)", pt)
        self.assertIsNotNone(m, "Missing T08 page-tests step: " + name)
        body = m.group(1)
        self.assertIn("set -euo pipefail", body)
        self.assertIn("shell: bash", body)
        self.assertIn('PYTHONUNBUFFERED: "1"', body)
        cm = re.search(r"^\s+timeout-minutes:\s*(\d+)\s*$", body, re.M)
        self.assertIsNotNone(cm, "Step must declare timeout-minutes")
        cap_s = int(cm.group(1)) * 60
        run_lines = [l.strip() for l in body.splitlines() if " python " in " " + l.strip() and not l.strip().startswith("#")]
        ceilings = []
        for rl in run_lines:
            tm = re.match(r"^timeout --kill-after=10 (\d+) python ", rl)
            self.assertIsNotNone(tm, "Every python line must carry explicit inner timeout guard: " + rl)
            ceilings.append(int(tm.group(1)))
        self.assertEqual(len(ceilings), len(expected), "Command count mismatch in T08 step: %r" % run_lines)
        self.assertLess(sum(ceilings), cap_s, "Inner ceilings (%ds) must be strictly below step cap (%ds)" % (sum(ceilings), cap_s))
        self.assertGreaterEqual(cap_s - sum(ceilings), 30, "At least 30s slack below step cap in T08 step")
        for item in expected:
            self.assertEqual(sum(1 for rl in run_lines if item in rl), 1, "Expected once in T08 step: " + item)

        for line in wf.splitlines():
            if "for module in " in line:
                self.assertNotIn("test_t08", line, "Keep test_t08 out of Tests per tool page loops")
        self.assertNotIn("smoke_elementaleon.py", body, "ElementalEon smoke already runs in browser (0) CI; never duplicate in T08 step")
        self.assertNotIn("smoke_elementaleon.py", pt, "ElementalEon smoke belongs to its existing CI entry outside page-tests")
        self.assertNotIn("test_elementaleon", pt, "ElementalEon unit suite already runs via selftest engine loop, not page-tests")
        self.assertIn("smoke_elementaleon.py", wf, "Existing ElementalEon smoke CI wiring must stay present")


if __name__ == "__main__":
    import unittest
    unittest.main()
