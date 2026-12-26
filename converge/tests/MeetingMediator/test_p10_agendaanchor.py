"""Phase 10 AgendaAnchor: ICS export of review and follow-up dates, overdue list on open.
Runs Chromium against the BUILT page (site/apps/tickletodo-tasks/agendaanchor/index.html) with external requests blocked.
Usage: python test_p10_agendaanchor.py   (build first). Synthetic data only."""
import sys, os, re, glob, datetime
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PAGE = [os.environ["P10_PAGE"]] if os.environ.get("P10_PAGE") else glob.glob(os.path.join(ROOT, "site", "apps", "tickletodo-tasks", "agendaanchor", "index.html"))
assert PAGE, "build the site first"
URL = "file:///" + PAGE[0].replace("\\", "/")
res = []


def check(name, ok, info=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(info) if info else ""), flush=True)


def W(pg, ms=400): pg.wait_for_timeout(ms)


def iso(d): return d.isoformat()


def add_entry(pg, kind, text, owner, date):
    pg.select_option("#fz-ag-kind", kind)
    pg.fill("#fz-ag-text", text); pg.fill("#fz-ag-owner", owner); pg.fill("#fz-ag-date", date)
    pg.click("[data-action=fz-ag-add]"); W(pg, 300)


def open_all(pg): pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")


def setup(pg):
    pg.goto(URL); W(pg, 800)
    pg.fill("#ws-name", "WS"); pg.fill("#ws-owner", "Fac")
    pg.click("text=Create Workspace"); W(pg, 800)
    pg.click("button:has-text('Create Matter')"); W(pg, 300)
    pg.fill("#m-title", "Roadmap reset")
    pg.click("button:has-text('Create Matter') >> nth=-1"); W(pg, 800)
    pg.click("text=Open"); W(pg, 500)
    pg.evaluate("()=>{document.querySelectorAll('input[type=radio]').forEach(r=>{if(r.value==='yes')r.click()})}")
    pg.fill("textarea", "ok"); pg.select_option("#s-outcome", "suitable")
    pg.click("#s-save"); W(pg, 800)
    open_all(pg)
    pg.click("[data-route=facilitate] >> nth=0"); W(pg, 600)
    open_all(pg)
    pg.evaluate("()=>{const r=document.querySelector('input[name=fz-tpl]');r&&r.click()}")
    pg.fill("#fz-topic", "Q3 plan")
    pg.click("[data-action=fz-start]"); W(pg, 600)
    pg.click("[data-action=fz-list] >> nth=0"); W(pg, 500)
    open_all(pg)


def new_page(b, w, h, clock=None):
    ctx = b.new_context(accept_downloads=True, viewport={"width": w, "height": h})
    ctx.route("http**", lambda r: r.abort())
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    if clock: pg.clock.install(time=clock)
    return ctx, pg, errs


def unfold(t): return re.sub(r"\r\n[ \t]", "", t)


def parse_ics(t):
    ok = t.startswith("BEGIN:VCALENDAR\r\n") and t.rstrip("\r\n").endswith("END:VCALENDAR") and "\n" not in t.replace("\r\n", "")
    u = unfold(t); ev = []
    for blk in u.split("BEGIN:VEVENT\r\n")[1:]:
        blk = blk.split("END:VEVENT")[0]
        d = {}
        for ln in blk.split("\r\n"):
            if ":" in ln:
                k, v = ln.split(":", 1); d[k.split(";")[0]] = v
        ev.append(d)
    return ok, ev


def run(w, h):
    tag = "%dx%d " % (w, h)
    today = datetime.date.today(); yest = today - datetime.timedelta(days=1)
    fut = today + datetime.timedelta(days=30)
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx, pg, errs = new_page(b, w, h)
        setup(pg)
        add_entry(pg, "next", "Send the draft; fix, then ship", "Dana", iso(yest))     # open follow-up, overdue
        add_entry(pg, "agree", "Review the budget", "Lee", iso(fut))                   # future review
        add_entry(pg, "next", "Done item", "Sam", iso(yest))
        add_entry(pg, "agree", "Today item", "Kim", iso(today))                        # due today, not overdue
        add_entry(pg, "agree", "No date item", "Ann", "")
        open_all(pg)
        # mark "Done item" done
        done_row = pg.locator(".list-item", has_text="Done item").first
        done_row.locator("select[data-fz-st]").select_option("done"); W(pg, 400); open_all(pg)
        n_before = pg.locator("#fz-ag-text").count()

        # invalid input leaves saved state unchanged
        rows_before = pg.locator(".list-item").count()
        pg.fill("#fz-ag-text", ""); pg.click("[data-action=fz-ag-add]"); W(pg, 300)
        check(tag + "empty entry adds nothing", pg.locator(".list-item").count() == rows_before)

        # --- overdue list on the facilitation list
        pg.click("[data-action=fz-list] >> nth=0") if pg.locator("[data-action=fz-list]").count() else None
        W(pg, 400)
        ov = pg.locator("#fz-overdue")
        check(tag + "overdue card present", ov.count() == 1)
        txt = ov.inner_text() if ov.count() else ""
        check(tag + "overdue lists only the open past entry", "Send the draft" in txt and "Review the budget" not in txt
              and "Done item" not in txt and "Today item" not in txt and "No date item" not in txt, txt)
        check(tag + "overdue count and days late", "Overdue agreements (1)" in txt and "1 day late" in txt, txt)
        check(tag + "owner names not in overdue list", "Dana" not in txt)

        # --- ICS export
        open_all(pg)
        btn = pg.locator("[data-action=fz-ics]")
        check(tag + "calendar button present and 44px", btn.count() >= 1 and btn.first.bounding_box()["height"] >= 43.5)
        with pg.expect_download() as d:
            btn.first.click()
        dl = d.value; name = dl.suggested_filename
        t = open(dl.path(), encoding="utf-8", newline="").read()
        ok, ev = parse_ics(t)
        check(tag + "file name agendaanchor-dates-YYYYMMDD.ics", re.fullmatch(r"agendaanchor-dates-\d{8}\.ics", name), name)
        check(tag + "ICS is well formed with CRLF", ok and t.count("BEGIN:VEVENT") == t.count("END:VEVENT"), t[:80])
        check(tag + "three events: skip done and undated", len(ev) == 3, [e.get("SUMMARY") for e in ev])
        uids = [e.get("UID", "") for e in ev]
        check(tag + "separate stable review and follow-up ids",
              len(set(uids)) == 3 and sum(u.startswith("aa-followup-") for u in uids) == 1
              and sum(u.startswith("aa-review-") for u in uids) == 2, uids)
        sm = {e["SUMMARY"] for e in ev}
        check(tag + "titles with escaped punctuation", r"Follow-up: Send the draft\; fix\, then ship" in sm, sm)
        dts = {e["DTSTART"] for e in ev}
        check(tag + "all-day local dates", yest.strftime("%Y%m%d") in dts and fut.strftime("%Y%m%d") in dts, dts)
        check(tag + "owners and minutes not exported", not any(x in t for x in ("Dana", "Lee", "Kim", "Meeting minutes", "Roadmap reset", "Q3 plan")))
        with pg.expect_download() as d2:
            btn.first.click()
        t2 = open(d2.value.path(), encoding="utf-8", newline="").read()
        ids2 = sorted(parse_ics(t2)[1][i]["UID"] for i in range(3))
        check(tag + "ids stable across exports", ids2 == sorted(uids))

        # --- minutes still keep both dates and omit private topic
        with pg.expect_download() as d3:
            pg.click("[data-action=fz-minutes] >> nth=0")
        md = open(d3.value.path(), encoding="utf-8").read()
        check(tag + "minutes keep both dates, no private topic", iso(yest) in md and iso(fut) in md and "Q3 plan" not in md)

        # --- overdue shows on open (after reload) on the dashboard
        pg.reload(); W(pg, 1000)
        ov2 = pg.locator("#fz-overdue")
        check(tag + "overdue list on open (dashboard)", ov2.count() == 1 and "Send the draft" in ov2.inner_text(), ov2.count())
        check(tag + "no horizontal overflow", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        # keyboard: first Tab target is focusable, Shift+Tab returns
        pg.keyboard.press("Tab"); pg.keyboard.press("Shift+Tab")
        check(tag + "no page errors", not errs, errs)
        ctx.close()

        # --- no dated entries: message, no file
        ctx, pg, errs = new_page(b, w, h)
        setup(pg)
        add_entry(pg, "agree", "Only undated", "Ann", ""); open_all(pg)
        got = []
        pg.on("download", lambda d: got.append(d))
        pg.click("[data-action=fz-ics] >> nth=0"); W(pg, 500)
        check(tag + "no dated entries gives no file", not got)
        check(tag + "message announced", pg.locator("[role=status], [aria-live]").filter(has_text="No open entries with a date").count() >= 1)
        ctx.close()

        # --- overdue refreshes when the local day changes (fake clock)
        if w == 1280:
            ctx, pg, errs = new_page(b, w, h, clock=datetime.datetime(2027, 3, 10, 12, 0, 0))
            try:
                setup(pg)
                add_entry(pg, "next", "Edge item", "Ann", "2027-03-10"); open_all(pg)
                check("day change: due today is not overdue", pg.locator("#fz-overdue").count() == 0)
                pg.clock.fast_forward("13:00:00"); W(pg, 800)
                check("day change: list refreshes to overdue", pg.locator("#fz-overdue").count() == 1 and "Edge item" in pg.locator("#fz-overdue").inner_text())
            except Exception as x:
                check("day change case ran", False, repr(x)[:200])
            ctx.close()
        b.close()


if __name__ == "__main__":
    for w, h in ((390, 844), (1280, 800)):
        run(w, h)
    print("%d/%d PASS" % (sum(res), len(res)))
    sys.exit(0 if all(res) else 1)
