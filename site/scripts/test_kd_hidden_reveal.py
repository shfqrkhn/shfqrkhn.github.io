"""Playwright: course reveal targets stay hidden until the learner acts.
Run from anywhere: python site/scripts/test_kd_hidden_reveal.py
Called from builder/selftest.py when Playwright is installed."""
from __future__ import annotations

import functools
import http.server
import sys
import threading
import time

_SCRIPT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _SCRIPT)

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)

COURSE = "courses/balancebuddy-accounting/index.html"
MAX_CARDS = 48


def check(out: list[bool], name: str, ok: bool, info: str = "") -> None:
    out.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok or not info else "  " + info))


def is_hidden(pg, sel: str) -> bool | None:
    return pg.evaluate(
        """(sel) => {
          const e = document.querySelector(sel);
          if (!e) return null;
          const hidden = e.hidden || e.hasAttribute('hidden');
          const cs = getComputedStyle(e);
          const shown = cs.display !== 'none' && cs.visibility !== 'hidden' && e.getClientRects().length > 0;
          return hidden && !shown;
        }""",
        sel,
    )


def all_hidden(pg, selector: str) -> bool:
    return pg.evaluate(
        """(sel) => {
          const nodes = [...document.querySelectorAll(sel)];
          if (!nodes.length) return false;
          return nodes.every((e) => {
            const cs = getComputedStyle(e);
            const shown = cs.display !== 'none' && cs.visibility !== 'hidden' && e.getClientRects().length > 0;
            return (e.hidden || e.hasAttribute('hidden')) && !shown;
          });
        }""",
        selector,
    )


def run_suite() -> list[bool]:
    out: list[bool] = []
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            ctx = br.new_context(viewport={"width": 390, "height": 800})
            pg = ctx.new_page()
            pg.goto(base + COURSE, wait_until="load")
            pg.wait_for_selector("#side a", timeout=20000)
            chap = pg.evaluate(
                """() => [...document.querySelectorAll('#side a')]
                  .map((a) => a.getAttribute('href'))
                  .find((h) => h && h.startsWith('#c-'))"""
            )
            check(out, "course exposes a lesson hash", bool(chap), chap or "")
            pg.evaluate("h => { location.hash = h; }", chap)
            pg.wait_for_selector(".lp-card", timeout=20000)
            check(out, "back button hidden on first card", is_hidden(pg, ".lp-nav button.btn:not(.primary)") is True)
            found_terms = False
            hidden_rv = 0
            for _ in range(MAX_CARDS):
                hidden_rv = max(
                    hidden_rv,
                    pg.evaluate("() => [...document.querySelectorAll('.rv')].filter((e) => e.hidden).length"),
                )
                if pg.locator(".flip .fd").count() > 0:
                    found_terms = True
                    break
                if pg.locator(".lp-nav .btn.primary").is_disabled():
                    break
                pg.click(".lp-nav .btn.primary")
                pg.wait_for_timeout(120)
            check(out, "lesson reaches a key-terms card", found_terms)
            if found_terms:
                check(out, "term definitions hidden before tap", all_hidden(pg, ".flip .fd"))
                fd = pg.locator(".flip .fd").first
                flip = pg.locator("button.flip").first
                flip.click()
                pg.wait_for_timeout(80)
                check(
                    out,
                    "term definition visible after tap",
                    pg.evaluate(
                        """() => {
                          const e = document.querySelector('.flip .fd');
                          if (!e || e.hidden) return false;
                          const cs = getComputedStyle(e);
                          return cs.display !== 'none' && e.getClientRects().length > 0;
                        }"""
                    ),
                )
                flip.click()
                check(out, "term definition hides again on second tap", all_hidden(pg, ".flip .fd"))
            check(out, "at least one reveal target (.rv) starts hidden", hidden_rv > 0, str(hidden_rv))
            ctx.close()
            br.close()
    finally:
        srv.shutdown()
    return out


def main() -> int:
    results = run_suite()
    failed = sum(1 for x in results if not x)
    print("\n%d checks, %d failed" % (len(results), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())