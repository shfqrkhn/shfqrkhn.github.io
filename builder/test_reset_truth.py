"""Reset does what its dialog says. Needs a built site/. Synthetic data only."""
import importlib.util
import json
import unittest
from pathlib import Path

from builder.browser_harness import ORIGIN, SITE, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
FLEXX = ORIGIN + "/apps/flexxfiles-workout-log/"
RESCUE = "strength_tracker_rescue_v1"
CLOSE_TABS = "close other tabs"

# Creates one database; with hold it stays open and has no onversionchange handler, like another tab.
MAKE = """([name, hold]) => new Promise((resolve, reject) => {
  const r = indexedDB.open(name, 1);
  r.onupgradeneeded = () => r.result.createObjectStore('rows', {keyPath: 'id'}).put({id: 1});
  r.onsuccess = () => { if (hold) globalThis.held = r.result; else r.result.close(); resolve(); };
  r.onerror = () => reject(r.error);
})"""

DATABASES = "indexedDB.databases().then(rows => rows.map(r => r.name).sort())"

SEED_OPFS = """async () => {
  const root = await navigator.storage.getDirectory();
  for (const name of ['ledger-suite-exports', 'commonground', 'unmapped-directory']) {
    const sub = await (await root.getDirectoryHandle(name, {create: true})).getDirectoryHandle('nested', {create: true});
    const w = await (await sub.getFileHandle('copy.txt', {create: true})).createWritable();
    await w.write('synthetic'); await w.close();
  }
}"""

LIST_OPFS = """async () => {
  const out = [];
  for await (const [name] of (await navigator.storage.getDirectory()).entries()) out.push(name);
  return out.sort();
}"""

# Rewinds the app to "nothing saved" and leaves one schema-6 rescue copy in the old mirror database.
SEED_RESCUE = """async (old) => {
  const done = r => new Promise((ok, no) => { r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
  old.schema = 6;
  old.prefs.unit = 'kg';
  await done(indexedDB.deleteDatabase('strength_tracker_v2'));
  await done(indexedDB.deleteDatabase('strength_tracker_rescue_v1'));  // the booting app made an empty one
  const r = indexedDB.open('strength_tracker_rescue_v1', 1);
  r.onupgradeneeded = () => r.result.createObjectStore('snapshots');
  const db = await done(r);
  const t = db.transaction('snapshots', 'readwrite');
  t.objectStore('snapshots').put({data: old}, 'latest');
  await new Promise(ok => { t.oncomplete = ok; });
  db.close();
}"""

# db and repo exist before the saved data is read; the app marks the body ready only after it has loaded.
BOOTED = "typeof db === 'object' && !!db && !!db.prefs && typeof repo === 'object' && !!repo && document.body.classList.contains('ready')"


class ResetTruth(OfflineFiles):
    def reset_everything(self, page):
        with page.expect_navigation():
            page.evaluate("setTimeout(() => OmnevumReset.resetOmnevum(), 0)")

    def test_reset_keeps_to_the_app_that_uses_the_data(self):
        page = self.tab()
        page.add_script_tag(url=ORIGIN + "/scripts/rebuild/reset.js")
        smap = json.loads((SITE / "scripts/rebuild/storage-map.json").read_text("utf-8"))
        # A key still read by a live page may not sit under a retired page's name: its Reset would delete live data.
        registry = json.loads((ROOT / "builder/registry.json").read_text("utf-8"))["pages"]
        modes = json.loads((ROOT / "builder/modes.json").read_text("utf-8"))
        live = {a["id"]: a["source"] for a in registry if not a.get("archived")}
        live.update({m["keys"]: m["source"] for m in modes.values()})
        texts = [sorted((ROOT / "sources").glob(pattern))[-1].read_text("utf-8") for pattern in set(live.values())]
        wrong = [key for key, owner in smap["exactKeys"].items() if owner not in live and owner != "hub"
                 and any('"%s"' % key in text or "'%s'" % key in text for text in texts)]
        self.assertEqual(wrong, [])
        # YarnYeti's saved data also holds the board games now played in PuzzlePlatypus: the dialog says so.
        for app, other in (("yarnyeti", "PuzzlePlatypus"), ("puzzleplatypus", "YarnYeti")):
            self.assertIn(other, page.evaluate("([m, a]) => OmnevumReset.rescueNote(m, a)", [smap, app]))

    def test_stale_app_tab_does_not_write_back_after_reset(self):
        stale = self.tab()
        stale.goto(ORIGIN + "/apps/musingmug-journal/")
        self.wait(stale, "typeof NoodleNudge === 'object' && !!NoodleNudge.State")
        stale.wait_for_timeout(800)
        stale.evaluate("NoodleNudge.State.set({marker: 'deleted'})")
        hub = self.tab(beside=stale)
        self.assertEqual([], hub.evaluate("OmnevumReset.resetApp('musingmug-journal')")["blocked"])
        stale.evaluate("NoodleNudge.State.set({later: 1})")
        stale.wait_for_timeout(500)
        self.assertNotIn("NoodleNudgeDB", hub.evaluate(DATABASES))
        self.assertIn("another tab. Reload", stale.locator("body").inner_text())

    def test_stale_agenda_tab_does_not_reopen_its_database(self):
        stale = self.tab()
        stale.goto(ORIGIN + "/apps/tickletodo-tasks/agendaanchor/")
        stale.wait_for_timeout(1500)
        name = stale.evaluate("indexedDB.databases().then(r => r.map(x => x.name).find(n => n === 'commonground-suite'))")
        self.assertEqual('commonground-suite', name)
        hub = self.tab(beside=stale)
        hub.evaluate("n => new Promise(ok => { const r = indexedDB.deleteDatabase(n); r.onsuccess = ok; })", name)
        self.wait(stale, "document.body.innerText.includes('another tab. Reload')")
        self.assertNotIn(name, hub.evaluate(DATABASES))

    def test_reset_everything_with_a_second_hub_tab(self):
        first = self.tab(hub=True)
        first.evaluate("OmnevumVault.set('hub-test', 'k', 1)")
        second = self.tab(hub=True, beside=first)
        self.reset_everything(second)
        self.assertIsNone(first.evaluate(
            "Promise.race([OmnevumVault.get('hub-test', 'k').then(v => v === undefined ? null : v),"
            " new Promise(ok => setTimeout(() => ok('hung'), 3000))])"))

    def test_reset_everything_waits_for_a_vault_tab_that_cannot_close(self):
        p = self.tab()
        p.evaluate(MAKE, ["OmnevumVault", True])
        p.evaluate("localStorage.setItem('nn.look', 'dark')")
        self.assertEqual(["OmnevumVault"], p.evaluate("OmnevumReset.resetOmnevum()")["blocked"])
        self.assertEqual("dark", p.evaluate("localStorage.getItem('nn.look')"))

    def test_app_reset_keeps_offline_page(self):
        p = self.tab()
        p.evaluate("""async () => {
          localStorage.setItem('nn.look', 'dark');
          for (const name of ['app-musingmug-journal-v1', 'app-flexxfiles-workout-log-v1']) {
            await (await caches.open(name)).put('/offline.html', new Response('synthetic'));
          }
        }""")
        p.evaluate("OmnevumReset.resetApp('musingmug-journal')")
        self.assertIsNone(p.evaluate("localStorage.getItem('nn.look')"))
        self.assertEqual(["app-flexxfiles-workout-log-v1", "app-musingmug-journal-v1"],
                         p.evaluate("caches.keys().then(k => k.sort())"))

    def test_resets_remove_export_copies(self):
        p = self.tab()
        p.evaluate(SEED_OPFS)
        self.assertEqual([], p.evaluate("OmnevumReset.resetApp('mullmatrix-briefs')")["blocked"])
        self.assertEqual(["commonground", "unmapped-directory"], p.evaluate(LIST_OPFS))
        p.evaluate("OmnevumReset.resetApp('agendaanchor-sessions')")
        self.assertEqual(["unmapped-directory"], p.evaluate(LIST_OPFS))
        p.evaluate(SEED_OPFS)
        self.reset_everything(p)
        self.assertEqual(["unmapped-directory"], p.evaluate(LIST_OPFS))

    def test_blocked_delete_is_reported(self):
        p = self.tab()
        p.evaluate(MAKE, ["NoodleNudgeDB", True])
        p.evaluate("localStorage.setItem('nn.look', 'dark')")
        result = p.evaluate("OmnevumReset.resetApp('musingmug-journal')")
        self.assertEqual(["NoodleNudgeDB"], result["blocked"])
        self.assertEqual("dark", p.evaluate("localStorage.getItem('nn.look')"))
        self.assertIn(CLOSE_TABS, p.evaluate("r => OmnevumReset.blockedSummary(r)", result).lower())
        p.evaluate("held.close()")
        p.wait_for_timeout(300)
        self.assertEqual(["NoodleNudgeDB"], p.evaluate(DATABASES))
        self.assertEqual("dark", p.evaluate("localStorage.getItem('nn.look')"))
        self.assertEqual([], p.evaluate("OmnevumReset.resetApp('musingmug-journal')")["blocked"])
        self.assertEqual([], p.evaluate(DATABASES))

    def test_reset_everything_waits_for_other_tabs(self):
        p = self.tab()
        p.evaluate(MAKE, ["NoodleNudgeDB", True])
        p.evaluate("localStorage.setItem('nn.look', 'dark')")
        result = p.evaluate("OmnevumReset.resetOmnevum()")
        self.assertEqual(["NoodleNudgeDB"], result["blocked"])
        self.assertEqual("dark", p.evaluate("localStorage.getItem('nn.look')"))
        p.evaluate("held.close()")
        p.wait_for_timeout(300)
        self.assertEqual(["NoodleNudgeDB"], p.evaluate(DATABASES))

    def test_rescue_copy_does_not_return_by_itself(self):
        p = self.tab()
        p.goto(FLEXX)
        self.wait(p, BOOTED)
        fresh = p.evaluate("JSON.parse(JSON.stringify(DEFAULT()))")
        # Leave the app before rewinding its storage: it saves what it holds as its page goes away, which raced the seeded copy.
        p.goto(ORIGIN + "/")
        p.evaluate("localStorage.clear()")
        p.evaluate(SEED_RESCUE, fresh)
        p.goto(FLEXX)
        self.wait(p, BOOTED)
        # The copy is real: with nothing else saved, the app takes its data from it.
        self.assertEqual("kg", p.evaluate("db.prefs.unit"))
        self.assertEqual([], p.evaluate("OmnevumReset.resetApp('strength-tracker')")["blocked"])
        self.assertIn(RESCUE, p.evaluate(DATABASES))
        p.reload()
        self.wait(p, BOOTED)
        self.assertEqual("lb", p.evaluate("db.prefs.unit"))
        self.assertIn(RESCUE, p.evaluate(DATABASES))

    def test_app_reset_is_not_blocked_by_its_own_page(self):
        for slug, ns in [("musingmug-journal", "musingmug-journal"), ("mellowmuffle-radio", "mellowmuffle-radio"),
                         ("stashsensei-budget", "stashsensei-budget")]:
            p = self.tab()
            p.goto(ORIGIN + "/apps/" + slug + "/")
            self.wait(p, "typeof OmnevumReset === 'object'")
            p.wait_for_timeout(800)  # let the app open its own database
            self.assertEqual([], p.evaluate("OmnevumReset.resetApp(%r)" % ns)["blocked"], slug)
            p.close()

    def test_reset_everything_deletes_the_rescue_copy(self):
        p = self.tab()
        p.evaluate(MAKE, [RESCUE, False])
        self.assertIn(RESCUE, p.evaluate(DATABASES))
        self.reset_everything(p)
        self.assertNotIn(RESCUE, p.evaluate(DATABASES))

    def test_reset_dialog_says_what_stays(self):
        p = self.tab()
        p.goto(FLEXX)
        self.wait(p, BOOTED)
        p.evaluate("document.getElementById('factory-reset').click()")
        dialog = "document.getElementById('omnFactoryReset')"
        self.wait(p, dialog + ".open && " + dialog + ".textContent.includes('safety copy')")
        text = p.evaluate(dialog + ".textContent")
        self.assertIn("does not restore", text)
        self.assertIn("Reset everything", text)
        p.goto(ORIGIN + "/apps/musingmug-journal/")
        p.evaluate("document.getElementById('factory-reset').click()")
        self.wait(p, dialog + ".open && " + dialog + ".textContent.includes('stay cached')")
        self.assertNotIn("safety copy", p.evaluate(dialog + ".textContent"))

    def test_storage_gate_sees_unmapped_directories_and_databases(self):
        spec = importlib.util.spec_from_file_location("check_storage_map", ROOT / "site/scripts/check_storage_map.py")
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        mapping = json.loads((SITE / "scripts/rebuild/storage-map.json").read_text("utf-8"))
        source = ('root.getDirectoryHandle("ledger-suite-exports", {create: true}); '
                  'root.getDirectoryHandle(`zz-unmapped-dir`); new Dexie("zz-unmapped-db"); new Dexie(`TSDashDB`);')
        self.assertEqual(["dexie:zz-unmapped-db", "opfs:zz-unmapped-dir"],
                         sorted(gate.unmapped_names(source, mapping)))


if __name__ == "__main__":
    unittest.main()
