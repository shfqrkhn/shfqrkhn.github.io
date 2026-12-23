"""Offline Phase 10 checks for levellore."""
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


if __name__ == "__main__":
    run_local("guides/levellore-game-guides/index.html", test_levellore_baseline)
