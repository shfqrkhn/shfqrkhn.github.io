"""Sleep timer cross-tab behaviour and store-backed OmnBackup stale import."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[3]
PAGE = ROOT / "site/apps/mellowmuffle-radio/index.html"
URL = "https://radio.test/"
H = "MellowMuffle"


def _open(browser, width):
    ctx = browser.new_context(viewport={"width": width, "height": 844}, service_workers="block")
    ctx.route(
        "http**",
        lambda route: route.fulfill(path=PAGE, content_type="text/html")
        if route.request.url == URL
        else route.abort(),
    )
    return ctx


def test_sleep_timer(browser, width):
    ctx = _open(browser, width)
    a, b = ctx.new_page(), ctx.new_page()
    errors = []
    for pg in (a, b):
        pg.on("pageerror", lambda error: errors.append(str(error)))
        pg.goto(URL + "#timers")
        pg.locator("#sleep-min").wait_for()
        expect(pg.locator("#sleep-start")).to_have_text("Start sleep timer")
    a.locator("#sleep-min").fill("1")
    a.locator("#sleep-start").click()
    expect(b.locator("#sleep-start")).to_have_text("Restart sleep timer")
    a.locator("#sleep-min").fill("3")
    a.locator("#sleep-start").click()
    expect(b.locator("#sleep-display")).to_have_text(__import__("re").compile(r"^(2:5[7-9]|3:00)$"))
    b.locator("#sleep-cancel").click()
    expect(a.locator("#sleep-start")).to_have_text("Start sleep timer")
    expect(a.locator("#sleep-display")).to_have_text("0:00")
    assert a.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    ctx.close()
    print(f"PASS {width} start, restart and cancel across tabs")


def test_import_stale_revision(browser, width):
    """OmnBackup must re-read Store revision and refuse before snapshot/apply."""
    ctx = _open(browser, width)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda error: errors.append(str(error)))
    pg.goto(URL + "#library")
    pg.wait_for_function("() => window.MellowMuffle && document.documentElement.dataset.ready === '1'")
    settings = pg.evaluate("() => MellowMuffle.state().settings")
    seed = {
        "app": "MellowMuffle",
        "schema": 3,
        "rev": 1,
        "favorites": [
            {
                "id": "rb:12345678-1234-1234-1234-123456789abc",
                "uuid": "12345678-1234-1234-1234-123456789abc",
                "name": "Keep Me",
                "url": "https://streams.fixture.test/a.wav",
                "source": "Radio Browser",
            }
        ],
        "customStations": [],
        "settings": settings,
    }
    pg.evaluate("(st) => MellowMuffle.writeStore('state', st)", seed)
    pg.reload()
    pg.goto(URL + "#library")
    pg.wait_for_function("() => window.MellowMuffle && document.documentElement.dataset.ready === '1'")
    pg.wait_for_selector("#fav-list")
    expect(pg.locator("#fav-list")).to_contain_text("Keep Me")
    base_rev = pg.evaluate("() => MellowMuffle.state().rev")
    assert base_rev == 1, base_rev
    backup = {
        "app": "MellowMuffle",
        "schema": 3,
        "exported": "2026-12-17T00:00:00Z",
        "favorites": [
            {
                "id": "rb:aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                "uuid": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                "name": "From File",
                "url": "https://streams.fixture.test/b.wav",
                "source": "Radio Browser",
            }
        ],
        "customStations": [],
        "settings": pg.evaluate("() => MellowMuffle.state().settings"),
    }
    raw = json.dumps(backup).encode()
    pg.set_input_files(
        "#import-file",
        files=[{"name": "stale.json", "mimeType": "application/json", "buffer": raw}],
    )
    pg.wait_for_selector("#dlg-import[open]")
    # Bump only the store; leave in-memory state.rev alone (no BroadcastChannel).
    bumped = pg.evaluate(
        """async (base) => {
      const st = await MellowMuffle.readStore('state');
      st.rev = (typeof st.rev === 'number' ? st.rev : 0) + 1;
      await MellowMuffle.writeStore('state', st);
      return { memory: MellowMuffle.state().rev, store: st.rev, base };
    }""",
        base_rev,
    )
    assert bumped["memory"] == base_rev, bumped
    assert bumped["store"] == base_rev + 1, bumped
    snaps = pg.evaluate(
        """() => {
      window.__mmSnap = 0;
      const orig = OmnBackup.commitPrepared.bind(OmnBackup);
      OmnBackup.commitPrepared = async (preview, adapter) => orig(preview, Object.assign({}, adapter, {
        snapshot: async () => { window.__mmSnap += 1; return adapter.snapshot(); }
      }));
      return true;
    }"""
    )
    assert snaps
    pg.click("#import-merge")
    pg.wait_for_function(
        "() => { const t = document.getElementById('backup-msg').textContent; return t.includes('another tab') || t.includes('try again'); }"
    )
    assert pg.evaluate("() => window.__mmSnap") == 0, "OmnBackup must refuse before snapshot when store rev moved"
    assert pg.evaluate("() => MellowMuffle.state().favorites.map(f => f.name)") == ["Keep Me"]
    store_names = pg.evaluate("async () => (await MellowMuffle.readStore('state')).favorites.map(f => f.name)")
    assert store_names == ["Keep Me"]
    assert not errors, errors
    ctx.close()
    print(f"PASS {width} store-backed OmnBackup stale import")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (390, 1280):
            test_sleep_timer(browser, width)
            test_import_stale_revision(browser, width)
        browser.close()
