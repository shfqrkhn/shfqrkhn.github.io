"""Platform contracts test: token cycles, all 5 looks, legacy prefs, unified semantic accent,
capability fail-closed guard, About dialog focus, and SourceSifter sibling sweep (V02, V03, V05, V12, V25).
Run from repo root after build: python site/scripts/test_platform_contracts.py"""
import functools
import http.server
import json
import os
import sys
import threading

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    handler = functools.partial(QuietHandler, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    res = []

    def ok(name, cond, info=""):
        res.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + name + ("" if cond or not info else " :: " + str(info)))

    try:
        man = json.loads(open(os.path.join(ROOT, "scripts", "rebuild", "app-manifests.json"), encoding="utf-8").read())
        ok("app-manifests.json carries capabilities on all entries", all("capabilities" in a and "about" in a["capabilities"] for a in man["apps"]))

        with sync_playwright() as pw:
            b = pw.chromium.launch()
            # 1. All 5 look modes + legacy aliases on hub and framed app
            for look, scheme, exp_acc in (
                ("paper", "light", "rgb(42, 99, 88)"),
                ("charcoal", "dark", "rgb(139, 196, 180)"),
                ("black", "dark", "rgb(122, 184, 168)"),
                ("ink", "light", "rgb(0, 0, 0)"),
                ("auto", "dark", "rgb(139, 196, 180)"),
            ):
                ctx = b.new_context(color_scheme=scheme, viewport={"width": 390, "height": 844})
                ctx.add_init_script("localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:%r, theme:'atelier', hue:180}));" % look)
                pg = ctx.new_page()
                pg.goto(base + "tools/chartchomp-charts/", wait_until="load")
                pg.wait_for_timeout(150)
                st = pg.evaluate("""() => {
                    const cs = getComputedStyle(document.documentElement);
                    return {
                        look: document.documentElement.getAttribute('data-look'),
                        theme: document.documentElement.getAttribute('data-omn-theme'),
                        acc: cs.getPropertyValue('--acc').trim(),
                        bg: cs.getPropertyValue('--bg').trim(),
                        compAcc: getComputedStyle(document.querySelector('#back-to-hub')).borderColor
                    };
                }""")
                exp_look = "charcoal" if look == "auto" else look
                ok("look %s resolves non-cyclic semantic tokens on app" % look, st["look"] == exp_look and st["theme"] == "precision-slab" and bool(st["acc"]) and bool(st["bg"]), st)
                # Also verify actual computed color on hub icon tile (.ic)
                pg.goto(base, wait_until="load")
                pg.wait_for_timeout(150)
                ic_color = pg.evaluate("""() => {
                    window.omnevumShowPanel('apps');
                    const ic = document.querySelector('.tile .ic');
                    return ic ? getComputedStyle(ic).color : '';
                }""")
                ok("hub look %s unifies tile icon semantic color" % look, ic_color == exp_acc, (look, ic_color, exp_acc))
                ctx.close()

            # 2. Legacy alias migration (light -> paper, dark -> charcoal, oled -> black)
            for leg, canon in (("light", "paper"), ("dark", "charcoal"), ("oled", "black")):
                ctx = b.new_context(viewport={"width": 390, "height": 844})
                ctx.add_init_script("localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:%r}));" % leg)
                pg = ctx.new_page()
                pg.goto(base + "apps/tickletodo-tasks/", wait_until="load")
                got = pg.evaluate("document.documentElement.getAttribute('data-look')")
                ok("legacy look %s migrates to %s" % (leg, canon), got == canon, got)
                ctx.close()

            # 3. Fail-closed capability validator + About/More dialog + focus return
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page()
            pg.goto(base + "apps/tickletodo-tasks/", wait_until="load")
            caps = pg.evaluate("""() => ({
                malformed: window.OmnevumFrameCaps.resolve("not-an-array"),
                unknown: window.OmnevumFrameCaps.resolve(["nuke_everything", "badCap"]),
                valid: window.OmnevumFrameCaps.resolve(["reset", "unknown_x", "about", "export"])
            })""")
            ok("capability guard fails closed on malformed/unknown input", caps["malformed"] == {} and caps["unknown"] == {}, caps)
            ok("capability guard orders valid known capabilities only", list(caps["valid"].keys()) == ["export", "about", "reset"], caps["valid"])
            pg.focus("[data-omnevum-about]")
            pg.click("[data-omnevum-about]")
            dlg_txt = pg.evaluate("document.getElementById('omnAbout') && document.getElementById('omnAbout').open ? document.getElementById('omnAbout').textContent : ''")
            ok("About dialog opens with its name and Back up / Reset app data actions", dlg_txt.startswith("About") and "Back up" in dlg_txt and "Reset app data" in dlg_txt and "Precision Slab" not in dlg_txt, dlg_txt[:100])
            pg.click("#omnAbout button:has-text('Close')")
            ret_cls = pg.evaluate("document.activeElement && document.activeElement.getAttribute('data-omnevum-about') !== null")
            ok("About dialog Close returns focus to trigger", bool(ret_cls))
            ctx.close()

            # 4. SourceSifter V25 sibling-defect check (no redundant GITHUB CATALOGUE sibling)
            ctx = b.new_context(viewport={"width": 390, "height": 844})
            pg = ctx.new_page()
            pg.goto(base + "references/sourcesifter-github-catalogue/", wait_until="load")
            brand_txt = pg.evaluate("document.querySelector('header .brand') ? document.querySelector('header .brand').textContent : ''")
            ok("SourceSifter header removes adjacent duplicate GITHUB CATALOGUE", "GITHUB CATALOGUE" not in brand_txt and "SourceSifter" in brand_txt, brand_txt)
            ctx.close()

            b.close()
    finally:
        srv.shutdown()

    passed = sum(res)
    print("platform contract checks: %d passed, %d failed" % (passed, len(res) - passed))
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(main())
