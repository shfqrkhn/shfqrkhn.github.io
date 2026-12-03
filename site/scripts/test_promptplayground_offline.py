"""PromptPlayground offline built-ins and factory reset. Needs Playwright."""
import http.server
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)


def check(msg, cond):
    print(("PASS " if cond else "FAIL ") + msg)
    return cond


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass


def wait_sw(page, timeout_s=20):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if page.evaluate("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller)"):
            return True
        page.wait_for_timeout(200)
    return False


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]
app = base + "tools/promptplayground-ai-chat/"

results = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    fresh = browser.new_context()
    fresh_page = fresh.new_page()
    fresh_page.goto(app + "#prompts", wait_until="load", timeout=60000)
    wait_sw(fresh_page)
    fresh_page.wait_for_function(
        """() => {
    const m = document.getElementById('pp-msg');
  const s = document.getElementById('pp-save');
  if (!m || !s) return false;
  if ((s.textContent || '').trim() === 'Loading') return false;
  return true;
  }""",
        timeout=30000,
    )
    load_err = fresh_page.evaluate(
        """() => (document.getElementById('pp-msg') || {}).textContent || ''"""
    )
    results.append(
        check(
            "fresh profile shows no built-in load error",
            "could not be loaded" not in load_err.lower(),
        )
    )
    builtin_n = fresh_page.evaluate(
        """() => document.querySelectorAll('#pp-list .pi').length"""
    )
    results.append(check("fresh profile lists built-in prompts", builtin_n >= 39))
    fresh.close()

    ctx = browser.new_context()
    page = ctx.new_page()
    page.goto(app, wait_until="load", timeout=60000)
    wait_sw(page)

    page.evaluate(
        """() => {
    localStorage.setItem('omn.apps.promptpantry-library.v1', JSON.stringify([{id:'personal-1',title:'Personal',body:'hi',tags:[]}]));
    localStorage.setItem('omn.apps.promptpantry-builtin-favs.v1', JSON.stringify(['oi-compact-contract']));
  }"""
    )
    page.evaluate(
        """async () => {
    const r = await fetch('./data/prompts.json');
    return r.ok ? (await r.json()).length : -1;
  }"""
    )
    ctx.set_offline(True)
    count = page.evaluate(
        """async () => {
    const r = await fetch('./data/prompts.json');
    if (!r.ok) return -1;
    return (await r.json()).length;
  }"""
    )
    results.append(check("offline fetch returns 39 built-in prompts", count == 39))

    ctx.set_offline(False)
    page.wait_for_function(
        "() => !!(window.OmnevumReset && window.OmnevumReset.resetApp)",
        timeout=30000,
    )
    page.evaluate("async () => { await window.OmnevumReset.resetApp('modeltab'); }")
    personal = page.evaluate("() => localStorage.getItem('omn.apps.promptpantry-library.v1')")
    favs = page.evaluate("() => localStorage.getItem('omn.apps.promptpantry-builtin-favs.v1')")
    results.append(check("factory reset clears personal prompts", personal is None))
    results.append(check("factory reset clears built-in favourites", favs is None))

    ctx.set_offline(True)
    count2 = page.evaluate(
        """async () => {
    const r = await fetch('./data/prompts.json');
    if (!r.ok) return -1;
    return (await r.json()).length;
  }"""
    )
    results.append(check("built-ins still available offline after reset", count2 == 39))
    browser.close()
srv.shutdown()
if not all(results):
    print("test_promptplayground_offline: FAIL")
    sys.exit(1)
print("test_promptplayground_offline: OK")
