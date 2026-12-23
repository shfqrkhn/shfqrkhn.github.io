"""Smoke for the hub "Restore backup" control: restores one app's export (and only that app's keys),
a whole "omnevum-export" file, refuses foreign files and never writes secret keys. Served over http (the map is fetched)."""
import json, os, pathlib, socket, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright

site = pathlib.Path(__file__).resolve().parents[3] / "site"
port = 8851
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=str(site),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(50):
    try:
        socket.create_connection(("127.0.0.1", port), 0.2).close(); break
    except OSError:
        time.sleep(0.1)
tmp = tempfile.mkdtemp(prefix="hubimp_")
def write(name, obj):
    p = os.path.join(tmp, name); open(p, "w", encoding="utf-8").write(obj if isinstance(obj, str) else json.dumps(obj)); return p
app_file = write("pmquiz-export.json", {"format": "omnevum-app-export", "appId": "pmquiz",
    "localStorage": {"pmquiz.save": "{\"n\":7}", "Done-Depot_tasks": "intruder"}, "vaultRecords": []})
all_file = write("omnevum-export.json", {"format": "omnevum-export",
    "localStorage": {"Done-Depot_tasks": "[1,2]", "byok-chat-key-vault-v1": "SECRET", "foreign-key": "bad", "hub.lastexport.v1": "yesterday"}})
bad_file = write("other.json", {"hello": 1})
errors, fails = [], []
def ok(c, m):
    print(("PASS " if c else "FAIL ") + m); (None if c else fails.append(m))
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_context(viewport={"width": 390, "height": 844}).new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        dialogs = []
        pg.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
        pg.goto("http://127.0.0.1:%d/" % port)
        pg.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('settings')")
        pg.wait_for_selector("#omnImportData")
        def load(path, want):
            pg.evaluate("document.getElementById('omnHubDataStatus').textContent=''")
            pg.set_input_files("#omnImportFile", path)
            for _ in range(50):
                t = pg.evaluate("document.getElementById('omnHubDataStatus').textContent")
                if want in t: return t
                time.sleep(0.1)
            return t
        t = load(app_file, "Restored")
        ok(t.startswith("Restored 1 saved item"), "app export restores only its own key: " + t)
        ok(pg.evaluate("localStorage.getItem('pmquiz.save')") == '{"n":7}', "pmquiz key written")
        ok(pg.evaluate("localStorage.getItem('Done-Depot_tasks')") is None, "another app's key in an app file is ignored")
        ok(any("Other apps are not affected" in d for d in dialogs), "app import asks first")
        pg.evaluate("localStorage.setItem('hub.lastexport.v1', 'today')")
        t = load(all_file, "Restored")
        ok(pg.evaluate("localStorage.getItem('foreign-key')") is None, "unmapped key ignored")
        ok(pg.evaluate("localStorage.getItem('hub.lastexport.v1')") == "today", "export date preserved")
        result = pg.evaluate("""async () => {
            const backup = {format:"omnevum-vault", records:[{ns:"hub",key:"sample",value:7}],
                localStorage:{"pmquiz.save":"restored","foreign-key":"bad","constructor":"bad",
                              "hub.lastexport.v1":"old","byok-chat-key-vault-v1":"bad"}};
            const run = () => window.omnevumRestorePreflight(JSON.stringify(backup));
            const first = await run();
            backup.records = [null];
            const second = await run();
            return [first,second,await OmnevumVault.get("hub","sample"),localStorage.getItem("pmquiz.save"),
                    ...["foreign-key","constructor","byok-chat-key-vault-v1","hub.lastexport.v1"].map(k=>localStorage.getItem(k))];
        }""")
        ok(result == ["imported","failed",7,"restored",None,None,None,"today"], "vault import filters preferences and retains records after invalid replacement " + str(result))
        groups = {
            "dicedigest-board-game-guides": ["dicedigest.playlog.v1","dicedigest.setup.v1","dicedigest.scorepad.v1"],
            "levellore-game-guides": ["hades-eris-protocol."+s for s in ("runs.v1","ticks","stamp","schema","ticks_backup_123")],
            "spoonspool-recipes": ["egg-salad-"+s for s in ("pantry","timers","before-restore","user-notes_backup")],
            "pmquiz": ["pmquiz.reviewday","pmquiz.dailycap","pmquiz.retention"],
            "musingmug-journal": ["nn.jmem","nn.jpins"],
            "fixturefortune-predictions": ["wc26_probe"],
        }
        for ns, keys in groups.items():
            ok(pg.evaluate("""async ([ns, keys]) => {
                keys.forEach(k=>localStorage.setItem(k,"sample"));
                const snap = JSON.parse(await OmnevumReset.exportAppData(ns));
                await OmnevumReset.resetApp(ns);
                return keys.every(k=>snap.localStorage[k]==="sample" && localStorage.getItem(k)===null)
                    && localStorage.getItem("Done-Depot_tasks")==="[1,2]";
            }""", [ns,keys]), "export and isolated reset for "+ns)
        pg.evaluate("""() => {
            window.realSet = Storage.prototype.setItem;
            Storage.prototype.setItem = function(k,v){
                if (k==="pmquiz.dailycap") throw new DOMException("full","QuotaExceededError");
                return window.realSet.call(this,k,v);
            };
        }""")
        for fmt in ("omnevum-export","omnevum-vault"):
            partial = write(fmt+".json", {"format":fmt,"records":[],"localStorage":{"pmquiz.save":"é😀","pmquiz.dailycap":"8"}})
            msg=load(partial, "could not save")
            ok("1 of 2" in msg and "could not save" in msg, fmt+" reports partial preferences: "+msg)
        pg.evaluate("() => { Storage.prototype.setItem=window.realSet; }")
        ok("Restored 2" in load(write("retry.json",{"format":"omnevum-export","localStorage":{"pmquiz.save":"é😀","pmquiz.dailycap":"8"}}),"Restored"),"quota retry")
        ok(pg.evaluate("async()=>OmnevumReset.storageUsage(await OmnevumReset.loadMap()).pmquiz.bytes") == len("pmquiz.saveé😀pmquiz.dailycap8".encode()), "UTF-8 usage")
        pg.evaluate("window.omnevumRestorePreflight=async()=> 'failed'")
        vault_file = write("vault.json", {"format":"omnevum-vault"})
        ok("Import failed" in load(vault_file,"Import failed"),"vault failure surfaced")
        ok(pg.evaluate("localStorage.getItem('Done-Depot_tasks')") == "[1,2]", "full export restores keys: " + t)
        ok(pg.evaluate("localStorage.getItem('byok-chat-key-vault-v1')") is None, "secret key never written")
        t = load(bad_file, "not an Omnevum")
        ok("not an Omnevum" in t, "foreign file refused: " + t)
        ok(pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0, "no sideways overflow")
        b.close()
finally:
    srv.terminate(); srv.wait()
ok(not errors, "no page errors " + str(errors[:3]))
print("FAILED" if fails else "OK"); sys.exit(1 if fails else 0)
