"""Restore must not lose, mix or later rewrite app data. Needs a built site/. Synthetic data only."""
import json
import unittest
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

DB = "FrugalFerretDB"

# Creates one database and leaves it closed, or open with no onversionchange handler (hold).
MAKE = """([name, version, stores, hold]) => new Promise((resolve, reject) => {
  const r = indexedDB.open(name, version);
  r.onupgradeneeded = () => {
    for (const s of stores) {
      const st = r.result.createObjectStore(s.name, {keyPath: s.keyPath});
      for (const row of s.rows) st.put(row);
    }
  };
  r.onsuccess = () => { if (hold) globalThis.held = r.result; else r.result.close(); resolve(); };
  r.onerror = () => reject(r.error);
})"""

READ = """name => indexedDB.databases().then(rows => {
  const found = rows.find(r => r.name === name);
  if (!found) return null;
  return new Promise((resolve, reject) => {
    const r = indexedDB.open(name);
    r.onsuccess = () => {
      const db = r.result, out = {version: db.version, stores: {}};
      const names = [...db.objectStoreNames];
      const t = db.transaction(names, 'readonly');
      for (const n of names) {
        const q = t.objectStore(n).getAll();
        q.onsuccess = () => { out.stores[n] = q.result; };
      }
      t.oncomplete = () => { db.close(); resolve(out); };
    };
    r.onerror = () => reject(r.error);
  });
})"""

RESTORE = """async data => {
  globalThis.said = [];
  globalThis.alert = m => said.push(String(m));
  return OmnevumReset.importData(JSON.stringify(data), () => true);
}"""


def store(name, rows, key="id", indexes=()):
    return {"name": name, "keyPath": key, "rows": rows, "indexes": list(indexes)}


def backup(version, *stores, local=None):
    return {"format": "omnevum-export", "localStorage": local or {}, "databases": [{
        "name": DB, "version": version,
        "stores": [{"name": s["name"], "keyPath": s["keyPath"], "autoIncrement": False,
                    "indexes": s["indexes"], "rows": [[r[s["keyPath"]], r] for r in s["rows"]]} for s in stores]}]}


INSTALLED = [store("accounts", [{"id": 1, "name": "now"}]),
             store("settings", [{"key": "apiKey", "value": "synthetic-secret"}], key="key")]
OLDER = (store("accounts", [{"id": 2, "name": "old"}]), store("settings", [], key="key"))


class RestoreSafety(OfflineFiles):
    def page(self, version=2, stores=INSTALLED, hold=False):
        p = self.tab()
        p.add_script_tag(url=ORIGIN + "/scripts/rebuild/vault.js")  # every built page has it
        self.downloads = []
        p.on("download", lambda d: self.downloads.append(d))
        p.evaluate(MAKE, [DB, version, stores, hold])
        return p

    def test_older_schema_restores_and_upgrades(self):
        p = self.page()
        self.assertEqual("imported", p.evaluate(RESTORE, backup(1, *OLDER))["result"])
        now = p.evaluate(READ, DB)
        self.assertEqual(1, now["version"])
        self.assertEqual([{"id": 2, "name": "old"}], now["stores"]["accounts"])
        self.assertEqual([{"key": "apiKey", "value": "synthetic-secret"}], now["stores"]["settings"])
        old = p.evaluate("""name => new Promise(resolve => {
          const r = indexedDB.open(name, 2);
          let from = null;
          r.onupgradeneeded = e => { from = e.oldVersion; };
          r.onsuccess = () => { r.result.close(); resolve(from); };
        })""", DB)
        self.assertEqual(1, old)

    def test_restore_downloads_current_data_first(self):
        p = self.page()
        p.evaluate(RESTORE, backup(1, *OLDER))
        p.wait_for_timeout(200)
        self.assertEqual(1, len(self.downloads))
        saved = json.loads(Path(self.downloads[0].path()).read_text("utf-8"))
        dump = next(d for d in saved["databases"] if d["name"] == DB)
        self.assertEqual(2, dump["version"])
        rows = next(s for s in dump["stores"] if s["name"] == "accounts")["rows"]
        self.assertEqual([[1, {"id": 1, "name": "now"}]], rows)
        self.assertNotIn("synthetic-secret", json.dumps(saved))
        # The safety copy restores through the same door.
        p.evaluate(RESTORE, saved)
        self.assertEqual([{"id": 1, "name": "now"}], p.evaluate(READ, DB)["stores"]["accounts"])

    def test_failed_recreate_puts_data_back(self):
        p = self.page()
        unique = {"name": "name", "keyPath": "name", "unique": True}
        bad = backup(1, store("accounts", [{"id": 2, "name": "same"}, {"id": 3, "name": "same"}], indexes=[unique]),
                     OLDER[1])
        result = p.evaluate(RESTORE, bad)
        self.assertEqual((1, "partial"), (result["failedDatabases"], result["result"]))
        now = p.evaluate(READ, DB)
        self.assertEqual(2, now["version"])
        self.assertEqual([{"id": 1, "name": "now"}], now["stores"]["accounts"])
        self.assertEqual([{"key": "apiKey", "value": "synthetic-secret"}], now["stores"]["settings"])

    def test_stale_tab_cannot_write_after_restore(self):
        p = self.page()
        p.evaluate("localStorage.setItem('ff_gen', 'before')")
        p.evaluate(RESTORE, backup(2, *OLDER, local={"ff_gen": "from-file"}))
        self.assertNotIn(p.evaluate("localStorage.getItem('ff_gen')"), (None, "before", "from-file"))

    def test_blocked_upgrade_does_not_run_later(self):
        p = self.page(version=1, hold=True)
        self.assertEqual(1, p.evaluate(RESTORE, backup(2, *OLDER))["failedDatabases"])
        p.evaluate("held.close()")
        p.wait_for_timeout(300)
        now = p.evaluate(READ, DB)
        self.assertEqual(1, now["version"])
        self.assertEqual([{"id": 1, "name": "now"}], now["stores"]["accounts"])

    def test_delete_never_runs_later(self):
        p = self.page(hold=True)
        result = p.evaluate(RESTORE, backup(1, *OLDER))
        self.assertEqual((1, 1), (result["failedDatabases"], result["blockedDatabases"]))
        self.assertIn("close", p.evaluate("r => OmnevumReset.restoreSummary(r)", result).lower())
        p.evaluate("held.close()")
        p.wait_for_timeout(300)
        now = p.evaluate(READ, DB)
        self.assertEqual(2, now["version"])
        self.assertEqual([{"id": 1, "name": "now"}], now["stores"]["accounts"])

    def test_summary_names_every_failure(self):
        p = self.tab()
        say = lambda r: p.evaluate("r => OmnevumReset.restoreSummary(r)", r)
        both = say({"requested": 3, "keys": 1, "failed": 2, "failedDatabases": 1, "blockedDatabases": 0})
        self.assertIn("1 app database", both)
        self.assertIn("could not save 2", both)
        self.assertNotIn("other Omnevum tabs", both)
        self.assertIn("other Omnevum tabs", say({"failed": 0, "failedDatabases": 1, "blockedDatabases": 1}))

    def test_backup_reports_omitted_database(self):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        # A Map cannot be written to JSON, so this database cannot be backed up.
        p.evaluate("""name => new Promise(resolve => {
          const r = indexedDB.open(name, 1);
          r.onupgradeneeded = () => r.result.createObjectStore('s').put(new Map(), 1);
          r.onsuccess = () => { r.result.close(); resolve(); };
        })""", DB)
        self.wait(p, "!!window.omnevumRestorePreflight")
        p.evaluate("window.omnevumShowPanel('settings')")
        with p.expect_download():
            p.get_by_role("button", name="Back up", exact=True).click()
        status = p.locator("#rebuildVaultStatus")
        self.wait(p, "document.querySelector('#rebuildVaultStatus').textContent.startsWith('Backup saved')")
        self.assertIn(DB, status.inner_text())
        self.assertIsNone(p.evaluate("OmnevumShellLoader.boot().then(s => s.vault.getMeta())"
                                     ".then(m => (m && m.lastBackup) || null)"))

    def back_up_all(self, unreadable):
        p = self.tab(hub=True)
        p.on("dialog", lambda d: d.accept())
        value = "new Map()" if unreadable else "{id: 1}"
        p.evaluate("""name => new Promise(resolve => {
          const r = indexedDB.open(name, 1);
          r.onupgradeneeded = () => r.result.createObjectStore('s').put(%s, 1);
          r.onsuccess = () => { r.result.close(); resolve(); };
        })""" % value, DB)
        self.wait(p, "!!window.omnevumShowPanel && !!window.omnevumRestorePreflight")
        p.evaluate("window.omnevumShowPanel('settings')")
        with p.expect_download():
            p.get_by_role("button", name="Back up all apps", exact=True).click()
        self.wait(p, "document.querySelector('#omnHubDataStatus').textContent.startsWith('Backup saved')")
        return p

    def test_back_up_all_with_omitted_database_is_not_a_full_export(self):
        p = self.back_up_all(unreadable=True)
        self.assertIn(DB, p.locator("#omnHubDataStatus").inner_text())
        self.assertIsNone(p.evaluate("localStorage.getItem('hub.lastexport.v1')"))
        self.assertIn("none on this device", p.locator("#omnLastExport").inner_text())

    def test_complete_back_up_all_is_recorded(self):
        p = self.back_up_all(unreadable=False)
        self.assertIsNotNone(p.evaluate("localStorage.getItem('hub.lastexport.v1')"))
        self.assertIn("(today)", p.locator("#omnLastExport").inner_text())

    def test_unreadable_browser_storage_is_not_a_full_backup(self):
        for button, line in (("Back up all apps", "#omnHubDataStatus"), ("Back up", "#rebuildVaultStatus")):
            with self.subTest(button):
                p = self.tab(hub=True)
                said = []
                p.on("dialog", lambda d: (said.append(d.message), d.accept()))
                self.wait(p, "!!window.omnevumShowPanel && !!window.omnevumRestorePreflight")
                p.evaluate("window.omnevumShowPanel('settings')")
                p.evaluate("""() => { localStorage.setItem('synthetic', '1');
                  globalThis.realKey = Storage.prototype.key;
                  Storage.prototype.key = () => { throw new DOMException('blocked', 'SecurityError'); }; }""")
                with p.expect_download():
                    p.get_by_role("button", name=button, exact=True).click()
                self.wait(p, "document.querySelector('%s').textContent.startsWith('Backup saved')" % line)
                self.assertIn("browser storage", p.locator(line).inner_text())
                self.assertIn("browser storage", " ".join(said))
                p.evaluate("() => { Storage.prototype.key = realKey; }")
                self.assertIsNone(p.evaluate("localStorage.getItem('hub.lastexport.v1')"))
                self.assertIsNone(p.evaluate("OmnevumShellLoader.boot().then(s => s.vault.getMeta())"
                                             ".then(m => (m && m.lastBackup) || null)"))

    BLOCK = """() => { localStorage.setItem('synthetic', '1');
      Storage.prototype.key = () => { throw new DOMException('blocked', 'SecurityError'); }; }"""

    def test_no_rebuild_when_the_safety_copy_cannot_read_storage(self):
        p = self.page()
        p.evaluate(self.BLOCK)
        result = p.evaluate(RESTORE, backup(1, *OLDER))
        self.assertEqual((1, "partial"), (result["failedDatabases"], result["result"]))
        p.wait_for_timeout(200)
        self.assertEqual([], self.downloads)
        now = p.evaluate(READ, DB)
        self.assertEqual(2, now["version"])
        self.assertEqual([{"id": 1, "name": "now"}], now["stores"]["accounts"])

    def test_one_app_back_up_says_storage_was_not_read(self):
        p = self.tab(hub=True)
        said = []
        p.on("dialog", lambda d: (said.append(d.message), d.accept()))
        self.wait(p, "!!window.omnevumShowPanel && !!window.omnevumRestorePreflight")
        p.evaluate("window.omnevumShowPanel('settings')")
        button = p.locator("#omnAppList button[aria-label^='Back up ']").first
        button.wait_for()
        p.evaluate(self.BLOCK)
        with p.expect_download():
            button.click()
        status = "#omnHubDataStatus"
        self.wait(p, "document.querySelector('%s').textContent.startsWith('Backed up')" % status)
        self.assertIn("browser storage", p.locator(status).inner_text())
        self.assertIn("browser storage", " ".join(said))

    NO_VAULT = "() => { OmnevumVault.open = () => Promise.reject(new Error('synthetic')); }"

    def hub_settings(self):
        p = self.tab(hub=True)
        self.said = []
        p.on("dialog", lambda d: (self.said.append(d.message), d.accept()))
        self.wait(p, "!!window.omnevumShowPanel && !!window.omnevumRestorePreflight")
        p.evaluate("window.omnevumShowPanel('settings')")
        p.locator("#omnAppList button[aria-label^='Back up ']").first.wait_for()
        return p

    def test_the_saved_data_list_shows_every_app_name_on_a_phone(self):
        p = self.hub_settings()
        for width in (360, 412):
            p.set_viewport_size({"width": width, "height": 800})
            p.evaluate("window.omnevumShowPanel('settings')")
            p.locator("#omnAppList .omn-app-name").first.wait_for()
            cut = p.evaluate("() => [...document.querySelectorAll('#omnAppList .omn-app-name')]"
                             ".filter(n => n.clientWidth < n.scrollWidth || n.clientWidth < 100).map(n => n.textContent)")
            self.assertEqual(cut, [], width)
            tall = p.evaluate("() => [...document.querySelectorAll('#omnAppList button')]"
                              ".filter(b => b.offsetHeight > 48).map(b => b.textContent)")
            self.assertEqual(tall, [], width)

    def told(self, p, button, start):
        with p.expect_download() as got:
            button.click()
        self.wait(p, "document.querySelector('#omnHubDataStatus').textContent.startsWith('%s')" % start)
        self.assertIn("vault", p.locator("#omnHubDataStatus").inner_text())
        self.assertIn("vault", " ".join(self.said))
        return json.loads(Path(got.value.path()).read_text("utf-8"))

    def test_one_app_back_up_says_the_vault_was_not_read(self):
        p = self.hub_settings()
        p.evaluate(self.NO_VAULT)
        saved = self.told(p, p.locator("#omnAppList button[aria-label^='Back up ']").first, "Backed up")
        self.assertTrue(saved["omittedVault"])

    def test_back_up_all_without_the_vault_is_not_a_full_export(self):
        p = self.hub_settings()
        p.evaluate("() => { delete window.OmnevumVault; }")
        self.told(p, p.get_by_role("button", name="Back up all apps", exact=True), "Backup saved")
        self.assertIsNone(p.evaluate("localStorage.getItem('hub.lastexport.v1')"))

    def test_no_rebuild_when_the_safety_copy_cannot_read_the_vault(self):
        p = self.page()
        p.evaluate(self.NO_VAULT)
        result = p.evaluate(RESTORE, backup(1, *OLDER))
        self.assertEqual((1, "partial"), (result["failedDatabases"], result["result"]))
        self.assertEqual([], self.downloads)
        self.assertEqual(2, p.evaluate(READ, DB)["version"])

    def test_vault_backup_says_when_settings_were_not_read(self):
        p = self.page()
        p.evaluate(self.BLOCK)
        saved = json.loads(p.evaluate("OmnevumVault.exportBackup({includeLocal: true})"))
        self.assertTrue(saved["omittedLocalStorage"])


if __name__ == "__main__":
    unittest.main()
