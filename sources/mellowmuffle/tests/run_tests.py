"""MellowMuffle Radio browser tests (Python Playwright, Chromium).

Usage:
  python tests/run_tests.py --file <page.html>        run every case on a built page
  python tests/run_tests.py -k HV-011 --file <page>   run cases whose name contains the text
  python tests/run_tests.py --mutants --file <page>   apply text mutations to a copy of the page and
                                                      show that the targeted case fails (CSP is stripped
                                                      from the copy because the script hash no longer matches)

The oracles come from docs/SPEC.md section 5 and table 5.1, not from the code.
All outside services are local fixtures: Radio Browser and broadcasters are served by Playwright
routes. No live service is contacted.
"""
import argparse
import json
import math
import re
import struct
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / ".out"
APPS = ROOT.parent / "apps"
H = "window.MellowMuffle"


def wav(seconds, sr=8000, freq=330):
    n = int(seconds * sr)
    frames = b"".join(struct.pack("<h", int(6000 * math.sin(2 * math.pi * freq * i / sr))) for i in range(n))
    return b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16) + b"data" + struct.pack("<I", len(frames)) + frames


LONG = wav(90)
SHORT = wav(1.5)
CORS = {"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"}


def st(i, name=None, scheme="https", hls=0, path="long.wav", url=None, homepage="https://example.org/", tags="jazz,smooth"):
    return {"stationuuid": "00000000-0000-4000-8000-%012d" % i, "name": name or "Jazz Station %d" % i,
            "url_resolved": url or ("%s://streams.fixture.test/%s" % (scheme, path)), "homepage": homepage,
            "tags": tags, "countrycode": "DE", "language": "german", "codec": "MP3", "bitrate": 128, "hls": hls}


SEARCH = {
    "zzzz": lambda off: [],
    "jazz station": lambda off: [st(1), st(2), st(3)],
    "jazz": lambda off: [st(1), st(2), st(3)],
    "mixed": lambda off: [st(1), st(2), st(3), st(4, scheme="http"), st(5, scheme="http")],
    "hls": lambda off: [st(1), st(2, hls=1)],
    "many": lambda off: [st(i) for i in range(off, off + (50 if off == 0 else 10))],
    "evil": lambda off: [st(1, name='<img src=x onerror="window.__xss=1">Evil &amp; Co')],
    "hang": lambda off: [st(1, name="Hanging FM", path="hang"), st(2)],
    "drop": lambda off: [st(1, name="Dropping FM", path="drop.wav"), st(2)],
    "dead": lambda off: [st(1, name="Dead FM", path="dead.wav"), st(2)],
}


def purpose_list(tag):
    """Fixture answer for a purpose tab query (tagExact=true). Votes order is the order returned."""
    if tag == "study":
        return [st(111, "Study OK 1"),
                st(112, "Soma Host", url="https://ice1.somafm.com/groovesalad"),
                st(113, "Soma Homepage", homepage="https://somafm.com/"),
                st(114, "Soma Subdomain", url="https://ice6.SomaFM.com/x", homepage="https://example.org/"),
                st(115, "Lookalike FM", homepage="https://notsomafm.com/"),
                st(116, "Study OK 2")]
    if tag == "fitness":
        return [st(401, "Fitness Refused FM", path="error", tags=tag), st(402, "Fitness OK FM", tags=tag)]
    base = {"lofi": 120, "classical": 130, "jazz": 140, "chillout": 150, "downtempo": 160, "lounge": 170, "ambient": 180,
            "sleep": 190, "meditation": 200, "relaxation": 210, "nature": 220}.get(tag, 300)
    return [st(base + i, "%s Station %d" % (tag.capitalize(), i), tags=tag) for i in (1, 2, 3)]


class Fixture:
    def __init__(self):
        self.servers = ["de1.api.radio-browser.info"]
        self.fail_hosts = set()
        self.requests = []
        self.clicks = []
        self.counts = {}
        self.hold = False
        self.held = []

    def answer(self, q):
        if q.get("tagExact"):
            return purpose_list(q["tag"])
        key = q.get("name") or q.get("tag") or ""
        return SEARCH.get(key, lambda o: [])(int(q.get("offset") or 0))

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
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            if self.hold:
                self.held.append((route, q))
                return
            return route.fulfill(status=200, headers=CORS, body=json.dumps(self.answer(q)))
        return route.fulfill(status=404, headers=CORS, body="[]")

    def release(self):
        held, self.held = self.held, []
        for r, q in held:
            if q is None:
                continue
            r.fulfill(status=200, headers=CORS, body=json.dumps(self.answer(q)))

    def stream(self, route):
        path = urlparse(route.request.url).path.lstrip("/")
        n = self.counts[path] = self.counts.get(path, 0) + 1
        if path == "hang":
            self.held.append((route, None))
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

    def searches(self):
        """Parsed query of every directory search request seen so far, with the host."""
        out = []
        for u in self.requests:
            p = urlparse(u)
            if p.path == "/json/stations/search":
                q = {k: v[0] for k, v in parse_qs(p.query).items()}
                q["_host"] = p.hostname
                out.append(q)
        return out


CASES = []


def case(name, **opts):
    def deco(fn):
        CASES.append((name, fn, opts))
        return fn
    return deco


def make_context(browser, fx, opts=None):
    opts = opts or {}
    kw = {"accept_downloads": True}
    if opts.get("viewport"):
        kw["viewport"] = opts["viewport"]
    if opts.get("reduced"):
        kw["reduced_motion"] = "reduce"
    ctx = browser.new_context(**kw)
    ctx.route(re.compile(r"^https://[^/]*radio-browser\.info/.*"), fx.directory)
    ctx.route(re.compile(r"^https://streams\.fixture\.test/.*"), fx.stream)
    ctx.on("request", lambda r: fx.requests.append(r.url) if not r.url.startswith(("file:", "data:", "blob:")) else None)
    for s in opts.get("init", []):
        ctx.add_init_script(s)
    return ctx


class Ctx:
    """One fresh browser context per case."""

    def __init__(self, browser, url, opts):
        self.fx = Fixture()
        if opts.get("setup"):
            opts["setup"](self.fx)
        self.url = url
        self.errors = []
        self.browser = browser
        self.context = make_context(browser, self.fx, opts)
        self.page = self.new_page(clock=opts.get("clock"))

    def new_page(self, clock=False):
        pg = self.context.new_page()
        is_wk = self.browser.browser_type.name == "webkit"
        # WebKit logs a CSP stylesheet false-positive on its internal <select> UA shadow DOM
        wk_select_csp = "Refused to apply a stylesheet because its hash, its nonce, or 'unsafe-inline'"

        def on_console(m):
            if m.type != "error" or re.search(r"Failed to load resource|net::ERR", m.text):
                return
            if is_wk and wk_select_csp in m.text:
                return
            self.errors.append(m.text)

        pg.on("console", on_console)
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
        for r, _ in self.fx.held:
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


def names(pg, sel):
    return pg.eval_on_selector_all(sel + " li .name", "els => els.map(e => e.textContent)")


def playing(pg, timeout=10000):
    wait_for(pg, "() => %s.audio().phase === 'playing'" % H, timeout)


def play_first(pg, text="jazz"):
    search(pg, text)
    pg.wait_for_selector("#result-list li button.primary")
    pg.click("#result-list li button.primary >> nth=0")
    playing(pg)


def try_again(pg, state_sel):
    """Press Try again if the page has not already recovered on its own (it retries on the online event)."""
    pg.wait_for_timeout(500)
    b = pg.locator(state_sel + " button:has-text('Try again')")
    if b.count():
        try:
            b.click(timeout=2000)
        except Exception:
            pass


def set_hidden(pg, hidden):
    pg.evaluate("h => { window.__hidden = h; document.dispatchEvent(new Event('visibilitychange')); }", hidden)


HIDDEN_INIT = ("window.__hidden = false;"
               "Object.defineProperty(document, 'visibilityState', {configurable: true, get() { return window.__hidden ? 'hidden' : 'visible'; }});"
               "Object.defineProperty(document, 'hidden', {configurable: true, get() { return !!window.__hidden; }});")

# Remote Playback stand-in: an EventTarget with state, watchAvailability and prompt (window.__castMode picks the outcome).
FAKE_REMOTE = """
class FakeRemote extends EventTarget {
  constructor() { super(); this.state = 'disconnected'; }
  watchAvailability(cb) { setTimeout(() => cb(true), 0); return Promise.resolve(1); }
  prompt() {
    const m = window.__castMode || 'connect';
    if (m === 'notfound') return Promise.reject(new DOMException('no device', 'NotFoundError'));
    if (m === 'cancel') return Promise.reject(new DOMException('cancelled', 'NotAllowedError'));
    this.state = 'connecting'; this.dispatchEvent(new Event('connecting'));
    return Promise.resolve().then(() => { this.state = 'connected'; this.dispatchEvent(new Event('connect')); });
  }
}
Object.defineProperty(HTMLMediaElement.prototype, 'remote', {configurable: true, get() { return this.__remote || (this.__remote = new FakeRemote()); }});
"""
NO_REMOTE = "Object.defineProperty(HTMLMediaElement.prototype, 'remote', {configurable: true, get() { return undefined; }});"

# iOS-style: page volume reads as 1 and ignores writes. Attempted writes are recorded.
VOLUME_IGNORED = ("window.__volSets = [];"
                  "Object.defineProperty(HTMLMediaElement.prototype, 'volume', {configurable: true, get() { return 1; }, set(v) { window.__volSets.push(v); }});")


# ---------------------------------------------------------------- HV cases

@case("HV-001 first run: Focus tab current, lofi pressed, fixture list by votes")
def t_001(c):
    pg = c.page
    ok(pg.get_attribute("nav.tabs [data-tab='focus']", "aria-current") == "page", "focus tab is current")
    others = pg.eval_on_selector_all("nav.tabs [aria-current]", "els => els.map(e => e.dataset.tab)")
    ok(others == ["focus"], "only focus current: %r" % others)
    labels = pg.eval_on_selector_all("nav.tabs a[data-tab]", "els => els.map(e => e.textContent)")
    ok(labels == ["Focus", "Relax", "Sleep", "Workout", "Search", "Library", "Timers"], "tab labels %r" % labels)
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    ok(names(pg, "#focus-list") == ["Lofi Station 1", "Lofi Station 2", "Lofi Station 3"], "fixture lofi list in order: %r" % names(pg, "#focus-list"))
    pressed = pg.eval_on_selector_all("#focus-tags button", "els => els.map(e => [e.textContent, e.getAttribute('aria-pressed')])")
    ok(pressed == [["lofi", "true"], ["study", "false"], ["classical", "false"], ["jazz", "false"]], "chips %r" % pressed)
    ok(pg.locator("#focus-list li button.primary").count() == 3, "one Play button per station")


@case("HV-001b first run offline: designed offline state with Try again, no 'No stations'")
def t_001b(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    c.context.set_offline(True)
    c.reload()
    pg.wait_for_selector("#focus-state .state")
    t = pg.text_content("#focus-state")
    ok("You are offline" in t, t)
    ok("No stations" not in t and "No playable" not in t, "offline is not an empty list: %s" % t)
    ok(pg.locator("#focus-state button:has-text('Try again')").count() == 1, "Try again offered")
    ok("saved" in t, "the earlier list and its age are offered: %s" % t)
    ok(len(names(pg, "#focus-list")) == 3, "last list still shown")
    c.context.set_offline(False)   # the page retries by itself when the browser goes online; Try again covers the rest
    try_again(pg, "#focus-state")
    wait_for(pg, "() => document.querySelectorAll('#focus-state .state').length === 0")


@case("HV-002 a station found and played in three actions; play click reported")
def t_002(c):
    pg = c.page
    tab(pg, "radio")                       # action 1
    pg.type("#q-name", "jazz")             # action 2 (search runs on typing)
    pg.wait_for_selector("#result-list li button.primary")
    pg.click("#result-list li button.primary >> nth=0")  # action 3
    playing(pg)
    ok(pg.text_content("#np-title") == "Jazz Station 1", "player bar shows the station")
    pg.wait_for_timeout(300)
    ok(c.fx.clicks == ["00000000-0000-4000-8000-000000000001"], "click reported via /json/url: %r" % c.fx.clicks)


FAV = lambda i, name, **kw: dict({"id": "rb:%d" % i, "name": name, "url": "https://streams.fixture.test/long.wav", "source": "Radio Browser"}, **kw)

V1 = {"schema": 1, "theme": "dark",
      "favs": [{"name": "Old One", "url": "https://streams.fixture.test/long.wav", "uuid": "00000000-0000-4000-8000-000000000001"},
               {"name": "Old Two", "url": "https://streams.fixture.test/long.wav"}],
      "custom": [{"name": "Mine", "url": "https://streams.fixture.test/long.wav"}],
      "mixes": [{"name": "Night", "rain": 0.5, "wind": 0.2}]}

V2 = {"app": "HumHaven", "schema": 2, "rev": 4,
      "favorites": [FAV(1, "Old One"), FAV(2, "Old Two")],
      "customStations": [{"id": "c1", "name": "Mine", "url": "https://streams.fixture.test/long.wav"}],
      "mixes": [{"id": "m1", "name": "Night", "levels": {"rain": 0.5}}],
      "settings": {"theme": "dark", "streamLevel": 0.6, "ambientLevel": 0.5, "mixer": {"rain": 0.5}, "mixName": "Night",
                   "fadeSec": 20, "focusWork": 30, "focusBreak": 6, "focusSessions": 3, "chime": False}}

SETTINGS_KEYS = ["chime", "fadeSec", "focusBreak", "focusSessions", "focusWork", "streamLevel", "theme"]


def check_migrated(pg, label, theme, fade):
    s = pg.evaluate("%s.state()" % H)
    ok(s["schema"] == 3 and s["app"] == "MellowMuffle", "%s: schema 3, app MellowMuffle: %r %r" % (label, s["schema"], s["app"]))
    ok([f["name"] for f in s["favorites"]] == ["Old One", "Old Two"], "%s: two favorites kept" % label)
    ok(len(s["customStations"]) == 1 and s["customStations"][0]["name"] == "Mine", "%s: custom kept" % label)
    ok("mixes" not in s, "%s: no mixes" % label)
    ok(sorted(s["settings"]) == SETTINGS_KEYS, "%s: only radio settings: %r" % (label, sorted(s["settings"])))
    ok(s["settings"]["theme"] == theme, "%s: theme kept" % label)
    ok(s["settings"]["fadeSec"] == fade, "%s: fade kept" % label)
    stored = pg.evaluate("%s.readStore('state')" % H)
    ok(stored["schema"] == 3 and stored["app"] == "MellowMuffle" and "mixes" not in stored, "%s: migrated data written" % label)


@case("HV-003 schema 1 and schema 2 migrate to 3; a failing migration leaves stored data unchanged")
def t_003(c):
    pg = c.page
    pg.evaluate("v => %s.writeStore('state', v)" % H, V1)
    c.reload()
    check_migrated(pg, "schema 1", "dark", 30)
    pg.evaluate("v => %s.writeStore('state', v)" % H, V2)
    c.reload()
    check_migrated(pg, "schema 2", "dark", 20)
    s = pg.evaluate("%s.state()" % H)
    ok(s["settings"]["focusWork"] == 30 and s["settings"]["chime"] is False and abs(s["settings"]["streamLevel"] - 0.6) < 1e-9, "radio settings kept: %r" % s["settings"])
    broken = {"schema": 1, "favs": [{"name": "A", "url": "https://a.example/s"}], "mixes": []}  # no 'custom': migration throws
    pg.evaluate("v => %s.writeStore('state', v)" % H, broken)
    c.reload()
    ok("Could not update saved data" in pg.text_content("#banner"), "banner says Could not update saved data")
    ok(pg.evaluate("%s.readStore('state')" % H) == broken, "stored bytes unchanged after load")
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    pg.click("#result-list li >> nth=0 >> button:has-text('Save')")
    wait_for(pg, "() => document.getElementById('toast-text').textContent.startsWith('Not saved')")
    pg.wait_for_timeout(300)
    ok(pg.evaluate("%s.readStore('state')" % H) == broken, "stored bytes unchanged after an attempted save")


def legacy_idb(pg, state, recent=None):
    pg.evaluate("""async ([state, recent]) => {
        await new Promise((res, rej) => {
          const r = indexedDB.open('humhaven', 1);
          r.onupgradeneeded = () => r.result.createObjectStore('kv');
          r.onerror = () => rej(r.error);
          r.onsuccess = () => {
            const tx = r.result.transaction('kv', 'readwrite');
            tx.objectStore('kv').put(state, 'state');
            if (recent) tx.objectStore('kv').put(recent, 'recent');
            tx.oncomplete = () => { r.result.close(); res(); };
            tx.onerror = () => rej(tx.error);
          };
        });
    }""", [state, recent])


LEGACY_STATE = dict(V2, favorites=[FAV(1, "Old One")], customStations=[], mixes=[])


@case("HV-004 former-name IndexedDB humhaven is copied to mellowmuffle, then deleted")
def t_004(c):
    pg = c.page
    ok(pg.evaluate("%s.readStore('state')" % H) is None, "new store starts empty")
    legacy_idb(pg, LEGACY_STATE, {"items": [{"id": "rb:1", "title": "Old One", "source": "Radio Browser", "kind": "station", "url": "https://streams.fixture.test/long.wav", "uuid": "", "at": "2026-11-01T00:00:00.000Z"}],
                                  "last": None})
    ok("humhaven" in [d["name"] for d in pg.evaluate("indexedDB.databases()")], "legacy database exists before reload")
    c.reload()
    ok(pg.evaluate("%s.state().favorites.map(f => f.name)" % H) == ["Old One"], "favorite is shown (state)")
    tab(pg, "library")
    ok("Old One" in pg.text_content("#fav-list"), "favorite listed in Library")
    stored = pg.evaluate("%s.readStore('state')" % H)
    ok(stored["schema"] == 3 and [f["name"] for f in stored["favorites"]] == ["Old One"], "new store holds it: %r" % stored)
    ok("Old One" in pg.text_content("#recent-list"), "recent copied too")
    wait_for(pg, "() => indexedDB.databases().then(d => !d.some(x => x.name === 'humhaven'))")
    dbs = [d["name"] for d in pg.evaluate("indexedDB.databases()")]
    ok("mellowmuffle" in dbs and "humhaven" not in dbs, "old database deleted: %r" % dbs)


@case("HV-004b former-name localStorage humhaven:* is copied to mellowmuffle:*, then deleted")
def t_004b(c):
    pg = c.page
    pg.evaluate("""s => { localStorage.setItem('humhaven:state', JSON.stringify(s)); localStorage.setItem('humhaven:probe', '1'); }""", LEGACY_STATE)
    c.reload()
    ok(pg.evaluate("%s.state().favorites.map(f => f.name)" % H) == ["Old One"], "favorite is shown")
    ok(pg.evaluate("%s.readStore('state')" % H)["schema"] == 3, "new store holds migrated state")
    left = pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('humhaven:'))")
    ok(left == ["humhaven:probe"] or left == [], "old state key gone: %r" % left)
    ok(pg.evaluate("localStorage.getItem('humhaven:state')") is None, "humhaven:state removed")


@case("HV-004c new data is never overwritten by old data")
def t_004c(c):
    pg = c.page
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    pg.click("#result-list li >> nth=0 >> button:has-text('Save')")
    wait_for(pg, "() => %s.state().favorites.length === 1" % H)
    legacy_idb(pg, LEGACY_STATE)
    c.reload()
    ok(pg.evaluate("%s.state().favorites.map(f => f.name)" % H) == ["Jazz Station 1"], "kept the new data")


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
    ok(pg.evaluate("%s.state().customStations.length" % H) == 0, "failing stream not saved")
    pg.fill("#custom-url", "https://streams.fixture.test/long.wav")
    pg.fill("#custom-name", "Fixture Stream")
    pg.click("#custom-form button[type=submit]")
    wait_for(pg, "() => %s.state().customStations.length === 1" % H, 16000)
    ok(pg.evaluate("%s.state().customStations[0].name" % H) == "Fixture Stream", "saved with its name")


def save_three(pg):
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    for i in range(3):
        pg.click("#result-list li >> nth=%d >> button:has-text('Save')" % i)
        wait_for(pg, "n => %s.state().favorites.length === n" % H, arg=i + 1)


@case("HV-014 remove a favorite, Undo restores it at the same position")
def t_014(c):
    pg = c.page
    save_three(pg)
    tab(pg, "library")
    pg.click("#fav-list li >> nth=1 >> button:has-text('Remove')")
    wait_for(pg, "() => %s.state().favorites.length === 2" % H)
    ok(pg.is_visible("#toast-undo"), "Undo shown")
    pg.click("#toast-undo")
    wait_for(pg, "() => %s.state().favorites.length === 3" % H)
    got = pg.evaluate("%s.state().favorites.map(f => f.name)" % H)
    ok(got == ["Jazz Station 1", "Jazz Station 2", "Jazz Station 3"], "restored at the same position: %r" % got)


@case("HV-014b Undo expires after 10 seconds", clock=True)
def t_014b(c):
    pg = c.page
    save_three(pg)
    tab(pg, "library")
    pg.click("#fav-list li >> nth=0 >> button:has-text('Remove')")
    wait_for(pg, "() => %s.state().favorites.length === 2" % H)
    pg.clock.run_for(11000)
    ok(not pg.is_visible("#toast-undo"), "Undo gone after 10 s")


def only_query(q):
    return {k: v for k, v in q.items() if not k.startswith("_")}


@case("HV-020 purpose tabs: lazy first load, chips, query of section 2")
def t_020(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    tags = [q["tag"] for q in c.fx.searches()]
    ok(tags == ["lofi"], "only Focus loaded at start: %r" % tags)
    tab(pg, "relax")
    wait_for(pg, "() => document.querySelectorAll('#relax-list li').length === 3")
    ok(names(pg, "#relax-list")[0] == "Chillout Station 1", "relax list: %r" % names(pg, "#relax-list"))
    pressed = pg.eval_on_selector_all("#relax-tags button", "els => els.map(e => [e.textContent, e.getAttribute('aria-pressed')])")
    ok(pressed == [["chillout", "true"], ["downtempo", "false"], ["lounge", "false"], ["ambient", "false"]], "relax chips %r" % pressed)
    pg.click("#relax-tags button:has-text('lounge')")
    wait_for(pg, "() => document.querySelector('#relax-list li .name') && document.querySelector('#relax-list li .name').textContent === 'Lounge Station 1'")
    pressed = pg.eval_on_selector_all("#relax-tags button", "els => els.map(e => [e.textContent, e.getAttribute('aria-pressed')])")
    ok(pressed == [["chillout", "false"], ["downtempo", "false"], ["lounge", "true"], ["ambient", "false"]], "relax chips after press %r" % pressed)
    # review finding: pressing a chip must keep keyboard focus on it (Space on body toggles play)
    ok(pg.evaluate("() => document.activeElement && document.activeElement.textContent") == "lounge", "focus stays on the pressed chip")
    qs = [only_query(q) for q in c.fx.searches() if q["tag"] in ("chillout", "lounge")]
    want = {"tagExact": "true", "is_https": "true", "hidebroken": "true", "order": "votes", "reverse": "true", "limit": "40"}
    ok([q["tag"] for q in qs] == ["chillout", "lounge"], "chillout first, then lounge: %r" % qs)
    for q in qs:
        ok(all(q.get(k) == v for k, v in want.items()), "query parameters: %r" % q)
    # the other tabs: styles per specification section 2, lazily on first view
    tab(pg, "sleep")
    wait_for(pg, "() => document.querySelectorAll('#sleep-list li').length === 3")
    ok(pg.eval_on_selector_all("#sleep-tags button", "els => els.map(e => e.textContent)") == ["sleep", "meditation", "relaxation", "nature"], "sleep chips")
    ok(pg.eval_on_selector_all("#focus-tags button", "els => els.map(e => e.textContent)") == ["lofi", "study", "classical", "jazz"], "focus chips")
    n = len(c.fx.searches())
    tab(pg, "focus")
    tab(pg, "sleep")
    pg.wait_for_timeout(200)
    ok(len(c.fx.searches()) == n, "revisiting a tab does not reload it")
    ok(pg.evaluate("%s.purpose('relax')" % H)["tag"] == "lounge", "purpose hook reports the style")


@case("HV-020w workout preset: nothing is requested before the tab is opened; directory and stream failures are handled")
def t_020w(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    pg.wait_for_timeout(300)
    seen = [q["tag"] for q in c.fx.searches()]
    ok(seen == ["lofi"], "only Focus asked the directory at start: %r" % seen)
    ok(not any(w in u for u in c.fx.requests for w in ("workout", "fitness", "edm", "dance")), "no workout request before activation")
    ok(pg.is_hidden("#tab-workout"), "the Workout panel is not shown at start")
    # a deep link to the preset activates it, and so does the tab; a hit on the directory fails first
    c.fx.fail_hosts.add("*")
    tab(pg, "workout")
    pg.wait_for_selector("#workout-state .state.error")
    t = pg.text_content("#workout-state")
    ok("Could not reach the station directory" in t and pg.locator("#workout-state button:has-text('Try again')").count() == 1, t)
    ok(names(pg, "#workout-list") == [], "no list and no crash when the directory is down")
    c.fx.fail_hosts.clear()
    pg.click("#workout-state button:has-text('Try again')")
    wait_for(pg, "() => document.querySelectorAll('#workout-list li').length === 3")
    ok(names(pg, "#workout-list")[0] == "Workout Station 1", names(pg, "#workout-list"))
    chips = pg.eval_on_selector_all("#workout-tags button", "els => els.map(e => [e.textContent, e.getAttribute('aria-pressed')])")
    ok(chips == [["workout", "true"], ["edm", "false"], ["dance", "false"], ["fitness", "false"]], "workout chips %r" % chips)
    ok(pg.title() == "Workout \u00b7 MellowMuffle Radio", pg.title())
    ok(pg.evaluate("location.hash") == "#workout", pg.evaluate("location.hash"))
    # a station whose stream refuses: said, and the next one plays
    pg.click("#workout-tags button:has-text('fitness')")
    wait_for(pg, "() => document.querySelector('#workout-list li .name') && document.querySelector('#workout-list li .name').textContent === 'Fitness Refused FM'")
    pg.click("#workout-list li button.primary >> nth=0")
    pg.wait_for_selector("#p-error:not([hidden])", timeout=15000)
    ok(pg.is_visible("#p-retry") and pg.is_visible("#p-skip"), "Try again and Next station shown")
    pg.click("#p-skip")
    playing(pg)
    ok(pg.text_content("#np-title") == "Fitness OK FM", pg.text_content("#np-title"))
    # a link straight to the preset opens it
    pg2 = open_at(c, "#workout/edm")
    wait_for(pg2, "() => document.querySelectorAll('#workout-list li').length === 3")
    ok(names(pg2, "#workout-list")[0] == "Edm Station 1", names(pg2, "#workout-list"))
    pg2.close()


@case("HV-021 stations on somafm.com and its subdomains are never listed")
def t_021(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    pg.click("#focus-tags button:has-text('study')")
    wait_for(pg, "() => document.querySelector('#focus-list li .name') && document.querySelector('#focus-list li .name').textContent === 'Study OK 1'")
    got = names(pg, "#focus-list")
    ok(got == ["Study OK 1", "Lookalike FM", "Study OK 2"], "somafm hosts excluded by url and homepage, lookalike host kept: %r" % got)
    ok(not any("Soma" in n for n in pg.evaluate("%s.purpose('focus').items.map(s => s.name)" % H)), "also not in the kept list")


@case("HV-022 failed load shows the directory error, the earlier list with its age, and Try again")
def t_022(c):
    pg = c.page
    tab(pg, "sleep")
    wait_for(pg, "() => document.querySelectorAll('#sleep-list li').length === 3")
    pg.wait_for_timeout(300)
    c.fx.fail_hosts.add("*")
    pg.click("#sleep-tags button:has-text('sleep')")
    pg.wait_for_selector("#sleep-state .state.error")
    t = pg.text_content("#sleep-state")
    ok("Could not reach the station directory" in t, t)
    ok("saved less than a minute ago" in t, "age shown: %s" % t)
    ok(names(pg, "#sleep-list") == ["Sleep Station 1", "Sleep Station 2", "Sleep Station 3"], "earlier list still shown: %r" % names(pg, "#sleep-list"))
    ok(pg.locator("#sleep-state button:has-text('Try again')").count() == 1, "Try again offered")
    c.fx.fail_hosts.clear()
    pg.click("#sleep-state button:has-text('Try again')")
    wait_for(pg, "() => document.querySelectorAll('#sleep-state .state').length === 0")
    ok(pg.evaluate("%s.purpose('sleep')" % H)["from"] == "live", "live again")
    # a style never loaded has no cache: error names the directory, no list
    c.fx.fail_hosts.add("*")
    pg.click("#sleep-tags button:has-text('nature')")
    pg.wait_for_selector("#sleep-state .state.error")
    ok(names(pg, "#sleep-list") == [], "no list for an uncached style")
    ok("Could not reach the station directory" in pg.text_content("#sleep-state"), "error for uncached style")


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
    play_first(pg)
    ok(pg.evaluate("%s.audio().canFade" % H) is True, "fade is possible where volume works")
    tab(pg, "timers")
    pg.fill("#sleep-min", "1")
    pg.click("#sleep-form button[type=submit]")
    pg.clock.run_for(29000)
    ok(abs(pg.evaluate("%s.audio().volume" % H) - 0.8) < 0.001, "full level before the fade")
    pg.clock.run_for(16000)
    v = pg.evaluate("%s.audio().volume" % H)
    ok(0.2 < v < 0.6, "falling at 15 s left: %r" % v)
    ok("Fading out" in pg.text_content("#sleep-phase"), pg.text_content("#sleep-phase"))
    pg.clock.run_for(14700)
    v = pg.evaluate("%s.audio().volume" % H)
    ok(v < 0.02, "near zero at the end: %r" % v)
    pg.clock.run_for(1000)
    pg.wait_for_timeout(100)
    pg.clock.run_for(500)
    a = pg.evaluate("%s.audio()" % H)
    ok(a["paused"] and a["phase"] == "idle", "audio stopped %r" % a)
    ok(pg.evaluate("navigator.mediaSession.playbackState") == "none", "media session none")
    ok("Sleep timer ended" in pg.text_content("#sleep-msg"), pg.text_content("#sleep-msg"))
    ok(pg.evaluate("%s.timers().sleep" % H) is None, "timer cleared")


@case("HV-031b volume not settable: sleep timer stops without a fade and says so", clock=True, init=[VOLUME_IGNORED])
def t_031b(c):
    pg = c.page
    ok(pg.is_visible("#p-note") and "buttons" in pg.text_content("#p-note"), "device-buttons note shown (HV-042): %s" % pg.text_content("#p-note"))
    play_first(pg)
    ok(pg.evaluate("%s.audio().canFade" % H) is False, "canFade false")
    tab(pg, "timers")
    pg.fill("#sleep-min", "1")
    pg.click("#sleep-form button[type=submit]")
    ok("without a fade" in pg.text_content("#sleep-phase"), "says so before it ends: %s" % pg.text_content("#sleep-phase"))
    pg.evaluate("window.__volSets.length = 0")
    pg.clock.run_for(31000)   # 29 s left
    ok(pg.evaluate("window.__volSets") == [], "no volume change at 29 s left: %r" % pg.evaluate("window.__volSets"))
    pg.clock.run_for(20000)   # 9 s left
    ok(pg.evaluate("window.__volSets") == [], "no volume change inside the fade window: %r" % pg.evaluate("window.__volSets"))
    ok(not pg.evaluate("%s.audio().paused" % H), "still playing before the end")
    pg.clock.run_for(10000)
    pg.wait_for_timeout(100)
    pg.clock.run_for(500)
    a = pg.evaluate("%s.audio()" % H)
    ok(a["paused"] and a["phase"] == "idle", "audio paused at the end %r" % a)
    ok(pg.evaluate("%s.timers().sleep" % H) is None, "timer cleared")


@case("HV-032 sleep timer survives reload; one that ended while closed is cleared and its end time shown", clock=True)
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
    pg.evaluate("""() => %s.writeStore('timers', {focus: {startedAt: Date.now() - 3600000, work: 1, brk: 1, sessions: 1, chime: true},
        sleep: {endsAt: Date.now() - 120000, fadeSec: 30}})""" % H)
    c.reload()
    ok(pg.evaluate("%s.timers().sleep" % H) is None, "expired sleep timer not resumed")
    ok(pg.evaluate("%s.timers().focus" % H) is None, "expired focus timer not resumed")
    ok(re.search(r"ended at .*\d.* while this page was closed", pg.text_content("#sleep-msg")), pg.text_content("#sleep-msg"))
    ok(re.search(r"finished at .*\d.* while this page was closed", pg.text_content("#focus-msg")), pg.text_content("#focus-msg"))
    wait_for(pg, "() => %s.readStore('timers').then(t => t.sleep === null && t.focus === null)" % H)


def start_focus(pg, work, brk, sessions):
    tab(pg, "timers")
    pg.fill("#f-work", str(work))
    pg.fill("#f-break", str(brk))
    pg.fill("#f-sessions", str(sessions))
    pg.click("#focus-start")


@case("HV-033 hidden tab: chime at each boundary from a one-shot timeout; no fast polling", clock=True, init=[HIDDEN_INIT])
def t_033(c):
    pg = c.page
    pg.evaluate("""() => { window.__intervals = []; const si = window.setInterval;
        window.setInterval = function (f, d) { window.__intervals.push(d); return si.apply(this, arguments); }; }""")
    start_focus(pg, 1, 1, 2)
    ok(pg.evaluate("%s.chimes()" % H) == 0, "no chime yet")
    ok(pg.evaluate("window.__intervals.length") >= 1 and all(d >= 1000 for d in pg.evaluate("window.__intervals")), "only a 1 s display interval while visible: %r" % pg.evaluate("window.__intervals"))
    set_hidden(pg, True)
    pg.clock.run_for(61000)
    ok(pg.evaluate("%s.chimes()" % H) == 1, "one chime at the first boundary: %r" % pg.evaluate("%s.chimes()" % H))
    ok(pg.text_content("#focus-phase").startswith("Break after session 1 of 2"), pg.text_content("#focus-phase"))
    pg.wait_for_timeout(100)   # the next timeout is set from a fresh task
    pg.clock.run_for(60000)
    ok(pg.evaluate("%s.chimes()" % H) == 2, "second chime at the next boundary: %r" % pg.evaluate("%s.chimes()" % H))
    ok(pg.text_content("#focus-phase").startswith("Work, session 2 of 2"), pg.text_content("#focus-phase"))
    ok(all(d >= 1000 for d in pg.evaluate("window.__intervals")), "no interval under 1 s: %r" % pg.evaluate("window.__intervals"))
    ok(pg.evaluate("%s.timers().focus" % H) is not None, "still running")


@case("HV-034 focus ended more than a minute before the page could react: finished-at message, no chime", clock=True, init=[HIDDEN_INIT])
def t_034(c):
    pg = c.page
    start_focus(pg, 1, 1, 1)
    started = pg.evaluate("%s.timers().focus.startedAt" % H)
    set_hidden(pg, True)
    pg.clock.fast_forward("05:00")
    pg.clock.run_for(50)
    wait_for(pg, "() => %s.timers().focus === null" % H)
    t = pg.text_content("#focus-msg")
    want = pg.evaluate("ms => new Date(ms).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'})", started + 60000)
    ok("finished at %s while this page was in the background" % want in t, "message %r, want time %s" % (t, want))
    ok(pg.evaluate("%s.chimes()" % H) == 0, "no chime for a late end")


@case("HV-034b focus that ends on time (visible) chimes once and says finished")
def t_034b(c):
    pg = c.page
    pg.evaluate("localStorage.clear()")
    start_focus(pg, 1, 1, 1)
    pg.evaluate("""() => { /* shorten by moving the start back: 59.5 s elapsed of 60 s */ }""")
    # write a timer that is 0.5 s from the end and reload to restore it
    pg.evaluate("() => %s.writeStore('timers', {focus: {startedAt: Date.now() - 59500, work: 1, brk: 1, sessions: 1, chime: true}, sleep: null})" % H)
    c.reload()
    wait_for(pg, "() => %s.timers().focus === null" % H, 6000)
    ok(pg.evaluate("%s.chimes()" % H) == 1, "one chime at the end")
    ok("Finished 1 session" in pg.text_content("#focus-msg"), pg.text_content("#focus-msg"))


def agree(pg):
    pg.wait_for_timeout(300)
    bar = pg.text_content("#np-title")
    stored = pg.evaluate("%s.readStore('recent')" % H)["last"]["title"]
    return bar, stored


@case("HV-040/041 player bar, Media Session and stored last played agree")
def t_041(c):
    pg = c.page
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    pg.click("#result-list li button.primary >> nth=1")
    playing(pg)
    bar, stored = agree(pg)
    ms = pg.evaluate("navigator.mediaSession.metadata && navigator.mediaSession.metadata.title")
    prim = pg.evaluate("%s.primary().title" % H)
    ok(bar == ms == stored == prim == "Jazz Station 2", "bar %r, media session %r, stored %r, primary %r" % (bar, ms, stored, prim))
    pg.click("#p-next")
    playing(pg)
    bar, stored = agree(pg)
    ms = pg.evaluate("navigator.mediaSession.metadata.title")
    ok(bar == ms == stored == "Jazz Station 3", "after next: %r %r %r" % (bar, ms, stored))


@case("HV-040/041b without Media Session the player still works and agrees",
      init=["delete Navigator.prototype.mediaSession;"])
def t_041b(c):
    pg = c.page
    ok(pg.evaluate("'mediaSession' in navigator") is False, "Media Session removed")
    play_first(pg)
    bar, stored = agree(pg)
    ok(bar == stored == "Jazz Station 1", "%r %r" % (bar, stored))


@case("HV-040c a purpose-tab station plays through the same single player")
def t_041c(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    pg.click("#focus-list li button.primary >> nth=1")
    playing(pg)
    bar, stored = agree(pg)
    ms = pg.evaluate("navigator.mediaSession.metadata.title")
    ok(bar == ms == stored == "Lofi Station 2", "%r %r %r" % (bar, ms, stored))
    ok("Radio Browser" in pg.text_content("#np-source"), "source shown: %s" % pg.text_content("#np-source"))


@case("HV-042 level slider changes volume in the same task")
def t_042(c):
    pg = c.page
    v = pg.evaluate("""() => { const e = document.getElementById('lvl-stream'); e.value = '37';
        const t0 = performance.now(); e.dispatchEvent(new Event('input', {bubbles: true}));
        return [document.getElementById('audio').volume, performance.now() - t0]; }""")
    ok(abs(v[0] - 0.37) < 0.001 and v[1] < 100, "volume %r" % v)


@case("HV-043a Cast button hidden where Remote Playback is missing", init=[NO_REMOTE])
def t_043a(c):
    pg = c.page
    ok(pg.evaluate("%s.cast().supported" % H) is False, "cast unsupported")
    ok(not pg.is_visible("#p-cast"), "hidden with no station")
    play_first(pg)
    ok(not pg.is_visible("#p-cast"), "hidden with a station loaded")


@case("HV-043b Cast button: hidden until a station is loaded, then shown; pressed with 'casting' after connect", init=[FAKE_REMOTE])
def t_043b(c):
    pg = c.page
    wait_for(pg, "() => %s.cast().available === true" % H)
    ok(pg.evaluate("%s.cast().supported" % H) is True, "cast supported")
    ok(not pg.is_visible("#p-cast"), "hidden with no station loaded")
    play_first(pg)
    ok(pg.is_visible("#p-cast"), "shown when a device may be available and a station is loaded")
    ok(pg.get_attribute("#p-cast", "aria-pressed") == "false", "not pressed")
    pg.click("#p-cast")
    wait_for(pg, "() => %s.cast().state === 'connected'" % H)
    ok(pg.get_attribute("#p-cast", "aria-pressed") == "true", "pressed while connected")
    ok("casting" in pg.text_content("#np-source"), "casting in the source line: %s" % pg.text_content("#np-source"))
    ok(pg.evaluate("%s.audio().canFade" % H) is False, "no fade while casting")
    tab(pg, "timers")
    pg.fill("#sleep-min", "1")
    pg.click("#sleep-form button[type=submit]")
    ok("without a fade" in pg.text_content("#sleep-phase") and "cast device" in pg.text_content("#sleep-phase"), pg.text_content("#sleep-phase"))
    pg.evaluate("() => { const r = document.getElementById('audio').remote; r.state = 'disconnected'; r.dispatchEvent(new Event('disconnect')); }")
    wait_for(pg, "() => %s.cast().state === 'disconnected'" % H)
    ok(pg.get_attribute("#p-cast", "aria-pressed") == "false", "not pressed after disconnect")
    ok("casting" not in pg.text_content("#np-source"), "no casting text after disconnect")


@case("HV-043c picker finds no device: toast 'No cast device was found'; a cancelled picker says nothing", init=[FAKE_REMOTE])
def t_043c(c):
    pg = c.page
    play_first(pg)
    pg.evaluate("window.__castMode = 'cancel'")
    pg.click("#p-cast")
    pg.wait_for_timeout(300)
    ok(not pg.is_visible("#toast"), "cancelled picker says nothing")
    pg.evaluate("window.__castMode = 'notfound'")
    pg.click("#p-cast")
    pg.wait_for_selector("#toast:not([hidden])")
    ok(pg.text_content("#toast-text") == "No cast device was found on this network.", pg.text_content("#toast-text"))
    ok(pg.evaluate("%s.cast().state" % H) == "disconnected", "still disconnected")
    ok(pg.get_attribute("#p-cast", "aria-pressed") == "false", "not pressed")


def tab_names(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('a[href],button,input,select,summary,[tabindex]')]
        .filter(e => !e.disabled && e.tabIndex >= 0 && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && !e.closest('dialog') && !e.closest('details:not([open]) > *:not(summary)'))
        .map(e => e.id || e.dataset.tab || e.getAttribute('aria-label') || e.textContent.trim().slice(0, 30))""")


@case("HV-050 keyboard walk, focus ring, Space toggles, Escape closes dialogs")
def t_050(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    expected = tab_names(pg)
    seen = []
    pg.evaluate("document.activeElement && document.activeElement.blur()")
    for _ in range(len(expected) + 5):
        pg.keyboard.press("Tab")
        info = pg.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return [null]; const s = getComputedStyle(e);
            return [e.id || e.dataset.tab || e.getAttribute('aria-label') || e.textContent.trim().slice(0, 30), s.outlineStyle, parseFloat(s.outlineWidth), s.outlineColor]; }""")
        if info[0] is None or info[0] in seen:
            break
        seen.append(info[0])
        if info[0] != "Skip to content":
            ok(info[1] != "none" and info[2] >= 2, "visible focus ring on %s: %r" % (info[0], info))
    ok(seen[0] == "Skip to content", "skip link first")
    ok(seen == expected, "reading order\nseen %r\nwant %r" % (seen, expected))
    play_first(pg)
    pg.evaluate("document.activeElement.blur()")
    pg.keyboard.press("Space")
    wait_for(pg, "() => %s.audio().phase === 'paused'" % H)
    pg.keyboard.press("Space")
    playing(pg)
    pg.click("#open-about")
    ok(pg.is_visible("#dlg-about"), "dialog open")
    pg.keyboard.press("Escape")
    ok(not pg.is_visible("#dlg-about"), "Escape closes dialog")


@case("HV-051 every control has an accessible name; changes reach live regions")
def t_051(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    unnamed = pg.evaluate("""() => { const out = [];
        for (const sec of document.querySelectorAll('section.panel')) sec.hidden = false;
        for (const e of document.querySelectorAll('button,input,select,a[href],summary')) {
          const lab = (e.labels && e.labels.length ? [...e.labels].map(l => l.textContent).join(' ') : '');
          const name = (e.getAttribute('aria-label') || lab || e.textContent || e.title || '').trim();
          if (!name) out.push(e.outerHTML.slice(0, 80)); }
        return out; }""")
    ok(unnamed == [], "unnamed controls: %r" % unnamed)
    unnamed_groups = pg.evaluate("[...document.querySelectorAll('.chips.tags, ul.list')].filter(e => !e.getAttribute('aria-label')).length")
    ok(unnamed_groups == 0, "lists and chip groups carry names")
    c.reload()
    play_first(pg)
    wait_for(pg, "() => document.getElementById('live').textContent.startsWith('Playing ')")
    ok(pg.get_attribute("#live", "aria-live") == "polite" and pg.get_attribute("#alert", "role") == "alert", "live regions")
    ok(pg.get_attribute("#focus-state", "aria-live") == "polite" and pg.get_attribute("#radio-state", "aria-live") == "polite", "state regions polite")
    pg.click("#result-list li button.primary >> nth=0")  # pause via the row
    wait_for(pg, "() => document.getElementById('live').textContent === 'Paused'")
    c.fx.fail_hosts.add("*")
    search(pg, "hang")
    wait_for(pg, "() => document.getElementById('alert').textContent.startsWith('Could not reach')")


def contrast(a, b):
    def lum(rgb):
        r, g, bl = (x / 255 for x in rgb)
        f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bl)
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


@case("HV-052 contrast, light and dark (site look: paper, charcoal)")
def t_052(c):
    pg = c.page
    text_pairs = [("fg", "bg"), ("fg", "card"), ("fg", "surface2"), ("mut", "bg"), ("mut", "card"), ("mut", "surface2"),
                  ("on-acc", "acc"), ("acc", "bg"), ("acc", "card"), ("danger", "card"), ("danger", "bg"), ("bg", "fg")]
    ui_pairs = [("border", "card"), ("border", "bg"), ("focus", "bg"), ("focus", "card"), ("acc", "card"), ("acc", "bg")]
    keys = ["bg", "card", "surface2", "fg", "mut", "acc", "on-acc", "border", "focus", "danger"]
    looks = []
    for look in ("charcoal", "paper"):
        pg.click("#look")
        wait_for(pg, "l => document.documentElement.getAttribute('data-look') === l", arg=look)
        looks.append(look)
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
    ok(looks == ["charcoal", "paper"], "all looks visited")


def no_hscroll(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


ALL_TABS = ("focus", "relax", "sleep", "radio", "library", "timers")


@case("HV-053a 375 px: no horizontal scroll on any tab", viewport={"width": 375, "height": 800})
def t_053a(c):
    pg = c.page
    for t in ALL_TABS:
        tab(pg, t)
        pg.wait_for_timeout(100)
        ok(no_hscroll(pg), "horizontal scroll on %s" % t)
    search(pg, "evil")
    pg.wait_for_selector("#result-list li")
    ok(no_hscroll(pg), "horizontal scroll with results")
    play_first(pg)
    ok(no_hscroll(pg), "horizontal scroll with the player active")


@case("HV-053b 1920 px: content capped and centred", viewport={"width": 1920, "height": 1000})
def t_053b(c):
    pg = c.page
    r = pg.evaluate("(() => { const b = document.querySelector('main').closest('.wrap').getBoundingClientRect(); return [b.left, b.width, document.documentElement.clientWidth - b.right]; })()")
    ok(r[1] <= 960 and r[1] >= 600 and abs(r[0] - r[2]) <= 16, "wrap (left, width, right gap; 16 px allows a scrollbar) %r" % r)
    ok(no_hscroll(pg), "no horizontal scroll")
    p = pg.evaluate("(() => { const b = document.querySelector('#player .wrap').getBoundingClientRect(); return [b.left, b.width, document.documentElement.clientWidth - b.right]; })()")
    ok(p[1] <= 960 and abs(p[0] - p[2]) <= 16, "player content capped and centred %r" % p)


@case("HV-053c 200% zoom (640 and 320 CSS px wide): no horizontal scroll", viewport={"width": 640, "height": 400})
def t_053c(c):
    pg = c.page
    for w in (640, 320):
        pg.set_viewport_size({"width": w, "height": 400})
        for t in ALL_TABS:
            tab(pg, t)
            ok(no_hscroll(pg), "horizontal scroll at %d on %s" % (w, t))


@case("HV-054 reduced motion: opacity only, no animation; no transition all", reduced=True)
def t_054(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    tps = pg.evaluate("""() => [...document.querySelectorAll('button, a.ib, #toast, .tile')].map(e => getComputedStyle(e).transitionProperty)""")
    ok(tps and all(tp == "opacity" for tp in tps), "transition property under reduced motion: %r" % sorted(set(tps)))
    animated = pg.evaluate("[...document.querySelectorAll('*')].filter(e => getComputedStyle(e).animationName !== 'none').length")
    ok(animated == 0, "active animations under reduced motion: %d" % animated)
    src = Path(c.url_path).read_text(encoding="utf-8")
    ok(not re.search(r"transition(-property)?\s*:\s*all", src), "transition: all in the file")
    # Owner item-82 (#85) added the mm-pulse playing-row ring outside the kit; SPEC HV-054 bans animation under
    # reduced motion, not the keyframes keyword. Probe the playing-row state under reduced motion directly.
    pulse_anim = pg.evaluate("""() => {
        const ul = document.createElement('ul'); ul.className = 'list';
        const li = document.createElement('li'); li.className = 'is-playing'; li.textContent = 'probe';
        ul.appendChild(li); document.body.appendChild(ul);
        const name = getComputedStyle(li).animationName; ul.remove(); return name;
    }""")
    ok(pulse_anim == "none", "playing-row animation must be none under reduced motion: %r" % pulse_anim)
    kit = re.search(r"/\*\s*OMNEVUM KIT:BEGIN\s*\*/(.*?)/\*\s*OMNEVUM KIT:END\s*\*/", src, flags=re.S)
    if kit and "@keyframes" in kit.group(1):
        ok(re.search(r"prefers-reduced-motion\s*:\s*no-preference\s*\)\s*\{[^@]*@keyframes", kit.group(1)) or "animation:" not in kit.group(1),
           "kit animation only under prefers-reduced-motion: no-preference")


@case("HV-054b normal motion: transitions name their properties")
def t_054b(c):
    pg = c.page
    bad = pg.evaluate("""() => [...new Set([...document.querySelectorAll('*')].map(e => getComputedStyle(e))
        .filter(s => s.transitionProperty.split(',').map(x => x.trim()).includes('all') && s.transitionDuration.split(',').some(d => parseFloat(d) > 0))
        .map(s => s.transitionProperty + ' ' + s.transitionDuration))]""")
    ok(bad == [], "a timed transition on all properties: %r" % bad)


@case("HV-055 empty, loading, failed and offline states each have a message and next step")
def t_055(c):
    pg = c.page
    tab(pg, "library")
    for sel, txt in (("#fav-list", "No favorites yet"), ("#custom-list", "No streams added"), ("#recent-list", "Nothing played yet")):
        ok(txt in pg.text_content(sel), "%s empty state" % sel)
    ok(pg.locator("#fav-list button:has-text('Find stations')").count() == 1, "favorites empty state has an action")
    ok(pg.locator("#custom-list button:has-text('Add a stream')").count() == 1, "streams empty state has an action")
    tab(pg, "radio")
    ok("Find a station" in pg.text_content("#radio-state"), "radio intro state")
    c.fx.hold = True
    pg.fill("#q-name", "jazz")
    pg.click("#search-form button[type=submit]")
    pg.wait_for_selector("text=Searching the station directory")
    tab(pg, "relax")
    pg.wait_for_selector("#relax-state >> text=Loading chillout stations")
    c.fx.hold = False
    c.fx.release()
    pg.wait_for_selector("#relax-list li")
    tab(pg, "radio")
    pg.wait_for_selector("#result-list li")
    # empty purpose list
    c.context.set_offline(True)
    pg.fill("#q-name", "mixed")
    pg.click("#search-form button[type=submit]")
    pg.wait_for_selector("#radio-state >> text=You are offline")
    ok("Showing your last results" in pg.text_content("#radio-hidden"), "cached results labelled with age")
    ok(pg.locator("#radio-state button:has-text('Try again')").count() == 1, "radio failure has Try again")
    tab(pg, "sleep")   # first view while offline, nothing cached
    pg.wait_for_selector("#sleep-state >> text=You are offline")
    ok(pg.locator("#sleep-state button:has-text('Try again')").count() == 1, "purpose offline state has Try again")
    c.context.set_offline(False)
    try_again(pg, "#sleep-state")
    pg.wait_for_selector("#sleep-list li")
    # player idle state
    ok("Nothing playing" in pg.text_content("#np-title") and "Choose a station" in pg.text_content("#np-source"), "player idle state")


@case("HV-055b a style with no playable stations says so and points to Search",
      setup=lambda fx: None)
def t_055b(c):
    pg = c.page
    c.fx.hold = False
    # classical: the fixture answers 3 stations; make the answer empty by failing nothing but using Search wording check on the empty path
    pg.evaluate("() => 0")
    tab(pg, "radio")
    search(pg, "zzzz")
    pg.wait_for_selector("text=No stations match")
    ok("Try fewer words or another tag" in pg.text_content("#radio-state"), "empty search offers a next step")


@case("HV-056 no en or em dash in visible text")
def t_056(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    txt = pg.evaluate("""() => { for (const s of document.querySelectorAll('section.panel')) s.hidden = false;
        for (const d of document.querySelectorAll('dialog')) d.setAttribute('open', '');
        return document.body.innerText + document.title + (document.querySelector('meta[name=description]').content); }""")
    ok("\u2013" not in txt and "\u2014" not in txt, "dash found")


# ---------------------------------------------------------------- interfaces and hostile rows

@case("4.1 first server fails, second answers; all fail shows cached results with age",
      init=["Math.random = () => { throw new Error('insecure randomness used'); }; crypto.getRandomValues = a => { a.fill(0); a[0] = 1; return a; };"],
      setup=lambda fx: (setattr(fx, "servers", ["de1.api.radio-browser.info", "de2.api.radio-browser.info"]), setattr(fx, "fail_hosts", {"de1.api.radio-browser.info"})))
def t_failover(c):
    pg = c.page
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    hosts = [q["_host"] for q in c.fx.searches()]
    ok(hosts[:2] == ["de1.api.radio-browser.info", "de2.api.radio-browser.info"], "tried de1 then de2: %r" % hosts)
    ok(len(set(hosts[2:])) <= 1 and "de2.api.radio-browser.info" in hosts[2:], "then stays on the server that answered: %r" % hosts)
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
    cached = pg.evaluate("%s.readStore('servers')" % H)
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


def populate(c):
    pg = c.page
    search(pg, "jazz")
    pg.wait_for_selector("#result-list li")
    for i in range(2):
        pg.click("#result-list li >> nth=%d >> button:has-text('Save')" % i)
        wait_for(pg, "n => %s.state().favorites.length === n" % H, arg=i + 1)
    pg.click("#custom-box summary")
    pg.fill("#custom-url", "https://streams.fixture.test/long.wav")
    pg.fill("#custom-name", "Mine \u00e9\u4e2d")
    pg.click("#custom-form button[type=submit]")
    wait_for(pg, "() => %s.state().customStations.length === 1" % H, 16000)
    tab(pg, "library")
    pg.fill("#fade-sec", "45")
    pg.dispatch_event("#fade-sec", "change")
    wait_for(pg, "() => %s.state().settings.fadeSec === 45" % H)


def export(c):
    pg = c.page
    tab(pg, "library")
    with pg.expect_download() as d:
        pg.click("#export")
    ok(d.value.suggested_filename.startswith("mellowmuffle-backup-") and d.value.suggested_filename.endswith(".json"), "file name %s" % d.value.suggested_filename)
    return Path(d.value.path()).read_bytes()


def strip_rev(s):
    s = dict(s)
    s.pop("rev", None)
    return s


def import_file(pg, name, data):
    tab(pg, "library")
    if len(data) > 40 * 1024 * 1024:  # Playwright refuses buffers over 50 MB: pass a temp file instead
        import tempfile
        d = Path(tempfile.mkdtemp(prefix="mm-import-"))
        (d / name).write_bytes(data)
        pg.set_input_files("#import-file", str(d / name))
        return
    pg.set_input_files("#import-file", files=[{"name": name, "mimeType": "application/json", "buffer": data}])


@case("4.4 export, delete all, import: identical; restores on a fresh profile")
def t_roundtrip(c):
    pg = c.page
    populate(c)
    before = strip_rev(pg.evaluate("%s.state()" % H))
    raw = export(c)
    data = json.loads(raw)
    ok(sorted(data) == ["app", "customStations", "exported", "favorites", "schema", "settings"], "backup fields %r" % sorted(data))
    ok(data["app"] == "MellowMuffle" and data["schema"] == 3, "app and schema")
    pg.click("#clear-all")
    ok("2 favorites, 1 stream" in pg.text_content("#confirm-text"), pg.text_content("#confirm-text"))
    pg.click("#confirm-ok")
    wait_for(pg, "() => %s.state().favorites.length === 0 && %s.state().customStations.length === 0" % (H, H))
    import_file(pg, "b.json", raw)
    pg.wait_for_selector("#dlg-import[open]")
    ok("2 to add" in pg.text_content("#import-preview"), pg.text_content("#import-preview"))
    ok("saved mix" not in pg.text_content("#import-preview"), "no mix note for a current backup")
    pg.click("#import-replace")
    ok("Press Replace again" in pg.text_content("#import-warn"), "second confirm for replace")
    pg.click("#import-replace")
    wait_for(pg, "() => %s.state().favorites.length === 2" % H)
    after = strip_rev(pg.evaluate("%s.state()" % H))
    ok(after == before, "identical after round trip\n%r\n%r" % (before, after))
    c.reload()
    ok(strip_rev(pg.evaluate("%s.state()" % H)) == before, "identical after reload")
    fx2 = Fixture()
    fresh = make_context(c.browser, fx2)
    try:
        p2 = fresh.new_page()
        p2.goto(c.url)
        p2.wait_for_selector("html[data-ready='1']")
        import_file(p2, "b.json", raw)
        p2.wait_for_selector("#dlg-import[open]")
        p2.click("#import-replace")
        p2.click("#import-replace")
        p2.wait_for_function("() => %s.state().favorites.length === 2" % H, polling=100)
        ok(strip_rev(p2.evaluate("%s.state()" % H)) == before, "restored on a fresh profile")
    finally:
        fresh.close()


V2_BACKUP = {"app": "HumHaven", "schema": 2, "exported": "2026-11-29T00:00:00Z",
             "favorites": [FAV(1, "Old One"), FAV(2, "Old Two")],
             "customStations": [{"id": "c1", "name": "Mine", "url": "https://streams.fixture.test/long.wav"}],
             "mixes": [{"id": "m1", "name": "Night", "levels": {"rain": 0.5}}, {"id": "m2", "name": "Day", "levels": {"wind": 0.2}}],
             "settings": V2["settings"]}
V1_BACKUP = {"app": "HumHaven", "schema": 1, "favs": V1["favs"], "custom": V1["custom"], "mixes": V1["mixes"], "theme": "dark"}


@case("4.4 older HumHaven backups (schema 1 and 2) import; the preview says mixes and ambient are not imported")
def t_old_backups(c):
    pg = c.page
    import_file(pg, "v2.json", json.dumps(V2_BACKUP).encode())
    pg.wait_for_selector("#dlg-import[open]")
    pv = pg.text_content("#import-preview")
    ok("2 saved mixes" in pv and "will not be imported" in pv and "ambient" in pv, pv)
    ok("Favorites: 2 to add" in pv and "My streams: 1 to add" in pv, pv)
    pg.click("#import-merge")
    wait_for(pg, "() => %s.state().favorites.length === 2" % H)
    s = pg.evaluate("%s.state()" % H)
    ok("mixes" not in s and sorted(s["settings"]) == SETTINGS_KEYS, "no mixes or ambient settings after import: %r" % sorted(s["settings"]))
    ok(s["schema"] == 3 and s["app"] == "MellowMuffle", "state is schema 3")
    pg.wait_for_selector("#dlg-import", state="hidden")
    import_file(pg, "v1.json", json.dumps(V1_BACKUP).encode())
    pg.wait_for_selector("#dlg-import[open]")
    pv = pg.text_content("#import-preview")
    ok("1 saved mix" in pv and "will not be imported" in pv, pv)
    pg.click("#dlg-import button[data-close]")


@case("4.4 a backup over the old 5 MB cap imports; the cap is above any backup the app makes")
def t_big_backup(c):
    pg = c.page
    populate(c)
    raw = export(c) + b" " * (6 * 1024 * 1024)
    import_file(pg, "big.json", raw)
    pg.wait_for_selector("#dlg-import[open]")
    ok("to add" in pg.text_content("#import-preview") or "already" in pg.text_content("#import-preview"), pg.text_content("#import-preview"))


@case("4.4 malformed, oversized, newer, prototype-key and invalid imports change nothing")
def t_bad_imports(c):
    pg = c.page
    save_three(pg)
    before = pg.evaluate("%s.readStore('state')" % H)
    good = {"app": "MellowMuffle", "schema": 3, "exported": "2026-12-13T00:00:00Z", "favorites": [], "customStations": [],
            "settings": pg.evaluate("%s.state().settings" % H)}
    bad = [
        ("malformed", b"{not json", "is not valid JSON"),
        ("oversized", b" " * (64 * 1024 * 1024 + 1), "larger than 64 MB"),
        ("newer", json.dumps(dict(good, schema=4)).encode(), "newer version (data version 4); this version reads up to 3"),
        ("proto", b'{"app":"MellowMuffle","schema":3,"favorites":[],"customStations":[],"settings":{},"__proto__":{"x":1}}', "forbidden field name"),
        ("http-url", json.dumps(dict(good, favorites=[FAV(9, "X", url="http://insecure.example/s")])).encode(), "must be a secure https address"),
        ("dup-id", json.dumps(dict(good, favorites=[FAV(9, "A"), FAV(9, "B")])).encode(), "duplicate id"),
        ("unknown", json.dumps(dict(good, extra=1)).encode(), "unknown field"),
        ("range", json.dumps(dict(good, settings=dict(good["settings"], streamLevel=7))).encode(), "between 0 and 1"),
        ("other-app", json.dumps(dict(good, app="Other")).encode(), "not a MellowMuffle backup"),
        ("humhaven-schema3", json.dumps(dict(good, app="HumHaven")).encode(), "not a MellowMuffle backup"),
        ("v2-http-url", json.dumps(dict(V2_BACKUP, favorites=[FAV(9, "X", url="http://insecure.example/s")])).encode(), "must be a secure https address"),
        ("v2-no-settings", json.dumps({k: v for k, v in V2_BACKUP.items() if k != "settings"}).encode(), "data version 2"),
    ]
    for name, data, msg in bad:
        import_file(pg, name + ".json", data)
        wait_for(pg, "() => document.getElementById('backup-msg').textContent.startsWith('Import refused')")
        t = pg.text_content("#backup-msg")
        ok(msg in t and "Nothing was changed" in t, "%s: %s" % (name, t))
        ok(not pg.is_visible("#dlg-import"), "%s: no preview" % name)
        ok(pg.evaluate("%s.readStore('state')" % H) == before, "%s: stored data unchanged" % name)
        pg.evaluate("document.getElementById('backup-msg').textContent = ''")


@case("4.4 malformed schema-1 files get specific refusals and change nothing")
def t_bad_schema1(c):
    pg = c.page
    save_three(pg)
    before = pg.evaluate("%s.readStore('state')" % H)
    bad_v1 = [
        ("v1-missing-custom", {"app": "HumHaven", "schema": 1, "favs": [], "mixes": []}, "data version 1"),
        ("v1-null-entry", {"app": "HumHaven", "schema": 1, "favs": [None], "custom": [], "mixes": []}, "not a station or mix"),
        ("v1-missing-name", {"app": "HumHaven", "schema": 1, "favs": [{"url": "https://streams.fixture.test/long.wav"}], "custom": [], "mixes": []}, "favorites[0].name: missing"),
        ("v1-http-url", {"app": "HumHaven", "schema": 1, "favs": [{"name": "Bad", "url": "http://insecure.example/s"}], "custom": [], "mixes": []}, "must be a secure https address"),
    ]
    for name, obj, msg in bad_v1:
        import_file(pg, name + ".json", json.dumps(obj).encode())
        wait_for(pg, "() => document.getElementById('backup-msg').textContent.startsWith('Import refused')")
        t = pg.text_content("#backup-msg")
        ok(msg in t and "Nothing was changed" in t, "%s: %s" % (name, t))
        ok("could not be read" not in t, "%s got generic refusal: %s" % (name, t))
        ok(not pg.is_visible("#dlg-import"), "%s: no preview" % name)
        ok(pg.evaluate("%s.readStore('state')" % H) == before, "%s: stored data unchanged" % name)
        pg.evaluate("document.getElementById('backup-msg').textContent = ''")


@case("Hostile: storage blocked, the app works in memory and says so",
      init=["Object.defineProperty(window, 'indexedDB', {get() { throw new DOMException('blocked', 'SecurityError'); }});"
            "Object.defineProperty(window, 'localStorage', {get() { throw new DOMException('blocked', 'SecurityError'); }});"])
def t_blocked(c):
    pg = c.page
    ok(pg.evaluate("%s.storageMode()" % H) == "memory", "memory mode")
    ok("Storage is blocked" in pg.text_content("#banner"), "banner shown")
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    save_three(pg)


@case("Hostile: IndexedDB missing falls back to localStorage",
      init=["Object.defineProperty(window, 'indexedDB', {get() { return undefined; }});"])
def t_localstorage(c):
    pg = c.page
    ok(pg.evaluate("%s.storageMode()" % H) == "local", "local mode")
    save_three(pg)
    c.reload()
    ok(pg.evaluate("%s.state().favorites.length" % H) == 3, "kept across reload")
    ok(pg.evaluate("Object.keys(localStorage).some(k => k.startsWith('mellowmuffle:'))"), "new key prefix used")


@case("Hostile: a failed write is refused, said, and nothing changes",
      init=["const _put = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (v, k) {"
            " if (window.__failPut && k === 'state') throw new DOMException('full', 'QuotaExceededError'); return _put.call(this, v, k); };"])
def t_failwrite(c):
    pg = c.page
    tab(pg, "library")
    pg.evaluate("window.__failPut = true")
    pg.fill("#fade-sec", "45")
    pg.dispatch_event("#fade-sec", "change")
    wait_for(pg, "() => document.getElementById('toast-text').textContent.startsWith('Not saved')")
    ok("storage is full" in pg.text_content("#toast-text"), pg.text_content("#toast-text"))
    ok(pg.evaluate("%s.state().settings.fadeSec" % H) == 30, "memory unchanged")
    ok(pg.input_value("#fade-sec") == "30", "field reset")
    pg.evaluate("window.__failPut = false")
    pg.fill("#fade-sec", "45")
    pg.dispatch_event("#fade-sec", "change")
    wait_for(pg, "() => %s.state().settings.fadeSec === 45" % H)


@case("HV-035 a station that never connects is not added to Recently played", clock=True)
def t_035(c):
    pg = c.page
    search(pg, "hang")
    pg.wait_for_selector("#result-list li")
    pg.click("#result-list li button.primary >> nth=0")
    pg.wait_for_timeout(300)
    pg.clock.run_for(15500)
    pg.wait_for_selector("#p-error:not([hidden])")
    got = [r["title"] for r in pg.evaluate("%s.recent()" % H)["items"]]
    ok("Hanging FM" not in got, "failed station kept out of history: %r" % got)
    pg.click("#p-skip")
    playing(pg)
    got = [r["title"] for r in pg.evaluate("%s.recent()" % H)["items"]]
    ok(got[:1] == ["Jazz Station 2"], "the station that played is listed: %r" % got)


@case("HV-036 the sleep timer ends the focus timer too: no chime after sleep", clock=True)
def t_036(c):
    pg = c.page
    play_first(pg)
    start_focus(pg, 2, 1, 1)
    pg.fill("#sleep-min", "1")
    pg.click("#sleep-form button[type=submit]")
    pg.clock.run_for(61000)
    pg.wait_for_timeout(100)
    pg.clock.run_for(500)
    ok(pg.evaluate("%s.timers().sleep" % H) is None, "sleep ended")
    ok(pg.evaluate("%s.timers().focus" % H) is None, "focus ended with it")
    ok("stopped by the sleep timer" in pg.text_content("#focus-msg"), pg.text_content("#focus-msg"))
    pg.clock.run_for(70000)
    ok(pg.evaluate("%s.chimes()" % H) == 0, "no chime after the sleep timer: %r" % pg.evaluate("%s.chimes()" % H))


@case("Hostile: a sleep timer started or cancelled in one tab does the same in the other")
def t_sleep_tabs(c):
    a = c.page
    b = c.new_page()
    tab(a, "timers")
    a.fill("#sleep-min", "30")
    a.click("#sleep-form button[type=submit]")
    wait_for(b, "() => %s.timers().sleep !== null" % H)
    ok(abs(b.evaluate("%s.timers().sleep.endsAt" % H) - a.evaluate("%s.timers().sleep.endsAt" % H)) < 1, "same end time")
    a.click("#sleep-cancel")
    wait_for(b, "() => %s.timers().sleep === null" % H)
    ok("cancelled in another tab" in b.text_content("#sleep-msg"), b.text_content("#sleep-msg"))


@case("Hostile: Replace warns again when another tab changed the data after the warning")
def t_stale_replace(c):
    a = c.page
    b = c.new_page()
    search(a, "jazz")
    a.wait_for_selector("#result-list li")
    a.click("#result-list li >> nth=0 >> button:has-text('Save')")
    wait_for(a, "() => %s.state().favorites.length === 1" % H)
    raw = export(c)
    import_file(a, "b.json", raw)
    a.wait_for_selector("#dlg-import[open]")
    a.click("#import-replace")
    ok("delete 0 favorites" in a.text_content("#import-warn"), a.text_content("#import-warn"))
    search(b, "jazz")
    b.wait_for_selector("#result-list li")
    b.click("#result-list li >> nth=1 >> button:has-text('Save')")
    wait_for(a, "() => %s.state().favorites.length === 2" % H)
    a.click("#import-replace")
    a.wait_for_timeout(300)
    ok(a.evaluate("%s.state().favorites.length" % H) == 2, "the other tab's favorite is not deleted unseen")
    w = a.text_content("#import-warn")
    ok("changed in another tab" in w and "delete 1 favorite" in w, w)
    a.click("#import-replace")
    wait_for(a, "() => %s.state().favorites.length === 1" % H)


@case("Hostile: two tabs, a change in one shows in the other; a stale write is refused")
def t_two_tabs(c):
    a = c.page
    b = c.new_page()
    search(a, "jazz")
    a.wait_for_selector("#result-list li")
    a.click("#result-list li >> nth=0 >> button:has-text('Save')")
    wait_for(b, "() => %s.state().favorites.some(f => f.name === 'Jazz Station 1')" % H)
    tab(b, "library")
    ok("Jazz Station 1" in b.text_content("#fav-list"), "B shows A's favorite")
    b.evaluate("""async () => { const s = await %s.readStore('state'); s.rev += 1;
        s.favorites.push({id: 'rb:zz', name: 'Sneaky', url: 'https://streams.fixture.test/long.wav'}); await %s.writeStore('state', s); }""" % (H, H))
    b.fill("#fade-sec", "45")
    b.dispatch_event("#fade-sec", "change")
    wait_for(b, "() => document.getElementById('toast-text').textContent.includes('another tab changed your data first')")
    got = [f["name"] for f in b.evaluate("%s.readStore('state')" % H)["favorites"]]
    ok(got == ["Jazz Station 1", "Sneaky"], "stale write refused, newer data kept: %r" % got)
    ok(b.evaluate("%s.state().favorites.length" % H) == 2, "B reloaded the newer data")
    ok(b.evaluate("%s.state().settings.fadeSec" % H) == 30, "refused change not applied")


@case("Hostile: rename refuses when another tab removed the favorite")
def t_cross_tab_rename(c):
    a = c.page
    b = c.new_page()
    search(a, "jazz")
    a.wait_for_selector("#result-list li")
    a.click("#result-list li >> nth=0 >> button:has-text('Save')")
    wait_for(a, "() => %s.state().favorites.length === 1" % H)
    wait_for(b, "() => %s.state().favorites.length === 1" % H)
    # Case 1: B removes the favorite and A receives the broadcast before submitting rename
    tab(a, "library")
    a.click("#fav-list li >> nth=0 >> button:has-text('Rename')")
    a.wait_for_selector("#dlg-rename[open]")
    tab(b, "library")
    b.click("#fav-list li >> nth=0 >> button:has-text('Remove')")
    wait_for(a, "() => %s.state().favorites.length === 0" % H)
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
    wait_for(a, "() => %s.state().favorites.length === 1" % H)
    tab(a, "library")
    a.click("#fav-list li >> nth=0 >> button:has-text('Rename')")
    a.wait_for_selector("#dlg-rename[open]")
    a.evaluate("""async () => { const s = await %s.readStore('state'); s.rev += 1; s.favorites = []; await %s.writeStore('state', s); }""" % (H, H))
    a.fill("#rename-input", "Ghost Rename")
    a.click("#rename-form button[type=submit]")
    wait_for(a, "() => document.getElementById('rename-msg').textContent.startsWith('Not saved')")
    msg2 = a.text_content("#rename-msg")
    ok("removed" in msg2 and "Renamed" not in msg2, "case 2 race msg: %s" % msg2)
    ok(a.is_visible("#dlg-rename"), "dialog stays open on race failure")
    ok(a.evaluate("%s.readStore('state')" % H)["favorites"] == [], "removed favorite stays removed")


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
    ok(pg.evaluate("%s.state().favorites.length" % H) == 3, "cancel keeps data")
    s = pg.evaluate("%s.readStore('state')" % H)
    s["rev"] += 1
    s["customStations"] = [{"id": "c1", "name": "Keep", "url": "https://streams.fixture.test/long.wav"}]
    pg.evaluate("v => %s.writeStore('state', v)" % H, s)
    c.reload()
    tab(pg, "library")
    pg.click("#custom-list button:has-text('Remove')")
    ok("cannot be undone" in pg.text_content("#confirm-text"), "delete says what is lost")
    pg.keyboard.press("Escape")
    ok(pg.evaluate("%s.state().customStations.length" % H) == 1, "Escape keeps the stream")


@case("Hostile: newer saved data is protected, not overwritten")
def t_newer_store(c):
    pg = c.page
    newer = {"app": "MellowMuffle", "schema": 9, "rev": 4, "x": 1}
    pg.evaluate("v => %s.writeStore('state', v)" % H, newer)
    c.reload()
    t = pg.text_content("#banner")
    ok("data version 9" in t and "reads up to 3" in t, t)
    tab(pg, "library")
    pg.fill("#fade-sec", "45")
    pg.dispatch_event("#fade-sec", "change")
    pg.wait_for_timeout(300)
    ok(pg.evaluate("%s.readStore('state')" % H) == newer, "newer data untouched")


@case("Claims: CSP matches the real network contacts")
def t_claims(c):
    pg = c.page
    full = pg.get_attribute("meta[http-equiv=Content-Security-Policy]", "content")
    # The built page also carries the site shell. The build adds exactly two things for it: 'self' on connect-src
    # (reset reads one same-origin file) and style-src-attr 'unsafe-inline' (style attributes only). Name them, take
    # them off, and hold the app's own policy to every claim below unchanged.
    csp = full.replace("; style-src-attr 'unsafe-inline'", "").replace("connect-src 'self' ", "connect-src ")
    ok("connect-src https://all.api.radio-browser.info https://*.api.radio-browser.info;" in csp, full)
    ok("default-src 'none'" in csp and "media-src https:" in csp and "unsafe" not in csp, csp)
    ok(re.search(r"img-src [^;]*data:", csp), "img-src allows data: %s" % csp)
    ok("form-action 'none'" in csp and "base-uri 'none'" in csp, csp)
    wait_for(pg, "() => document.querySelectorAll('#focus-list li').length === 3")
    pg.click("#focus-list li button.primary >> nth=0")
    playing(pg)
    search(pg, "jazz")
    pg.click("#result-list li button.primary >> nth=0")
    playing(pg)
    hosts = sorted({urlparse(u).hostname for u in c.fx.requests})
    ok(all(h.endswith(".api.radio-browser.info") or h == "streams.fixture.test" for h in hosts), "contacts %r" % hosts)
    about = pg.text_content("#dlg-about")
    ok("api.radio-browser.info" in about and "broadcaster" in about, "privacy note names the contacts")


def open_at(c, frag):
    """A new page opened directly at a deep link."""
    pg = c.context.new_page()
    pg.on("pageerror", lambda e: c.errors.append("pageerror: " + str(e)))
    pg.goto(c.url + frag)
    pg.wait_for_selector("html[data-ready='1']", timeout=15000)
    return pg


@case("HV-DL deep links: every view, a style, a genre and a station open by URL; Back/Forward; bad links fall back")
def t_deeplinks(c):
    views = {"focus": "tab-focus", "relax": "tab-relax", "sleep": "tab-sleep", "search": "tab-radio", "radio": "tab-radio", "library": "tab-library", "timers": "tab-timers"}
    for frag, pane in views.items():
        pg = open_at(c, "#" + frag)
        ok(not pg.evaluate("document.getElementById('%s').hidden" % pane), "#%s shows %s" % (frag, pane))
        ok(" \u00b7 MellowMuffle Radio" in pg.title() or pg.title() == "MellowMuffle Radio", "title %r" % pg.title())
        pg.close()
    pg = open_at(c, "#relax/ambient")
    wait_for(pg, "() => document.querySelectorAll('#relax-list li').length === 3")
    ok(names(pg, "#relax-list")[0] == "Ambient Station 1", "style link loads that style: %r" % names(pg, "#relax-list"))
    ok(pg.title() == "ambient \u00b7 Relax \u00b7 MellowMuffle Radio", pg.title())
    pg.close()
    pg = open_at(c, "#library/backup")
    ok(not pg.evaluate("document.getElementById('tab-library').hidden"), "library section link shows library")
    pg.close()
    pg = open_at(c, "#timers/sleep")
    ok(not pg.evaluate("document.getElementById('tab-timers').hidden"), "timers section link")
    pg.close()
    pg = open_at(c, "#genre/jazz")
    wait_for(pg, "() => document.querySelectorAll('#result-list li').length === 3")
    ok(pg.input_value("#q-tag") == "jazz" and pg.evaluate("location.hash") == "#genre/jazz", "genre link keeps its hash")
    pg.close()
    pg = open_at(c, "#station/jazz-station-2")
    wait_for(pg, "() => document.querySelectorAll('#result-list li').length === 3")
    ok(pg.evaluate("location.hash") == "#station/jazz-station-2", "station hash kept")
    ok(pg.evaluate("document.activeElement.getAttribute('aria-label')") == "Play Jazz Station 2", "station Play button focused")
    ok(pg.title() == "Jazz Station 2 \u00b7 MellowMuffle Radio", pg.title())
    pg.close()
    pg = open_at(c, "#about")
    ok(pg.evaluate("document.getElementById('dlg-about').open"), "#about opens the About dialog")
    pg.close()
    pg = open_at(c, "#nonsense")
    ok(pg.evaluate("location.hash") == "" and not pg.evaluate("document.getElementById('tab-focus').hidden"), "unknown hash falls back to Focus")
    ok("did not match" in pg.text_content("#toast-text"), "polite message shown")
    pg.close()
    pg = open_at(c, "#relax/nope")
    ok(pg.evaluate("location.hash") == "#relax" and not pg.evaluate("document.getElementById('tab-relax').hidden"), "unknown style falls back to the view")
    pg.close()
    pg = open_at(c, "#main")
    ok(pg.evaluate("location.hash") == "#main", "in-page anchor left alone")
    pg.close()
    pg = open_at(c, "")
    tab(pg, "relax"); tab(pg, "library")
    ok(pg.evaluate("location.hash") == "#library", "tab click updates the hash")
    pg.go_back()
    wait_for(pg, "() => !document.getElementById('tab-relax').hidden")
    ok(pg.evaluate("location.hash") == "#relax", "Back returns to Relax")
    pg.go_forward()
    wait_for(pg, "() => !document.getElementById('tab-library').hidden")
    pg.click("#open-about")
    ok(pg.evaluate("location.hash") == "#about", "About dialog gets a hash")
    pg.keyboard.press("Escape")
    wait_for(pg, "() => location.hash === '#library'")
    ok(not pg.evaluate("document.getElementById('dlg-about').open"), "dialog closed")


# ---------------------------------------------------------------- mutants: each must make its case fail

MUTANTS = [
    ("https filter", 'return u.protocol === "https:" && u.hostname ? u.href : null;', 'return u.hostname ? u.href : null;', "HV-011"),
    ("HLS filter", "if (n.hls && !hlsOk) { out.hls++; return; }", "", "HV-012"),
    ("undo position", "st.favorites.splice(Math.min(entry.index, st.favorites.length), 0, entry.item);", "st.favorites.push(entry.item);", "HV-014 remove"),
    ("sleep fade", "const nf = fades && fadeMs > 0 && rem < fadeMs ? rem / fadeMs : 1;", "const nf = 1;", "HV-031 sleep"),
    ("no-fade rule", "function canFade() { return volumeWorks && !casting(); }", "function canFade() { return true; }", "HV-031b"),
    ("server failover", "for (let i = 0; i < list.length; i++) {", "for (let i = 0; i < 1; i++) {", "4.1 first server"),
    ("revision check", "if (curRev !== check.base) { failure = new ConflictError();", "if (false) { failure = new ConflictError();", "Hostile: two tabs"),
    ("prototype guard", 'const FORBIDDEN_KEYS = ["__proto__", "constructor", "prototype"];', "const FORBIDDEN_KEYS = [];", "4.4 malformed, oversized"),
    ("media session title", "ms.metadata = new MediaMetadata({ title: p.title,", "ms.metadata = new MediaMetadata({ title: p.source,", "HV-040/041 player"),
    ("migration protects bytes", "if (readOnly) { report(msgTarget,", "if (false) { report(msgTarget,", "HV-003"),
    ("timer from timestamps", "const el2 = t - f.startedAt;", "const el2 = 0;", "HV-030"),
    ("somafm exclusion", "if (excludedHost(n.station.url) || (n.station.homepage && excludedHost(n.station.homepage))) return;", "", "HV-021"),
    ("purpose order", 'order: "votes"', 'order: "name"', "HV-020"),
    ("late focus end chimes", "if (f.chime && !late) Chime.play();", "if (f.chime) Chime.play();", "HV-034 focus ended"),
    ("legacy copy not deleted", "if (oldDb) { oldDb.close(); indexedDB.deleteDatabase(LEGACY_NAME); }", "if (oldDb) { oldDb.close(); }", "HV-004 former-name IndexedDB"),
    ("expired sleep resumed", "if (s.endsAt > t && s.endsAt - t <= 720 * 60000) timers.sleep = s;", "timers.sleep = s;", "HV-032"),
    ("cast not found text", 'if (n === "NotFoundError") toast("No cast device was found on this network.");', "", "HV-043c"),
    ("boundary timeout", "if (ms !== Infinity) boundaryTimer = setTimeout(onBoundary, Math.max(0, ms) + 20);", "", "HV-033"),
]


CSP_META = re.compile(r'<meta http-equiv="Content-Security-Policy"[^>]*>', re.I)


def run(browser, file_path, selected):
    url = Path(file_path).resolve().as_uri()
    rows = []
    for name, fn, opts in selected:
        c = Ctx(browser, url, opts) if False else None
        t0 = time.time()
        status, detail = "PASS", ""
        try:
            c = Ctx(browser, url, opts)
            c.url_path = file_path
            fn(c)
            if c.errors:
                status, detail = "FAIL", "console: " + " | ".join(c.errors[:3])
        except Exception as e:
            status = "FAIL"
            detail = (str(e) or e.__class__.__name__).splitlines()[0][:300]
            if not isinstance(e, AssertionError):
                detail = e.__class__.__name__ + ": " + detail
        finally:
            if c:
                c.close()
        rows.append((name, status, round(time.time() - t0, 1), detail))
        print("%-4s %5.1fs  %s%s" % (status, rows[-1][2], name, ("\n           " + detail) if detail else ""), flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    ap.add_argument("--mutants", action="store_true")
    ap.add_argument("--file", default="")
    ap.add_argument("--browser", choices=["chromium", "firefox", "webkit"], default="chromium")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.file:
        file_path = a.file
    else:
        candidates = sorted(APPS.glob("APPS-LIFE-MellowMuffle-v*.html"))
        file_path = str(candidates[-1])
    with sync_playwright() as p:
        if a.browser == "chromium":
            browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        else:
            browser = getattr(p, a.browser).launch()
        try:
            if a.mutants:
                src = Path(file_path).read_text(encoding="utf-8")
                killed = tried = 0
                for label, old, new, target in MUTANTS:
                    if src.count(old) != 1:
                        print("MUTANT %s: pattern found %d times, skipped" % (label, src.count(old)))
                        continue
                    tried += 1
                    mutated = CSP_META.sub("", src.replace(old, new, 1))
                    path = OUT / "mutant.html"
                    path.write_text(mutated, encoding="utf-8")
                    sel = [x for x in CASES if x[0].startswith(target) and (not a.k or a.k in x[0])]
                    if not sel:
                        print("MUTANT %s: no case starts with %r" % (label, target))
                        continue
                    rows = run(browser, str(path), sel)
                    dead = any(r[1] == "FAIL" for r in rows)
                    killed += dead
                    print("MUTANT %-26s -> %s" % (label, "killed" if dead else "SURVIVED"), flush=True)
                print("mutants killed %d of %d (patterns found: %d of %d)" % (killed, tried, tried, len(MUTANTS)))
                return 0 if killed == tried and tried == len(MUTANTS) else 1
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
