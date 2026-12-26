"""Offline Phase 10 checks for stashsensei."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_local_pages import run_local


def test_stashsensei_baseline(page):
    from smoke_reconcile import IDB, SEED
    deadline = time.monotonic() + 30  # wait_for_function does not await a promise
    while not page.evaluate("async()=> (await indexedDB.databases()).some(d=>d.name==='FrugalFerretDB')"):
        assert time.monotonic() < deadline, 'the app database was never created'
        page.wait_for_timeout(50)
    page.evaluate(IDB.replace("return await (new Function('db','run','arg','return (async()=>{'+js+'})()'))(db,run,arg)",SEED), ["", None])
    page.goto(page.url + "#/accounts/1")
    page.reload()
    page.wait_for_selector("#ff-recon")
    assert page.locator("#ff-recon-rows").count() == 1


if __name__ == "__main__":
    run_local("apps/stashsensei-budget/index.html", test_stashsensei_baseline)
