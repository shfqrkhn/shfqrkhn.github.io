"""HumHaven browser tests (Python Playwright, Chromium).

Usage:
  python tests/run_tests.py                 run every case on the built dist file
  python tests/run_tests.py -k HV-011       run cases whose name contains the text
  python tests/run_tests.py --mutants       build each mutant and show that its target case fails

All outside services are local fixtures: Radio Browser and broadcasters are served by
Playwright routes. No live service is contacted.
"""
import argparse
import importlib.util
import json
import math
import re
import struct
import sys
import time
import traceback
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / ".out"
SRC = ROOT / "src" / "humhaven.html"


def load_build():
    spec = importlib.util.spec_from_file_location("hhbuild", ROOT / "tools" / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def wav(seconds, sr=8000, freq=330):
    n = int(seconds * sr)
    frames = b"".join(struct.pack("<h", int(6000 * math.sin(2 * math.pi * freq * i / sr))) for i in range(n))
    return b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16) + b"data" + struct.pack("<I", len(frames)) + frames


LONG = wav(90)
SHORT = wav(1.5)
CORS = {"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"}


def st(i, name=None, scheme="https", hls=0, path="long.wav"):
    return {"stationuuid": "00000000-0000-4000-8000-%012d" % i, "name": name or "Jazz Station %d" % i,
            "url_resolved": "%s://streams.fixture.test/%s" % (scheme, path), "homepage": "https://example.org/",
            "tags": "jazz,smooth", "countrycode": "DE", "language": "german", "codec": "MP3", "bitrate": 128, "hls": hls}


SEARCH = {
    "zzzz": lambda off: [],
    "jazz": lambda off: [st(1), st(2), st(3)],
    "mixed": lambda off: [st(1), st(2), st(3), st(4, scheme="http"), st(5, scheme="http")],
    "hls": lambda off: [st(1), st(2, hls=1)],
    "many": lambda off: [st(i) for i in range(off, off + (50 if off == 0 else 10))],
    "evil": lambda off: [st(1, name='<img src=x onerror="window.__xss=1">Evil &amp; Co')],
    "hang": lambda off: [st(1, name="Hanging FM", path="hang"), st(2)],
    "drop": lambda off: [st(1, name="Dropping FM", path="drop.wav"), st(2)],
    "dead": lambda off: [st(1, name="Dead FM", path="dead.wav"), st(2)],
}


class Fixture:
    def __init__(self):
        self.servers = ["de1.api.radio-browser.info"]
        self.fail_hosts = set()
        self.requests = []
        self.clicks = []
        self.counts = {}
        self.hold = False
        self.held = []

    def directory(self, route):
        u = urlparse(route.request.url)
        if u.hostname == "all.api.radio-browser.info" and u.path == "/json/servers":
            return route.fulfill(status=200, headers=CORS, body=json.dumps([{"name": s} for s in self.servers]))
        if u.hostname in self.fail_hosts or "*" in self.fail_hosts:
            return route.fulfill(status=503, headers=CORS, body="[]")
        if u.path.startswith("/json/url/"):
            self.clicks.append(u.path.rsplit("/", 1)[1])
            return route.fulfill(status=200, headers=CORS, body='{"ok":true}')
        if u.path == "/json/stations/search":
            q = parse_qs(u.query)
            key = (q.get("name") or q.get("tag") or [""])[0]
            off = int((q.get("offset") or ["0"])[0])
            if self.hold:
                self.held.append((route, key, off))
                return
            return route.fulfill(status=200, headers=CORS, body=json.dumps(SEARCH.get(key, lambda o: [])(off)))
        return route.fulfill(status=404, headers=CORS, body="[]")

    def stream(self, route):
        path = urlparse(route.request.url).path.lstrip("/")
        n = self.counts[path] = self.counts.get(path, 0) + 1
        if path == "hang":
            self.held.append((route, None, 0))
            return  # never answered: the request stays pending
        if path == "error":
            return route.abort("connectionrefused")
        if path == "drop.wav":
            return route.fulfill(status=200, headers={"Content-Type": "audio/wav"}, body=SHORT if n == 1 else LONG)
        if path == "dead.wav":
            if n == 1:
                return route.fulfill(status=200, headers={"Content-Type": "audio/wav"}, body=SHORT)
            return route.abort("connectionrefused")
        return route.fulfill(status=200, headers={"Content-Type": "audio/wav"}, body=LONG)


CASES = []


def case(name, **opts):
    def deco(fn):
        CASES.append((name, fn, opts))
        return fn
    return deco


class Ctx:
    """One fresh browser context per case."""

    def __init__(self, browser, url, opts):
        self.fx = Fixture()
        self.url = url
        self.errors = []
        kw = {"accept_downloads": True}
        if opts.get("viewport"):
            kw["viewport"] = opts["viewport"]
        if opts.get("reduced"):
            kw["reduced_motion"] = "reduce"
        self.context = browser.new_context(**kw)
        self.context.route(re.compile(r"^https://[^/]*radio-browser\.info/.*"), self.fx.directory)
        self.context.route(re.compile(r"^https://streams\.fixture\.test/.*"), self.fx.stream)
        self.context.on("request", lambda r: self.fx.requests.append(r.url) if not r.url.startswith(("file:", "data:", "blob:")) else None)
        for s in opts.get("init", []):
            self.context.add_init_script(s)
        self.page = self.new_page(clock=opts.get("clock"))

    def new_page(self, clock=False):
        pg = self.context.new_page()
        pg.on("console", lambda m: self.errors.append(m.text) if m.type == "error" and not re.search(r"Failed to load resource|net::ERR", m.text) else None)
        pg.on("pageerror", lambda e: self.errors.append("pageerror: " + str(e)))
        pg.on("dialog", lambda d: (self.errors.append("unexpected native dialog: " + d.message), d.dismiss()))
        if clock:
            pg.clock.install()
        pg.goto(self.url)
        pg.wait_for_selector("html[data-ready='1']", timeout=15000)
        return pg

    def reload(self, pg=None):
        pg = pg or self.page
        pg.reload()
        pg.wait_for_selector("html[data-ready='1']", timeout=15000)

    def close(self):
        for r, _, _ in self.fx.held:
            try:
                r.abort()
            except Exception:
                pass
        try:
            self.context.close()
        except Exception:
            pass


def ok(cond, msg):
    if not cond:
        raise AssertionError(msg)


def wait_for(pg, js, timeout=8000, arg=None):
    pg.wait_for_function(js, arg=arg, timeout=timeout, polling=100)


def set_range(pg, sel, value):
    pg.evaluate("([s,v]) => { const e = document.querySelector(s); e.value = String(v); e.dispatchEvent(new Event('input', {bubbles:true})); e.dispatchEvent(new Event('change', {bubbles:true})); }", [sel, value])


def tab(pg, name):
    pg.click("nav.tabs [data-tab='%s']" % name)


def search(pg, text, field="#q-name"):
    tab(pg, "radio")
    pg.fill(field, text)
    pg.click("#search-form button[type=submit]")


def results(pg):
    return pg.eval_on_selector_all("#result-list li .name", "els => els.map(e => e.textContent)")


def playing(pg, timeout=10000):
    wait_for(pg, "() => HumHaven.audio().phase === 'playing'", timeout)


# ---------------------------------------------------------------- HV cases

@case("HV-001 offline first run: Rain plays in one tap, no network request")
def t_001(c):
    c.context.set_offline(True)
    pg = c.page
    ok(pg.text_content("#ambient-name") == "Rain", "hero shows Rain")
    ok(pg.locator("#tab-ambient .hero button").count() == 1, "one Play button in the hero")
    pg.click("#ambient-play")
    wait_for(pg, "() => HumHaven.ambient().running && HumHaven.ambient().master > 0")
    ok(c.fx.requests == [], "no network request: %r" % c.fx.requests)


@case("HV-002 a station found and played in three actions; play click reported")
def t_002(c):
    pg = c.page
    tab(pg, "radio")                       # action 1
    pg.type("#q-name", "jazz")             # action 2 (search runs on typing)
    pg.wait_for_selector("#result-list li button.primary")
    pg.click("#result-list li button.primary >> nth=0")  # action 3
    playing(pg)
    ok(pg.text_content("#np-title") == "Jazz Station 1", "player bar shows the station")
    wait_for(pg, "() => true")
    pg.wait_for_timeout(300)
    ok(c.fx.clicks == ["00000000-0000-4000-8000-000000000001"], "click reported via /json/url: %r" % c.fx.clicks)


V1 = {"schema": 1, "theme": "dark",
      "favs": [{"name": "Old One", "url": "https://streams.fixture.test/long.wav", "uuid": "00000000-0000-4000-8000-000000000001"},
               {"name": "Old Two", "url": "https://streams.fixture.test/long.wav"}],
      "custom": [{"name": "Mine", "url": "https://streams.fixture.test/long.wav"}],
      "mixes": [{"name": "Night", "rain": 0.5, "wind": 0.2}]}


@case("HV-003 schema 1 migrates; a failing migration leaves stored data unchanged")
def t_003(c):
    pg = c.page
    pg.evaluate("v => HumHaven.writeStore('state', v)", V1)
    c.reload()
    s = pg.evaluate("HumHaven.state()")
    ok(s["schema"] == 2, "schema current")
    ok([f["name"] for f in s["favorites"]] == ["Old One", "Old Two"], "two favorites kept")
    ok(len(s["customStations"]) == 1 and len(s["mixes"]) == 1, "custom and mix kept")
    ok(s["mixes"][0]["levels"] == {"rain": 0.5, "wind": 0.2}, "mix levels kept")
    ok(s["settings"]["theme"] == "dark", "theme kept")
    stored = pg.evaluate("HumHaven.readStore('state')")
    ok(stored["schema"] == 2, "migrated data written")
    broken = {"schema": 1, "favs": [{"name": "A", "url": "https://a.example/s"}], "mixes": []}  # no 'custom': migration throws
    pg.evaluate("v => HumHaven.writeStore('state', v)", broken)
    c.reload()
    ok("Could not update saved data" in pg.text_content("#banner"), "banner says Could not update saved data")
    ok(pg.evaluate("HumHaven.readStore('state')") == broken, "stored bytes unchanged after load")
    tab(pg, "ambient")
    pg.fill("#mix-name", "Try")
    pg.click("#mix-form button[type=submit]")
    pg.wait_for_timeout(300)
    ok(pg.evaluate("HumHaven.readStore('state')") == broken, "stored bytes unchanged after an attempted save")


@case("HV-010 no match is distinct from directory failure")
def t_010(c):
    pg = c.page
    search(pg, "zzzz")
    pg.wait_for_selector("text=No stations match")
    ok("name: zzzz" in pg.text_content("#radio-state"), "filters shown")
    c.fx.fail_hosts.add("*")
    search(pg, "jazz")
    pg.wait_for_selector("text=Could not reach the station directory")
    ok("No stations match" not in pg.text_content("#radio-state"), "never No stations match on failure")


@case("HV-011 HTTP stations are hidden and counted")
def t_011(c):
    pg = c.page
    search(pg, "mixed")
    pg.wait_for_selector("#result-list li")
    ok(len(results(pg)) == 3, "three listed: %r" % results(pg))
    ok(pg.text_content("#radio-hidden").startswith("2 stations hidden: not secure (HTTP)"), pg.text_content("#radio-hidden"))


@case("HV-012 HLS hidden and counted when the browser has no native HLS",
      init=["HTMLMediaElement.prototype.canPlayType = function (t) { return /mpegurl/i.test(t) ? '' : 'probably'; };"])
def t_012(c):
    pg = c.page
    search(pg, "hls")
    pg.wait_for_selector("#result-list li")
    ok(results(pg) == ["Jazz Station 1"], "HLS station not listed: %r" % results(pg))
    ok("1 station hidden" in pg.text_content("#radio-hidden") and "HLS" in pg.text_content("#radio-hidden"), pg.text_content("#radio-hidden"))


@case("HV-013 custom streams: http refused, playing https saved, failing https not saved")
def t_013(c):
    pg = c.page
    tab(pg, "radio")
    pg.click("#custom-box summary")
    pg.fill("#custom-url", "http://x")
    pg.click("#custom-form button[type=submit]")
    ok(pg.text_content("#custom-msg") == "Only secure (https) streams can play here", pg.text_content("#custom-msg"))
    pg.fill("#custom-url", "https://streams.fixture.test/error")
    pg.click("#custom-form button[type=submit]")
    wait_for(pg, "() => document.getElementById('custom-msg').textContent.startsWith('Not saved')", 16000)
    ok(pg.evaluate("HumHaven.state().customStations.length") == 0, "failing stream not saved")
    pg.fill("#custom-url", "https://streams.fixture.test/long.wav")
    pg.fill("#custom-name", "Fixture Stream")
    pg.click("#custom-form button[type=submit]")
    wait_for(pg, "() => HumHaven.state().customStations.length === 1", 16000)
    ok(pg.evaluate("HumHaven.state().customStations[0].name") == "Fixture Stream", "saved with its name")


def save_three(pg):
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    for i in range(3):
        pg.click("#result-list li >> nth=%d >> button:has-text('Save')" % i)
        wait_for(pg, "n => HumHaven.state().favorites.length === n", arg=i + 1)


@case("HV-014 remove a favorite, Undo restores it at the same position")
def t_014(c):
    pg = c.page
    save_three(pg)
    tab(pg, "library")
    pg.click("#fav-list li >> nth=1 >> button:has-text('Remove')")
    wait_for(pg, "() => HumHaven.state().favorites.length === 2")
    ok(pg.is_visible("#toast-undo"), "Undo shown")
    pg.click("#toast-undo")
    wait_for(pg, "() => HumHaven.state().favorites.length === 3")
    names = pg.evaluate("HumHaven.state().favorites.map(f => f.name)")
    ok(names == ["Jazz Station 1", "Jazz Station 2", "Jazz Station 3"], "restored at the same position: %r" % names)


@case("HV-014b Undo expires after 10 seconds", clock=True)
def t_014b(c):
    pg = c.page
    save_three(pg)
    tab(pg, "library")
    pg.click("#fav-list li >> nth=0 >> button:has-text('Remove')")
    wait_for(pg, "() => HumHaven.state().favorites.length === 2")
    pg.clock.run_for(11000)
    ok(not pg.is_visible("#toast-undo"), "Undo gone after 10 s")


@case("HV-020 offline, first library track plays with title, artist and licence")
def t_020(c):
    c.context.set_offline(True)
    pg = c.page
    tab(pg, "focus")
    meta = pg.text_content("#track-list li >> nth=0")
    ok("Paper Lanterns" in meta and "HumHaven (generated)" in meta and "CC0 1.0" in meta, meta)
    pg.click("#track-list li >> nth=0 >> button.primary")
    playing(pg, 20000)
    ok(pg.text_content("#np-title") == "Paper Lanterns", "title in player")
    ok(c.fx.requests == [], "no network request")


@case("HV-021 each gain equals its slider value")
def t_021(c):
    pg = c.page
    pg.click("#ambient-play")
    wait_for(pg, "() => HumHaven.ambient().on")
    set_range(pg, "#mx-rain", 60)
    set_range(pg, "#mx-wind", 30)
    pg.wait_for_timeout(200)
    g = pg.evaluate("HumHaven.ambient().gains")
    ok(abs(g["rain"] - 0.6) < 0.01 and abs(g["wind"] - 0.3) < 0.01, "gains %r" % g)


@case("HV-022 station and ambient together at separate levels")
def t_022(c):
    pg = c.page
    search(pg, "jazz")
    pg.click("#result-list li button.primary >> nth=0")
    playing(pg)
    set_range(pg, "#lvl-stream", 50)
    tab(pg, "ambient")
    pg.click("#ambient-play")
    set_range(pg, "#lvl-ambient", 40)
    pg.wait_for_timeout(200)
    a, m = pg.evaluate("HumHaven.audio()"), pg.evaluate("HumHaven.ambient()")
    ok(abs(a["volume"] - 0.5) < 0.001 and not a["paused"], "audio volume %r" % a)
    ok(abs(m["master"] - 0.4) < 0.01 and m["running"], "ambient master %r" % m)


@case("HV-023 saved mix restores exact levels")
def t_023(c):
    pg = c.page
    set_range(pg, "#mx-rain", 60)
    set_range(pg, "#mx-fire", 25)
    pg.fill("#mix-name", "Desk")
    pg.click("#mix-form button[type=submit]")
    wait_for(pg, "() => HumHaven.state().mixes.length === 1")
    set_range(pg, "#mx-rain", 10)
    set_range(pg, "#mx-fire", 90)
    pg.click("#mix-list li >> nth=0 >> button:has-text('Load')")
    pg.wait_for_timeout(300)
    lv = pg.evaluate("HumHaven.state().settings.mixer")
    ok(lv == {"rain": 0.6, "fire": 0.25}, "levels %r" % lv)
    ok(pg.input_value("#mx-rain") == "60" and pg.input_value("#mx-fire") == "25", "sliders back")
    g = pg.evaluate("HumHaven.ambient().gains")
    ok(abs(g["rain"] - 0.6) < 0.01 and abs(g["fire"] - 0.25) < 0.01, "gains %r" % g)


@case("HV-023b saving a mix under an existing name confirms before overwriting")
def t_023b(c):
    pg = c.page
    set_range(pg, "#mx-rain", 60)
    set_range(pg, "#mx-fire", 25)
    pg.fill("#mix-name", "Desk")
    pg.click("#mix-form button[type=submit]")
    wait_for(pg, "() => HumHaven.state().mixes.length === 1")
    set_range(pg, "#mx-rain", 10)
    set_range(pg, "#mx-fire", 90)
    pg.fill("#mix-name", "desk")
    pg.click("#mix-form button[type=submit]")
    pg.wait_for_selector("#dlg-confirm[open]")
    ok("Desk" in pg.text_content("#confirm-text") and "already exists" in pg.text_content("#confirm-text"), pg.text_content("#confirm-text"))
    ok(pg.evaluate("HumHaven.readStore('state')")["mixes"][0]["levels"] == {"rain": 0.6, "fire": 0.25}, "not overwritten before confirm")
    pg.click("#dlg-confirm button[data-close]")
    ok(not pg.is_visible("#dlg-confirm"), "confirm closed on cancel")
    ok(pg.evaluate("HumHaven.readStore('state')")["mixes"][0]["levels"] == {"rain": 0.6, "fire": 0.25}, "cancel keeps original mix")
    pg.click("#mix-form button[type=submit]")
    pg.wait_for_selector("#dlg-confirm[open]")
    pg.click("#confirm-ok")
    wait_for(pg, "() => HumHaven.state().mixes[0].levels.rain === 0.1 && HumHaven.state().mixes[0].levels.fire === 0.9")
    ok(pg.evaluate("HumHaven.state().mixes.length") == 1, "replaced in place, no duplicate")
    ok("Updated mix" in pg.text_content("#toast-text"), pg.text_content("#toast-text"))


@case("HV-030 focus timer computed from its start time", clock=True)
def t_030(c):
    pg = c.page
    tab(pg, "timers")
    pg.click("#focus-start")
    pg.clock.fast_forward("10:00")
    pg.clock.run_for(300)
    d = pg.text_content("#focus-display")
    ok(d in ("15:00", "14:59"), "display %s" % d)
    ok(pg.text_content("#focus-phase").startswith("Work, session 1 of 4"), pg.text_content("#focus-phase"))


@case("HV-031 sleep timer fades, then stops everything", clock=True)
def t_031(c):
    pg = c.page
    search(pg, "jazz")
    pg.click("#result-list li button.primary >> nth=0")
    playing(pg)
    tab(pg, "ambient")
    pg.click("#ambient-play")
    wait_for(pg, "() => HumHaven.ambient().on")
    tab(pg, "timers")
    pg.fill("#sleep-min", "1")
    pg.click("#sleep-form button[type=submit]")
    pg.clock.run_for(29000)
    ok(abs(pg.evaluate("HumHaven.audio().volume") - 0.8) < 0.001, "full level before the fade")
    pg.clock.run_for(16000)
    v = pg.evaluate("HumHaven.audio().volume")
    ok(0.2 < v < 0.6, "falling at 15 s left: %r" % v)
    pg.clock.run_for(14700)
    v = pg.evaluate("HumHaven.audio().volume")
    ok(v < 0.02, "near zero at the end: %r" % v)
    pg.clock.run_for(1000)
    pg.wait_for_timeout(100)
    pg.clock.run_for(500)
    a, m = pg.evaluate("HumHaven.audio()"), pg.evaluate("HumHaven.ambient()")
    ok(a["paused"] and a["phase"] == "idle", "audio stopped %r" % a)
    ok(not m["on"], "ambient stopped")
    ok(pg.evaluate("navigator.mediaSession.playbackState") == "none", "media session none")


@case("HV-032 sleep timer survives reload; an expired one is cleared", clock=True)
def t_032(c):
    pg = c.page
    tab(pg, "timers")
    pg.fill("#sleep-min", "5")
    pg.click("#sleep-form button[type=submit]")
    pg.clock.run_for(2000)
    c.reload()
    pg.clock.run_for(500)
    d = pg.text_content("#sleep-display")
    ok(re.match(r"^4:5\d$", d), "about 5 min left: %s" % d)
    pg.evaluate("HumHaven.writeStore('timers', {focus: null, sleep: {endsAt: Date.now() - 1000, fadeSec: 30}})")
    c.reload()
    ok(pg.evaluate("HumHaven.timers().sleep") is None, "expired timer not resumed")
    ok(pg.evaluate("HumHaven.readStore('timers')")["sleep"] is None, "expired timer cleared from storage")


def agree(pg, want):
    pg.wait_for_timeout(300)
    bar = pg.text_content("#np-title")
    stored = pg.evaluate("HumHaven.readStore('recent')")["last"]["title"]
    return bar, stored


@case("HV-040/041 player bar, Media Session and stored last played agree")
def t_041(c):
    pg = c.page
    search(pg, "jazz")
    pg.click("#result-list li button.primary >> nth=1")
    playing(pg)
    bar, stored = agree(pg, "Jazz Station 2")
    ms = pg.evaluate("navigator.mediaSession.metadata && navigator.mediaSession.metadata.title")
    ok(bar == ms == stored == "Jazz Station 2", "bar %r, media session %r, stored %r" % (bar, ms, stored))
    pg.click("#p-next")
    playing(pg)
    bar, stored = agree(pg, "Jazz Station 3")
    ms = pg.evaluate("navigator.mediaSession.metadata.title")
    ok(bar == ms == stored == "Jazz Station 3", "after next: %r %r %r" % (bar, ms, stored))


@case("HV-040/041b without Media Session the player still works and agrees",
      init=["delete Navigator.prototype.mediaSession;"])
def t_041b(c):
    pg = c.page
    ok(pg.evaluate("'mediaSession' in navigator") is False, "Media Session removed")
    search(pg, "jazz")
    pg.click("#result-list li button.primary >> nth=0")
    playing(pg)
    bar, stored = agree(pg, "Jazz Station 1")
    ok(bar == stored == "Jazz Station 1", "%r %r" % (bar, stored))


@case("HV-042 level slider changes volume in the same task")
def t_042(c):
    pg = c.page
    v = pg.evaluate("""() => { const e = document.getElementById('lvl-stream'); e.value = '37';
        const t0 = performance.now(); e.dispatchEvent(new Event('input', {bubbles: true}));
        return [document.getElementById('audio').volume, performance.now() - t0]; }""")
    ok(abs(v[0] - 0.37) < 0.001 and v[1] < 100, "volume %r" % v)


@case("HV-050 keyboard walk, focus ring, Space toggles, Escape closes dialogs")
def t_050(c):
    pg = c.page
    expected = pg.evaluate("""() => [...document.querySelectorAll('a[href],button,input,select,summary,[tabindex]')]
        .filter(e => !e.disabled && e.tabIndex >= 0 && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && !e.closest('dialog'))
        .map(e => e.id || e.dataset.tab || e.textContent.trim().slice(0, 30))""")
    seen = []
    pg.evaluate("document.activeElement && document.activeElement.blur()")
    for _ in range(len(expected) + 5):
        pg.keyboard.press("Tab")
        info = pg.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return [null]; const s = getComputedStyle(e);
            return [e.id || e.dataset.tab || e.textContent.trim().slice(0, 30), s.outlineStyle, parseFloat(s.outlineWidth)]; }""")
        if info[0] is None or info[0] in seen:
            break
        seen.append(info[0])
        if info[0] != "Skip to content":
            ok(info[1] != "none" and info[2] >= 2, "visible focus ring on %s: %r" % (info[0], info))
    ok(seen[0] == "Skip to content", "skip link first")
    ok(seen[1:len(expected) + 1] == expected[0:len(expected)] or seen == expected, "reading order\nseen %r\nwant %r" % (seen, expected))
    pg.evaluate("document.activeElement.blur()")
    pg.keyboard.press("Space")
    wait_for(pg, "() => HumHaven.ambient().on")
    pg.keyboard.press("Space")
    wait_for(pg, "() => !HumHaven.ambient().on")
    pg.click("#open-about")
    ok(pg.is_visible("#dlg-about"), "dialog open")
    pg.keyboard.press("Escape")
    ok(not pg.is_visible("#dlg-about"), "Escape closes dialog")


@case("HV-051 every control has an accessible name; changes reach live regions")
def t_051(c):
    pg = c.page
    unnamed = pg.evaluate("""() => { const out = [];
        for (const sec of document.querySelectorAll('section.panel')) sec.hidden = false;
        for (const e of document.querySelectorAll('button,input,select,a[href],summary')) {
          const lab = (e.labels && e.labels.length ? [...e.labels].map(l => l.textContent).join(' ') : '');
          const name = (e.getAttribute('aria-label') || lab || e.textContent || e.title || '').trim();
          if (!name) out.push(e.outerHTML.slice(0, 80)); }
        return out; }""")
    ok(unnamed == [], "unnamed controls: %r" % unnamed)
    c.reload()
    pg.click("#ambient-play")
    wait_for(pg, "() => document.getElementById('live').textContent.startsWith('Playing ambient')")
    search(pg, "hang")
    pg.wait_for_selector("#result-list li")
    ok(pg.get_attribute("#live", "aria-live") == "polite" and pg.get_attribute("#alert", "role") == "alert", "live regions")


def contrast(a, b):
    def lum(rgb):
        r, g, bl = (c / 255 for c in rgb)
        f = lambda x: x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bl)
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


@case("HV-052 contrast, light and dark")
def t_052(c):
    pg = c.page
    text_pairs = [("text", "bg"), ("text", "surface"), ("text", "surface2"), ("muted", "bg"), ("muted", "surface"),
                  ("muted", "surface2"), ("on-accent", "accent"), ("on-accent", "accent-strong"), ("accent-strong", "bg"),
                  ("accent-strong", "surface"), ("danger", "surface"), ("danger", "bg"), ("bg", "text")]
    ui_pairs = [("border", "surface"), ("border", "bg"), ("focus", "bg"), ("focus", "surface"), ("accent", "surface"), ("accent", "bg")]
    keys = ["bg", "surface", "surface2", "text", "muted", "accent", "accent-strong", "on-accent", "border", "focus", "danger"]
    for look in ("paper", "charcoal", "black"):
        pg.click("#look")
        wait_for(pg, "l => document.documentElement.getAttribute('data-look') === l", arg=look)
        v = pg.evaluate("""(keys) => {
            const c = document.createElement('canvas'); c.width = c.height = 1;
            const ctx = c.getContext('2d');
            const probe = document.createElement('div');
            document.body.appendChild(probe);
            const o = {};
            for (const k of keys) {
                probe.style.color = 'var(--' + k + ')';
                const col = getComputedStyle(probe).color;
                ctx.clearRect(0, 0, 1, 1);
                ctx.fillStyle = col;
                ctx.fillRect(0, 0, 1, 1);
                const d = ctx.getImageData(0, 0, 1, 1).data;
                o[k] = [d[0], d[1], d[2]];
            }
            probe.remove();
            return o;
        }""", keys)
        for a, b in text_pairs:
            r = contrast(v[a], v[b])
            ok(r >= 4.5, "%s: %s on %s is %.2f" % (look, a, b, r))
        for a, b in ui_pairs:
            r = contrast(v[a], v[b])
            ok(r >= 3.0, "%s: %s against %s is %.2f" % (look, a, b, r))


def no_hscroll(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


@case("HV-053a 375 px: no horizontal scroll on any tab", viewport={"width": 375, "height": 800})
def t_053a(c):
    pg = c.page
    for t in ("ambient", "focus", "radio", "library", "timers"):
        tab(pg, t)
        ok(no_hscroll(pg), "horizontal scroll on %s" % t)
    search(pg, "evil")
    pg.wait_for_selector("#result-list li")
    ok(no_hscroll(pg), "horizontal scroll with results")


@case("HV-053b 1920 px: content capped and centred", viewport={"width": 1920, "height": 1000})
def t_053b(c):
    pg = c.page
    r = pg.evaluate("(() => { const b = document.querySelector('main').closest('.wrap').getBoundingClientRect(); return [b.left, b.width, document.body.clientWidth - b.right]; })()")
    ok(r[1] <= 960 and abs(r[0] - r[2]) < 2, "wrap %r" % r)
    ok(no_hscroll(pg), "no horizontal scroll")


@case("HV-053c 200% zoom (640 and 320 CSS px wide): no horizontal scroll", viewport={"width": 640, "height": 400})
def t_053c(c):
    pg = c.page
    for w in (640, 320):
        pg.set_viewport_size({"width": w, "height": 400})
        for t in ("ambient", "focus", "radio", "library", "timers"):
            tab(pg, t)
            ok(no_hscroll(pg), "horizontal scroll at %d on %s" % (w, t))


@case("HV-054 reduced motion: opacity only; no transition all in the file", reduced=True)
def t_054(c):
    pg = c.page
    tp = pg.evaluate("getComputedStyle(document.querySelector('#ambient-play')).transitionProperty")
    ok(tp == "opacity", "transition property under reduced motion: %s" % tp)
    animated = pg.evaluate("[...document.querySelectorAll('*')].filter(e => getComputedStyle(e).animationName !== 'none').length")
    ok(animated == 0, "active animations under reduced motion: %d" % animated)
    src = Path(c.url_path).read_text(encoding="utf-8")
    ok(not re.search(r"transition\s*:\s*all", src), "transition: all in the file")
    app_src = re.sub(r"/\*\s*OMNEVUM KIT:BEGIN\s*\*/.*?/\*\s*OMNEVUM KIT:END\s*\*/", "", src, flags=re.S)
    ok("@keyframes" not in app_src, "no app keyframe animation")


@case("HV-055 empty, loading, failed and offline states each have a message and next step")
def t_055(c):
    pg = c.page
    tab(pg, "library")
    for sel, txt in (("#fav-list", "No favorites yet"), ("#custom-list", "No streams added"), ("#recent-list", "Nothing played yet")):
        ok(txt in pg.text_content(sel), "%s empty state" % sel)
    ok(pg.locator("#fav-list button:has-text('Find stations')").count() == 1, "favorites empty state has an action")
    ok("No saved mixes" in pg.text_content("#mix-list"), "mixes empty state")
    tab(pg, "radio")
    ok("Find a station" in pg.text_content("#radio-state"), "radio intro state")
    c.fx.hold = True
    pg.fill("#q-name", "jazz")
    pg.click("#search-form button[type=submit]")
    pg.wait_for_selector("text=Searching the station directory")
    c.fx.hold = False
    for r, key, off in c.fx.held:
        r.fulfill(status=200, headers=CORS, body=json.dumps(SEARCH[key](off)))
    pg.wait_for_selector("#result-list li")
    c.context.set_offline(True)
    pg.fill("#q-name", "mixed")
    pg.click("#search-form button[type=submit]")
    pg.wait_for_selector("#radio-state >> text=You are offline")
    ok("Showing your last results" in pg.text_content("#radio-hidden"), "cached results labelled with age")
    tab(pg, "focus")
    ok("You are offline" in pg.text_content("#focus-state"), "focus offline state")


@case("HV-056 no en or em dash in visible text")
def t_056(c):
    pg = c.page
    txt = pg.evaluate("""() => { for (const s of document.querySelectorAll('section.panel')) s.hidden = false;
        for (const d of document.querySelectorAll('dialog')) d.setAttribute('open', '');
        return document.body.innerText + document.title + (document.querySelector('meta[name=description]').content); }""")
    ok("\u2013" not in txt and "\u2014" not in txt, "dash found")


# ---------------------------------------------------------------- interfaces and hostile rows

@case("4.1 first server fails, second answers; all fail shows cached results with age",
      init=["Math.random = () => { throw new Error('insecure randomness used'); }; crypto.getRandomValues = a => { a.fill(0); a[0] = 1; return a; };"])
def t_failover(c):
    c.fx.servers = ["de1.api.radio-browser.info", "de2.api.radio-browser.info"]
    c.fx.fail_hosts = {"de1.api.radio-browser.info"}
    pg = c.page
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    hosts = [urlparse(u).hostname for u in c.fx.requests if "/json/stations/search" in u]
    ok(hosts[:2] == ["de1.api.radio-browser.info", "de2.api.radio-browser.info"], "tried de1 then de2: %r" % hosts)
    c.fx.fail_hosts = {"*"}
    search(pg, "mixed")
    pg.wait_for_selector("text=Could not reach the station directory")
    ok("Showing your last results, saved less than a minute ago" in pg.text_content("#radio-hidden"), pg.text_content("#radio-hidden"))
    ok(len(results(pg)) == 3, "cached results listed")


@case("4.1 paging with Show more; server list cached")
def t_paging(c):
    pg = c.page
    search(pg, "many")
    wait_for(pg, "() => document.querySelectorAll('#result-list li').length === 50")
    ok(pg.is_visible("#more"), "Show more visible at 50")
    pg.click("#more")
    wait_for(pg, "() => document.querySelectorAll('#result-list li').length === 60")
    ok(not pg.is_visible("#more"), "Show more hidden after a short page")
    cached = pg.evaluate("HumHaven.readStore('servers')")
    ok(cached["list"] == ["de1.api.radio-browser.info"], "server list cached %r" % cached)
    n = sum(1 for u in c.fx.requests if u.endswith("/json/servers"))
    ok(n == 1, "server list fetched once: %d" % n)


@case("4.2 a stream that never starts errors at 15 s with Try again and Next station", clock=True)
def t_hang(c):
    pg = c.page
    search(pg, "hang")
    pg.wait_for_selector("#result-list li")
    pg.click("#result-list li button.primary >> nth=0")
    pg.wait_for_timeout(300)
    pg.clock.run_for(15500)
    pg.wait_for_selector("#p-error:not([hidden])")
    ok("did not start within 15 seconds" in pg.text_content("#p-error-text"), pg.text_content("#p-error-text"))
    ok(pg.is_visible("#p-retry") and pg.is_visible("#p-skip"), "Try again and Next station shown")
    ok("did not start" in pg.text_content("#alert"), "error announced")
    pg.click("#p-skip")
    playing(pg)
    ok(pg.text_content("#np-title") == "Jazz Station 2", "next station plays")


@case("4.2 a stream that drops reconnects")
def t_drop(c):
    pg = c.page
    pg.evaluate("""() => { window.__phases = []; new MutationObserver(() => window.__phases.push(document.getElementById('np-source').textContent))
        .observe(document.getElementById('np-source'), {childList: true, characterData: true, subtree: true}); }""")
    search(pg, "drop")
    pg.wait_for_selector("#result-list li")
    pg.click("#result-list li button.primary >> nth=0")
    wait_for(pg, "() => window.__phases.some(p => p.includes('reconnecting'))", 12000)
    playing(pg, 12000)
    ok(c.fx.counts.get("drop.wav", 0) >= 2, "requested again")
    ok(pg.text_content("#np-title") == "Dropping FM", "same station")


@case("4.2 a stream that drops for good stops after 3 tries with the cause")
def t_dead(c):
    pg = c.page
    search(pg, "dead")
    pg.wait_for_selector("#result-list li")
    pg.click("#result-list li button.primary >> nth=0")
    pg.wait_for_selector("#p-error:not([hidden])", timeout=25000)
    t = pg.text_content("#p-error-text")
    ok("could not reconnect after 3 tries" in t, t)
    ok(c.fx.counts.get("dead.wav", 0) == 4, "1 play plus 3 reconnects: %r" % c.fx.counts)


BACKUP_FAVS = ["Jazz Station 1", "Jazz Station 2"]


def populate(c):
    pg = c.page
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    for i in range(2):
        pg.click("#result-list li >> nth=%d >> button:has-text('Save')" % i)
        wait_for(pg, "n => HumHaven.state().favorites.length === n", arg=i + 1)
    pg.click("#custom-box summary")
    pg.fill("#custom-url", "https://streams.fixture.test/long.wav")
    pg.fill("#custom-name", "Mine \u00e9\u4e2d")
    pg.click("#custom-form button[type=submit]")
    wait_for(pg, "() => HumHaven.state().customStations.length === 1", 16000)
    tab(pg, "ambient")
    set_range(pg, "#mx-rain", 60)
    set_range(pg, "#mx-fire", 25)
    pg.fill("#mix-name", "Desk")
    pg.click("#mix-form button[type=submit]")
    wait_for(pg, "() => HumHaven.state().mixes.length === 1")
    tab(pg, "library")
    pg.fill("#fade-sec", "45")
    pg.dispatch_event("#fade-sec", "change")
    wait_for(pg, "() => HumHaven.state().settings.fadeSec === 45")


def export(c):
    pg = c.page
    tab(pg, "library")
    with pg.expect_download() as d:
        pg.click("#export")
    path = d.value.path()
    return Path(path).read_bytes()


def strip_rev(s):
    s = dict(s)
    s.pop("rev", None)
    return s


def import_file(pg, name, data):
    tab(pg, "library")
    pg.set_input_files("#import-file", files=[{"name": name, "mimeType": "application/json", "buffer": data}])


@case("4.4 export, delete all, import: identical; restores on a fresh profile")
def t_roundtrip(c):
    pg = c.page
    populate(c)
    before = strip_rev(pg.evaluate("HumHaven.state()"))
    raw = export(c)
    data = json.loads(raw)
    ok(sorted(data) == ["app", "customStations", "exported", "favorites", "mixes", "schema", "settings"], "backup fields %r" % sorted(data))
    pg.click("#clear-all")
    ok("2 favorites, 1 stream, 1 mix" in pg.text_content("#confirm-text"), pg.text_content("#confirm-text"))
    pg.click("#confirm-ok")
    wait_for(pg, "() => HumHaven.state().favorites.length === 0 && HumHaven.state().mixes.length === 0")
    import_file(pg, "b.json", raw)
    pg.wait_for_selector("#dlg-import[open]")
    ok("2 to add" in pg.text_content("#import-preview"), pg.text_content("#import-preview"))
    pg.click("#import-replace")
    ok("Press Replace again" in pg.text_content("#import-warn"), "second confirm for replace")
    pg.click("#import-replace")
    wait_for(pg, "() => HumHaven.state().favorites.length === 2")
    after = strip_rev(pg.evaluate("HumHaven.state()"))
    ok(after == before, "identical after round trip\n%r\n%r" % (before, after))
    c.reload()
    ok(strip_rev(pg.evaluate("HumHaven.state()")) == before, "identical after reload")
    fresh = c.context.browser.new_context()
    try:
        p2 = fresh.new_page()
        p2.goto(c.url)
        p2.wait_for_selector("html[data-ready='1']")
        import_file(p2, "b.json", raw)
        p2.wait_for_selector("#dlg-import[open]")
        p2.click("#import-replace")
        p2.click("#import-replace")
        p2.wait_for_function("() => HumHaven.state().favorites.length === 2", polling=100)
        ok(strip_rev(p2.evaluate("HumHaven.state()")) == before, "restored on a fresh profile")
    finally:
        fresh.close()


@case("4.4 malformed, oversized, newer, prototype-key and invalid imports change nothing")
def t_bad_imports(c):
    pg = c.page
    save_three(pg)
    before = pg.evaluate("HumHaven.readStore('state')")
    good = {"app": "HumHaven", "schema": 2, "exported": "2026-11-29T00:00:00Z", "favorites": [], "customStations": [], "mixes": [],
            "settings": pg.evaluate("HumHaven.state().settings")}
    bad = [
        ("malformed", b"{not json", "is not valid JSON"),
        ("oversized", b" " * (6 * 1024 * 1024), "larger than 5 MB"),
        ("newer", json.dumps(dict(good, schema=3)).encode(), "newer version (data version 3); this version reads up to 2"),
        ("proto", b'{"app":"HumHaven","schema":2,"favorites":[],"customStations":[],"mixes":[],"settings":{},"__proto__":{"x":1}}', "forbidden field name"),
        ("http-url", json.dumps(dict(good, favorites=[{"id": "x", "name": "X", "url": "http://insecure.example/s"}])).encode(), "must be a secure https address"),
        ("dup-id", json.dumps(dict(good, mixes=[{"id": "a", "name": "A", "levels": {}}, {"id": "a", "name": "B", "levels": {}}])).encode(), "duplicate id"),
        ("unknown", json.dumps(dict(good, extra=1)).encode(), "unknown field"),
        ("range", json.dumps(dict(good, settings=dict(good["settings"], streamLevel=7))).encode(), "between 0 and 1"),
        ("other-app", json.dumps(dict(good, app="Other")).encode(), "not a HumHaven backup"),
    ]
    for name, data, msg in bad:
        import_file(pg, name + ".json", data)
        wait_for(pg, "() => document.getElementById('backup-msg').textContent.startsWith('Import refused')")
        t = pg.text_content("#backup-msg")
        ok(msg in t and "Nothing was changed" in t, "%s: %s" % (name, t))
        ok(not pg.is_visible("#dlg-import"), "%s: no preview" % name)
        ok(pg.evaluate("HumHaven.readStore('state')") == before, "%s: stored data unchanged" % name)
        pg.evaluate("document.getElementById('backup-msg').textContent = ''")


@case("4.4 malformed schema-1 files get specific refusals and change nothing")
def t_bad_schema1(c):
    pg = c.page
    save_three(pg)
    before = pg.evaluate("HumHaven.readStore('state')")
    bad_v1 = [
        ("v1-missing-custom", {"app": "HumHaven", "schema": 1, "favs": [], "mixes": []}, "data version 1"),
        ("v1-null-entry", {"app": "HumHaven", "schema": 1, "favs": [None], "custom": [], "mixes": []}, "not a station or mix"),
        ("v1-missing-name", {"app": "HumHaven", "schema": 1, "favs": [{"url": "https://streams.fixture.test/long.wav"}], "custom": [], "mixes": []}, "favorites[0].name: missing"),
        ("v1-http-url", {"app": "HumHaven", "schema": 1, "favs": [{"name": "Bad", "url": "http://insecure.example/s"}], "custom": [], "mixes": []}, "must be a secure https address"),
        ("v1-bad-level", {"app": "HumHaven", "schema": 1, "favs": [], "custom": [], "mixes": [{"name": "Loud", "rain": 5}]}, "between 0 and 1"),
    ]
    for name, obj, msg in bad_v1:
        import_file(pg, name + ".json", json.dumps(obj).encode())
        wait_for(pg, "() => document.getElementById('backup-msg').textContent.startsWith('Import refused')")
        t = pg.text_content("#backup-msg")
        ok(msg in t and "Nothing was changed" in t, "%s: %s" % (name, t))
        ok("could not be read" not in t, "%s got generic refusal: %s" % (name, t))
        ok(not pg.is_visible("#dlg-import"), "%s: no preview" % name)
        ok(pg.evaluate("HumHaven.readStore('state')") == before, "%s: stored data unchanged" % name)
        pg.evaluate("document.getElementById('backup-msg').textContent = ''")


@case("Hostile: storage blocked, the app works in memory and says so",
      init=["Object.defineProperty(window, 'indexedDB', {get() { throw new DOMException('blocked', 'SecurityError'); }});"
            "Object.defineProperty(window, 'localStorage', {get() { throw new DOMException('blocked', 'SecurityError'); }});"])
def t_blocked(c):
    pg = c.page
    ok(pg.evaluate("HumHaven.storageMode()") == "memory", "memory mode")
    ok("Storage is blocked" in pg.text_content("#banner"), "banner shown")
    pg.click("#ambient-play")
    wait_for(pg, "() => HumHaven.ambient().on")
    save_three(pg)


@case("Hostile: IndexedDB missing falls back to localStorage",
      init=["Object.defineProperty(window, 'indexedDB', {get() { return undefined; }});"])
def t_localstorage(c):
    pg = c.page
    ok(pg.evaluate("HumHaven.storageMode()") == "local", "local mode")
    save_three(pg)
    c.reload()
    ok(pg.evaluate("HumHaven.state().favorites.length") == 3, "kept across reload")


@case("Hostile: a failed write is refused, said, and nothing changes",
      init=["const _put = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (v, k) {"
            " if (window.__failPut && k === 'state') throw new DOMException('full', 'QuotaExceededError'); return _put.call(this, v, k); };"])
def t_failwrite(c):
    pg = c.page
    pg.evaluate("window.__failPut = true")
    pg.fill("#mix-name", "Desk")
    pg.click("#mix-form button[type=submit]")
    wait_for(pg, "() => document.getElementById('toast-text').textContent.startsWith('Not saved')")
    ok("storage is full" in pg.text_content("#toast-text"), pg.text_content("#toast-text"))
    ok(pg.evaluate("HumHaven.state().mixes.length") == 0, "memory unchanged")
    ok("No saved mixes" in pg.text_content("#mix-list"), "list unchanged")
    pg.evaluate("window.__failPut = false")
    pg.click("#mix-form button[type=submit]")
    wait_for(pg, "() => HumHaven.state().mixes.length === 1")


@case("Hostile: two tabs, a change in one shows in the other; a stale write is refused")
def t_two_tabs(c):
    a = c.page
    b = c.new_page()
    a.fill("#mix-name", "From A")
    a.click("#mix-form button[type=submit]")
    wait_for(b, "() => HumHaven.state().mixes.some(m => m.name === 'From A')")
    ok("From A" in b.text_content("#mix-list"), "B shows A's mix")
    b.evaluate("""async () => { const s = await HumHaven.readStore('state'); s.rev += 1; s.mixes.push({id: 'zz', name: 'Sneaky', levels: {}}); await HumHaven.writeStore('state', s); }""")
    b.fill("#mix-name", "From B")
    b.click("#mix-form button[type=submit]")
    wait_for(b, "() => document.getElementById('toast-text').textContent.includes('another tab changed your data first')")
    names = [m["name"] for m in b.evaluate("HumHaven.readStore('state')")["mixes"]]
    ok(names == ["From A", "Sneaky"], "stale write refused, newer data kept: %r" % names)
    ok(b.evaluate("HumHaven.state().mixes.length") == 2, "B reloaded the newer data")


@case("Hostile: rename refuses when another tab removed the favorite")
def t_cross_tab_rename(c):
    a = c.page
    b = c.new_page()
    search(a, "jazz")
    a.wait_for_selector("#result-list li")
    a.click("#result-list li >> nth=0 >> button:has-text('Save')")
    wait_for(a, "() => HumHaven.state().favorites.length === 1")
    wait_for(b, "() => HumHaven.state().favorites.length === 1")
    # Case 1: B removes the favorite and A receives the broadcast before submitting rename
    tab(a, "library")
    a.click("#fav-list li >> nth=0 >> button:has-text('Rename')")
    a.wait_for_selector("#dlg-rename[open]")
    tab(b, "library")
    b.click("#fav-list li >> nth=0 >> button:has-text('Remove')")
    wait_for(a, "() => HumHaven.state().favorites.length === 0")
    a.fill("#rename-input", "Renamed After Delete")
    a.click("#rename-form button[type=submit]")
    wait_for(a, "() => document.getElementById('rename-msg').textContent.startsWith('Not saved')")
    msg1 = a.text_content("#rename-msg")
    ok("removed" in msg1 and "Renamed" not in msg1, "case 1 msg: %s" % msg1)
    ok(a.is_visible("#dlg-rename"), "dialog stays open on failure")
    a.click("#dlg-rename button[data-close]")
    # Case 2: race where another tab removed the favorite in storage without BroadcastChannel firing yet
    tab(a, "radio")
    a.click("#result-list li >> nth=0 >> button:has-text('Save')")
    wait_for(a, "() => HumHaven.state().favorites.length === 1")
    tab(a, "library")
    a.click("#fav-list li >> nth=0 >> button:has-text('Rename')")
    a.wait_for_selector("#dlg-rename[open]")
    a.evaluate("""async () => { const s = await HumHaven.readStore('state'); s.rev += 1; s.favorites = []; await HumHaven.writeStore('state', s); }""")
    a.fill("#rename-input", "Ghost Rename")
    a.click("#rename-form button[type=submit]")
    wait_for(a, "() => document.getElementById('rename-msg').textContent.startsWith('Not saved')")
    msg2 = a.text_content("#rename-msg")
    ok("removed" in msg2 and "Renamed" not in msg2, "case 2 race msg: %s" % msg2)
    ok(a.is_visible("#dlg-rename"), "dialog stays open on race failure")
    ok(a.evaluate("HumHaven.readStore('state')")["favorites"] == [], "removed favorite stays removed")


@case("Hostile: untrusted station text is shown as text")
def t_untrusted(c):
    pg = c.page
    search(pg, "evil")
    pg.wait_for_selector("#result-list li")
    ok(pg.locator("#result-list img").count() == 0, "no element injected")
    ok(results(pg) == ['<img src=x onerror="window.__xss=1">Evil &amp; Co'], results(pg))
    ok(pg.evaluate("window.__xss") is None, "no script ran")


@case("Hostile: destructive actions confirm; Cancel keeps data")
def t_destructive(c):
    pg = c.page
    save_three(pg)
    tab(pg, "library")
    pg.click("#clear-all")
    pg.click("#dlg-confirm button[data-close]")
    ok(pg.evaluate("HumHaven.state().favorites.length") == 3, "cancel keeps data")
    tab(pg, "ambient")
    pg.fill("#mix-name", "Keep")
    pg.click("#mix-form button[type=submit]")
    wait_for(pg, "() => HumHaven.state().mixes.length === 1")
    pg.click("#mix-list button:has-text('Delete')")
    ok("cannot be undone" in pg.text_content("#confirm-text"), "delete says what is lost")
    pg.keyboard.press("Escape")
    ok(pg.evaluate("HumHaven.state().mixes.length") == 1, "Escape keeps the mix")


@case("Hostile: newer saved data is protected, not overwritten")
def t_newer_store(c):
    pg = c.page
    newer = {"app": "HumHaven", "schema": 9, "rev": 4, "x": 1}
    pg.evaluate("v => HumHaven.writeStore('state', v)", newer)
    c.reload()
    t = pg.text_content("#banner")
    ok("data version 9" in t and "reads up to 2" in t, t)
    pg.fill("#mix-name", "Try")
    pg.click("#mix-form button[type=submit]")
    pg.wait_for_timeout(300)
    ok(pg.evaluate("HumHaven.readStore('state')") == newer, "newer data untouched")


@case("Claims: CSP matches the real network contacts")
def t_claims(c):
    pg = c.page
    csp = pg.get_attribute("meta[http-equiv=Content-Security-Policy]", "content")
    ok("connect-src https://all.api.radio-browser.info https://*.api.radio-browser.info;" in csp, csp)
    ok("default-src 'none'" in csp and "media-src https: data:" in csp and "unsafe" not in csp, csp)
    search(pg, "jazz")
    pg.click("#result-list li button.primary >> nth=0")
    playing(pg)
    tab(pg, "ambient")
    pg.click("#ambient-play")
    tab(pg, "focus")
    pg.click("#track-list li >> nth=0 >> button.primary")
    playing(pg, 20000)
    hosts = sorted({urlparse(u).hostname for u in c.fx.requests})
    ok(all(h.endswith(".api.radio-browser.info") or h == "streams.fixture.test" for h in hosts), "contacts %r" % hosts)
    about = pg.text_content("#dlg-about")
    ok("api.radio-browser.info" in about and "broadcaster" in about, "privacy note names the contacts")


# ---------------------------------------------------------------- mutants: each must make its case fail

MUTANTS = [
    ("https filter", 'return u.protocol === "https:" && u.hostname ? u.href : null;', 'return u.hostname ? u.href : null;', "HV-011"),
    ("HLS filter", "if (n.hls && !hlsOk) { out.hls++; return; }", "", "HV-012"),
    ("undo position", "st.favorites.splice(Math.min(entry.index, st.favorites.length), 0, entry.item);", "st.favorites.push(entry.item);", "HV-014 remove"),
    ("sleep fade", "const nf = fadeMs > 0 && rem < fadeMs ? rem / fadeMs : 1;", "const nf = 1;", "HV-031"),
    ("server failover", "for (let i = 0; i < list.length; i++) {", "for (let i = 0; i < 1; i++) {", "4.1 first server"),
    ("revision check", "if (curRev !== check.base) { failure = new ConflictError();", "if (false) { failure = new ConflictError();", "Hostile: two tabs"),
    ("prototype guard", 'const FORBIDDEN_KEYS = ["__proto__", "constructor", "prototype"];', "const FORBIDDEN_KEYS = [];", "4.4 malformed"),
    ("media session title", "ms.metadata = new MediaMetadata({ title: p.title,", "ms.metadata = new MediaMetadata({ title: p.source,", "HV-040/041 player"),
    ("migration keeps bytes", "readOnly = true; rawStored = raw;\n      showBanner(\"Could not update saved data.", "rawStored = raw;\n      showBanner(\"Could not update saved data.", "HV-003"),
    ("timer from timestamps", "const el2 = t - f.startedAt;", "const el2 = 0;", "HV-030"),
]


def run(browser, file_path, selected):
    url = Path(file_path).resolve().as_uri()
    rows = []
    for name, fn, opts in selected:
        c = Ctx(browser, url, opts)
        c.url_path = file_path
        t0 = time.time()
        status, detail = "PASS", ""
        try:
            fn(c)
            if c.errors:
                status, detail = "FAIL", "console: " + " | ".join(c.errors[:3])
        except Exception as e:
            status = "FAIL"
            detail = (str(e) or e.__class__.__name__).splitlines()[0][:300]
            if not isinstance(e, AssertionError):
                detail = e.__class__.__name__ + ": " + detail
        finally:
            c.close()
        rows.append((name, status, round(time.time() - t0, 1), detail))
        print("%-4s %5.1fs  %s%s" % (status, rows[-1][2], name, ("\n           " + detail) if detail else ""), flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    ap.add_argument("--mutants", action="store_true")
    ap.add_argument("--file", default="")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    build = load_build()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        try:
            if a.mutants:
                src = SRC.read_text(encoding="utf-8")
                killed = 0
                for label, old, new, target in MUTANTS:
                    if src.count(old) != 1:
                        print("MUTANT %s: pattern found %d times" % (label, src.count(old)))
                        continue
                    data, errors, _ = build.render(src.replace(old, new, 1))
                    path = OUT / "mutant.html"
                    path.write_bytes(data)
                    sel = [x for x in CASES if x[0].startswith(target)]
                    rows = run(browser, str(path), sel)
                    dead = any(r[1] == "FAIL" for r in rows)
                    killed += dead
                    print("MUTANT %-22s -> %s" % (label, "killed" if dead else "SURVIVED"))
                print("mutants killed %d of %d" % (killed, len(MUTANTS)))
                return 0 if killed == len(MUTANTS) else 1
            if a.file:
                file_path = a.file
            else:
                candidates = sorted((ROOT.parent / "apps").glob("APPS-LIFE-MellowMuffle-v*.html")) or sorted((ROOT / "dist").glob("APPS-LIFE-MellowMuffle-v*.html"))
                file_path = str(candidates[-1])
            sel = [x for x in CASES if a.k in x[0]]
            rows = run(browser, file_path, sel)
        finally:
            browser.close()
    passed = sum(r[1] == "PASS" for r in rows)
    print("\n%d of %d passed (%s)" % (passed, len(rows), Path(file_path).name))
    (OUT / "results.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
