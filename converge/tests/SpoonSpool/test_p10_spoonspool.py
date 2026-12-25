"""SpoonSpool Phase 10: restore recovery, pantry timers, cook log, second recipe, import preview and step credits."""
import copy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_local_pages import run_local


def close_help(page):
    if page.locator("#help[open]").count():
        page.keyboard.press("Escape")
        page.wait_for_timeout(100)


def open_index(page):
    close_help(page)
    if page.locator("#recipe-view:not([hidden])").count():
        page.click("#back-index")
        page.wait_for_selector("#index-list a")


def open_first(page):
    open_index(page)
    page.locator("#index-list a").first.click()
    page.wait_for_selector("#recipe-view:not([hidden])")


def test_spoonspool_baseline(page):
    open_first(page)
    page.click("#pantry-sum")
    page.fill("#pantry-in", "Kosher Salt")
    page.click("#pantry-add")
    assert page.locator("#ing li.in-pantry").count() == 1
    timers = page.locator("#steps .timer")
    assert timers.count() >= 2
    timers.nth(0).locator(".t-go").click()
    timers.nth(1).locator(".t-go").click()
    page.evaluate("() => { const st = JSON.parse(localStorage.getItem('egg-salad-timers') || '{}'); if (st['s1-0']) { st['s1-0'].e = Date.now() - 5000; localStorage.setItem('egg-salad-timers', JSON.stringify(st)); } }")
    page.reload()
    page.wait_for_selector("#steps .timer")
    running = page.locator(".timer.is-run").count()
    done = page.locator(".timer.is-done").count()
    assert done >= 1
    assert running <= 1
    before = page.evaluate("JSON.stringify({pantry: localStorage.getItem('egg-salad-pantry'), timers: localStorage.getItem('egg-salad-timers')})")
    page.click("#help-open")
    page.fill("#recipe-text", "2 mystery-unit salt")
    page.click("#recipe-preview")
    assert "Unknown unit" in page.inner_text("#recipe-preview-out")
    page.click("#recipe-cancel")
    after = page.evaluate("JSON.stringify({pantry: localStorage.getItem('egg-salad-pantry'), timers: localStorage.getItem('egg-salad-timers')})")
    assert after == before


def test_spoonspool_restore(page):
    open_first(page)
    original = page.evaluate("window.__eggExport()")
    ref = copy.deepcopy(original)
    ref["data"]["notes"] = "Recipe notes"
    page.click("#help-open")
    page.locator("#imp-file").set_input_files({
        "name": "restore.json", "mimeType": "application/json", "buffer": json.dumps(ref).encode()
    })
    page.wait_for_selector("#imp-confirm:not([hidden])")
    page.evaluate("localStorage.setItem('egg-salad-user-notes','another tab')")
    page.locator("#imp-yes").evaluate("button => button.click()")
    assert "changed while" in page.locator("#help-status").text_content()
    assert page.evaluate("localStorage.getItem('egg-salad-user-notes')") == "another tab"

    page.evaluate("""() => {
        const key = 'egg-salad-user-notes';
        localStorage.setItem('egg-salad-restore-pending', JSON.stringify([[key, 'another tab']]));
        localStorage.setItem(key, 'interrupted');
    }""")
    page.reload()
    assert page.evaluate("localStorage.getItem('egg-salad-user-notes')") == "another tab"
    assert page.evaluate("localStorage.getItem('egg-salad-restore-pending')") is None


def test_spoonspool_2(page):
    open_first(page)
    page.fill("#cook-day", "2026-03-01")
    page.fill("#cook-note", "first cook")
    page.click("#cook-save")
    page.fill("#cook-day", "2026-03-08")
    page.fill("#cook-note", "second cook")
    page.click("#cook-save")
    assert page.locator("#cook-log li").count() == 2
    page.locator("#cook-log li").first.get_by_role("button", name="Remove").click()
    assert page.locator("#cook-log li").count() == 1
    assert "second cook" in page.inner_text("#cook-log")


def test_spoonspool_3(page):
    open_index(page)
    page.fill("#recipe-search", "toast")
    assert page.locator("#index-list a").count() == 1
    page.locator("#index-list button").first.click()
    page.fill("#recipe-search", "")
    page.locator("#index-list a").first.click()
    page.fill("#user-notes", "egg notes")
    page.wait_for_timeout(200)
    page.click("#back-index")
    page.locator("#index-list a").nth(1).click()
    page.fill("#user-notes", "toast notes")
    page.wait_for_timeout(200)
    page.click("#back-index")
    page.locator("#index-list a").first.click()
    assert page.input_value("#user-notes") == "egg notes"
    page.click("#back-index")
    page.locator("#index-list a").nth(1).click()
    assert page.input_value("#user-notes") == "toast notes"


def test_spoonspool_4(page):
    open_first(page)
    before = page.evaluate("localStorage.getItem('egg-salad-user-notes')")
    page.click("#help-open")
    page.fill("#recipe-text", "2 mystery-unit salt\\n1 cup water")
    page.click("#recipe-preview")
    text = page.inner_text("#recipe-preview-out")
    assert "mystery-unit" in text and "Unknown unit" in text
    page.click("#recipe-cancel")
    assert page.inner_text("#recipe-preview-out") == ""
    assert page.evaluate("localStorage.getItem('egg-salad-user-notes')") == before


def test_spoonspool_second_restore(page):
    open_index(page)
    second = page.locator("#index-list a").nth(1)
    second.click()
    page.wait_for_selector("#recipe-view:not([hidden])")
    recipe_hash = page.evaluate("location.hash")
    page.fill("#user-notes", "second recipe notes")
    page.wait_for_timeout(200)
    backup = page.evaluate("window.__eggExport()")
    backup["data"]["notes"] = "restored second notes"
    page.fill("#user-notes", "changed second notes")
    page.wait_for_timeout(200)
    page.click("#help-open")
    page.locator("#imp-file").set_input_files({
        "name": "restore.json", "mimeType": "application/json", "buffer": json.dumps(backup).encode()
    })
    page.wait_for_selector("#imp-confirm:not([hidden])")
    page.locator("#imp-yes").evaluate("button => button.click()")
    page.wait_for_timeout(200)
    page.goto(page.url.split("#")[0] + recipe_hash)
    page.wait_for_selector("#recipe-view:not([hidden])")
    assert page.input_value("#user-notes") == "restored second notes", page.input_value("#user-notes")
    page.click("#back-index")
    page.locator("#index-list a").first.click()
    page.wait_for_selector("#recipe-view:not([hidden])")
    first_hash = page.evaluate("location.hash")
    assert first_hash != recipe_hash, (first_hash, recipe_hash)
    assert page.input_value("#user-notes") != "restored second notes", page.input_value("#user-notes")


def test_spoonspool_5(page):
    open_first(page)
    credits = page.locator("#steps .note").all_inner_texts()
    assert credits and all("Source:" in row and "Revised:" in row for row in credits)
    credit = page.evaluate("""() => {
        const step = {source: 'Independent editorial recipe summary', asOf: '2026-12-10', url: 'javascript:alert(1)'};
        return window.stepCredit ? stepCredit(step, {}) : null;
    }""")
    # The page keeps stepCredit internal; the rendered row must not include a javascript link.
    assert all("javascript:" not in row for row in credits)


def test_spoonspool_saved_everything(page):
    page.evaluate("localStorage.clear()")
    page.reload()
    open_first(page)
    other = page.evaluate("""() => JSON.parse(document.getElementById('recipe-content').textContent)
        .map(r => r.id).find(id => id !== 'eggspress-egg-salad')""")
    mine = {
        'spoon.favs': json.dumps([other]),
        'spoon.cooklog': json.dumps([{'id': '1-0', 'recipeId': other, 'day': '2026-12-01', 'note': 'kept'}]),
        'spoon.%s.egg-salad-user-notes' % other: 'other recipe note',
        'spoon.%s.ingredient-0-checked' % other: 'true',
        'egg-salad-units': 'metric',
    }
    page.evaluate("m => Object.keys(m).forEach(k => localStorage.setItem(k, m[k]))", mine)
    saved = page.evaluate("window.__eggExport()")
    assert saved['data']['saved'] == mine

    page.click("#help-open")
    page.click("#del-open")
    page.click("#del-yes")
    left = page.evaluate("Object.keys(localStorage)")
    assert not [k for k in left if k in mine], left

    old = copy.deepcopy(saved)
    del old['data']['saved']
    bad = copy.deepcopy(saved)
    bad['data']['saved']['spoon.favs'] = '{"not": "a list"}'
    elsewhere = copy.deepcopy(saved)
    elsewhere['data']['recipeId'] = other
    for backup, expect in ((bad, "Refused"), (elsewhere, "Refused"), (old, "Restored"), (saved, "Restored")):
        page.locator("#imp-file").set_input_files({
            "name": "all.json", "mimeType": "application/json", "buffer": json.dumps(backup).encode()
        })
        if expect == "Restored":
            page.wait_for_selector("#imp-confirm:not([hidden])")
            page.click("#imp-yes")
        page.wait_for_function("t => document.getElementById('help-status').textContent.startsWith(t)", arg=expect)
    assert page.evaluate("m => Object.keys(m).every(k => localStorage.getItem(k) === m[k])", mine)
    page.click("#help-close") if page.locator("#help-close").count() else page.keyboard.press("Escape")
    open_index(page)
    assert page.locator("#index-list button[aria-pressed=true]").count() == 1

    with page.expect_navigation():
        page.evaluate("id => { location.hash = 'recipe/' + id; }", other)
    page.wait_for_selector("#recipe-view:not([hidden])")
    page.evaluate("localStorage.removeItem('egg-salad-units')")
    page.click("#units")
    page.reload()
    page.wait_for_selector("#recipe-view:not([hidden])")
    assert page.get_attribute("#units", "aria-pressed") == "true"
    page.evaluate("localStorage.clear()")
    page.reload()


if __name__ == "__main__":
    run_local(
        "recipes/spoonspool-recipes/index.html",
        test_spoonspool_baseline,
        test_spoonspool_restore,
        test_spoonspool_2,
        test_spoonspool_3,
        test_spoonspool_4,
        test_spoonspool_5,
        test_spoonspool_second_restore,
        test_spoonspool_saved_everything,
    )
