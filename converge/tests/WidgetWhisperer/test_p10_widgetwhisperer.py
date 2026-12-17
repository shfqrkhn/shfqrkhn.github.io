"""Phase 10 WidgetWhisperer: leap-day care reminder, calendar export and annual cost sim."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "KD-App"))
from p10_kd_course import fits, go, result, sim_ok, skip_guess, run

KIND, SLUG = "guides", "widgetwhisperer-care-guides"


def unfold(text):
    import re
    return re.sub(r"\r?\n[ \t]", "", text).splitlines()


def test_widgetwhisperer_baseline(page):
    go(page, KIND, SLUG, "care")
    task = page.locator(".care-task").first
    task.get_by_label("Last done").fill("2028-02-28")
    task.get_by_label("Repeat after (days)").fill("1")
    task.get_by_role("button", name="Save reminder").click()
    assert "No reminder" in task.inner_text()
    task.get_by_label("Last done").fill("2024-02-28")
    task.get_by_label("Repeat after (days)").fill("1")
    task.get_by_role("button", name="Save reminder").click()
    assert "2024-02-29" in task.inner_text()
    go(page, KIND, SLUG, "c-quest-devmode")
    page.locator("main a[href='#steps-quest-devmode']").click()
    page.get_by_role("button", name="Show next step").click()
    page.reload()
    page.wait_for_selector("main h1")
    assert "Step 2 of" in page.inner_text("main")
    go(page, KIND, SLUG, "care")
    assert "2024-02-29" in page.locator(".care-task").first.inner_text()
    fits(page)


def test_widgetwhisperer_2(page):
    go(page, KIND, SLUG, "care")
    task = page.locator(".care-task").first
    task.get_by_label("Last done").fill("2024-02-28")
    task.get_by_label("Repeat after (days)").fill("1")
    task.get_by_role("button", name="Save reminder").click()
    with page.expect_download(timeout=10000) as event:
        page.get_by_role("button", name="Download care calendar (.ics)").click()
    first = unfold(event.value.path().read_bytes().decode("utf8"))
    uids = [line[4:] for line in first if line.startswith("UID:")]
    dates = [line.split(":")[1] for line in first if line.startswith("DTSTART")]
    assert len(uids) == 1 and dates == ["20240229"]
    task.get_by_label("Last done").fill("2024-02-29")
    task.get_by_role("button", name="Save reminder").click()
    with page.expect_download(timeout=10000) as event:
        page.get_by_role("button", name="Download care calendar (.ics)").click()
    again = unfold(event.value.path().read_bytes().decode("utf8"))
    assert [line[4:] for line in again if line.startswith("UID:")] == uids
    assert [line.split(":")[1] for line in again if line.startswith("DTSTART")] == ["20240301"]
    fits(page)


def test_widgetwhisperer_3(page):
    sim_ok(page, KIND, SLUG, "annual-cost", [("H5/47 standard per year", 53.33, 0.02)])
    skip_guess(page)
    slider = page.get_by_label("Years you keep the battery", exact=True)
    assert slider.get_attribute("min") == "1"
    slider.fill("1")
    page.wait_for_timeout(40)
    assert abs(result(page, "H5/47 standard per year") - 159.99) <= 0.02
    slider.fill("3")
    page.wait_for_timeout(40)
    assert abs(result(page, "H5/47 standard per year") - (159.99 / 3)) <= 0.02
    fits(page)


if __name__ == "__main__":
    run([
        ("test_widgetwhisperer_baseline", test_widgetwhisperer_baseline),
        ("test_widgetwhisperer_2", test_widgetwhisperer_2),
        ("test_widgetwhisperer_3", test_widgetwhisperer_3),
    ])
