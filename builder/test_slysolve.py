"""SlySolve engine, registry, and optional keyboard smoke (Playwright)."""
import json, os, re, subprocess, sys, tempfile, time

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
SRC = os.path.join(ROOT, "sources", "apps", "APPS-GAME-SlySolve-v0.1.0.html")
MAP = os.path.join(ROOT, "sources", "rebuild", "storage-map.json")
REG = os.path.join(OM, "registry.json")
NODE = os.path.join(ROOT, "sources", "slysolve", "selftest-node.js")
fail = 0


def ok(name, cond, detail=""):
    global fail
    if not cond:
        fail += 1
        print("FAIL " + name + (("  " + detail) if detail else ""))
    else:
        print("PASS " + name)


def main():
    html = open(SRC, encoding="utf-8").read()
    m_id = re.search(r'var APP_ID = "([^"]+)"', html) or re.search(r'APP_ID: "([^"]+)"', html)
    m_key = re.search(r'var KEY = "([^"]+)"', html) or re.search(r'KEY: "([^"]+)"', html)
    ok("page declares APP_ID", bool(m_id), "missing APP_ID")
    ok("page declares storage KEY", bool(m_key), "missing KEY")
    app_id = m_id.group(1) if m_id else ""
    key = m_key.group(1) if m_key else ""
    smap = json.load(open(MAP, encoding="utf-8"))
    ok("storage-map reset id matches registry slug", smap.get("exactKeys", {}).get(key) == app_id, key)
    reg = json.load(open(REG, encoding="utf-8"))
    row = [p for p in reg["pages"] if p.get("id") == app_id]
    ok("single registry row for SlySolve", len(row) == 1, app_id)
    if row:
        ok("registry topic home", row[0].get("topic") == "home")

    demo_path = os.path.join(ROOT, "sources", "slysolve", "demo-mode.js")
    demo_src = open(demo_path, encoding="utf-8").read()
    ok("demo-mode restores hub.prefs on exit", "restoreHubPrefs" in demo_src and "snapshotHubPrefs" in demo_src)
    r = subprocess.run(["node", NODE], cwd=os.path.join(ROOT, "sources", "slysolve"))
    ok("slysolve engine node harness", r.returncode == 0)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("SKIP slysolve keyboard (no Playwright)")
        return fail

    scratch = tempfile.mkdtemp()
    page_html = os.path.join(scratch, "page.html")
    body = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', "", html)
    open(page_html, "w", encoding="utf-8").write(body)
    port = 8844
    import subprocess as sp
    srv = sp.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        cwd=scratch,
        stdout=sp.DEVNULL,
        stderr=sp.DEVNULL,
    )
    url = "http://127.0.0.1:%d/page.html" % port
    time.sleep(0.8)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url)
            page.wait_for_selector("#board")
            page.select_option("#puzzle-pick", "match-tea")
            page.wait_for_timeout(200)
            page.locator("#board").focus()
            for seq in (
                ["ArrowRight", "Space"],
                ["ArrowDown", "ArrowRight", "Space"],
                ["ArrowDown", "ArrowLeft", "ArrowLeft", "Space"],
            ):
                for key in seq:
                    page.keyboard.press(key)
                page.wait_for_timeout(80)
            page.click("#check")
            page.wait_for_timeout(150)
            status = page.locator("#status").inner_text()
            ok("keyboard-only match solve path", "matches" in status.lower(), status[:80])
            browser.close()
    finally:
        srv.terminate()
        srv.wait(timeout=5)
    return fail


if __name__ == "__main__":
    sys.exit(main())