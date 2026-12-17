"""WidgetWhisperer Phase 9 smoke on the built reader at phone width."""
import datetime as dt
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[3] / "site"
REL = "guides/widgetwhisperer-care-guides/index.html"


def main():
    results, errors = [], []

    def check(name, cond):
        results.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + name)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 840})
        page.set_default_timeout(5000)
        page.on("pageerror", lambda error: errors.append(str(error)))
        url = (SITE / REL).as_uri()

        def go(route):
            page.goto(url + "#" + route)
            page.wait_for_function("r => location.hash === '#' + r && !!document.querySelector('main h1')", arg=route)
            page.wait_for_timeout(80)

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def export():
            go("me")
            with page.expect_download() as dl:
                button("Save progress file").click()
            return json.loads(dl.value.path().read_text(encoding="utf-8"))

        def restore(data, action):
            page.locator("#rf").set_input_files({
                "name": "progress.json", "mimeType": "application/json", "buffer": json.dumps(data).encode()
            })
            button(action).click()

        def fits():
            return page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

        today = dt.date.today()
        try:
            go("care")
            tasks = page.locator(".care-task")
            check("empty schedule", tasks.count() == 3 and "No reminder" in tasks.first.inner_text())
            task = tasks.first
            date = task.get_by_label("Last done")
            days = task.get_by_label("Repeat after (days)")
            keep = task.get_by_role("button", name="Save reminder")
            date.fill(str(today + dt.timedelta(days=1)))
            days.fill("10")
            keep.click()
            check("reject future dates", "No reminder" in task.inner_text())
            date.fill(str(today - dt.timedelta(days=12)))
            days.fill("3651")
            keep.click()
            check("reject oversized interval", "No reminder" in task.inner_text())
            days.fill("10")
            keep.press("Enter")
            due = str(today - dt.timedelta(days=2))
            page.reload()
            check("next date and overdue status", due in task.inner_text() and "overdue" in task.inner_text())
            check("schedule fits", fits())
            for chapter in ["quest-devmode", "cast-setup"]:
                go("c-" + chapter)
                page.locator(f"main a[href='#steps-{chapter}']").click()
                button("Show next step").press("Enter")
                page.reload()
                check(chapter + " resumes on reload", "Step 2 of 4" in page.inner_text("main") and fits())
                go("care")
                link = page.locator(f"main a[href='#steps-{chapter}']")
                check(chapter + " resume link", "Resume step 2" in link.inner_text())
                link.click()
                button("Previous step").click()
                for i in range(3):
                    button("Show next step").click()
                button("Finish procedure").click()
                check(chapter + " completion", "Procedure complete" in page.inner_text("main"))
                button("Start over").click()
                button("Show next step").click()
            data = export()
            check("file has both positions and reminder", data["data"]["steps"] == {"cast-setup": 1, "quest-devmode": 1} and data["data"]["care"]["descale"]["days"] == 10)
            go("care")
            task.get_by_role("button", name="Clear reminder").click()
            check("clear reminder", "No reminder" in task.inner_text())
            data["data"]["care"]["clean"] = {"last": "2026-02-31", "days": -4}
            data["data"]["steps"]["quest-devmode"] = 9999
            go("me")
            restore(data, "Replace my progress")
            go("care")
            check("valid reminder restored", due in task.inner_text())
            check("bad date and position dropped", "No reminder" in tasks.nth(1).inner_text() and "Step mode" in page.locator("main a[href='#steps-quest-devmode']").inner_text())
            go("steps-cast-setup")
            check("valid setup restored", "Step 2 of 4" in page.inner_text("main"))
        except Exception as exc:
            print(exc)
            check("all interactions completed", False)
        check("no page errors", not errors)
        if errors:
            print(errors)
        browser.close()
    print(f"{sum(results)}/{len(results)} PASS")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()

