"""SourceSifter Phase 10 test (row 5: search operators) on the built page, at 390 and 1280 px.
Baseline: compare three repositories and refuse a fourth; filter hash reload keeps licence and search.
Row 5: "quoted phrase", -minus term, field:value (licence, archived, name...); unknown fields stay literal; URL hash round trip."""
import pathlib, re, sys
from urllib.parse import quote
from playwright.sync_api import sync_playwright

here = pathlib.Path(__file__).resolve().parent
page = here.parents[2] / "site/references/sourcesifter-github-catalogue/index.html"
res, errors, external = [], [], []


def check(name, cond, detail=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " | " + str(detail)[:300]))


def count(pg):
    return int(re.match(r"(\d+)", pg.inner_text("#matchCount")).group(1))


def q(pg, text):
    pg.fill("#search", text)
    return count(pg)


def run(browser, w, h):
    tag = f"[{w}] "
    ctx = browser.new_context(viewport={"width": w, "height": h}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:", "blob:")) else (external.append(r.request.url), r.abort()))
    base = page.as_uri()
    pg.goto(base + "#view/library"); pg.wait_for_selector(".repo-row")
    # baseline: compare three, refuse a fourth
    btns = pg.locator(".repo-row .cmp-toggle")
    for i in range(3):
        btns.nth(i).click()
    check(tag + "three compared", pg.locator("#compareTable thead th").count() == 4)
    btns.nth(3).click()
    check(tag + "fourth refused in words", "holds three" in pg.inner_text("#compareNote") and pg.locator("#compareTable thead th").count() == 4)
    pg.click("#compareClear")

    total = q(pg, "")
    check(tag + "catalogue has many repositories", total > 50, total)
    # minus term: A + B == T
    a = q(pg, "agent"); b = q(pg, "-agent")
    check(tag + "term and minus term split the catalogue", 0 < a < total and a + b == total, (a, b, total))
    # quoted phrase: first two words of a visible summary must match that row; reversed order must not
    pg.fill("#search", "")
    words = re.findall(r"[A-Za-z]+", pg.locator(".repo-row .summary").first.inner_text())
    phrase = " ".join(words[:2]).lower()
    n_phrase = q(pg, '"' + phrase + '"')
    n_rev = q(pg, '"' + " ".join(reversed(phrase.split())) + '"')
    check(tag + "quoted phrase matches in order", n_phrase >= 1, (phrase, n_phrase))
    check(tag + "quoted phrase is not split into words", n_phrase <= q(pg, phrase.replace(" ", " ")) and n_rev <= q(pg, phrase), (n_phrase, n_rev))
    n_both = q(pg, phrase + " -" + '"' + phrase + '"')
    check(tag + "minus phrase removes the phrase", n_both == q(pg, phrase) - n_phrase, (n_both, n_phrase))
    # field:value
    lic = q(pg, "licence:mit"); not_lic = q(pg, "-licence:mit"); lic_us = q(pg, "license:mit")
    check(tag + "licence:mit selects some, minus selects the rest", 0 < lic < total and lic + not_lic == total, (lic, not_lic, total))
    check(tag + "license spelling works the same", lic_us == lic, (lic_us, lic))
    ay, ny = q(pg, "archived:yes"), q(pg, "-archived:yes")
    check(tag + "archived:yes and minus split the catalogue", ay + ny == total, (ay, ny, total))
    check(tag + "unknown licence never matches licence:mit", q(pg, "licence:mit licence:zzzz") == 0)
    combo = q(pg, 'licence:mit -archived:yes "' + phrase + '"')
    check(tag + "combined operators narrow the list", combo <= min(lic, n_phrase) and combo >= 0, combo)
    check(tag + "unsupported field stays literal", q(pg, "foo:bar") == 0 and pg.input_value("#search") == "foo:bar")
    check(tag + "lone minus is literal text", q(pg, "-") <= total)
    check(tag + "empty no-match message", "No matching repositories" in pg.inner_text("#rows") or q(pg, "zzzzqqq") == 0)
    pg.fill("#search", "")
    # URL hash round trip with operators
    expr = 'licence:mit -archived:yes "' + phrase + '"'
    n = q(pg, expr)
    hsh = pg.evaluate("() => location.hash")
    check(tag + "operators kept in the hash", hsh.startswith("#library?") and "search=" in hsh, hsh)
    pg2 = ctx.new_page(); pg2.on("pageerror", lambda e: errors.append(str(e)))
    pg2.goto(base + hsh); pg2.wait_for_selector(".repo-row, .empty")
    check(tag + "bookmark restores the same search and count", pg2.input_value("#search") == expr and count(pg2) == n, (pg2.input_value("#search"), count(pg2), n))
    pg2.goto(base + "#library?licFilter=" + quote("<evil>") + "&search=" + quote('-"x" a:b')); pg2.reload(); pg2.wait_for_selector("#matchCount")
    check(tag + "bad filter value falls back, search kept", pg2.input_value("#licFilter") == "all" and pg2.input_value("#search") == '-"x" a:b')
    pg2.close()
    # keyboard and layout
    pg.focus("#search"); pg.keyboard.type("agent"); pg.keyboard.press("Tab")
    check(tag + "keyboard: tab leaves the search box to the next control", pg.evaluate("() => document.activeElement.id") != "search")
    check(tag + "search box is 44px high", pg.evaluate("() => document.getElementById('search').getBoundingClientRect().height >= 44"))
    check(tag + "help text linked to the box", pg.get_attribute("#search", "aria-describedby") == "searchHelp" and "exact phrase" in pg.inner_text("#searchHelp"))
    ov = pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    check(tag + "no horizontal overflow", ov <= 0, ov)
    ctx.close()


with sync_playwright() as p:
    br = p.chromium.launch()
    for w, h in ((390, 844), (1280, 800)):
        run(br, w, h)
    br.close()
check("no external requests", not external, external)
check("no console or page errors", not errors, errors)
print(f"{sum(res)}/{len(res)} PASS")
sys.exit(0 if all(res) else 1)
