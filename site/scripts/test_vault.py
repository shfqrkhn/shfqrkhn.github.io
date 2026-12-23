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
    page.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('settings')")
    deadline = time.time() + 8.0
    while time.time() < deadline:
        ready = page.evaluate(
            """() => {
              const back = [...document.querySelectorAll('#rebuildVaultMount button')]
                .find(b => /Back up/i.test(b.textContent));
              return !!back;
            }"""
        )
        if ready:
            break
        page.wait_for_timeout(100)
    ok(
        "default vault mounts inside Settings",
        page.evaluate("""() => {
          const settings = document.getElementById('panel-settings');
          const prev = document.getElementById('rebuildPrev');
          return !!(settings && !settings.hidden && prev && !prev.hidden && settings.contains(prev)
            && !document.getElementById('suggestNext')
            && !document.querySelector('.omn-suggest'));
        }"""),
    )
    page.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1,look:'paper',hue:null,size:null}))")
    ok(
        "hub: backup file includes localStorage snapshot",
        page.evaluate("""async () => {
      const shell = await OmnevumShellLoader.boot();
      const json = await shell.vault.exportBackup({ includeLocal: true });
      const data = JSON.parse(json);
      return !!(data.localStorage && data.localStorage['hub.prefs.v1']);
    }"""),
    )
    _shell_js = open(os.path.join(ROOT, "scripts", "rebuild", "shell.js"), encoding="utf-8").read()
    ok(
        "hub: vault Back up wires includeLocal true",
        "includeLocal: true" in _shell_js or "includeLocal:!0" in _shell_js,
    )
    ok(
        "hub: restore requires preflight confirm",
        page.evaluate("""async () => {
      let asked = 0;
      const prev = window.confirm;
      window.confirm = () => { asked++; return false; };
      const btn = [...document.querySelectorAll('#rebuildVaultMount button')]
        .find(b => /Restore/i.test(b.textContent));
      if (typeof window.omnevumRestorePreflight !== 'function') { window.confirm = prev; return false; }
      const fixture = JSON.stringify({format:'omnevum-vault',schemaVersion:1,exportedAt:'2026-12-11T00:00:00.000Z',records:[],meta:[],localStorage:{}});
      const r1 = await window.omnevumRestorePreflight(fixture);
      window.confirm = () => { asked++; return true; };
      const r2 = await window.omnevumRestorePreflight(fixture);
      window.confirm = prev;
      return asked >= 2 && r1 === 'cancelled' && r2 === 'imported';
    }"""),
    )
    # Secrets never leave the device in a backup.
    KEY, HDR = "test-key-000", "test-hdr-000"
    REC = {"ns": "stashsensei-budget", "key": 'idb:settings:"geminiApiKey"',
           "value": {"key": "geminiApiKey", "value": KEY}, "at": "2026-12-01T00:00:00.000Z"}
    PLANT = """async (rec) => { const db = await OmnevumVault.open();
      await new Promise((ok, no) => { const t = db.transaction('records', 'readwrite');
        t.objectStore('records').put(rec); t.oncomplete = ok; t.onerror = no; }); }"""
    VAULT_GET = "async (r) => (await OmnevumVault.get(r.ns, r.key)) || null"
    APP_DB = """async (key) => new Promise((ok, no) => {
      const r = indexedDB.open('FrugalFerretDB');
      r.onupgradeneeded = () => r.result.createObjectStore('settings', { keyPath: 'key' });
      r.onerror = no;
      r.onsuccess = () => { const t = r.result.transaction('settings', 'readwrite');
        const st = t.objectStore('settings');
        if (key) st.put({ key: 'geminiApiKey', value: key });
        const g = st.get('geminiApiKey');
        t.oncomplete = () => { r.result.close(); ok(g.result ? g.result.value : null); }; }; })"""

    def hub(init=None):
        ctx = browser.new_context()
        if init:
            ctx.add_init_script(init)
        pg = ctx.new_page()
        pg.goto(base)
        pg.locator("#rebuildVaultMount button").first.wait_for(state="attached", timeout=8000)
        return ctx, pg

    ctx, pg = hub()
    pg.evaluate(PLANT, REC)
    full = pg.evaluate("async () => await OmnevumReset.exportAllData()")
    one = pg.evaluate("async () => await OmnevumReset.exportAppData('stashsensei-budget')")
    direct = pg.evaluate("async () => await OmnevumVault.exportBackup({ includeLocal: true })")
    ok("test_exports_omit_copied_secrets", all(KEY not in x for x in (full, one, direct)))
    ctx.close()

    ctx, pg = hub()
    pg.evaluate(APP_DB, KEY)
    pg.evaluate(PLANT, REC)
    flag = pg.evaluate("localStorage.getItem('omnevum.vault.migrated.v1')")
    pg.reload()
    pg.locator("#rebuildVaultMount button").first.wait_for(state="attached", timeout=8000)
    ok("test_old_vault_copies_are_purged",
       flag == "1" and pg.evaluate(VAULT_GET, REC) is None and pg.evaluate(APP_DB, None) == KEY)
    pg.evaluate("async () => await OmnevumMigrate.migrate({force:true})")
    ok("migration never copies the key", pg.evaluate(VAULT_GET, REC) is None)
    ctx.close()

    ctx, pg = hub()
    pg.evaluate("async (rec) => await OmnevumVault.importBackup({format:'omnevum-vault',records:[rec]})", REC)
    ok("test_import_skips_secret_records", pg.evaluate(VAULT_GET, REC) is None)
    ctx.close()

    STUB = ("window.__shares = 0; navigator.share = () => { window.__shares++; return Promise.resolve(); };"
            "navigator.canShare = () => %s;")
    results = []
    for can in ("true", "false"):
        ctx, pg = hub(STUB % can)
        pg.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('settings')")
        pg.locator("#rebuildVaultMount button", has_text="Back up").click()
        pg.locator("#rebuildVaultStatus", has_text="Backup saved.").wait_for(timeout=8000)
        auto = pg.evaluate("window.__shares")
        share = pg.locator("#rebuildVaultMount button", has_text="Share backup (not encrypted)")
        shown = share.count() == 1 and share.is_visible()
        if shown:
            share.click()
        results.append((auto, shown, pg.evaluate("window.__shares")))
        ctx.close()
    ok("test_backup_does_not_share_by_itself", results == [(0, True, 1), (0, False, 0)])

    state = json.dumps({"providers": [{"id": "p", "extraHeaders": json.dumps(
        {"Authorization": "Bearer " + HDR, "X-Title": "keep-me"})}]})
    copies = {
        "modeltab-state-v1": state,
        "byok-chat-state-v1": state,
        "modeltab-state-premigration-v1": state,
        "modeltab-state-recovery-v1": json.dumps({"savedAt": "x", "raw": state}),
        "modeltab-state-v1_backup_1": state[:-3],  # unreadable copy, kept as it was
    }
    ctx, pg = hub()
    pg.evaluate("(c) => { for (const k in c) localStorage.setItem(k, c[k]); }", copies)
    pg.evaluate("async () => await OmnevumMigrate.migrate({force:true})")
    full = pg.evaluate("async () => await OmnevumReset.exportAllData()")
    one = pg.evaluate("async () => await OmnevumReset.exportAppData('yapyard-ai-chat')")
    direct = pg.evaluate("async () => await OmnevumVault.exportBackup({ includeLocal: true })")
    ok("test_exports_blank_auth_headers",
       all(HDR not in x and "keep-me" in x for x in (full, one, direct))
       and pg.evaluate("localStorage.getItem('modeltab-state-v1')") == state)
    ctx.close()
    ctx = browser.new_context()
    pg = ctx.new_page()
    pg.goto(base + "scripts/rebuild/storage-map.json")
    pg.evaluate("v=>{localStorage.setItem('nn.look','keep-me');localStorage.setItem('modeltab-state-v1',v)}", state)
    pg.add_script_tag(url=base + "scripts/rebuild/reset.js")
    alone = [pg.evaluate("async () => await OmnevumReset.exportAllData()"),
             pg.evaluate("async () => await OmnevumReset.exportAppData('musingmug-journal')")]
    ok("test_export_without_vault_is_not_empty",
       all('"nn.look"' in x and HDR not in x for x in alone) and "modeltab-state-v1" in json.loads(alone[0])["omittedSecrets"])
    ctx.close()
    browser.close()
srv.shutdown()

sys.exit(0 if all(c for c, _ in out) else 1)