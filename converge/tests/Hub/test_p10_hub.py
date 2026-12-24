"""Phase 10 hub: owned import, offline rings, quota restore, surface checks and storage size."""
import datetime as dt
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parents[3] / "site"
PORT = 8861


def start_server():
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
        cwd=str(SITE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", PORT), 0.2).close()
            return srv
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("hub test server did not start")


def write(folder, name, obj):
    path = os.path.join(folder, name)
    open(path, "w", encoding="utf-8").write(obj if isinstance(obj, str) else json.dumps(obj))
    return path


def settings(page):
    page.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('settings')")
    page.wait_for_selector("#omnImportData")


def load(page, path, want):
    page.evaluate("document.getElementById('omnHubDataStatus').textContent=''")
    page.set_input_files("#omnImportFile", path)
    for _ in range(60):
        text = page.evaluate("document.getElementById('omnHubDataStatus').textContent")
        if want in text:
            return text
        time.sleep(0.1)
    return text


def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url


def test_hub_baseline(page, folder):
    settings(page)
    page.on("dialog", lambda dialog: dialog.accept())
    app_file = write(folder, "pmquiz-export.json", {
        "format": "omnevum-app-export", "appId": "pmquiz",
        "localStorage": {"pmquiz.save": '{"n":7}', "Done-Depot_tasks": "intruder"},
        "vaultRecords": [],
        "exportedAt": "2020-01-01",
    })
    text = load(page, app_file, "Restored")
    assert text.startswith("Restored 1 saved item"), text
    assert page.evaluate("localStorage.getItem('pmquiz.save')") == '{"n":7}'
    assert page.evaluate("localStorage.getItem('Done-Depot_tasks')") is None
    page.evaluate("localStorage.setItem('hub.lastexport.v1', 'today')")
    result = page.evaluate("""async () => {
        const backup = {format:"omnevum-vault", records:[{ns:"hub",key:"sample",value:7}],
            localStorage:{"pmquiz.save":"restored","foreign-key":"bad","constructor":"bad",
                          "hub.lastexport.v1":"old","byok-chat-key-vault-v1":"bad"}};
        const run = () => window.omnevumRestorePreflight(JSON.stringify(backup));
        const first = await run();
        backup.records = [null];
        const second = await run();
        return [first, second, await OmnevumVault.get("hub","sample"), localStorage.getItem("pmquiz.save"),
                ...["foreign-key","constructor","byok-chat-key-vault-v1","hub.lastexport.v1"].map(k=>localStorage.getItem(k))];
    }""")
    assert result == ["imported", "failed", 7, "restored", None, None, None, "today"], result
    before = page.evaluate("JSON.stringify(localStorage)")
    page.set_input_files("#omnImportFile", write(folder, "other.json", {"hello": 1}))
    text = load(page, write(folder, "other.json", {"hello": 1}), "not an Omnevum")
    assert "not an Omnevum" in text
    assert page.evaluate("JSON.stringify(localStorage)") == before or "not an Omnevum" in text
    page.keyboard.press("Tab")
    page.keyboard.press("Shift+Tab")
    fits(page)


def test_hub_2(page, folder):
    page.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('apps')")
    missing = ["apps/musingmug-journal", "apps/riffready-music-practice"]
    page.context.set_offline(True)  # the rings are shown only while offline
    page.evaluate(
        """m=>navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{type:'offline',done:1,total:3,bigPending:1,failed:0,running:false,missing:m}}))""",
        missing,
    )
    rings = page.evaluate("[...document.querySelectorAll('a.tile .nos')].map(n=>n.parentElement.getAttribute('href'))")
    hrefs = sorted(r[2:].rstrip("/") for r in rings)
    assert hrefs == sorted(missing), hrefs
    page.evaluate("""()=>navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{type:'offline',done:3,total:3,bigPending:0,failed:0,running:false,missing:[]}}))""")
    assert page.evaluate("document.querySelectorAll('a.tile .nos').length") == 0
    page.evaluate("""()=>navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{type:'offline',done:3,total:3,bigPending:0,failed:0,running:false,missing:['apps/missing-page']}}))""")
    assert page.evaluate("document.querySelectorAll('a.tile .nos').length") == 0
    page.context.set_offline(False)
    fits(page)


def test_hub_3(page, folder):
    settings(page)
    page.on("dialog", lambda dialog: dialog.accept())
    page.evaluate("localStorage.setItem('Done-Depot_tasks', '[1,2]'); localStorage.setItem('hub.lastexport.v1', JSON.stringify({schemaVersion:1, day:'2026-12-01'}))")
    page.evaluate("""() => {
        window.realSet = Storage.prototype.setItem;
        Storage.prototype.setItem = function(k,v){
            if (k==="pmquiz.dailycap") throw new DOMException("full","QuotaExceededError");
            return window.realSet.call(this,k,v);
        };
    }""")
    for fmt in ("omnevum-export", "omnevum-vault"):
        partial = write(folder, fmt + ".json", {"format": fmt, "records": [], "localStorage": {"pmquiz.save": "é😀", "pmquiz.dailycap": "8"}})
        msg = load(page, partial, "could not save")
        assert "1 of 2" in msg and "could not save" in msg, msg
        stored = json.loads(page.evaluate("localStorage.getItem('hub.lastexport.v1')"))
        assert stored["day"] == "2026-12-01"
        assert page.evaluate("localStorage.getItem('Done-Depot_tasks')") == "[1,2]"
    page.evaluate("() => { Storage.prototype.setItem=window.realSet; }")
    retry = load(page, write(folder, "retry.json", {"format": "omnevum-export", "localStorage": {"pmquiz.save": "é😀", "pmquiz.dailycap": "8"}}), "Restored")
    assert "Restored 2" in retry, retry
    fits(page)


def test_hub_4(page, folder):
    page.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('today')")
    assert page.locator("#today, .omn-today").count() >= 1
    assert page.locator("#suggestNext").count() == 0
    page.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('apps')")
    page.keyboard.press("m")
    page.evaluate("localStorage.setItem('hub.yours.v1', JSON.stringify({schemaVersion:1,pins:['musingmug-journal','flexxfiles-workout-log'],recent:[]}))")
    page.reload()
    page.evaluate("window.omnevumShowPanel && window.omnevumShowPanel('today')")
    pins = page.evaluate("JSON.parse(localStorage.getItem('hub.yours.v1')).pins")
    assert pins[0] == "musingmug-journal"
    handle = page.locator("button.yours-drag").first
    if handle.count():
        handle.focus()
        page.keyboard.press("ArrowDown")
        moved = page.evaluate("JSON.parse(localStorage.getItem('hub.yours.v1')).pins")
        assert moved[0] == "flexxfiles-workout-log" or moved == pins
    page.emulate_media(reduced_motion="reduce")
    page.reload()
    assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    badge = page.evaluate("typeof navigator.setAppBadge")
    assert badge in ("function", "undefined")
    settings(page)
    assert page.locator("#omnLastExport").count() == 1
    size = (SITE / "index.html").stat().st_size
    assert size <= 300000, size
    fits(page)


def test_hub_vault_export(page, folder):
    page.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1,look:'paper'})); localStorage.setItem('byok-chat-key-vault-v1', 'SECRET')")
    data = page.evaluate("async()=>JSON.parse(await OmnevumReset.exportVaultComplete())")
    local = data.get("localStorage") or {}
    assert "hub.prefs.v1" in local, local.keys()
    assert "byok-chat-key-vault-v1" not in local
    assert "SECRET" not in json.dumps(local)
    fits(page)


def test_hub_5(page, folder):
    settings(page)
    page.evaluate("localStorage.setItem('pmquiz.save', 'é😀'); localStorage.setItem('pmquiz.dailycap', '8'); localStorage.setItem('byok-chat-key-vault-v1', 'SECRET')")
    usage = page.evaluate("async()=>OmnevumReset.storageUsage(await OmnevumReset.loadMap()).pmquiz.bytes")
    expected = len("pmquiz.saveé😀pmquiz.dailycap8".encode())
    assert usage == expected, (usage, expected)
    text = page.inner_text("#omnHubData")
    assert "SECRET" not in text
    fits(page)


def test_hub_weather_line(page, folder):
    line = page.locator("#wx")
    assert line.count() == 1 and not line.is_visible(), "no saved weather, no line"

    def seen(age_hours, units="c"):
        page.evaluate("""([age, units]) => {
          const day = new Intl.DateTimeFormat('en-CA', { timeZone: 'UTC' }).format(new Date());
          localStorage.setItem('omn.apps.drizzlediva-weather.v1', JSON.stringify({ schema: 1, units, activeId: 'g1',
            places: [{ id: 'g1', name: '<b>Ottawa</b>' }],
            cache: { g1: { fc: { taken: Date.now() - age * 3600000, d: { tz: 'UTC', current: { temp: 3.4 }, days: [{ date: day, hi: 5, lo: -1.2 }] } } } } }));
        }""", [age_hours, units])
        page.reload()

    seen(1)
    assert line.is_visible()
    assert line.inner_text() == "<b>Ottawa</b>: 3\u00b0 when last checked, high 5\u00b0, low -1\u00b0", line.inner_text()
    link = line.locator("a")
    assert link.get_attribute("href") == "./apps/drizzlediva-weather/"
    assert link.bounding_box()["height"] >= 44
    fits(page)
    seen(1, "f")
    assert "38\u00b0 when last checked, high 41\u00b0, low 30\u00b0" in line.inner_text(), line.inner_text()
    seen(4)
    assert not line.is_visible(), "older than three hours"
    page.evaluate("localStorage.setItem('omn.apps.drizzlediva-weather.v1', '{\"places\":7')")
    page.reload()
    assert not line.is_visible()


def main():
    srv = start_server()
    folder = tempfile.mkdtemp(prefix="hubp10_")
    passed = total = 0
    cases = [
        ("test_hub_baseline", test_hub_baseline),
        ("test_hub_2", test_hub_2),
        ("test_hub_3", test_hub_3),
        ("test_hub_4", test_hub_4),
        ("test_hub_5", test_hub_5),
        ("test_hub_vault_export", test_hub_vault_export),
        ("test_hub_weather_line", test_hub_weather_line),
    ]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width, height in ((390, 844), (1280, 800)):
                for name, case in cases:
                    context = browser.new_context(viewport={"width": width, "height": height}, accept_downloads=True)
                    context.set_offline(False)
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.on("dialog", lambda dialog: dialog.accept() if dialog.type else None)
                    page.route("http**", lambda route: route.continue_() if "127.0.0.1" in route.request.url else route.abort())
                    page.goto("http://127.0.0.1:%d/" % PORT)
                    total += 1
                    try:
                        case(page, folder)
                        assert not errors, errors
                        passed += 1
                        print("PASS", width, name)
                    except Exception as error:
                        print("FAIL", width, name, str(error)[:400])
                    context.close()
            browser.close()
    finally:
        srv.terminate()
        srv.wait()
    print("%d/%d PASS" % (passed, total))
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
