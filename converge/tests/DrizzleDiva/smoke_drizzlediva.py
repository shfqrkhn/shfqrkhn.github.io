"""DrizzleDiva browser journeys on the built page, with invented service answers and no real network.
Run: python converge/tests/DrizzleDiva/smoke_drizzlediva.py [--only text] [--shard 1/4] [--engine webkit] [--page path/to/index.html]"""
import argparse, contextlib, datetime as dt, functools, http.server, itertools, json, pathlib, re, sys, threading, time, urllib.parse as up
from zoneinfo import ZoneInfo
from playwright.sync_api import Error as PlaywrightError, sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "site" / "scripts"))
KEY = "omn.apps.drizzlediva-weather.v1"
NOW = dt.datetime(2026, 1, 15, 15, 0, 30, tzinfo=dt.timezone.utc)  # 10:00 in Ottawa
PLACES = {
    "Ottawa": dict(id=1, name="Ottawa", latitude=45.41117, longitude=-75.69812, country_code="CA", timezone="America/Toronto", country="Canada", admin1="Ontario"),
    "Buffalo": dict(id=2, name="Buffalo", latitude=42.88645, longitude=-78.87837, country_code="US", timezone="America/New_York", country="United States", admin1="New York"),
    "Tokyo": dict(id=3, name="Tokyo", latitude=35.6895, longitude=139.69171, country_code="JP", timezone="Asia/Tokyo", country="Japan", admin1="Tokyo"),
    "Oslo": dict(id=4, name="Oslo", latitude=59.91273, longitude=10.74609, country_code="NO", timezone="Europe/Oslo", country="Norway", admin1="Oslo"),
    "Lima": dict(id=5, name="Lima", latitude=-12.04318, longitude=-77.02824, country_code="PE", timezone="America/Lima", country="Peru", admin1="Lima"),
    "Berlin": dict(id=7, name="Berlin", latitude=52.52437, longitude=13.41053, country_code="DE", timezone="Europe/Berlin", country="Germany", admin1="Berlin"),
    "Hostile": dict(id=6, name="<img src=x onerror=window.pwned=1>", latitude=1.0, longitude=1.0, country_code="NO", timezone="Europe/Oslo", country="<b>x</b>", admin1="'\"&"),
}
ZONES = {(round(p["latitude"], 2), round(p["longitude"], 2)): p["timezone"] for p in PLACES.values()}
results = []


def check(name, cond, info=""):
    results.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:500]))


class Mock:
    """Answers for the services. `plan` maps a service to a callable(route, query) that replaces the usual answer."""
    def __init__(self):
        self.now, self.calls, self.plan, self.stray, self.feels = NOW, [], {}, [], -12

    def service(self, url):
        h, p = url.hostname, url.path
        if h == "api.weather.gc.ca" and "aqhi" in p:
            return "aqhi"
        if h == "archive-api.open-meteo.com" and "precipitation_sum" in url.query:
            return "past"
        if h == "api.open-meteo.com":
            if "wind_direction_10m" in url.query:
                return "wind"
            return "models" if "gem_seamless" in url.query else "forecast"
        return {"ensemble-api.open-meteo.com": "ensemble", "archive-api.open-meteo.com": "history", "geocoding-api.open-meteo.com": "search", "api.weather.gc.ca": "ca", "api.weather.gov": "us",
                "air-quality-api.open-meteo.com": "air", "previous-runs-api.open-meteo.com": "previous", "api.brightsky.dev": "de", "api.met.no": "no"}.get(h)

    def handle(self, route):
        url = up.urlsplit(route.request.url)
        if url.hostname == "127.0.0.1":
            return route.continue_()
        s = self.service(url)
        if not s:
            self.stray.append(route.request.url)
            return route.abort()
        self.calls.append((s, route.request.url))
        q = {k: v[0] for k, v in up.parse_qs(url.query).items()}
        if s in self.plan:
            return self.plan[s](route, q)
        self.json(route, getattr(self, s)(q))

    @staticmethod
    def json(route, body, status=200):
        route.fulfill(status=status, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps(body))

    def base(self, q):
        z = ZoneInfo(ZONES.get((float(q["latitude"]), float(q["longitude"])), "America/Toronto"))
        local = self.now.astimezone(z)
        off = int(local.utcoffset().total_seconds())
        day0 = int(dt.datetime(local.year, local.month, local.day, tzinfo=dt.timezone.utc).timestamp()) - off
        hour0 = int(local.replace(minute=0, second=0, microsecond=0).timestamp())
        return dict(timezone=str(z), utc_offset_seconds=off), day0, hour0

    def forecast(self, q):
        out, day0, hour0 = self.base(q)
        n = int(q["forecast_hours"])
        flat = lambda v: [v] * n
        H = dict(temperature_2m=flat(-6), apparent_temperature=flat(self.feels), dew_point_2m=flat(-9), rain=flat(0), showers=flat(0), snowfall=[0, 0, 0, .5, .5] + [0] * (n - 5),
                 wind_speed_10m=flat(20), wind_gusts_10m=flat(30), weather_code=flat(71), uv_index=flat(1))
        D = dict(temperature_2m_max=[-3, 5, 2, 1, 0, -1, -2, -3], temperature_2m_min=[-9, -2, -4, -5, -6, -7, -8, -9], apparent_temperature_max=[-9] * 8, rain_sum=[0] * 8, showers_sum=[0] * 8, snowfall_sum=[1] * 8, weather_code=[71] * 8)
        out["current"] = dict(time=hour0, temperature_2m=-2.7, apparent_temperature=-6.9, weather_code=71, is_day=1)
        out["hourly"] = dict(time=[hour0 + 3600 * i for i in range(n)], **{k + "_best_match": v for k, v in H.items()})
        out["daily"] = dict(time=[day0 + 86400 * i for i in range(8)], **{k + "_best_match": v for k, v in D.items()}, apparent_temperature_max_ecmwf_ifs=[-12] * 8)
        return out

    def wind(self, q):
        return [dict(current=dict(time=0, wind_speed_10m=20 + i % 7, wind_direction_10m=270)) for i in range(len(q["latitude"].split(",")))]

    def ensemble(self, q):
        out, day0, hour0 = self.base(q)
        hi, lo = [-3, 5, 2, 1, 0, -1, -2, -3], [-9, -2, -4, -5, -6, -7, -8, -9]
        D, H = dict(time=[day0 + 86400 * i for i in range(8)]), dict(time=[hour0 + 3600 * i for i in range(36)])
        for c, runs in (("gem_global_ensemble", 21), ("ecmwf_ifs025_ensemble", 51), ("ncep_gefs_seamless", 31)):
            for m in range(runs):
                tag = ("_member%02d" % m if m else "") + "_" + c
                spread = (m % 11 - 5) / 5
                D["temperature_2m_max" + tag] = [v + spread * i for i, v in enumerate(hi)]
                D["temperature_2m_min" + tag] = [v + spread * i / 2 for i, v in enumerate(lo)]
                D["precipitation_sum" + tag] = [2 if m % 10 < 7 else 0] * 8
                H["precipitation" + tag] = [0, 0, 0, 1 if m % 10 < 7 else 0, .1] + [0] * 31
        return dict(out, daily=D, hourly=H)

    def models(self, q):
        out, day0, _ = self.base(q)
        D = dict(time=[day0 + 86400 * i for i in range(8)])
        for i, m in enumerate(q["models"].split(",")):
            gap = lambda v: [x if not (m.startswith("meteofrance") and d > 4) else None for d, x in enumerate([v] * 8)]
            D["temperature_2m_max_" + m], D["temperature_2m_min_" + m], D["precipitation_sum_" + m] = gap(1 + i), gap(-6 + i), gap(i)
        return dict(out, daily=D)

    def history(self, q):
        start, end = (dt.date.fromisoformat(q[k]) for k in ("start_date", "end_date"))
        n = (end - start).days + 1
        t0 = int(dt.datetime(start.year, start.month, start.day, tzinfo=dt.timezone.utc).timestamp())
        return dict(utc_offset_seconds=0, daily=dict(time=[t0 + 86400 * i for i in range(n)], apparent_temperature_max=[-8 + (start.year - 2023 if start.year > 2020 else 0) * 0] * n))

    def search(self, q):
        return dict(results=[p for k, p in PLACES.items() if k.lower().startswith(q["name"].lower())])

    def aqhi(self, q):
        near = dict(geometry=dict(coordinates=[-75.7, 45.42]), properties=dict(aqhi=2.2, location_name_en="Ottawa Downtown", observation_datetime=iso(self.now)))
        west, south, east, north = map(float, q["bbox"].split(","))
        return dict(features=[near] if west < -75.7 < east and south < 45.42 < north else [])

    def air(self, q):
        return dict(current=dict(us_aqi=42, european_aqi=25))

    def previous(self, q):
        out, day0, _ = self.base(q)
        times = [day0 + 3600 * i for i in range(8 * 24)]
        return dict(out, hourly=dict(time=times, temperature_2m=[-5] * len(times), temperature_2m_previous_day1=[-9] * len(times)))

    def past(self, q):
        return dict(daily=dict(time=[0], temperature_2m_max=[21], temperature_2m_min=[9], precipitation_sum=[4]))

    def de(self, q):
        return dict(alerts=[])

    def no(self, q):
        return dict(features=[])

    def ca(self, q):
        return dict(type="FeatureCollection", features=[])

    def us(self, q):
        lat, lon = map(float, q["point"].split(","))
        return dict(features=[])


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def ca_alert(**p):
    return dict(id=p.get("id", "c1"), properties=dict(dict(alert_type="warning", alert_name_en="snowfall warning", alert_text_en="First line.\n<script>window.pwned=2</script>", feature_name_en="Ottawa North",
                status_en="issued", expiration_datetime=iso(NOW + dt.timedelta(hours=1)), event_end_datetime=iso(NOW + dt.timedelta(hours=6))), **p))


def us_alert(**p):
    vtec = p.pop("vtec", "NEW")
    return dict(id="u1", properties=dict(dict(event="Winter Storm Warning", headline="Headline", description="WHAT...\nSnow", instruction="Stay in", areaDesc="Northern Erie", senderName="NWS Buffalo NY", status="Actual", messageType="Alert",
                urgency="Expected", severity="Severe", ends=iso(NOW + dt.timedelta(hours=6)), expires=iso(NOW + dt.timedelta(hours=1)), parameters=dict(VTEC=["/O.%s.KBUF.WS.W.0001.000000T0000Z-260116T0000Z/" % vtec])), **p))


class Tab:
    def __init__(self, suite, mock, ctx=None, now=NOW, url="", **opt):
        self.s, self.m = suite, mock
        self.ctx = ctx or suite.browser.new_context(**dict(dict(viewport=dict(width=360, height=640), locale="en-CA", timezone_id="America/Toronto", accept_downloads=True, service_workers="block"), **opt))
        if not ctx:
            self.ctx.route("**/*", mock.handle)
        self.p = self.ctx.new_page(); self.p.set_default_timeout(4000)
        self.errors = []
        self.p.on("pageerror", lambda e: self.errors.append(str(e)))
        self.p.on("console", lambda c: self.errors.append(c.text) if c.type == "error" and "Failed to load resource" not in c.text and "ERR_" not in c.text and "Cross-Origin Request Blocked" not in c.text else None)  # both engines' wording for a call the mock aborts; stray calls are caught by the mock
        self.time(now)
        self.p.goto(suite.url + url)

    def time(self, t):
        self.m.now = t
        self.p.clock.set_fixed_time(t)

    def until(self, js, arg=None, sec=6):
        end = time.time() + sec
        while time.time() < end:
            with contextlib.suppress(PlaywrightError):  # the page may be reloading
                if self.p.evaluate(js, arg):
                    return True
            time.sleep(.04)
        return False

    def text(self, sel):
        return self.p.evaluate("s=>{const e=document.querySelector(s);return e&&e.getClientRects().length?e.innerText.trim():''}", sel)

    def has(self, sel, want, sec=6):
        return self.until("([s,w])=>{const e=document.querySelector(s);return !!e&&e.getClientRects().length>0&&e.innerText.includes(w)}", [sel, want], sec)

    def add(self, name):
        if not self.p.locator("#q").is_visible():
            self.p.click("#place")
        self.p.fill("#q", name)
        self.p.press("#q", "Enter")
        self.p.locator("#results button").first.click()

    def idle(self):
        self.until("()=>document.documentElement.dataset.busy==='0'")

    def back(self, t):
        """Time passes while the page is hidden, then the person returns to it."""
        self.time(t)
        self.p.evaluate("()=>document.dispatchEvent(new Event('visibilitychange'))")
        self.p.wait_for_timeout(120)
        self.idle()

    def saved(self):
        return json.loads(self.p.evaluate("k=>localStorage.getItem(k)", KEY) or "null")

    def count(self, s):
        return sum(c[0] == s for c in self.m.calls)

    def close(self):
        self.ctx.unroute_all(behavior="ignoreErrors")
        self.ctx.close()


JOURNEYS = []


def journey(f):
    JOURNEYS.append(f)
    return f


@journey
def search_region(s):
    hopes = [dict(id=200 + i, name="Hope", latitude=33.67, longitude=-93.59, country_code="US", timezone="America/Chicago", country="United States", admin1=region) for i, region in enumerate(["Arkansas", "Indiana", "Maine", "Kansas", "North Dakota", "New Jersey", "Alaska", "Idaho", "Kentucky", "Michigan", "Minnesota", "Rhode Island", "Missouri", "Louisiana", "Ohio"])]
    hopes.append(dict(id=300, name="Hope", latitude=49.38299, longitude=-121.44144, country_code="CA", timezone="America/Vancouver", country="Canada", admin1="British Columbia"))
    m = Mock(); m.plan["search"] = lambda r, q: m.json(r, dict(results=hopes[: int(q.get("count") or 8)]))
    t = Tab(s, m)
    t.p.fill("#q", "Hope"); t.p.press("#q", "Enter"); t.has("#results", "British Columbia")
    check("searching Hope can reach Hope, British Columbia", t.has("#results", "Hope, British Columbia, Canada"), t.text("#results"))
    t.p.fill("#q", "Hope BC"); t.p.press("#q", "Enter"); t.has("#results", "British Columbia")
    names = t.p.locator("#results button").all_inner_texts()
    asked = [up.parse_qs(up.urlsplit(u).query).get("name", [""])[0] for s, u in m.calls if s == "search"]
    check("Hope BC keeps only the British Columbia match", names == ["Hope, British Columbia, Canada"], names)
    check("Hope BC is sent as Hope, BC", asked[-1] == "Hope, BC", asked)
    t.close()


@journey
def search_apart(s):
    peaks = [
        dict(id=401, name="Hope Peak", latitude=51.07, longitude=-117.64, country_code="CA", timezone="America/Vancouver", country="Canada", admin1="British Columbia", admin2="Columbia-Shuswap Regional District", feature_code="PK"),
        dict(id=402, name="Hope Peak", latitude=54.15, longitude=-127.89, country_code="CA", timezone="America/Vancouver", country="Canada", admin1="British Columbia", admin2="Regional District of Kitimat-Stikine", feature_code="PK"),
    ]
    m = Mock(); m.plan["search"] = lambda r, q: m.json(r, dict(results=peaks))
    t = Tab(s, m)
    t.p.fill("#q", "Hope Peak"); t.p.press("#q", "Enter"); t.has("#results", "Hope Peak")
    names = t.p.locator("#results button").all_inner_texts()
    check("two Hope Peak hits are labelled apart", names == ["Hope Peak, British Columbia, Canada, Columbia-Shuswap Regional District", "Hope Peak, British Columbia, Canada, Regional District of Kitimat-Stikine"], names)
    t.p.locator("#results button").nth(1).click(); t.has("#place", "Hope Peak")
    t.p.click("#place"); t.p.fill("#q", "Hope Peak"); t.p.press("#q", "Enter"); t.has("#results", "Hope Peak")
    t.p.locator("#results button").first.click(); t.has("#place", "Hope Peak")
    t.p.click("#place"); t.has("#saved", "Kitimat-Stikine")
    saved = t.p.locator("#saved button.go").all_inner_texts()
    check("two saved Hope Peaks stay labelled apart", saved == ["Hope Peak, British Columbia, Canada, Columbia-Shuswap Regional District", "Hope Peak, British Columbia, Canada, Regional District of Kitimat-Stikine"] or saved == ["Hope Peak, British Columbia, Canada, Regional District of Kitimat-Stikine", "Hope Peak, British Columbia, Canada, Columbia-Shuswap Regional District"], saved)
    t.close()


@journey
def search_postal(s):
    m = Mock()
    m.plan["search"] = lambda r, q: m.json(r, dict(results=[] if q["name"].upper().startswith("M5V") else [dict(id=10001, name="New York", latitude=40.71, longitude=-74.01, country_code="US", timezone="America/New_York", country="United States", admin1="New York")]))
    t = Tab(s, m)
    t.p.fill("#q", "M5V 2T6"); t.p.press("#q", "Enter"); t.has("#find-msg", "postal")
    check("a Canadian postal miss asks for the town", t.has("#find-msg", "No place found for that postal code. Try the city or town name."), t.text("#find-msg"))
    t.p.fill("#q", "10001"); t.p.press("#q", "Enter"); t.has("#results", "New York")
    check("a US ZIP that the place service knows still returns a place", t.has("#results", "New York, New York, United States"), t.text("#results"))
    t.close()


@journey
def search_airport(s):
    hits = [
        dict(id=501, name="Vancouver", latitude=49.25, longitude=-123.12, country_code="CA", timezone="America/Vancouver", country="Canada", admin1="British Columbia", feature_code="PPL"),
        dict(id=502, name="Vancouver International Airport", latitude=49.19, longitude=-123.18, country_code="CA", timezone="America/Vancouver", country="Canada", admin1="British Columbia", feature_code="AIRP"),
        dict(id=505, name="Victoria River Downs Airport", latitude=-16.4, longitude=131.0, country_code="AU", timezone="Australia/Darwin", country="Australia", admin1="Northern Territory", feature_code="AIRP"),
    ]
    m = Mock(); m.plan["search"] = lambda r, q: m.json(r, dict(results=hits if q["name"].upper() == "YVR" else m.search(q).get("results", [])))
    t = Tab(s, m)
    t.p.fill("#q", "YVR"); t.p.press("#q", "Enter"); t.has("#results", "Vancouver")
    names = t.p.locator("#results button").all_inner_texts()
    check("YVR lists the airport before the city", names[0].startswith("Vancouver International Airport"), names)
    t.p.locator("#results button").first.click(); t.idle()
    check("picking the YVR airport keeps the flights link", t.p.locator('#flights[href="https://shfqrkhn.github.io/apps/planepeeper-flight-map/?city=yvr"]').is_visible())
    t.close()
    t = Tab(s, m)
    t.p.fill("#q", "YVR"); t.p.press("#q", "Enter"); t.has("#results", "Victoria River")
    t.p.locator("#results button").nth(1).click(); t.idle()
    check("picking another airport from a YVR search does not keep YVR", not t.p.locator("#flights").is_visible(), t.text("#place"))
    t.close()
    dam = [
        dict(id=503, name="John F. Kennedy International Airport", latitude=40.64, longitude=-73.78, country_code="US", timezone="America/New_York", country="United States", admin1="New York", feature_code="AIRP"),
        dict(id=504, name="JFK Dam", latitude=48.24, longitude=-108.26, country_code="US", timezone="America/Denver", country="United States", admin1="Montana", feature_code="DAM"),
    ]
    m = Mock(); m.plan["search"] = lambda r, q: m.json(r, dict(results=dam))
    t = Tab(s, m)
    t.p.fill("#q", "JFK"); t.p.press("#q", "Enter"); t.has("#results", "JFK Dam")
    t.p.locator("#results button").nth(1).click(); t.idle()
    check("picking JFK Dam does not add a flights link", not t.p.locator("#flights").is_visible(), t.text("#place"))
    t.close()


@journey
def linked_airport(s):
    link = "#at=43.6777,-79.6248&name=Toronto%20Pearson&cc=CA&iata=yyz"
    t = Tab(s, Mock(), url=link)
    check("a linked airport opens", t.has("#place", "Toronto Pearson"), t.text("#place"))
    check("the address is cleared once read", t.p.evaluate("location.hash") == "", t.p.evaluate("location.hash"))
    check("it links to flights near that airport", t.p.locator('#flights[href="https://shfqrkhn.github.io/apps/planepeeper-flight-map/?city=yyz"]').is_visible())
    t.p.evaluate("h => { location.hash = h }", "#at=49.19,-123.18&name=Vancouver%20International&cc=CA")
    check("the next link replaces the linked airport", t.has("#place", "Vancouver International") and [p["name"] for p in t.saved()["places"]] == ["Vancouver International"], t.saved()["places"])
    check("no flights link without a code", not t.p.locator("#flights").is_visible())
    full = {"schema": 1, "places": [{"id": "p%d" % i, "name": "Town %d" % i, "cc": None, "lat": i, "lon": i, "tz": None} for i in range(8)], "activeId": "p0"}
    t.p.evaluate("([k,v,h])=>{localStorage.setItem(k,v);location.hash=h}", [KEY, json.dumps(full), link])
    check("with 8 places a link says why it was not added", t.has("#places[open] #find-msg", "You can keep 8 places") and len(t.saved()["places"]) == 8, t.text("#find-msg"))
    t.close()


@journey
def first_run(s):
    t = Tab(s, Mock())
    check("first run offers search, location and demo, and calls nothing", t.p.locator("#q").is_visible() and t.p.locator("#locate").is_visible() and t.p.locator("#try-demo").is_visible() and not t.m.calls, t.m.calls)
    check("first run hides the empty forecast", not t.p.locator("#today").is_visible())
    t.p.fill("#q", "Ott"); t.p.wait_for_timeout(200)
    check("typing alone sends nothing", not t.m.calls)
    t.add("Ottawa"); t.idle()
    check("search result opens the place", t.has("#place", "Ottawa"))
    check("current and feels-like", t.has("#now", "-3\u00b0") and t.has("#now", "feels like -7\u00b0"), t.text("#now"))
    check("clothing sentence", t.has("#wear", "Heavy coat, hat, gloves, boots"), t.text("#wear"))
    check("comparison uses one model on both sides", t.has("#usual", "Today's high feels 4 colder than usual"), t.text("#usual"))
    check("wind chill note is separate from feels like", t.has("#notes", "Wind chill -13"), t.text("#notes"))
    check("answer fits above the fold at 360 x 640", t.p.evaluate("()=>['#now','#wear','#usual'].every(q=>document.querySelector(q).getBoundingClientRect().bottom<=innerHeight)"), t.p.evaluate("()=>['#now','#wear','#usual'].map(q=>document.querySelector(q).getBoundingClientRect().bottom)"))
    check("credit sits beside the data", "Weather data by Open-Meteo.com" in t.text("#today") and t.p.locator("#today a[href^='https://open-meteo.com']").count() == 1)
    n = len(t.m.calls)
    t.p.locator("#week summary").first.click(); t.has("#week", "models have data"); t.has("#week", "Yesterday's forecast"); t.idle()
    check("first open with search and one day detail is at most 13 requests", len(t.m.calls) <= 13 and len(t.m.calls) == n + 2, [c[0] for c in t.m.calls])
    check("forecast is asked before history", [c[0] for c in t.m.calls].index("forecast") < [c[0] for c in t.m.calls].index("history"))
    check("only rounded coordinates leave the device", not re.search(r"45\.411|75\.698", " ".join(c[1] for c in t.m.calls)))
    rest = t.p.url.split("/", 3)[-1]   # path, query and fragment: the test server port is random
    check("the address shows no place", "45" not in rest and "ttawa" not in rest, t.p.url)
    t.p.reload(); t.idle()
    check("a reload keeps the place and asks for nothing again", t.has("#place", "Ottawa") and t.has("#wear", "Heavy coat") and len(t.m.calls) == n + 2, len(t.m.calls) - n)
    check("no page errors or blocked calls", not t.errors and not t.m.stray, (t.errors, t.m.stray))
    s.shot(t, "verdict"); t.close()


@journey
def first_run_offline(s):
    m = Mock()
    for k in ("search", "forecast", "ensemble", "history", "ca", "us"):
        m.plan[k] = lambda r, q: r.abort()
    t = Tab(s, m); t.p.fill("#q", "Oslo"); t.p.press("#q", "Enter")
    check("no connection and nothing saved says so, with Retry", t.has("#find-msg", "Needs a connection") and t.p.locator("#find-msg button").is_visible(), t.text("#find-msg"))
    m.plan.clear(); t.p.click("#find-msg button")
    check("Retry finds the place", t.has("#results", "Oslo")); t.close()


@journey
def age_and_failure(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle()
    for k in ("forecast", "ensemble", "ca"):
        m.plan[k] = lambda r, q: r.abort()
    t.back(NOW + dt.timedelta(minutes=40))
    check("a failed refresh keeps the last result with its age and Retry", t.has("#age", "Updated 40 min ago") and t.has("#wear", "Heavy coat") and t.p.locator("#fc-msg button").is_visible(), t.text("#today"))
    t.back(NOW + dt.timedelta(hours=2, minutes=59))
    check("2 h 59 still shows advice", t.has("#wear", "Heavy coat"))
    t.back(NOW + dt.timedelta(hours=3, minutes=1))
    check("3 h replaces advice with a request for a connection", t.has("#today", "Needs a connection") and not t.text("#wear") and not t.text("#notes") and not t.text("#now"), t.text("#today"))
    check("old forecast hides the hours and days, keeps past years without today", not t.text("#hours") and not t.text("#week") and "2025" in t.text("#years") and "Today" not in t.text("#years"), t.text("#years"))
    m.plan.clear(); t.p.click("#fc-msg button")
    check("Retry brings it back", t.has("#age", "Updated just now") and t.has("#wear", "Heavy coat"), t.text("#today")); t.close()


@journey
def reopened(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle(); m.calls.clear()
    m.feels = -20; hold = []
    m.plan["forecast"] = lambda r, q: hold.append((r, q))
    t.time(NOW + dt.timedelta(minutes=40)); t.p.reload()
    check("reopened page shows the last result at once", t.has("#wear", "Heavy coat, hat, gloves", 1) and t.has("#age", "40 min", 1), t.text("#today"))
    t.until("()=>true"); t.p.wait_for_timeout(150)
    r, q = hold.pop(); m.json(r, m.forecast(q)); t.idle()
    check("then the new result", t.has("#wear", "base layer"), t.text("#wear"))
    check("a refresh makes at most 3 requests", len(m.calls) <= 3, [c[0] for c in m.calls]); t.close()


@journey
def hidden_first_load(s):
    m = Mock()
    ctx = s.browser.new_context(viewport=dict(width=360, height=640), locale="en-CA", timezone_id="America/Toronto", accept_downloads=True, service_workers="block")
    ctx.route("**/*", m.handle)
    ctx.add_init_script("window.__vis='hidden';Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>window.__vis});")
    t = Tab(s, m, ctx=ctx, url="#at=43.6777,-79.6248&name=Toronto%20Pearson&cc=CA&iata=yyz")
    t.p.wait_for_timeout(150)
    check("hidden first load calls nothing and does not claim no connection", not m.calls and t.has("#fc-msg", "Loading the forecast") and not t.p.locator("#fc-msg button").is_visible() and t.has("#years-note", "Loading past years"), (m.calls, t.text("#fc-msg"), t.text("#years-note")))
    t.p.evaluate("()=>{window.__vis='visible';document.dispatchEvent(new Event('visibilitychange'))}")
    t.idle()
    check("becoming visible loads the forecast without Retry", t.has("#place", "Toronto Pearson") and t.has("#wear", "Heavy coat") and not t.text("#fc-msg") and "2025" in t.text("#years"), (t.text("#today"), t.text("#years")))
    t.close()
    m = Mock()
    ctx = s.browser.new_context(viewport=dict(width=360, height=640), locale="en-CA", timezone_id="America/Toronto", accept_downloads=True, service_workers="block")
    ctx.route("**/*", m.handle)
    saved = json.dumps({"schema": 1, "places": [{"id": "g1", "name": "Ottawa", "region": "Ontario", "country": "Canada", "cc": "CA", "lat": 45.41, "lon": -75.7, "tz": "America/Toronto"}], "activeId": "g1", "units": "c", "warmth": 0})
    ctx.add_init_script("const k=%s,v=%s;if(!localStorage.getItem(k))localStorage.setItem(k,v);window.__vis='hidden';Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>window.__vis});" % (json.dumps(KEY), json.dumps(saved)))
    t = Tab(s, m, ctx=ctx, url="#week")
    t.p.wait_for_timeout(150)
    check("hidden saved place without cache says loading", not m.calls and t.has("#fc-msg", "Loading the forecast") and not t.p.locator("#fc-msg button").is_visible(), (m.calls, t.text("#fc-msg")))
    t.p.evaluate("()=>{window.__vis='visible';document.dispatchEvent(new Event('visibilitychange'))}")
    t.idle(); t.p.wait_for_timeout(150)
    top = t.p.evaluate("()=>document.getElementById('week').getBoundingClientRect().top")
    check("becoming visible loads the saved place and opens #week", t.has("#place", "Ottawa") and t.has("#wear", "Heavy coat") and not t.text("#fc-msg") and -5 <= top < 640, (top, t.text("#today")))
    t.p.evaluate("()=>{window.__vis='hidden'}")
    t.time(NOW + dt.timedelta(minutes=40)); m.feels = -20; m.calls.clear()
    t.p.reload(); t.p.wait_for_timeout(150)
    check("hidden reload with recent cache keeps last result and calls nothing", not m.calls and t.has("#wear", "Heavy coat, hat, gloves") and t.has("#age", "40 min") and not t.text("#fc-msg"), (m.calls, t.text("#today")))
    t.p.evaluate("()=>{window.__vis='visible';document.dispatchEvent(new Event('visibilitychange'))}")
    t.idle()
    check("becoming visible refreshes cached place", t.has("#wear", "base layer") and len(m.calls) > 0, (t.text("#wear"), len(m.calls)))
    t.close()


@journey
def service_failures(s):
    m = Mock(); m.plan["history"] = lambda r, q: r.fulfill(status=500, body="{}", headers={"access-control-allow-origin": "*"})
    t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("history down: forecast stays, card says why with Retry", t.has("#wear", "Heavy coat") and t.has("#hi-msg", "Past years") and t.p.locator("#hi-msg button").is_visible(), t.text("#years"))
    m.plan.clear(); hold = []; m.plan["history"] = lambda r, q: hold.append(r); m.calls.clear()
    for _ in range(5):
        t.p.evaluate("()=>{const b=document.querySelector('#hi-msg button');b&&b.click()}")
    t.p.wait_for_timeout(300)
    check("Retry tapped five times sends each year once", len({c[1] for c in m.calls}) == len(m.calls) == 5, len(m.calls)); t.close()

    m = Mock(); m.plan["history"] = lambda r, q: m.json(r, {}) if q["start_date"].startswith("2024") else m.json(r, m.history(q))
    t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("one missing year shows as missing, not zero", t.has("#years", "2024") and "no data" in t.text("#years").lower(), t.text("#years")); t.close()

    m = Mock(); m.plan["forecast"] = lambda r, q: m.json(r, dict(error=True), 429)
    t = Tab(s, m); t.add("Ottawa"); t.idle(); n = t.count("forecast"); t.p.click("#fc-msg button"); t.idle()
    check("429 says busy and pauses that service", t.has("#fc-msg", "busy") and t.count("forecast") == n == 1, (t.text("#fc-msg"), t.count("forecast"))); t.close()

    m = Mock(); m.plan["forecast"] = lambda r, q: r.fulfill(status=200, body="<html>", headers={"access-control-allow-origin": "*"})
    t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("an unreadable forecast is reported, not guessed", t.p.locator("#fc-msg button").is_visible() and not t.text("#wear") and "NaN" not in t.text("body"), t.text("#today")); t.close()

    def gaps(r, q):
        j = m.forecast(q)
        for k in ("snowfall_best_match", "uv_index_best_match", "wind_speed_10m_best_match"):
            j["hourly"][k] = [None] * len(j["hourly"][k])
        j["hourly"]["apparent_temperature_best_match"][2:5] = [None] * 3
        m.json(r, j)
    m = Mock(); m.plan["forecast"] = gaps; t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("missing values never read as numbers", t.has("#wear", "Heavy coat") and not re.search("NaN|null|undefined", t.text("body")) and not t.errors, (t.text("#today"), t.errors))
    check("missing values are named, not shown as none", "Rain or snow, wind chill and UV could not be checked" in t.text("#notes") and "No rain or snow" not in t.text("#hours") and "could not be checked" in t.text("#share"), (t.text("#notes"), t.text("#share"))); t.close()


@journey
def ensembles(s):
    m = Mock(); m.plan["ensemble"] = lambda r, q: r.fulfill(status=500, body="{}", headers={"access-control-allow-origin": "*"})
    t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("no ensembles: model range without a certainty word", t.has("#week", "range across models") and not "".join(t.p.locator("#week .w").all_inner_texts()).strip(), t.text("#week"))
    check("no ensembles: amounts without a share", "% of forecasts" not in t.text("#hours") and "1 cm" in t.text("#hours"), t.text("#hours"))
    n = t.count("models"); t.p.locator("#week summary").first.click(); t.idle(); check("the model request is never sent twice", n == t.count("models") == 1, t.count("models")); t.close()
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle(); m.plan["ensemble"] = lambda r, q: r.abort()
    t.back(NOW + dt.timedelta(hours=3, minutes=5))
    check("fresh forecast never sits beside old certainty", t.has("#wear", "Heavy coat") and t.has("#week", "range across models"), t.text("#week")); t.close()


@journey
def evening_and_midnight(s):
    m = Mock(); start = NOW.replace(hour=22, minute=30); t = Tab(s, m, now=start); t.add("Ottawa"); t.idle()
    for k in ("forecast", "ensemble", "ca"):
        m.plan[k] = lambda r, q: r.abort()
    t.back(start + dt.timedelta(minutes=40))
    check("a result from 17:30 shown at 18:10 switches to tonight and tomorrow", t.has("#wear", "Tonight") and t.has("#wear", "Tomorrow") and "70% of forecasts" in t.text("#hours"), (t.text("#wear"), t.text("#hours")))
    m.plan.clear(); late = NOW.replace(hour=4, minute=50) + dt.timedelta(days=1); t.back(late)
    for k in ("forecast", "ensemble", "ca"):
        m.plan[k] = lambda r, q: r.abort()
    t.back(late + dt.timedelta(minutes=30))
    check("after midnight: says From 06:00, drops yesterday's comparison and starts the list tomorrow", t.has("#wear", "From 06:00") and not t.text("#usual") and t.text("#week").lstrip().split("\n")[1].startswith("Sat"), (t.text("#wear"), t.text("#usual"), t.text("#week")[:60])); t.close()


@journey
def place_clock(s):
    m = Mock(); t = Tab(s, m); t.add("Tokyo"); t.idle()   # Friday 00:00 in Tokyo, Thursday 10:00 on the phone
    check("the place's day is used, not the phone's", t.has("#place", "Tokyo") and "00:00" in t.text("#today") and "Sat" in t.text("#week")[:30], t.text("#week")[:60])
    check("uncovered place says what warnings cover, with the world link", t.has("#alerts", "Warnings here cover Canada, the US, Germany, Norway and Hong Kong only") and t.p.locator("#alerts a[href='https://severeweather.wmo.int/']").count() == 1 and not t.count("ca") and not t.count("us"), t.text("#alerts")); t.close()


@journey
def late_answer(s):
    m = Mock(); hold = []; m.plan["forecast"] = lambda r, q: hold.append((r, q)); t = Tab(s, m); t.add("Ottawa"); t.p.wait_for_timeout(150)
    m.plan.clear(); m.feels = 12; t.add("Lima"); t.idle(); m.feels = -20; r, q = hold[0]; m.json(r, m.forecast(q)); t.p.wait_for_timeout(300)
    check("a late answer never shows under another place", t.has("#place", "Lima") and "Long sleeves" in t.text("#wear"), t.text("#today")); t.close()


@journey
def air_and_lines(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("air quality from the nearest Canadian station", t.has("#air", "low health risk (AQHI 2, Ottawa Downtown)") and not t.count("air"), (t.text("#air"), [c[0] for c in m.calls]))
    check("snow that starts soon is said", "Snow" in t.text("#ahead"), t.text("#ahead"))
    t.p.locator("#week summary").first.click(); check("a day says what yesterday's forecast said", t.has("#week", "Yesterday's forecast for this day: high -9"), t.text("#week details[open]"))
    t.add("Tokyo"); t.idle(); check("elsewhere the air quality is a named model estimate", t.has("#air", "European index 25, model estimate"), t.text("#air")); t.close()
    m = Mock(); t = Tab(s, m, geolocation=dict(latitude=45.41117, longitude=-75.69812), permissions=["geolocation"]); t.p.click("#locate"); t.has("#place", "My location"); t.idle()
    check("a Canadian phone location uses the station too", t.has("#air", "Ottawa Downtown"), (t.text("#air"), [c[0] for c in m.calls])); t.close()
    m = Mock(); m.plan["air"] = m.plan["previous"] = lambda r, q: r.abort(); t = Tab(s, m); t.add("Tokyo"); t.idle()
    check("no air quality answer leaves no line and keeps the forecast", not t.text("#air") and t.has("#wear", "Heavy coat"), t.text("#today")); t.close()


@journey
def germany_and_norway(s):
    alert = dict(alert_id=1, status="actual", event_en="storm", headline_en="Storm warning", description_en="Gusts", instruction_en="Stay in", severity="severe", expires=iso(NOW + dt.timedelta(hours=6)))
    m = Mock(); m.plan["de"] = lambda r, q: m.json(r, dict(location=dict(name="Berlin Mitte"), alerts=[alert])); t = Tab(s, m); t.add("Berlin"); t.idle()
    check("German warning with its source and link", t.has("#alerts", "Storm") and t.has("#alerts", "until") and not t.count("ca") and not t.count("us"), t.text("#alerts"))
    t.p.locator("#alerts summary").first.click(); check("says who issued it", t.has("#alerts", "Issued by Deutscher Wetterdienst") and t.p.locator("#alerts a[href^='https://www.dwd.de/']").count() == 1, t.text("#alerts")); t.close()
    later = dict(alert, onset=iso(NOW + dt.timedelta(hours=3)))
    m = Mock(); m.plan["de"] = lambda r, q: m.json(r, dict(location=dict(name="Berlin Mitte"), alerts=[later])); t = Tab(s, m); t.add("Berlin"); t.idle()
    check("a warning not yet in force says when it starts", t.has("#alerts summary", "from ") and t.has("#alerts summary", "until "), t.text("#alerts")); t.close()
    m = Mock(); m.plan["de"] = lambda r, q: m.json(r, dict(title="404 Not Found"), 404); t = Tab(s, m); t.add("Berlin"); t.idle()
    check("no German coverage is never shown as no warnings", t.has("#alerts", "Could not check German warnings") and "No official warnings" not in t.text("#alerts"), t.text("#alerts")); t.close()
    feature = dict(properties=dict(id="n1", status="Actual", type="Alert", riskMatrixColor="Orange", eventAwarenessName="Gale", area="Oslofjord", description="Strong wind", severity="Severe"), when=dict(interval=[iso(NOW), iso(NOW + dt.timedelta(hours=6))]))
    m = Mock(); m.plan["no"] = lambda r, q: m.json(r, dict(features=[feature])); t = Tab(s, m); t.add("Oslo"); t.idle()
    check("Norwegian warning with its colour", t.has("#alerts", "Gale") and t.p.locator("#alerts details.orange .lvl").count() == 1, t.text("#alerts"))
    t.p.locator("#alerts summary").first.click(); check("says MET Norway", t.has("#alerts", "Issued by MET Norway") and t.p.locator("#alerts a[href^='https://www.yr.no/']").count() == 1, t.text("#alerts")); t.close()


@journey
def copy_past_and_log(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle()
    t.p.evaluate("()=>{navigator.clipboard.writeText=x=>{window.copied=x;return Promise.resolve()}}"); t.p.click("#copy")
    copied = t.p.evaluate("()=>window.copied||''")
    check("copy gives today in words without the place", "high -3" in copied and "Ottawa" not in copied and t.has("#copy-msg", "Copied"), (copied, t.text("#copy-msg")))
    m.calls.clear(); t.p.fill("#past", "2001-07-04"); t.p.press("#past", "Tab")   # where a date box is a plain text box (desktop WebKit), leaving it sends the value
    check("a past date is one request and says it is an estimate", t.has("#past-out", "high 21") and t.has("#past-out", "weather archive") and t.count("past") == 1 == len(m.calls), (t.text("#past-out"), [c[0] for c in m.calls]))
    with t.p.expect_download() as d:
        t.p.click("#log")
    rows = pathlib.Path(d.value.path()).read_text(encoding="utf-8").splitlines()
    check("forecast log downloads as CSV", rows[0] == "date,high_c,low_c,rain_mm,snow_cm" and rows[1].startswith("2026-01-15,-3,-9"), rows)
    t.add("Lima"); t.idle(); check("the copy message does not follow to another place", not t.text("#copy-msg"), t.text("#copy-msg"))
    before = t.saved()["log"]
    backup = dict(app="drizzlediva-weather", schema=1, places=[x for x in t.saved()["places"] if x["name"] == "Lima"], units="c", warmth=0); backup["activeId"] = backup["places"][0]["id"]
    t.p.set_input_files("#restore", dict(name="b.json", mimeType="application/json", buffer=json.dumps(backup).encode())); t.until("k=>JSON.parse(localStorage.getItem(k)).places.length===1", KEY)
    t.p.click("#bk-msg button"); t.until("k=>JSON.parse(localStorage.getItem(k)).places.length===2", KEY)
    check("undoing a restore brings the forecast logs back", all(k in t.saved()["log"] for k in before), (list(before), list(t.saved()["log"]))); t.close()


@journey
def week_and_links(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle()
    w = t.text("#week"); check("each day has a word and the share", len(re.findall(r"\b(?:fairly sure|unsure|sure)\b", w)) == 7 and "Snow: 70% of forecasts" in w, w)
    t.p.locator("#week summary").nth(5).focus(); t.p.keyboard.press("Enter"); t.idle()
    check("a day opens by keyboard and counts only models with data", t.has("#week details[open]", "4 of 5 models have data"), t.text("#week details[open]"))
    check("focus stays on the opened day after models arrive", t.p.evaluate("()=>document.activeElement.closest('details')===document.querySelector('#week details[open]')"))
    t.p.locator("#week details[open]").scroll_into_view_if_needed(); s.shot(t, "week")
    check("chart has a text equivalent", t.text("#hours-text") == "Feels like -12\u00b0 all day. Snow 12:00 to 14:00.", t.text("#hours-text"))
    for h in ("week", "years", "today"):
        u = Tab(s, m, ctx=t.ctx, url="#" + h); u.idle(); u.p.wait_for_timeout(150)
        top = u.p.evaluate("h=>document.getElementById(h).getBoundingClientRect().top", h)
        check("#%s opens on that part" % h, -5 <= top < 640, top); u.p.close()
    u = Tab(s, m, ctx=t.ctx, url="#nothing"); u.idle(); check("an unknown link opens the top", u.p.evaluate("()=>scrollY") == 0); t.close()


@journey
def places(s):
    m = Mock(); t = Tab(s, m)
    for n in ("Ottawa", "Lima", "Oslo"):
        t.add(n); t.idle()
    t.p.click("#place"); t.p.locator("#saved button.go", has_text="Ottawa").click(); check("switching places", t.has("#place", "Ottawa"))
    t.p.click("#place"); t.p.locator("#saved li", has_text="Lima").locator("button.del").click()
    check("deleting offers undo", "Lima" not in t.text("#saved") and t.has("#undo", "Removed Lima"), t.text("#saved"))
    t.p.click("#undo button"); check("undo restores the place", t.has("#saved", "Lima") and len(t.saved()["places"]) == 3)
    t.p.keyboard.press("Escape"); m.calls.clear()
    t.p.locator("#units-f").check(); check("switching units changes the text and calls nothing", t.has("#now", "27\u00b0") and t.has("#usual", "7 colder") and not m.calls, t.text("#now"))
    m.plan["forecast"] = lambda r, q: (lambda j: (j["hourly"].update(snowfall_best_match=[0, 0, .1] + [0] * (len(j["hourly"]["time"]) - 3)), m.json(r, j)))(m.forecast(q)); t.p.evaluate("k=>{const s=JSON.parse(localStorage.getItem(k));s.cache={};localStorage.setItem(k,JSON.stringify(s))}", KEY); t.p.reload(); t.idle()
    check("a trace is not shown as zero", t.has("#share", "a trace of snow"), t.text("#share")); m.plan.clear()
    t.p.locator("#units-c").check(); t.p.locator("#warm--1").check(); check("I run cold shifts the clothing", t.has("#wear", "Heavy coat, hat, gloves"), t.text("#wear"))
    t.p.reload(); t.idle(); check("settings survive a reload", t.p.locator("#warm--1").is_checked() and t.p.locator("#units-c").is_checked()); t.close()
    t = Tab(s, Mock(), locale="en-US"); t.add("Buffalo"); t.idle(); check("US English starts in Fahrenheit", t.has("#now", "27\u00b0"), t.text("#now")); check("a place on the phone's own clock is not called away", "there" not in t.text("#age"), t.text("#age")); t.close()
    m = Mock(); m.plan["search"] = lambda r, q: m.json(r, dict(results=[dict(PLACES["Oslo"], id=100 + i, name="Oslo %d" % i) for i in range(8)]) if q["name"] == "Oslo" else m.search(q))
    t = Tab(s, m); t.add("Oslo"); t.idle(); m.plan["forecast"] = m.plan["ensemble"] = m.plan["history"] = lambda r, q: r.abort()
    for i in range(1, 8):
        t.p.click("#place"); t.p.fill("#q", "Oslo"); t.p.press("#q", "Enter"); t.p.locator("#results button").nth(i).click(); t.p.wait_for_timeout(60)
    t.add("Lima")
    check("a ninth place is refused with a reason", t.has("#find-msg", "8 places") and len(t.saved()["places"]) == 8, t.text("#find-msg")); t.close()


@journey
def location(s):
    m = Mock(); t = Tab(s, m, geolocation=dict(latitude=45.41117, longitude=-75.69812), permissions=["geolocation"])
    check("location is not asked for on opening", not m.calls); t.p.click("#locate"); t.has("#place", "My location"); t.idle()
    check("location is rounded before sending", t.has("#place", "My location") and any("latitude=45.41&longitude=-75.7&" in c[1] for c in m.calls) and "45.411" not in str(m.calls), m.calls[:1])
    check("a phone location asks both warning services", t.count("ca") == t.count("us") == 1 and len(m.calls) <= 13, [c[0] for c in m.calls]); t.close()
    m = Mock(); m.plan["forecast"] = m.plan["ensemble"] = lambda r, q: r.abort(); m.plan["ca"] = lambda r, q: m.json(r, dict(features=[])); m.plan["us"] = lambda r, q: m.json(r, dict(title="Bad Request", detail="Parameter \"point\" is invalid: out of bounds"), 400)
    t = Tab(s, m, geolocation=dict(latitude=45.41117, longitude=-75.69812), permissions=["geolocation"]); t.p.click("#locate"); t.has("#place", "My location"); t.idle()
    check("phone location without a forecast: covered, and times in the phone's zone", t.has("#alerts", "No official warnings here. Checked 10:00"), t.text("#alerts")); t.close()
    t = Tab(s, Mock()); t.p.evaluate("()=>{navigator.geolocation.getCurrentPosition=(ok,no)=>no({code:1})}")  # Firefox automation never answers the prompt
    t.p.click("#locate"); check("a refusal falls back to search", t.has("#find-msg", "Search") and t.p.locator("#q").is_visible(), t.text("#find-msg")); t.close()


@journey
def warnings(s):
    def ca(*a):
        m = Mock(); m.plan["ca"] = lambda r, q: m.json(r, dict(features=list(a))); t = Tab(s, m); t.add("Ottawa"); t.idle(); return m, t
    m, t = ca(ca_alert())
    box = t.p.locator("#alerts details").first; box.locator("summary").click()
    check("Canadian warning: name, area, agency, unchanged text, official link, credit", all(x in t.text("#alerts") for x in ("Snowfall warning", "Ottawa North", "Environment and Climate Change Canada", "First line.\n<script>window.pwned=2</script>", "Data Source")) and t.p.locator("#alerts a[href='https://weather.gc.ca/index_e.html']").count() == 1, t.text("#alerts"))
    check("warning sits above the clothing", t.p.evaluate("()=>document.querySelector('#alerts').getBoundingClientRect().top<document.querySelector('#wear').getBoundingClientRect().top"))
    check("Canadian warning without a colour shows none", not t.p.locator("#alerts .lvl").count())
    for c in ("yellow", "orange", "red"):
        m2, t2 = ca(ca_alert(risk_colour_en=c)); chip = t2.p.locator("#alerts summary .lvl")
        check("Canadian %s warning says its colour in words and on the band" % c, chip.count() == 1 and chip.inner_text() == c.capitalize() and t2.p.locator("#alerts details.%s" % c).count() == 1, t2.text("#alerts")); t2.close()
    m.plan["ca"] = lambda r, q: r.abort(); t.back(NOW + dt.timedelta(hours=2)); check("message expired, event live: still shown with its check time", t.has("#alerts", "Snowfall warning") and t.has("#alerts", "may have changed") and t.has("#alerts", "Checked 10:00"), t.text("#alerts"))
    m.plan["forecast"] = m.plan["ca"]; t.back(NOW + dt.timedelta(hours=5)); check("a live warning outlasts an old forecast", t.has("#alerts", "Snowfall warning") and not t.text("#wear"), t.text("#today"))
    t.back(NOW + dt.timedelta(hours=6, minutes=1)); check("event over: gone, and not called all clear", "Snowfall warning" not in t.text("#alerts") and t.has("#alerts", "Could not check warnings"), t.text("#alerts")); t.close()
    for status, shown in (("ended", False), ("changed_from", True), ("mystery", True)):
        m, t = ca(ca_alert(status_en=status)); check("Canadian status %s %s" % (status, "shown" if shown else "hidden"), ("Snowfall warning" in t.text("#alerts")) == shown, t.text("#alerts")); t.close()
    for label, a, shown in (("live", {}, True), ("replaced", dict(vtec="UPG"), False), ("test message", dict(status="Test"), False)):
        m = Mock(); m.plan["us"] = lambda r, q, a=a: m.json(r, dict(features=[us_alert(**dict(a))])); t = Tab(s, m); t.add("Buffalo"); t.idle()
        if shown:
            t.p.locator("#alerts summary").first.click()
        ok = ("Winter Storm Warning" in t.text("#alerts")) == shown and (not shown or all(x in t.text("#alerts") for x in ("Issued by NWS Buffalo NY", "Northern Erie", "WHAT...\nSnow", "Stay in")))
        check("US warning: " + label, ok and t.count("us") == 1 and not t.count("ca"), t.text("#alerts")); t.close()
    m = Mock(); m.plan["ca"] = lambda r, q: r.fulfill(status=500, body="{}", headers={"access-control-allow-origin": "*"}); t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("failed feed says so, with a link and Retry", t.has("#alerts", "Could not check warnings") and t.p.locator("#alerts button").count() == 1 and t.p.locator("#alerts a").count() == 1, t.text("#alerts")); t.close()
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle(); check("none says none, with the check time", t.has("#alerts", "No official warnings") and t.has("#alerts", "10:00"), t.text("#alerts")); t.close()


@journey
def two_tabs(s):
    m = Mock(); a = Tab(s, m); a.add("Ottawa"); a.idle(); b = Tab(s, m, ctx=a.ctx); b.idle()
    a.add("Oslo"); a.idle(); b.add("Lima"); b.idle(); names = [p["name"] for p in a.saved()["places"]]
    check("two tabs: both additions are kept", names == ["Ottawa", "Oslo", "Lima"], names)
    a.p.evaluate("k=>localStorage.removeItem(k)", KEY); hold = m.calls.clear(); b.back(NOW + dt.timedelta(minutes=20))
    check("a tab that refreshes after a reset revives nothing", not (b.saved() or {}).get("places"), b.saved())
    b.add("Oslo"); b.idle(); hold = []; b.time(NOW + dt.timedelta(minutes=60)); m.plan["forecast"] = lambda r, q: hold.append((r, q)); b.p.click("#refresh"); b.p.wait_for_timeout(150)
    a.p.evaluate("k=>localStorage.removeItem(k)", KEY); r, q = hold[0]; m.json(r, m.forecast(q)); b.idle(); m.plan.clear()
    check("a reset during another tab's refresh revives nothing", not (b.saved() or {}).get("places"), b.saved())
    check("that tab returns to first run", b.p.locator("#q").is_visible() and not b.p.locator("#today").is_visible()); a.close()


@journey
def moved_in_another_tab(s):
    m = Mock(); geo = dict(latitude=45.41117, longitude=-75.69812); a = Tab(s, m, geolocation=geo, permissions=["geolocation"]); a.p.click("#locate"); a.has("#place", "My location"); a.idle()
    b = Tab(s, m, ctx=a.ctx); b.idle(); a.ctx.set_geolocation(dict(latitude=-12.04, longitude=-77.03)); m.feels = 12; m.calls.clear(); b.p.click("#place"); b.p.click("#locate")
    check("moving in one tab replaces the old spot's weather in the other", a.has("#wear", "Long sleeves") and b.has("#wear", "Long sleeves"), (a.text("#wear"), b.text("#wear"))); a.close()


@journey
def refresh_button(s):
    m = Mock(); m.plan["ca"] = lambda r, q: m.json(r, dict(features=[])); t = Tab(s, m); t.add("Ottawa"); t.idle()
    asked = []; t.p.on("request", lambda r: asked.append(r.url) if "api.open-meteo.com/v1/forecast" in r.url or "weather-alerts" in r.url else None)
    def tap(seconds):
        asked.clear(); t.time(NOW + dt.timedelta(seconds=seconds)); t.p.click("#refresh"); t.p.wait_for_timeout(300); t.idle()
        return [u for u in asked if "current=" in u], [u for u in asked if "weather-alerts" in u]
    fc, al = tap(50); check("Refresh within a minute asks for nothing again", not fc and not al, asked)
    fc, al = tap(61); check("Refresh after a minute fetches weather and warnings again", len(fc) == 1 and len(al) == 1, asked); t.close()


@journey
def minute_redraw(s):
    m = Mock(); m.plan["ca"] = lambda r, q: m.json(r, dict(features=[ca_alert()])); m.plan["history"] = lambda r, q: r.abort(); t = Tab(s, m); t.add("Ottawa"); t.idle()
    t.p.evaluate("()=>{window.n=0;const o=new MutationObserver(l=>{window.n+=l.length});for(const q of ['#wear','#hi-msg','#alerts','#now','#notes'])o.observe(document.querySelector(q),{childList:true,subtree:true,characterData:true})}")
    t.p.locator("#hi-msg button").focus(); t.back(NOW + dt.timedelta(minutes=1)); t.back(NOW + dt.timedelta(minutes=2))
    check("a redraw with nothing new touches nothing a screen reader announces", t.p.evaluate("()=>window.n") == 0 and t.has("#age", "2 min ago"), t.p.evaluate("()=>window.n"))
    check("focus stays on Retry", t.p.evaluate("()=>!!document.activeElement.closest('#hi-msg')"), t.p.evaluate("()=>document.activeElement.tagName"))
    t.p.locator("#alerts summary").click(); t.p.locator("#alerts details a").focus(); t.back(NOW + dt.timedelta(minutes=3)); check("focus stays on a link inside an open warning", t.p.evaluate("()=>!!document.activeElement.closest('#alerts details[open]')"))
    m.plan.clear(); t.p.click("#hi-msg button"); check("Retry still works after redraws", t.has("#years", "2025"), t.text("#years")); t.close()


@journey
def reset_button(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle(); t.p.click("#factory-reset"); t.p.locator("dialog.omn-factory-reset input").first.fill("DELETE"); t.p.locator("dialog.omn-factory-reset button.danger").click()
    check("Reset app data empties this app", t.until("k=>!localStorage.getItem(k)&&!!document.querySelector('#q')&&document.querySelector('#q').getClientRects().length>0", KEY), t.saved()); t.close()


@journey
def backup(s):
    m = Mock(); t = Tab(s, m)
    for n in ("Ottawa", "Oslo"):
        t.add(n); t.idle()
    t.p.locator("#warm-1").check(); before = t.saved()
    with t.p.expect_download() as d:
        t.p.click("#export")
    data = pathlib.Path(d.value.path()).read_bytes(); check("backup holds places, settings and the log, no forecasts", b"Oslo" in data and b"cache" not in data)
    t.p.evaluate("k=>localStorage.removeItem(k)", KEY); t.p.reload(); check("after a reset the page is empty", t.p.locator("#q").is_visible())
    up_ = lambda b: t.p.set_input_files("#restore", dict(name="b.json", mimeType="application/json", buffer=b))
    up_(b"{broken"); check("a damaged backup is refused and changes nothing", t.has("#bk-msg", "Nothing was changed") and not t.saved(), t.text("#bk-msg"))
    up_(data); t.until("k=>!!localStorage.getItem(k)", KEY); t.idle(); after = t.saved(); check("restore gives identical places and settings", all(before[k] == after[k] for k in ("places", "activeId", "units", "warmth")), after)
    check("restored place loads", t.has("#place", "Oslo") and t.has("#wear", "coat")); t.close()


@journey
def demo(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle(); m.calls.clear(); before = t.p.evaluate("k=>localStorage.getItem(k)", KEY)
    t.p.click("#omnDemoEntry"); check("demo opens with a tour", t.until("()=>!!document.querySelector('#omnDemoTour[open]')"))
    steps = 0
    while t.p.evaluate("()=>!!document.querySelector('#omnDemoTour[open]')") and steps < 12:
        t.p.locator("#omnDemoTour button").last.click(); steps += 1
    check("tour reaches its end and leaves nothing outlined", 4 <= steps < 12 and not t.p.locator(".omn-demo-focus").count(), (steps, t.p.locator(".omn-demo-focus").count()))
    check("demo shows every card, labelled as an example", all(t.text(x) for x in ("#now", "#wear", "#hours", "#week", "#years", "#alerts")) and "Example" in t.text("#place"), t.text("#today")); s.shot(t, "demo", full=True)
    t.p.locator("#week summary").first.click(); t.p.click("#refresh"); t.p.click("#place"); t.p.fill("#q", "Oslo"); t.p.press("#q", "Enter"); t.p.wait_for_timeout(200); t.p.click("#places [data-close]")
    check("demo makes no requests", not m.calls, m.calls); t.p.click("#omnExitDemo")
    check("leaving the demo returns the real place, unchanged", t.has("#place", "Ottawa") and t.p.evaluate("k=>localStorage.getItem(k)", KEY) == before, (t.text("#place"), t.saved() == json.loads(before), [c[0] for c in m.calls]))
    check("demo data is wiped", t.p.evaluate("()=>Object.keys(localStorage).filter(k=>k.startsWith('omn.demo')).length") == 0); t.close()
    t = Tab(s, Mock()); t.p.click("#try-demo"); check("first run can start the demo", t.until("()=>!!document.querySelector('#omnDemoTour[open]')")); t.close()


@journey
def iphone_note(s):
    ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
    t = Tab(s, Mock(), user_agent=ua); t.add("Ottawa"); t.idle(); check("Safari is told about the seven-day rule", t.has("#keep", "7 days"), t.text("#keep")); t.close()
    t = Tab(s, Mock(), user_agent=ua); t.p.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})"); t.p.reload(); t.add("Ottawa"); t.idle(); check("nor is the installed app", not t.text("#keep")); t.close()
    t = Tab(s, Mock()); t.add("Ottawa"); t.idle(); check("other browsers are not", not t.text("#keep")); t.close()


@journey
def hostile_and_storage(s):
    m = Mock(); m.plan["ca"] = lambda r, q: m.json(r, dict(features=[ca_alert()])); t = Tab(s, m); t.add("Hostile"); t.idle(); t.add("Ottawa"); t.idle(); t.p.click("#place"); t.p.wait_for_timeout(100)
    check("hostile names and warnings stay text", t.p.evaluate("()=>window.pwned") is None and "<img" in t.text("#saved") and not t.p.locator("#saved img").count()); t.close()
    t = Tab(s, Mock()); t.p.evaluate("()=>{try{const b='x'.repeat(1e5);for(let i=0;i<99;i++)localStorage.setItem('fill'+i,b)}catch(e){}try{const b='x'.repeat(5e3);for(let i=0;i<99;i++)localStorage.setItem('fil'+i,b)}catch(e){}}")
    t.add("Ottawa"); t.idle(); check("full storage keeps the place and drops only forecasts", t.has("#wear", "Heavy coat") and [p["name"] for p in (t.saved() or {}).get("places", [])] == ["Ottawa"] and not t.errors, (t.saved(), t.errors)); t.close()
    m = Mock(); t = Tab(s, m); t.p.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('no','SecurityError')}})"); t.p.reload()
    t.add("Ottawa"); t.idle(); check("blocked storage still works for this visit and says so", t.has("#wear", "Heavy coat") and t.has("#store-msg", "not saving"), (t.text("#store-msg"), t.errors[:2])); t.close()
    for bad in ("{", '{"schema":1,"places":[{"id":"g1","name":"Ottawa","cc":"CA","lat":45.41,"lon":-75.7,"tz":"America/Toronto"}],"activeId":"g1","units":"c","warmth":0,"cache":{"g1":{"fc":{"taken":%d,"d":{"hours":5}},"al":7,"hi":[]}}}' % int(NOW.timestamp() * 1000)):
        t = Tab(s, Mock()); t.p.evaluate("([k,v])=>localStorage.setItem(k,v)", [KEY, bad]); t.p.reload(); t.idle()
        check("damaged saved data is survived", not t.errors and (t.p.locator("#q").is_visible() or t.has("#wear", "Heavy coat")), t.errors); t.close()


@journey
def layout_and_access(s):
    from check_axe_hub import load_axe
    axe = load_axe(); m = Mock(); m.plan["ca"] = lambda r, q: m.json(r, dict(features=[ca_alert()])); m.plan["history"] = lambda r, q: r.fulfill(status=500, body="{}", headers={"access-control-allow-origin": "*"})
    for look, scheme in (("paper", "light"), ("charcoal", "dark")):
        t = Tab(s, m, color_scheme=scheme, viewport=dict(width=320, height=640), bypass_csp=True); t.add("Ottawa"); t.idle(); t.p.locator("#week summary").first.click(); t.idle()
        check("%s: no sideways scroll at 320" % look, t.p.evaluate("()=>document.documentElement.scrollWidth<=320"), t.p.evaluate("()=>[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>321).slice(0,5).map(e=>e.tagName+'#'+e.id+'.'+e.className)"))
        small = t.p.evaluate("""()=>[...document.querySelectorAll('button,summary,select,input:not([type=radio]):not([type=file]),label.opt')].filter(e=>e.getClientRects().length&&!e.closest('.vh')).map(e=>[e.id||e.className||e.textContent.slice(0,20),Math.round(e.getBoundingClientRect().width),Math.round(e.getBoundingClientRect().height)]).filter(x=>x[2]<44||x[1]<44)""")
        check("%s: controls are at least 44 px" % look, not small, small); t.p.evaluate(axe)
        for opened in (False, True):
            if opened:
                t.p.click("#place")
            v = t.p.evaluate("async()=>(await axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']})).violations.map(v=>[v.id,v.nodes.slice(0,3).map(n=>n.target.join(' ')+' '+(n.any[0]||{}).message)])")
            check("%s: axe finds nothing%s" % (look, ", places open" if opened else ""), not v, v)
        t.close()
    t = Tab(s, Mock()); csp = t.p.evaluate("()=>document.querySelector('meta[http-equiv]').content"); hosts = re.search(r"connect-src ([^;]*)", csp).group(1).split()
    want = {"https://" + h for h in ("api.open-meteo.com", "ensemble-api.open-meteo.com", "archive-api.open-meteo.com", "geocoding-api.open-meteo.com", "api.weather.gc.ca", "api.weather.gov",
                                  "air-quality-api.open-meteo.com", "previous-runs-api.open-meteo.com", "api.brightsky.dev", "api.met.no", "data.weather.gov.hk",
                                  "nominatim.openstreetmap.org", "overpass-api.de", "en.wikipedia.org", "query.wikidata.org", "date.nager.at", "api.frankfurter.dev", "earthquake.usgs.gov", "eonet.gsfc.nasa.gov", "services.swpc.noaa.gov", "ll.thespacedevs.com", "api.wikimedia.org", "api.wheretheiss.at")}
    check("policy allows the named services and this site, nothing else", set(hosts) - {"'self'"} == want and "unsafe" not in csp.replace("'unsafe-hashes'", ""), csp[:900])
    t.p.click("#help"); h = t.text("#help-box"); need = ("90 days", "CC BY 4.0", "GeoNames", "ECMWF", "Data Source: Environment and Climate Change Canada", "National Weather Service", "MIT", "values are combined", "Canada's official", "Deutscher Wetterdienst", "MET Norway", "CAMS")
    check("Help covers logs, credits and scales", all(x in h for x in need), [x for x in need if x not in h]); t.close()


def pairwise(axes):
    """Greedy set of rows in which every pair of values from two axes appears at least once."""
    names = list(axes); rows = []
    left = {(a, x, b, y) for a, b in itertools.combinations(names, 2) for x in axes[a] for y in axes[b]}
    every = [dict(zip(names, v)) for v in itertools.product(*axes.values())]
    covers = lambda r: {(a, r[a], b, r[b]) for a, b in itertools.combinations(names, 2)}
    while left:
        best = max(every, key=lambda r: len(covers(r) & left)); rows.append(best); left -= covers(best)
    return rows


def combination(s, c, warn=False):
    m = Mock(); m.plan.update(ca=lambda r, q: m.json(r, dict(features=[ca_alert(event_end_datetime=iso(m.now + dt.timedelta(hours=9)))])), us=lambda r, q: m.json(r, dict(features=[us_alert(ends=iso(m.now + dt.timedelta(hours=9)))]))) if warn else None
    down = lambda r, q: r.fulfill(status=500, body="{}", headers={"access-control-allow-origin": "*"})
    if c["data"] == "partial":
        m.plan.update(history=down, ensemble=down, models=down)
    z = ZoneInfo(PLACES[c["place"]]["timezone"]); start = dt.datetime(2026, 1, 15, 10 if c["time"] == "day" else 19, 0, 30, tzinfo=z).astimezone(dt.timezone.utc)
    t = Tab(s, m, now=start, color_scheme=c["look"], viewport=dict(width=320, height=640)); t.add(c["place"]); t.has("#place", c["place"]); t.idle()
    t.p.locator("#units-" + c["units"]).check(); t.p.locator("#warm-%d" % c["warmth"]).check()
    if c["data"] in ("aged", "old"):
        m.plan.update({k: (lambda r, q: r.abort()) for k in ("forecast", "ensemble", "models", "history", "ca", "us")})
        t.back(start + dt.timedelta(hours=2 if c["data"] == "aged" else 3, minutes=5))
    wear, page, bad = t.text("#wear"), t.text("body"), []
    if c["data"] == "old":
        bad += ["advice from old data"] if wear or t.text("#notes") or t.text("#now") or "Needs a connection" not in page else []
    else:
        bad += ["no advice"] if "coat" not in wear.lower() else []
        bad += ["wrong window"] if ("Tonight" in wear) != (c["time"] == "evening") else []
        bad += ["wrong unit"] if ("27\u00b0" if c["units"] == "f" else "-3\u00b0") not in t.text("#now") else []
    bad += ["unreadable value"] if re.search("NaN|null|undefined|Infinity", page) else []
    bad += ["sideways scroll"] if t.p.evaluate("()=>document.documentElement.scrollWidth>320") else []
    alerts = t.text("#alerts")
    bad += ["warning lost"] if warn and not re.search("snowfall warning|winter storm warning", alerts, re.I) else []
    bad += ["false all clear"] if c["data"] in ("aged", "old") and c["place"] != "Tokyo" and "No official warnings" in alerts else []
    bad += t.errors; t.close(); return bad


BAD = "<img src=x onerror=window.pwned=3>"


def around_answer(url):
    h, q = url.hostname, up.unquote_plus(url.query)
    if h == "nominatim.openstreetmap.org":
        return {"address": {"suburb": "Centretown", "city": "Ottawa", "state": "Ontario", "ISO3166-2-lvl4": "CA-ON", "country": "Canada", "country_code": "ca"}}
    if h == "overpass-api.de":
        return {"elements": [{"type": "node", "id": 1, "lat": 45.412, "lon": -75.699, "tags": {"amenity": "hospital", "name": BAD}}]}
    if h == "en.wikipedia.org":
        return {"query": {"geosearch": [{"pageid": 7, "title": "Parliament Hill", "dist": 450.0}]}}
    if h == "query.wikidata.org":
        if "P238" in q:
            return {"results": {"bindings": [{"l": {"value": "Ottawa Airport"}, "iata": {"value": "YOW"}, "d": {"value": "10.4"}}]}}
        return {"results": {"bindings": [{"cap": {"value": "Ottawa"}, "code": {"value": "CAD"}, "pop": {"value": "41000000"}}]}}
    if h == "date.nager.at":
        return [{"date": "2026-02-16", "name": "Family Day", "global": False, "counties": ["CA-ON"]}]
    if h == "api.frankfurter.dev":
        return {"base": "USD", "date": "2026-01-14", "rates": {"CAD": 1.39}}
    if h == "earthquake.usgs.gov":
        return {"features": [{"properties": {"mag": 5.2, "place": BAD, "time": 1768400000000, "url": "javascript:window.pwned=4"}, "geometry": {"coordinates": [142, 38, 10]}}]}
    if h == "eonet.gsfc.nasa.gov":
        return {"events": [{"title": "Test Fire", "categories": [{"title": "Wildfires"}], "sources": [{"url": "https://example.org/fire"}], "geometry": [{"coordinates": [-120, 40]}]}]}
    if h == "services.swpc.noaa.gov":
        return [{"time_tag": "2026-01-15T12:00:00", "Kp": 6.0}]
    if h == "ll.thespacedevs.com":
        return {"results": [{"name": "Test Rocket", "net": "2026-02-01T10:00:00Z", "status": {"abbrev": "Go"}}]}
    if h == "api.wikimedia.org":
        return {"news": [{"story": "A <b>headline</b> happened."}]}
    if h == "api.wheretheiss.at":
        return {"latitude": 10.0, "longitude": 20.0}


class AroundMock(Mock):
    def __init__(self):
        super().__init__(); self.around, self.down = [], set()

    def handle(self, route):
        url = up.urlsplit(route.request.url)
        if url.hostname == "127.0.0.1":
            return route.continue_()
        body = around_answer(url)
        if body is None:
            return super().handle(route)
        self.around.append(url.hostname)
        if url.hostname in self.down:
            return route.fulfill(status=500, body="{}", headers={"access-control-allow-origin": "*"})
        self.json(route, body)


@journey
def other_views(s):
    m = AroundMock(); t = Tab(s, m); t.p.click("#tab-nearby")
    check("Nearby without a place asks for one and calls nothing", "Pick a place" in t.text("#view-nearby") and not m.around, (t.text("#view-nearby"), m.around))
    t.p.click("#tab-weather"); t.add("Ottawa"); t.has("#place", "Ottawa"); t.idle()
    check("the weather view calls none of the new services", not m.around, m.around)
    t.p.click("#tab-nearby")
    check("Nearby names the neighbourhood", t.has("#nb-where", "Centretown"), t.text("#nb-where"))
    check("Nearby lists essentials and articles", t.has("#nb-need", "onerror") and t.has("#nb-wiki", "Parliament Hill"), t.text("#view-nearby"))
    t.p.click("#tab-country")
    check("Country shows emergency numbers", t.has("#co-sos", "911"), t.text("#co-sos"))
    check("Country shows facts, rate and holiday", t.has("#co-facts", "1.39") and t.has("#co-days", "Family Day"), t.text("#view-country"))
    t.p.click("#tab-world")
    check("World fills every card", all(t.has(i, w) for i, w in (("#wo-quakes", "M5.2"), ("#wo-events", "Test Fire"), ("#wo-sky", "storm"), ("#wo-launch", "Test Rocket"), ("#wo-news", "headline"))), t.text("#view-world"))
    check("the world map draws land and dots", t.p.evaluate("()=>document.querySelectorAll('#wo-map .land').length===window.DDLand.length && document.querySelectorAll('#wo-map circle').length===3"), t.p.evaluate("()=>document.querySelectorAll('#wo-map circle').length"))
    t.p.click("#tab-skies")
    check("Skies names the airport and the station", t.has("#sk-air", "YOW") and t.has("#sk-iss", "Station"), t.text("#view-skies"))
    check("the flight map waits for a tap", t.p.locator("iframe").count() == 0)
    check("service text never becomes markup or a script link", t.p.evaluate("()=>!window.pwned && !document.querySelector('.feed img') && !document.querySelector('a[href^=\\'javascript:\\']')"))
    check("no sideways scroll on the views", t.p.evaluate("()=>document.documentElement.scrollWidth<=360"))
    before = len(m.around); t.p.click("#tab-nearby"); t.p.wait_for_timeout(300)
    check("going back to a view asks nothing again", len(m.around) == before, m.around[before:])
    check("no errors on the views", not t.errors and not m.stray, (t.errors, m.stray)); t.close()
    m = AroundMock(); m.down = {"overpass-api.de"}; t = Tab(s, m); t.add("Ottawa"); t.has("#place", "Ottawa"); t.idle(); t.p.click("#tab-nearby")
    check("a failed service says so and offers Retry", t.has("#nb-need", "Retry", 20) and t.has("#nb-wiki", "Parliament Hill"), t.text("#view-nearby")); t.close()


@journey
def combinations_everyday(s):
    rows = pairwise(dict(place=["Ottawa", "Buffalo", "Tokyo"], time=["day", "evening"], data=["fresh", "aged", "old", "partial"], units=["c", "f"], warmth=[-1, 0, 1], look=["light", "dark"]))
    wrong = [(c, b) for c in rows for b in [combination(s, c)] if b]
    check("%d combinations cover every pair of place, time, data, units, warmth and look" % len(rows), 12 <= len(rows) <= 24 and not wrong, wrong)


@journey
def combinations_old_with_warning(s):
    rows = [dict(place=p, time=t, data=d, units="c", warmth=0, look="light") for p in ("Ottawa", "Buffalo") for t in ("day", "evening") for d in ("aged", "old")]
    wrong = [(c, b) for c in rows for b in [combination(s, c, warn=True)] if b]
    check("a live warning stays with every kind of old forecast", not wrong, wrong)


@journey
def glimmer_gardener(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("GlimmerGardener gives a golden hour for the place", t.has("#glimmer", "GlimmerGardener") and t.has("#golden", "Golden hour: about 16:0") and "this evening" in t.text("#golden"), t.text("#glimmer"))
    check("GlimmerGardener reads frost from the coming days", t.has("#plant", "Frost possible on 7 of the next 7 days"), t.text("#plant"))
    check("GlimmerGardener links the planting calendar and frost table", t.p.locator('#glimmer a[href="../tickletodo-tasks/rootroutine/"]').count() == 1 and t.p.locator('#glimmer a[href="../../library/tables/canada-frost-dates/"]').count() == 1)
    t.close()


def painted(t):
    return t.p.evaluate("()=>document.querySelector('#globe').toDataURL()")


@journey
def gusty_globe(s):
    m = Mock(); t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("GustyGlobe asks for no winds until tapped", not t.count("wind") and t.has("#gusty", "GustyGlobe") and not t.p.locator("#globe").is_visible(), t.text("#gusty"))
    t.p.click("#spin"); t.has("#wind-text", "At your place")
    check("one tap is one request to the allowed host", t.count("wind") == 1 and t.has("#wind-text", "from the west"), (t.count("wind"), t.text("#gusty")))
    a = painted(t); t.p.wait_for_timeout(300); b = painted(t)
    check("the wind moves", a != b)
    t.p.click("#wind-play"); t.p.wait_for_timeout(100); a = painted(t); t.p.wait_for_timeout(300)
    check("Pause stops it", painted(t) == a)
    t.p.click("#turn-east"); t.p.wait_for_timeout(100)
    check("the globe can be turned while paused", painted(t) != a)
    small = t.p.evaluate("()=>[...document.querySelectorAll('#gusty button')].filter(e=>e.getClientRects().length).map(e=>e.getBoundingClientRect().height).filter(h=>h<44)")
    check("globe controls are at least 44 px", not small, small)
    t.add("Lima"); t.idle(); check("another place starts without the old winds", not t.text("#wind-text") and t.count("wind") == 1, t.text("#gusty")); t.close()
    m = Mock(); t = Tab(s, m, reduced_motion="reduce"); t.add("Ottawa"); t.idle(); t.p.click("#spin"); t.has("#wind-text", "At your place")
    a = painted(t); t.p.wait_for_timeout(300)
    check("reduced motion: the arrows stand still until Play", painted(t) == a and t.text("#wind-play") == "Play", t.text("#gusty")); t.close()
    m = Mock(); m.plan["wind"] = lambda r, q: r.abort(); t = Tab(s, m); t.add("Ottawa"); t.idle(); t.p.click("#spin")
    check("no winds is said, with the button left to retry", t.has("#wind-msg", "could not be loaded") and t.p.locator("#spin").is_visible() and not t.p.locator("#globe").is_visible(), t.text("#gusty")); t.close()


@journey
def nickname_and_shuffle(s):
    m = Mock(); geo = dict(latitude=45.41117, longitude=-75.69812)
    t = Tab(s, m, geolocation=geo, permissions=["geolocation"], viewport=dict(width=390, height=700)); t.p.click("#locate"); t.has("#place", "My location"); t.idle(); t.add("Lima"); t.idle(); t.add("Oslo"); t.idle()
    t.p.click("#place"); t.p.locator('#saved [data-k="rnhere"]').click()
    box = t.p.locator("#saved input")
    check("rename opens a labelled, focused box", box.count() == 1 and t.p.evaluate("()=>document.activeElement.labels.length") == 1, t.text("#saved"))
    box.fill("The <b>cabin</b>"); t.back(NOW + dt.timedelta(minutes=1))
    check("the minute redraw keeps what is being typed", box.input_value() == "The <b>cabin</b>", box.input_value())
    box.press("Enter")
    check("the nickname is saved as text", t.has("#saved", "The <b>cabin</b>") and not t.p.locator("#saved b").count() and t.saved()["places"][0]["name"] == "The <b>cabin</b>", t.saved()["places"])
    t.p.locator('#saved [data-k="downhere"]').click()
    check("a place moves down, with focus and a message", [p["name"] for p in t.saved()["places"]] == ["Lima", "The <b>cabin</b>", "Oslo"] and t.p.evaluate("()=>document.activeElement.dataset.k") == "downhere" and t.has("#move-msg", "2 of 3"), (t.saved()["places"], t.text("#move-msg")))
    t.p.locator('#saved [data-k="uphere"]').click()
    check("and up again", t.saved()["places"][0]["id"] == "here", t.saved()["places"])
    small = t.p.evaluate("()=>[...document.querySelectorAll('#saved button')].map(e=>e.getBoundingClientRect()).filter(r=>r.height<44||r.width<44).length")
    check("place controls are 44 px with no sideways scroll at 390", not small and t.p.evaluate("()=>{const d=document.querySelector('#places');return d.scrollWidth<=d.clientWidth}"), small)
    s.shot(t, "places")
    t.p.locator("#locate").click(); t.has("#place", "cabin"); t.idle()
    check("locating again in the same spot keeps the nickname", t.saved()["places"][0]["name"] == "The <b>cabin</b>", t.saved()["places"])
    with t.p.expect_download() as d:
        t.p.click("#export")
    data = pathlib.Path(d.value.path()).read_bytes(); t.p.evaluate("k=>localStorage.removeItem(k)", KEY); t.p.reload()
    t.p.set_input_files("#restore", dict(name="b.json", mimeType="application/json", buffer=data)); t.until("k=>!!localStorage.getItem(k)", KEY); t.idle()
    check("nickname and order survive backup and restore", [p["name"] for p in t.saved()["places"]] == ["The <b>cabin</b>", "Lima", "Oslo"] and t.saved()["places"][0].get("mine") is True, t.saved()["places"]); t.close()


@journey
def thunder_and_pacific(s):
    def storm(r, q):
        j = m.forecast(q); j["hourly"]["weather_code_best_match"][3] = 95; m.json(r, j)
    m = Mock(); m.plan["forecast"] = storm; t = Tab(s, m); t.add("Ottawa"); t.idle()
    check("Thunder Tattle names thunderstorms with the clothing", t.has("#wear", "Thunder Tattle: Thunderstorms forecast around 13:00."), t.text("#wear")); t.close()
    pohnpei = dict(id=8, name="Kolonia", latitude=6.96, longitude=158.21, country_code="FM", timezone="Pacific/Pohnpei", country="Micronesia", admin1="Pohnpei")
    m = Mock(); m.plan["search"] = lambda r, q: m.json(r, dict(results=[pohnpei])); m.plan["us"] = lambda r, q: m.json(r, dict(features=[us_alert(event="High Surf Advisory")])); t = Tab(s, m); t.add("Kolonia"); t.idle()
    check("Pacific Pager: a Micronesian place asks the US warning service", t.has("#alerts", "High Surf Advisory") and t.count("us") == 1 and not t.count("ca"), (t.text("#alerts"), [c[0] for c in m.calls])); t.close()


class Suite:
    shots = None

    def shot(self, t, name, full=False):
        if self.shots:
            t.p.screenshot(path=str(pathlib.Path(self.shots) / (name + ".png")), full_page=full)


@journey
def playthings(s):
    m = Mock()
    stamp = lambda d: int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp())

    def days(q):
        a, b = (dt.date.fromisoformat(q[k]) for k in ("start_date", "end_date"))
        return [stamp((a + dt.timedelta(i)).isoformat()) for i in range((b - a).days + 1)]

    def past(route, q):
        t = days(q)
        body = dict(time=t, temperature_2m_max=[21] * len(t), temperature_2m_min=[9] * len(t), precipitation_sum=[4] * len(t))
        if "daylight_duration" in q["daily"]:
            body["daylight_duration"] = [36000] * len(t)
        m.json(route, dict(utc_offset_seconds=0, daily=body))

    def history(route, q):
        t = days(q)
        if "hourly" in q:
            return m.json(route, dict(hourly=dict(global_tilted_irradiance=[150] * 8760)))
        if q["daily"] == "temperature_2m_max":
            return m.json(route, dict(utc_offset_seconds=0, daily=dict(time=t, temperature_2m_max=[21] * len(t))))
        m.json(route, m.history(q))

    m.plan["past"], m.plan["history"] = past, history
    t = Tab(s, m)
    t.add("Ottawa"); t.add("Tokyo"); t.idle()
    calls = len(m.calls)
    check("the playthings ask nothing until opened and tapped", not any("daylight" in u or "tilted" in u for _, u in m.calls), m.calls)
    for name in ("Month Matchmaker", "Yarn Yearbook", "Sunbeam Sums", "Birthday Barometer"):
        t.p.locator("#play summary", has_text=name).click()
    check("opening them asks nothing either", len(m.calls) == calls, m.calls[calls:])
    t.p.click("#mm-go")
    check("Month Matchmaker compares the saved places month by month", t.has("#mm-out", "Jan") and "Ottawa" in t.text("#mm-out") and "Tokyo" in t.text("#mm-out"), t.text("#mm-out"))
    check("each month shows heat", "21\u00b0" in t.text("#mm-out"), t.text("#mm-out"))
    t.p.click("label[for=mm-what-light]")
    check("and daylight on a second look", t.has("#mm-out", "10 h"), t.text("#mm-out"))
    t.p.fill("#yy-year", "2025"); t.p.click("#yy-go")
    check("Yarn Yearbook counts rows by colour", t.has("#yy-out", "Orange") and "365 rows" in t.text("#yy-out"), t.text("#yy-out"))
    check("and draws one stripe a day", t.p.locator("#yy-out svg rect").count() == 365)
    with t.p.expect_download() as d:
        t.p.click("#yy-save")
    rows = pathlib.Path(d.value.path()).read_text("utf-8").strip().splitlines()
    check("the row list can be saved", len(rows) == 366 and rows[1].startswith("1,2025-01-01,21,Orange"), rows[:3])
    t.p.fill("#ss-kw", "4"); t.p.fill("#ss-price", "0.2"); t.p.fill("#ss-cost", "8000"); t.p.click("#ss-go")
    check("Sunbeam Sums gives energy, savings and payback", t.has("#ss-out", "4205 kWh") and "841" in t.text("#ss-out") and "9.5 years" in t.text("#ss-out"), t.text("#ss-out"))
    t.p.fill("#bb-born", "2000-06-01"); t.p.click("#bb-go")
    check("Birthday Barometer tells the weather on past birthdays", t.has("#bb-out", "1 Jun 2000") and "days" in t.text("#bb-out"), t.text("#bb-out"))
    check("no sideways scroll with everything open", t.p.evaluate("document.documentElement.scrollWidth<=360"))
    check("controls are at least 44 px high", t.p.evaluate("[...document.querySelectorAll('#play summary,#play button,#play label.opt,#play input:not([type=radio])')].every(e=>e.getBoundingClientRect().height>=43.5)"))
    kept = json.dumps(t.saved())
    check("nothing from the playthings is saved", "2000-06-01" not in kept and "ss-" not in kept and '"cost"' not in kept, kept)
    check("no errors or stray calls", not t.errors and not m.stray, (t.errors, m.stray))
    t.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--page", default="apps/drizzlediva-weather/index.html"); ap.add_argument("--engine", default="chromium"); ap.add_argument("--shots"); ap.add_argument("--shard", default="1/1")
    a = ap.parse_args(); s = Suite(); s.shots = a.shots

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "site"))) as srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start(); s.url = "http://127.0.0.1:%d/%s" % (srv.server_address[1], a.page)
        with sync_playwright() as pw:
            s.browser = getattr(pw, a.engine).launch()
            k, of = map(int, a.shard.split("/"))
            for j in JOURNEYS[k - 1::of]:
                if a.only and not re.search(a.only, j.__name__):
                    continue
                try:
                    j(s)
                except Exception as e:  # one broken journey must not hide the others
                    check(j.__name__ + " ran to its end", False, str(e))
                    for c in s.browser.contexts:
                        with contextlib.suppress(Exception):
                            c.close()
            s.browser.close()
        srv.shutdown()
    print("%d checks, %d failed" % (len(results), results.count(False))); sys.exit(0 if results and all(results) else 1)


if __name__ == "__main__":
    main()
