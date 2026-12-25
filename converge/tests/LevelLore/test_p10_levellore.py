"""Offline Phase 10 checks for levellore."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_local_pages import run_local


def test_levellore_baseline(page):
    page.evaluate("""() => {
        document.querySelector("#desired-heat").value = "7";
        document.querySelector("#preset-name").value = "First route";
        document.querySelector("#preset-save").click();
        document.querySelector("#desired-heat").value = "10";
        document.querySelector("#preset-name").value = "Second route";
        document.querySelector("#preset-save").click();
    }""")
    page.reload()
    page.evaluate("""() => {
        document.querySelector("#preset-list").value = "First route";
        document.querySelector("#preset-apply").click();
    }""")
    assert page.locator("#desired-heat").input_value() == "7"
    assert page.locator("#preset-list option").count() == 2
    assert page.evaluate("localStorage.getItem('hades-eris-protocol.runs.v1')") is None


def test_levellore_backup_holds_the_spoiler_choice(page):
    spoilers = "()=>document.documentElement.getAttribute('data-spoilers')"
    toggle = "()=>document.querySelector('.js-spoiler-toggle').click()"
    if page.evaluate(spoilers) != "shown":
        page.evaluate(toggle)
    with page.expect_download() as download:
        page.evaluate("()=>document.getElementById('export-ticks').click()")
    saved = Path(download.value.path()).read_bytes()
    assert json.loads(saved)["spoilers"] == "shown", saved
    page.evaluate(toggle)
    assert page.evaluate(spoilers) == "hidden"
    page.set_input_files("#import-file", files=[{"name": "t.json", "mimeType": "application/json", "buffer": saved}])
    page.wait_for_function("()=>document.documentElement.getAttribute('data-spoilers')==='shown'")
    assert page.evaluate("localStorage.getItem('hades-eris-protocol.spoilers')") == "shown"


if __name__ == "__main__":
    run_local("guides/levellore-game-guides/index.html", test_levellore_baseline, test_levellore_backup_holds_the_spoiler_choice)
