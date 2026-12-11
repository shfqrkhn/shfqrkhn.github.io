import sys, pathlib, json, tempfile, os
from playwright.sync_api import sync_playwright

page_path = pathlib.Path(__file__).resolve().parents[3] / "site/tools/intelinsight-workbench/index.html"
url = page_path.as_uri()
errors = []
checks = []

def check(name, cond, detail=""):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ((" | " + str(detail)) if detail and not cond else ""))

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    pg.goto(url)
    pg.wait_for_selector("#hashIn")
    # Tools: text hash of "abc"
    pg.fill("#hashIn", "abc")
    pg.click("#hashGo")
    pg.wait_for_function("document.getElementById('hashOut').textContent.indexOf('ba7816bf') >= 0")
    check("text hash of abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad" in pg.inner_text("#hashOut"))
    # Tools: URL with login details gets a warning and the credentials are removed for the case
    pg.fill("#urlIn", "https://user:secret@example.org/a?x=1&y=2")
    pg.click("#urlGo")
    out = pg.inner_text("#urlOut")
    check("URL warns about login details", "login details" in out, out)
    check("URL shows query field count", "Query fields: 2" in out, out)
    check("URL add enabled", pg.is_enabled("#urlAdd"))
    # Tools: time conversion
    pg.fill("#timeIn", "2026-12-10T18:00:00-05:00")
    pg.click("#timeGo")
    check("time converts to UTC", "2026-12-10T23:00:00.000Z" in pg.inner_text("#timeOut"), pg.inner_text("#timeOut"))
    # Tools: hex encode
    pg.fill("#encIn", "Hi")
    pg.click("#hexGo")
    check("hex encode", pg.inner_text("#encOut").strip() == "48 69", pg.inner_text("#encOut"))
    # Case tab
    pg.click("#tabCase")
    check("case panel visible", pg.is_visible("#case"))
    pg.fill("#caseTitle", "Test case")
    pg.fill("#caseQuestion", "Does the filing match?")
    pg.click("#caseSave")
    pg.wait_for_timeout(300)
    pg.fill("#evLabel", "Note one")
    pg.fill("#evText", "hello world")
    pg.click("#evAdd")
    pg.wait_for_function("document.querySelectorAll('#recList li').length === 1")
    check("note added", pg.locator("#recList li").count() == 1)
    # Person step without purpose must be blocked
    pg.check("#person")
    pg.fill("#evLabel", "Person step")
    pg.fill("#evText", "")
    pg.fill("#evSource", "https://example.org/profile")
    pg.click("#evAdd")
    pg.wait_for_timeout(300)
    msg = pg.inner_text("#caseMsg")
    check("person step blocked without purpose", "at least 10 characters" in msg and pg.locator("#recList li").count() == 1, msg)
    # With a purpose it is allowed and logged
    pg.fill("#purpose", "Verify public corporate filing record")
    pg.click("#evAdd")
    pg.wait_for_function("document.querySelectorAll('#recList li').length === 2")
    check("person step allowed with purpose", pg.locator("#purList li").count() == 1)
    pg.uncheck("#person")
    # Custody log verifies
    pg.click("#verify")
    pg.wait_for_function("document.getElementById('status').textContent.indexOf('checks out') >= 0")
    check("custody chain checks out", "checks out: 3 entries" in pg.inner_text("#status"), pg.inner_text("#status"))
    # Search
    pg.fill("#find", "hello")
    pg.wait_for_timeout(100)
    check("search finds note", "1 matches" in pg.inner_text("#findCount"), pg.inner_text("#findCount"))
    pg.fill("#find", "")
    # Persistence across reload
    pg.reload()
    pg.click("#tabCase")
    pg.wait_for_selector("#recList", state="attached")
    check("evidence persists after reload", pg.locator("#recList li").count() == 2)
    check("case title persists", pg.input_value("#caseTitle") == "Test case")
    # Bad restore file is refused
    bad = os.path.join(tempfile.gettempdir(), "intel_bad.json")
    open(bad, "w", encoding="utf-8").write("{not json")
    pg.set_input_files("#restoreFile", bad)
    pg.click("#restoreGo")
    pg.wait_for_timeout(300)
    check("bad restore file refused", "not valid JSON" in pg.inner_text("#caseMsg"), pg.inner_text("#caseMsg"))
    # Wrong format is refused with a clear message
    wrong = os.path.join(tempfile.gettempdir(), "intel_wrong.json")
    open(wrong, "w", encoding="utf-8").write(json.dumps({"format": "other", "version": 1, "case": {}}))
    pg.set_input_files("#restoreFile", wrong)
    pg.click("#restoreGo")
    pg.wait_for_timeout(300)
    check("wrong format refused", "Not an IntelInsight case file" in pg.inner_text("#caseMsg"), pg.inner_text("#caseMsg"))
    # Session-only moves the case out of localStorage
    pg.check("#sessionOnly")
    pg.wait_for_timeout(200)
    in_session = pg.evaluate("sessionStorage.getItem('omn.tools.intelinsight-workbench.v1') !== null")
    in_local = pg.evaluate("localStorage.getItem('omn.tools.intelinsight-workbench.v1') !== null")
    check("session-only uses sessionStorage", in_session and not in_local, (in_session, in_local))
    # Academy and mobile overflow
    pg.click("#tabAcademy")
    check("academy panel visible", pg.is_visible("#academy"))
    overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("no horizontal overflow at 390px", overflow <= 0, overflow)
    browser.close()

print("errors:", errors)
failed = [n for n, ok in checks if not ok]
check("no console or page errors", not errors, errors)
print("total", len(checks), "failed", len(failed))
sys.exit(1 if failed or errors else 0)
