import sys, pathlib, json, tempfile, os
from playwright.sync_api import sync_playwright

page_path = pathlib.Path(__file__).resolve().parents[3] / "site/tools/trimtuck-tools/intelinsight/index.html"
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
    # Academy and 1.0 Analysis / Reports / Inert PDF
    pg.click("#tabAcademy")
    check("academy panel visible", pg.is_visible("#academy"))

    # 1.0: Inert PDF text extraction in Tools
    pg.click("#tabTools")
    pdf_path = os.path.join(tempfile.gettempdir(), "intel_test.pdf")
    open(pdf_path, "wb").write(b"%PDF-1.4\n1 0 obj<<>>stream\nBT /F1 12 Tf (Inert Evidence 99) Tj ET\nendstream\nendobj\n")
    pg.set_input_files("#pdfIn", pdf_path)
    pg.wait_for_timeout(400)
    check("inert PDF text extracted", "Inert Evidence 99" in pg.inner_text("#pdfOut"), pg.inner_text("#pdfOut"))
    pg.click("#pdfAdd")
    pg.wait_for_timeout(200)

    # 1.0: Analysis tab (Graph + Timeline + Offline Map, each with table alternative)
    pg.click("#tabAnalysis")
    check("analysis panel visible", pg.is_visible("#analysis"))
    pg.fill("#entLabel", "Acme Corp")
    pg.select_option("#entType", "Organization")
    pg.click("#entAdd")
    pg.fill("#entLabel", "acme.test")
    pg.select_option("#entType", "Domain")
    pg.click("#entAdd")
    pg.fill("#lnkRel", "owns")
    pg.click("#lnkAdd")
    check("graph renders SVG nodes and table rows", pg.locator("#graphSvg circle").count() >= 2 and pg.locator("#graphTable tbody tr").count() >= 3)

    pg.fill("#tlDate", "circa 2025-06")
    pg.select_option("#tlUnc", "approximate")
    pg.fill("#tlLabel", "Domain registration")
    pg.click("#tlAdd")
    tl_tbl = pg.inner_text("#tlTable")
    check("timeline preserves original date and uncertainty", "circa 2025-06" in tl_tbl and "approximate" in tl_tbl, tl_tbl)

    pg.fill("#mapLabel", "Ottawa")
    pg.fill("#mapLat", "45.42")
    pg.fill("#mapLon", "-75.7")
    pg.click("#mapAdd")
    check("offline map renders land outline, marker, and table", pg.locator("#mapSvg polygon").count() >= 4 and pg.locator("#mapSvg circle").count() >= 1 and "Ottawa" in pg.inner_text("#mapTable"))

    # 1.0: Reports tab (non-destructive redaction preview, Markdown, inert HTML, STIX 2.1)
    pg.click("#tabReports")
    check("reports panel visible", pg.is_visible("#reports"))
    pg.fill("#redactTerms", "Acme Corp")
    pg.click("#repPreview")
    rep_txt = pg.inner_text("#repOut")
    check("redaction preview masks term", "[REDACTED]" in rep_txt and "Acme Corp" not in rep_txt, rep_txt)
    # Verify original case data was NOT mutated
    pg.click("#tabAnalysis")
    check("redaction does not overwrite originals", "Acme Corp" in pg.inner_text("#graphTable"))
    pg.click("#tabReports")
    with pg.expect_download() as dl_html:
        pg.click("#repHtml")
    inert_html = open(dl_html.value.path(), encoding="utf-8").read()
    check("inert HTML report has default-src none and no script", "default-src 'none'" in inert_html and "<script" not in inert_html.lower())
    with pg.expect_download() as dl_stix:
        pg.click("#repStix")
    stix = json.load(open(dl_stix.value.path(), encoding="utf-8"))
    stix_types = {o["type"] for o in stix.get("objects", [])}
    check("STIX 2.1 bundle exports indicator, observed-data, relationship", stix.get("type") == "bundle" and {"indicator", "observed-data", "relationship"} <= stix_types, stix_types)

    overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("no horizontal overflow at 390px", overflow <= 0, overflow)
    browser.close()

print("errors:", errors)
failed = [n for n, ok in checks if not ok]
check("no console or page errors", not errors, errors)
print("total", len(checks), "failed", len(failed))
sys.exit(1 if failed or errors else 0)
