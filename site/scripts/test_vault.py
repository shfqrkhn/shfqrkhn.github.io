"""Vault migration smoke test. Needs Playwright. Run: python site/scripts/test_vault.py"""
import http.server
import json
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)

out = []


def ok(name, cond):
    out.append((cond, name))
    print(("PASS " if cond else "FAIL ") + name)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(base)
    page.evaluate("localStorage.setItem('hub.yours.v1',JSON.stringify({schemaVersion:1,pins:['widgetwhisperer-care-guides'],recent:[{id:'musingmug-journal',at:'2026-01-01T00:00:00.000Z'}]}))")
    page.evaluate("localStorage.setItem('hub.prefs.v1',JSON.stringify({schemaVersion:1,look:'paper'}))")
    page.add_script_tag(url=base + "scripts/rebuild/vault.js")
    page.add_script_tag(url=base + "scripts/rebuild/migrate.js")
    ok("vault round-trip", page.evaluate("async () => await OmnevumMigrate.roundTripSelfTest()"))
    mig = page.evaluate("async () => await OmnevumMigrate.migrate({force:true})")
    ok("migration runs", isinstance(mig, dict) and mig.get("rows", 0) > 0)
    has = page.evaluate("async () => await OmnevumVault.get('hub','ls:hub.yours.v1')")
    ok("hub.yours.v1 in vault", bool(has) and "widgetwhisperer-care-guides" in json.dumps(has))
    backup = page.evaluate("async () => await OmnevumVault.exportBackup()")
    page.evaluate("() => { indexedDB.deleteDatabase('OmnevumVault'); }")
    page.wait_for_timeout(200)
    page.add_script_tag(url=base + "scripts/rebuild/vault.js")
    ok("backup import round-trip", page.evaluate(
        "async (b) => { await OmnevumVault.importBackup(b); const v = await OmnevumVault.get('hub','ls:hub.yours.v1');"
        " return v && JSON.stringify(v).indexOf('widgetwhisperer-care-guides') >= 0; }",
        backup,
    ))
    man = json.load(open(os.path.join(ROOT, "scripts", "rebuild", "app-manifests.json"), encoding="utf-8"))
    ok("manifests match apps", man.get("schemaVersion") == 1 and len(man.get("apps", [])) >= 30)
    page.reload()
    deadline = time.time() + 8.0
    while time.time() < deadline:
        ready = page.evaluate(
            """() => {
              const back = [...document.querySelectorAll('#rebuildVaultMount button')]
                .find(b => /Back up/i.test(b.textContent));
              const sug = document.querySelector('#suggestNext a');
              return !!(back || sug);
            }"""
        )
        if ready:
            break
        page.wait_for_timeout(100)
    ok("default vault panel visible without preview flag", page.evaluate("() => !document.getElementById('rebuildPrev').hidden"))
    ok(
        "suggested next renders on Today",
        page.evaluate(
            "() => { var e = document.querySelector('#suggestNext .omn-suggest a');"
            " return !!(e && e.getAttribute('href')); }"
        ),
    )
    ok(
        "vault mount has no suggest card",
        page.evaluate("() => !document.querySelector('#rebuildVaultMount .omn-suggest')"),
    )
    browser.close()
srv.shutdown()

sys.exit(0 if all(c for c, _ in out) else 1)