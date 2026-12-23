"""KD-App Phase 9 smoke on the built reader at phone width."""
import datetime as dt
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[3] / "site"
REL = "courses/ampauditor-energy-audit/index.html"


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
            go("me")
            page.locator("#review-stats summary").click()
            check("empty history", "No answers yet" in page.inner_text("main"))
            page.get_by_label("Target recall").select_option("80")
            page.get_by_label("Text size").select_option("130")
            page.get_by_label("Line spacing").select_option("2")
            page.reload()
            check("reading settings survive reload", page.evaluate(
                "Math.abs(parseFloat(getComputedStyle(document.documentElement).fontSize)-20.8)<0.1 && document.documentElement.style.getPropertyValue('--lh') === '2'"
            ))
            check("settings fit", fits())
            go("drill")
            page.get_by_label("Session size").select_option("20")
            button("Apply and start practice").press("Enter")
            check("20-card session", page.locator(".q").count() == 20)
            page.get_by_label("Chapter", exact=True).select_option("audit-plan")
            button("Apply and start practice").click()
            check("chapter filter and context", page.locator(".q .context a[href='#r-audit-plan']").count() == page.locator(".q").count() == 2)
            card = page.locator(".q").first
            card.get_by_role("button", name="Show answer").click()
            qid = card.locator(".gr").first.get_attribute("data-q")
            check("80% interval preview", card.locator(".gp").all_inner_texts() == ["today", "in 3 days", "in 8 days", "in 38 days"])
            card.locator(".gr").first.press("1")
            card.locator(".gr").first.press("3")
            check("practice fits", fits())
            go("start")
            check("recall on map", "Predicted recall: 100%" in page.locator(".recall").first.inner_text())
            go("c-audit-plan")
            page.get_by_text("Notes and highlights", exact=True).click()
            page.get_by_label("Lesson notes").fill("Test <em>text</em>")
            page.locator(".kd-mark").first.press("Enter")
            go("r-audit-plan")
            check("highlight in full page", page.locator(".highlighted").count() == 1)
            data = export()
            state = data["data"]
            check("notes in JSON", state["notes"]["audit-plan"] == "Test <em>text</em>")
            check("regrade replaces event", len(state["log"]) == 1 and state["log"][0]["g"] == 3)
            check("preview matches due date", state["qd"][qid]["d"] == str(today + dt.timedelta(days=8)))
            page.locator("#review-stats summary").click()
            check("answer calendar and forecast", page.locator(".kd-day").count() == 58 and page.locator(".kd-day strong").nth(27).inner_text() == page.locator(".kd-day strong").nth(36).inner_text() == "1")
            check("forecast fits", fits())
            state["xp"] = 400
            state["notes"]["audit-plan"] = "conflict"
            state["q"][qid] = "review"
            state["qd"][qid].update(at=1000000000000, last="2001-09-09", reps=12)
            state["log"].extend([None, {"id": [], "at": 10, "g": 0}])
            restore(data, "Merge progress")
            merged = export()["data"]
            check("merge keeps newer rating and higher counters", merged["q"][qid] == "got" and merged["xp"] == 400 and merged["qd"][qid]["reps"] == 12)
            check("merge keeps local notes and deduplicates history", merged["notes"]["audit-plan"].startswith("Test") and len(merged["log"]) == 1)
            state.update(target=0, spacing="bad", size=-1, highlights={"audit-plan": [9999, "2"]})
            restore(data, "Replace my progress")
            clean = export()["data"]
            check("invalid settings default", (clean["target"], clean["spacing"], clean["size"]) == (90, 0, 100) and not clean["highlights"]["audit-plan"])
            state["qd"][qid].update(at=int(dt.datetime.now().timestamp()*1000), last=str(today), d=str(today))
            state["q"][qid] = "got"
            restore(data, "Merge progress")
            check("merge takes newer answer from file", export()["data"]["q"][qid] == "got")
            go("a-power-hours")
            button("Pin this run").click()
            page.locator("main input[type=range]").first.press("ArrowRight")
            values = page.locator(".comparison tbody tr").first.locator("td").all_text_contents()
            check("pinned and live values differ", values[1] != values[2] and fits())
            button("Remove pin").click()
            check("pin removed", not page.locator(".comparison table").count())
            url = (SITE / "courses/bargainbout-negotiation-guide/index.html").as_uri()
            go("a-grid-conflict-modes-0")
            check("grid has four quadrants", page.locator(".kd-grid section").count() == 4)
            for i, name in enumerate(["Competing", "Collaborating", "Avoiding", "Accommodating"]):
                if i == 0:
                    button(name).drag_to(page.locator(".kd-grid section").first)
                else:
                    button(name).press("Enter")
                    page.locator(f"[data-k=t{i}]").press("Enter")
            button("Check").click()
            check("drag and keyboard grid solved", "4 of 4" in page.locator("main [role=status]").first.text_content() and fits())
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

