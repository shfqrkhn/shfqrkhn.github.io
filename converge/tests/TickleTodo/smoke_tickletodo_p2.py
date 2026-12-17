"""Phase 9 TickleTodo checks against the built page."""
import csv
import io
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

page = pathlib.Path(__file__).resolve().parents[3] / "site/apps/tickletodo-tasks/index.html"
url = page.as_uri()
ok, errors = [], []


def check(name, cond):
    ok.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name)


with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

    def download(selector):
        with pg.expect_download() as event:
            pg.click(selector)
        return event.value.path().read_text(encoding="utf-8-sig")

    pg.goto(url)
    pg.clock.set_fixed_time("2027-03-01T15:00:00Z")
    pg.reload()
    pg.click("#barAddBtn")
    pg.fill("#itemText", "Walk")
    pg.fill("#itemDueDate", "2027-03-01")
    pg.select_option("#itemRepeat", "weekly")
    pg.fill("#repeatInterval", "2")
    for day in ("1", "3"):
        pg.check(f'#repeatDays input[value="{day}"]')
    pg.click('#itemForm [type="submit"]')
    pg.click(".skip-btn")
    pg.click("[data-view=month]")
    check("Wednesday marked", pg.is_visible('[data-day="2027-03-03"].due'))
    check("month fits phone", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    pg.click('[data-day="2027-03-03"]')
    pg.click(".item-checkbox")
    check("next active week skips a week", pg.is_visible('[data-day="2027-03-15"].due'))
    pg.click("[data-view=all]")
    for title in ("Alpha", "Beta"):
        pg.fill("#quickInput", title)
        pg.press("#quickInput", "Enter")
    pg.click("[data-view=unscheduled]")
    check("two undated", pg.inner_text("#countUnscheduled") == "2" and pg.locator(".task").count() == 2)
    pg.click("#bulkMode")
    pg.click("#pickVisible")
    pg.click("#bulkHigh")
    check("bulk priority", pg.locator(".prio-high").count() == 2)
    pg.click(".foot-undo")
    check("undo both", pg.locator(".prio-high").count() == 0)
    pg.click("[data-view=all]")
    pg.click("#tools summary")
    pg.select_option("#sortSelect", "manual")
    row = pg.locator('.task[aria-level="1"]').last
    task_id = row.get_attribute("data-id")
    target = pg.locator(f'.task[data-id="{task_id}"]')
    target.locator(".item-checkbox").first.press("Alt+ArrowRight")
    check("indent", target.get_attribute("aria-level") == "2")
    target.locator(".item-checkbox").first.press("Alt+ArrowLeft")
    check("outdent", target.get_attribute("aria-level") == "1")
    pg.reload()
    if not pg.is_visible("#exportBtn"):
        pg.click("#tools summary")
    items = json.loads(download("#exportBtn"))["data"]["items"]
    walk = next(t for t in items if t["text"] == "Walk" and t["status"] == "pending")
    check("saved repeat", walk["interval"] == 2 and walk["weekdays"] == [1, 3])
    rows = list(csv.DictReader(io.StringIO(download("#exportCsvBtn"))))
    check("CSV repeat", any(r["interval"] == "2" and r["weekdays"] == "1 3" for r in rows))
    check("phone width", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    check("no errors " + str(errors), not errors)
    browser.close()

print(f"{sum(ok)}/{len(ok)} PASS")
sys.exit(0 if all(ok) else 1)
