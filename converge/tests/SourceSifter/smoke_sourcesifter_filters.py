"""Smoke for SourceSifter 4.7.0: licence, archived and last-push filters in the complete library, on the built page at phone width.
Expected counts come from the page's own catalogue data, so a data refresh does not break the check."""
import json, pathlib, re
from datetime import date
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
page = here.parents[2] / "site/references/sourcesifter-github-catalogue/index.html"
html = page.read_text(encoding="utf-8")
repos = json.loads(re.search(r'<script[^>]*id="omniData"[^>]*>(.*?)</script>', html, re.S).group(1))["repositories"]

def lic(x):
    x = x or ""
    if not x or x == "NOASSERTION": return "unclear"
    if re.fullmatch(r"MIT|MIT-0|Apache-2\.0|BSD-[0-4]-Clause|0BSD|ISC|CC0-1\.0|Unlicense|Zlib|BSL-1\.0", x): return "permissive"
    if re.match(r"MPL-|LGPL-|EPL-", x): return "weak"
    if re.match(r"GPL-|AGPL-", x): return "strong"
    return "other"

def age(r):
    a, b = r["assessment"].get("github_last_push"), r["assessment"].get("observed_on")
    if not a or not b: return None
    return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days

want = {
    ("licFilter", "permissive"): sum(lic(r["assessment"]["github_license_spdx"]) == "permissive" for r in repos),
    ("licFilter", "strong"): sum(lic(r["assessment"]["github_license_spdx"]) == "strong" for r in repos),
    ("licFilter", "unclear"): sum(lic(r["assessment"]["github_license_spdx"]) == "unclear" for r in repos),
    ("archFilter", "only"): sum(r["assessment"]["github_archived_snapshot"] is True for r in repos),
    ("archFilter", "hide"): sum(r["assessment"]["github_archived_snapshot"] is not True for r in repos),
    ("pushFilter", "180"): sum((age(r) is not None and age(r) <= 180) for r in repos),
    ("pushFilter", "old"): sum((age(r) is not None and age(r) > 365) for r in repos),
}
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 390, "height": 844})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(page.as_uri() + "#view/library")
    pg.wait_for_selector("#libraryView:not([hidden])")
    count = lambda: int(pg.locator("#matchCount").inner_text().split()[0])
    total = count()
    print("library:", total, "of", len(repos))
    assert total == len(repos)
    for (sel, val), n in want.items():
        pg.select_option(f"#{sel}", val)
        got = count()
        label = pg.locator(f"#{sel} option[value='{val}']").inner_text()
        print(f"{sel}={val}: {got} (want {n}); option reads {label!r}")
        assert got == n and label.endswith(f"({n})"), (sel, val, got, n, label)
        pg.select_option(f"#{sel}", "all")
    pg.select_option("#licFilter", "strong")
    pg.select_option("#archFilter", "hide")
    both = count()
    pg.click("#reset")
    assert count() == total and pg.locator("#licFilter").input_value() == "all"
    print("strong copyleft and not archived:", both, "| reset back to", total)
    over = pg.evaluate("document.documentElement.scrollWidth-innerWidth")
    print("overflow:", over, "errors:", errors)
    assert over <= 0 and not errors
    browser.close()
print("OK")
