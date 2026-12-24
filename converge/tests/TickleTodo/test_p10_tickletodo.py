"""Phase 10 TickleTodo checks against the BUILT page (site/apps/tickletodo-tasks/index.html).

Rows: 6 done history, 7 due time and zone, 8 calendar file, 9 focus minutes and breaks, 10 todo.txt, 12 print.
Synthetic data only. No network. Run after the lead's build:  python converge/tests/TickleTodo/test_p10_tickletodo.py
"""
import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

page_path = pathlib.Path(__file__).resolve().parents[3] / "site/apps/tickletodo-tasks/index.html"
url = page_path.as_uri()
KEY = "Done-Depot_v1_base"
ok, errors = [], []


def check(name, cond):
    ok.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name)


def task(i, text, **kw):
    d = {"id": i, "text": text, "status": "pending", "subItems": []}
    d.update(kw)
    return d


def seed(pg, items, name="Phase ten"):
    pg.evaluate("([k,v])=>localStorage.setItem(k,v)", [KEY, json.dumps({"checklistName": name, "items": items})])


def saved(pg):
    return json.loads(pg.evaluate("(k)=>localStorage.getItem(k)", KEY))["items"]


def open_tools(pg):
    if not pg.is_visible("#exportBtn"):
        pg.click("#tools summary")


def download(pg, selector):
    open_tools(pg)
    with pg.expect_download() as event:
        pg.click(selector)
    return event.value.path().read_bytes().decode("utf-8")


def no_overflow(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= innerWidth")


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="America/New_York", locale="en-US", accept_downloads=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

    # an old save (no dueTime, no focusDays) must still load
    pg.goto(url)
    pg.clock.set_fixed_time("2026-12-16T12:00:00-05:00")
    seed(pg, [
        task("o1", "Open dated", dueDate="2026-12-20", notes="SECRETNOTE"),
        task("o2", "Open undated"),
        task("o3", "Alpha search", dueDate="2026-12-25", priority="high"),
        task("d1", "Finished yesterday", status="completed", completedTimestamp="2026-12-15T15:00:00.000Z"),
    ])
    pg.reload()
    check("old save loads", pg.locator(".task").count() == 4)
    check("fits phone", no_overflow(pg))

    # row 7: due time, gap refused, repeated hour accepted
    pg.click("#barAddBtn")
    pg.fill("#itemText", "Gap task")
    pg.fill("#itemDueDate", "2026-03-08")
    pg.fill("#itemDueTime", "02:30")
    pg.click('#itemForm [type="submit"]')
    check("missing hour refused", pg.is_visible("#itemModal") and len(pg.inner_text("#itemTimeErr").strip()) > 0)
    check("nothing saved on refusal", not any(t["text"] == "Gap task" for t in saved(pg)))
    pg.fill("#itemDueTime", "09:30")
    pg.click('#itemForm [type="submit"]')
    check("time saved", any(t["text"] == "Gap task" and t.get("dueTime") == "09:30" for t in saved(pg)))
    check("time shown", "09:30" in pg.inner_text("#checklist"))
    pg.click("#barAddBtn")
    pg.fill("#itemText", "Twice task")
    pg.fill("#itemDueDate", "2026-11-01")
    pg.fill("#itemDueTime", "01:30")
    pg.click('#itemForm [type="submit"]')
    check("repeated hour says so", "twice" in pg.inner_text("#footbar").lower())
    check("repeated hour saved", any(t["text"] == "Twice task" and t.get("dueTime") == "01:30" for t in saved(pg)))
    check("time is optional", any(t["text"] == "Open dated" and not t.get("dueTime") for t in saved(pg)))
    if "DoneDepot" in pg.evaluate("typeof DoneDepot === 'undefined' ? '' : 'DoneDepot'"):
        r = pg.evaluate("DoneDepot.api.dueAt('2026-11-01','01:30','America/New_York')")
        check("dueAt first instant", r["ok"] and r["iso"] == "2026-11-01T05:30:00.000Z" and r["ambiguous"])
        r = pg.evaluate("DoneDepot.api.dueAt('2026-03-08','02:30','America/New_York')")
        check("dueAt gap", not r["ok"])
    check("fits phone after form", no_overflow(pg))

    # row 6: done history by day
    pg.click("[data-view=done]")
    pg.fill("#doneDay", "2026-12-15")
    pg.dispatch_event("#doneDay", "change")
    check("done on 15th", pg.locator(".task").count() == 1 and "Finished yesterday" in pg.inner_text("#checklist"))
    pg.click("#doneNext")
    check("none on 16th", pg.locator(".task").count() == 0 and pg.inner_text("#doneSummary").startswith("0 "))
    pg.click("[data-view=all]")
    pg.locator('.task:has-text("Open undated") .item-checkbox').first.check()
    pg.click("[data-view=done]")
    check("finished today listed", pg.locator(".task").count() == 1 and "Open undated" in pg.inner_text("#checklist"))
    pg.locator('.task:has-text("Open undated") .item-checkbox').first.click()
    check("reopened leaves that day", pg.locator(".task").count() == 0)
    pg.click("#doneBack")
    check("other day untouched", pg.locator(".task").count() == 1)
    check("done view fits phone", no_overflow(pg))
    pg.click("[data-view=all]")

    # row 8: calendar file
    ics = download(pg, "#exportIcsBtn")
    events = ics.count("BEGIN:VEVENT")
    check("ics frame", ics.startswith("BEGIN:VCALENDAR\r\n") and ics.rstrip().endswith("END:VCALENDAR") and "VERSION:2.0" in ics)
    open_dated = [t for t in saved(pg) if t["status"] != "completed" and t.get("dueDate")]
    check("one event per open dated task", events == len(open_dated) and events == ics.count("END:VEVENT"))
    check("all-day local dates", "DTSTART;VALUE=DATE:20261220" in ics and "DTSTART;VALUE=DATE:20261225" in ics)
    check("unscheduled and done excluded", "Open undated" not in ics and "Finished yesterday" not in ics)
    check("every line short", all(len(l.encode("utf-8")) <= 75 for l in ics.split("\r\n")))
    check("time in description", "Due time 09:30" in ics)

    # row 9: focus minutes, break not counted, two tabs no double record
    pg.clock.install(time="2026-12-16T12:00:00-05:00")
    pg.reload()
    open_tools(pg)
    pg.fill("#focusMinutes", "1")
    pg.dispatch_event("#focusMinutes", "change")
    pg.locator('.task:has-text("Alpha search") .focus-btn').first.dispatch_event("click")
    pg.clock.run_for(61000)
    check("focus done", pg.is_visible("#focusBreakBtn"))
    check("stats show a minute", "1 min today" in pg.inner_text("#focusStats"))
    data = saved(pg)
    alpha = next(t for t in data if t["text"] == "Alpha search")
    check("focus day stored", alpha.get("focusSeconds") == 60 and sum(alpha.get("focusDays", {}).values()) == 60)
    pg.click("#focusBreakBtn")
    check("break running", "Break" in pg.inner_text("#focusHeading"))
    pg.clock.run_for(5 * 60000 + 2000)
    check("break over", "Break over" in pg.inner_text("#focusHeading"))
    alpha = next(t for t in saved(pg) if t["text"] == "Alpha search")
    check("break not counted", alpha.get("focusSeconds") == 60 and "1 min today" in pg.inner_text("#focusStats"))
    pg.click("#focusDismissBtn")
    tabB = ctx.new_page()
    tabB.on("pageerror", lambda e: errors.append(str(e)))
    tabB.goto(url)
    tabB.clock.install(time="2026-12-16T12:10:00-05:00")
    tabB.reload()
    pg.clock.run_for(1000)
    pg.fill("#focusMinutes", "1")
    pg.dispatch_event("#focusMinutes", "change")
    pg.locator('.task:has-text("Alpha search") .focus-btn').first.dispatch_event("click")
    tabB.wait_for_timeout(300)
    pg.clock.run_for(61000)
    tabB.clock.run_for(61000)
    alpha = next(t for t in saved(pg) if t["text"] == "Alpha search")
    check("two tabs record once", alpha.get("focusSeconds") in (120, 119, 121) and alpha["focusSeconds"] < 130)
    tabB.close()

    # row 10: todo.txt out and back in
    pg.reload()
    todo = download(pg, "#exportTodoBtn")
    lines = [l for l in todo.split("\n") if l]
    check("todo.txt ends with newline, LF only", todo.endswith("\n") and "\r" not in todo)
    check("done line has two dates", any(re.match(r"^x \d{4}-\d\d-\d\d \d{4}-\d\d-\d\d ", l) for l in lines))
    check("priority letter", any(l.startswith("(A) ") and "Alpha search" in l for l in lines))
    check("due key", any("due:2026-12-20" in l for l in lines) and any("time:0930" in l for l in lines))
    check("notes not written", "SECRETNOTE" not in todo)
    count_before = pg.locator(".task").count()
    saved_before = len(saved(pg))
    extra = "(B) 2026-12-01 Call mom @phone +family due:2026-12-30\nx 2026-12-02 2026-12-01 Water plants tag:big_one pri:C\nBuy milk due:notadate rec:2y key:value\n\n"
    open_tools(pg)
    pg.set_input_files("#todoFile", files=[{"name": "in.txt", "mimeType": "text/plain", "buffer": extra.encode()}])
    pg.wait_for_selector("#todoModal[open]")
    check("preview lists three", pg.locator("#todoPreview li").count() == 3)
    check("warnings shown", "not valid" in pg.inner_text("#todoReport") and "not supported" in pg.inner_text("#todoReport"))
    check("fits phone in dialog", no_overflow(pg))
    pg.click('#todoModal [data-close] >> nth=-1')
    check("cancel writes nothing", len(saved(pg)) == saved_before and pg.locator(".task").count() == count_before)
    pg.set_input_files("#todoFile", files=[{"name": "in.txt", "mimeType": "text/plain", "buffer": extra.encode()}])
    pg.wait_for_selector("#todoModal[open]")
    pg.click("#todoConfirmBtn")
    data = saved(pg)
    mom = next((t for t in data if t["text"] == "Call mom"), None)
    check("import mapped fields", mom and mom["priority"] == "medium" and mom["dueDate"] == "2026-12-30" and set(mom["tags"]) == {"@phone", "+family"})
    check("done line imported", any(t["text"] == "Water plants" and t["status"] == "completed" and t["priority"] == "low" and "big one" in t["tags"] for t in data))
    milk = next((t for t in data if t["text"].startswith("Buy milk")), None)
    check("unrecognised stays literal", milk and "due:notadate" in milk["text"] and "rec:2y" in milk["text"] and "key:value" in milk["text"] and not milk["dueDate"])
    pg.click(".foot-undo")
    check("undo removes the import", not any(t["text"] == "Call mom" for t in saved(pg)))
    pg.set_input_files("#todoFile", files=[{"name": "empty.txt", "mimeType": "text/plain", "buffer": b"\n\n"}])
    check("blank file refused", pg.locator("#todoModal[open]").count() == 0)

    # row 12: print shows only the filtered titles
    pg.click("[data-view=all]")
    pg.fill("#searchInput", "Alpha")
    pg.wait_for_function("""() => {
        const tasks = [...document.querySelectorAll('.task')];
        return tasks.length > 0 && tasks.every(task => task.innerText.includes('Alpha'));
    }""")
    pg.emulate_media(media="print")
    pg.evaluate("window.dispatchEvent(new Event('beforeprint'))")
    shown = pg.evaluate("Array.from(document.querySelectorAll('.task')).filter(e=>e.offsetParent!==null).map(e=>e.innerText)")
    check("only filtered titles", len(shown) >= 1 and all("Alpha" in s for s in shown))
    body = pg.evaluate("document.body.innerText")
    check("no hidden notes", "SECRETNOTE" not in body)
    check("controls hidden in print", not pg.is_visible("#tools") and not pg.is_visible(".views") and not pg.is_visible("#quickForm") and not pg.is_visible(".item-actions >> nth=0"))
    check("print heading", "Alpha" in pg.inner_text("#printHead") and pg.is_visible("#printHead"))
    pg.emulate_media(media="screen")
    check("print heading hidden on screen", not pg.is_visible("#printHead"))
    pg.fill("#searchInput", "")

    # item links: web addresses and pages next to this one can be tapped, nothing else becomes a link
    ctx3 = browser.new_context(viewport={"width": 390, "height": 844})   # its own storage: the checks below reload the first page
    pg3 = ctx3.new_page()
    pg3.on("pageerror", lambda e: errors.append(str(e)))
    pg3.goto(url)
    seed(pg3, [task("l1", "With links", references=["https://example.org/rules/", "../drizzlediva-weather/#today", "spec_v1.doc", "javascript:alert(1)", "//evil.example"])])
    pg3.reload()
    hrefs = pg3.evaluate("Array.from(document.querySelectorAll('.task a')).map(a=>a.getAttribute('href'))")
    check("only web and neighbouring-page links are tappable", hrefs == ["https://example.org/rules/", "../drizzlediva-weather/#today"])
    check("link names are readable", pg3.locator(".task a").all_inner_texts() == ["example.org/rules", "drizzlediva-weather"])
    check("links open safely", pg3.get_attribute(".task a >> nth=0", "rel") == "noopener noreferrer" and pg3.get_attribute(".task a >> nth=0", "target") == "_blank")
    box = pg3.locator(".task a >> nth=0").bounding_box()
    check("link is easy to tap", bool(box) and box["height"] >= 44 and no_overflow(pg3))
    tpl = json.loads(pg3.evaluate("document.getElementById('dd-bundled-checklists').textContent"))
    step = next(i for i in tpl["dji-mini-3-pro-flight-checklist"]["items"] if i["text"].startswith("Check Weather"))
    check("weather step links to DrizzleDiva", step["references"] == ["../drizzlediva-weather/#today"])
    ctx3.close()

    # offline reload, desktop width
    ctx.set_offline(True)
    pg.reload()
    check("offline reload keeps tasks", pg.locator(".task").count() >= 4)
    ctx.set_offline(False)
    pg.set_viewport_size({"width": 1280, "height": 800})
    check("fits desktop", no_overflow(pg))
    pg.set_viewport_size({"width": 390, "height": 844})
    check("fits phone at end", no_overflow(pg))

    # nothing to export paths
    pg2 = ctx.new_page()
    pg2.goto(url)
    seed(pg2, [task("u1", "Only undated")])
    pg2.reload()
    open_tools(pg2)
    got = False
    try:
        with pg2.expect_download(timeout=1500):
            pg2.click("#exportIcsBtn")
        got = True
    except Exception:
        got = False
    check("no events means no file", not got and "no open tasks" in pg2.inner_text("#footbar").lower())

    # quota failure must not report a successful import
    pg3 = ctx.new_page()
    pg3.goto(url)
    seed(pg3, [task("keep", "Keep this task")])
    pg3.reload()
    open_tools(pg3)
    before = json.dumps(saved(pg3))
    pg3.evaluate("""() => {
        window.realSet = Storage.prototype.setItem;
        Storage.prototype.setItem = function(k, v) {
            if (k === 'Done-Depot_v1_base') throw new DOMException('full', 'QuotaExceededError');
            return window.realSet.call(this, k, v);
        };
    }""")
    incoming = json.dumps({"app": "Done Depot", "schemaVersion": 2, "exportedAt": "2026-12-17T00:00:00.000Z", "data": {"checklistName": "Imported", "items": [task("new", "Imported task")]}})
    pg3.set_input_files("#importFile", files=[{"name": "in.json", "mimeType": "application/json", "buffer": incoming.encode()}])
    pg3.wait_for_selector("#replaceModal[open]")
    pg3.click("#confirmReplaceBtn")
    pg3.wait_for_timeout(600)
    pg3.evaluate("() => { if (window.realSet) Storage.prototype.setItem = window.realSet; }")
    after = json.dumps(saved(pg3))
    foot = pg3.inner_text("#footbar").lower() if pg3.locator("#footbar").count() else ""
    check("quota import keeps the previous list " + after + " " + foot, after == before and "imported task" not in pg3.inner_text("body").lower())
    check("quota import does not claim success " + foot, "imported 1 task" not in foot)

    check("no page errors " + str(errors), not errors)
    browser.close()

print(f"{sum(ok)}/{len(ok)} PASS")
sys.exit(0 if all(ok) else 1)
