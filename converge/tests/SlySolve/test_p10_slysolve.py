"""Offline Phase 10 checks for slysolve."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_local_pages import run_local


def test_slysolve_baseline(page):
    board = page.locator("#board button")
    original = board.evaluate_all("cells => cells.map(cell => cell.getAttribute('aria-pressed'))")
    board.first.click()
    changed = board.evaluate_all("cells => cells.map(cell => cell.getAttribute('aria-pressed'))")
    assert original != changed
    saved = page.evaluate("JSON.stringify(localStorage)")
    page.locator("#replay").click()
    page.locator("#replayPrev").click()
    assert page.locator("#replayPosition").inner_text() == "Move 0 of 1"
    assert page.locator("#replayBoard .cell").evaluate_all("cells => cells.map(cell => String(cell.classList.contains('replay-on')))") == original
    page.locator("#replayNext").click()
    assert page.locator("#replayPosition").inner_text() == "Move 1 of 1"
    page.locator("#replay-dialog").get_by_role("button", name="Close").click()
    assert board.evaluate_all("cells => cells.map(cell => cell.getAttribute('aria-pressed'))") == changed
    assert page.evaluate("JSON.stringify(localStorage)") == saved


if __name__ == "__main__":
    run_local("games/dicedigest-board-game-guides/index.html#puzzles", test_slysolve_baseline)
