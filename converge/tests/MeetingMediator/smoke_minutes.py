"""Smoke test for AgendaAnchor 0.7.0 minutes export: every entry (no cap of four), owners hidden
unless names are on, Markdown escaping, and a session-scoped file. Usage: python smoke_minutes.py [--url URL]
Default: a CSP-stripped scratch copy of the newest source, served on port 8836."""
import sys, os, glob, argparse
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--url")
ap.add_argument("--port", type=int, default=8836)
ap.add_argument("--shot", default=os.path.join(os.environ.get("TEMP", "."), "aa-minutes.png"))
A = ap.parse_args()
if A.url:
    URL = A.url
else:
    sys.path.insert(0, os.path.join(HERE, "..", "FlexxFiles"))
    from serve_page import prepare
    src = sorted(glob.glob(os.path.join(ROOT, "sources", "apps", "APPS-WORK-AgendaAnchor-v*.html")))[-1]
    _srv, URL = prepare(src, A.port)
res = []


def check(name, ok, info=""):
    res.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(info) if info else ""), flush=True)


def W(pg, ms=400): pg.wait_for_timeout(ms)


def add_entry(pg, kind, text, owner, date):
    pg.select_option("#fz-ag-kind", kind)
    pg.fill("#fz-ag-text", text); pg.fill("#fz-ag-owner", owner); pg.fill("#fz-ag-date", date)
    pg.click("[data-action=fz-ag-add]"); W(pg, 300)


def save(pg):
    with pg.expect_download() as d:
        pg.click("[data-action=fz-minutes] >> nth=0")
    dl = d.value
    return dl.suggested_filename, open(dl.path(), encoding="utf-8").read()


with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(accept_downloads=True); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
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
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    pg.click("[data-route=facilitate] >> nth=0"); W(pg, 600)
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    pg.evaluate("()=>{const r=document.querySelector('input[name=fz-tpl]');r&&r.click()}")
    pg.fill("#fz-topic", "Q3 plan")
    pg.click("[data-action=fz-start]"); W(pg, 600)
    check("session started", pg.locator("[data-action=fz-list]").count() > 0)
    pg.click("[data-action=fz-list] >> nth=0"); W(pg, 500)
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    for i in range(5):
        add_entry(pg, "agree", f"Agreement {i+1}", "Dana", "2027-01-0" + str(i + 1))
    add_entry(pg, "next", "Ship *beta* [now] #1 & ~~x~~!", "Lee", "2027-02-01")
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    btn = pg.locator("[data-action=fz-minutes]")
    check("minutes button present", btn.count() >= 1, btn.count())
    name, md = save(pg)
    check("file name agendaanchor-minutes-YYYYMMDD.md", name.startswith("agendaanchor-minutes-") and name.endswith(".md") and len(name) == len("agendaanchor-minutes-20270101.md"), name)
    check("all five agreements listed (no cap)", all(f"Agreement {i}" in md for i in range(1, 6)))
    check("headings and counts", "## Agreements (5)" in md and "## Action items (next steps) (1)" in md, md[:200])
    check("session listed, topic hidden by default", "## Sessions" in md and "(started " in md and "Q3 plan" not in md)
    check("owners hidden by default", "Dana" not in md and "Owner: not shown" in md)
    check("matter title hidden by default", "Roadmap reset" not in md)
    check("markdown escaped", "Ship \\*beta\\* \\[now\\] \\#1 \\& \\~\\~x\\~\\~\\!" in md, [l for l in md.splitlines() if "Ship" in l])
    check("status and dates", "Due: 2027-02-01. Status: Open." in md and "Review: 2027-01-05" in md)
    pg.check("#fz-pnames"); W(pg, 300)
    _, md2 = save(pg)
    check("owners shown when names on", "Owner: Dana" in md2 and "Owner: Lee" in md2)
    check("matter title and topic shown when names on", "Matter: Roadmap reset" in md2 and "Topic: Q3 plan" in md2)
    check("success notice", "Minutes saved" in pg.evaluate("document.querySelector('#global-notice')?.innerText||''"))
    pg.set_viewport_size({"width": 360, "height": 800}); W(pg, 300)
    pg.locator("[data-action=fz-minutes] >> nth=0").scroll_into_view_if_needed()
    check("no sideways scroll at 360 px", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
    pg.screenshot(path=A.shot)
    check("footer shows v0.7.0", "AgendaAnchor v0.7.0" in pg.evaluate("document.body.innerText"))
    check("no page errors", not errs, errs[:2])
    b.close()
print(f"{sum(res)}/{len(res)} PASS")
sys.exit(0 if all(res) else 1)
