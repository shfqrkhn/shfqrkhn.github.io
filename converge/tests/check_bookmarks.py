"""Run after builder/build.py: python converge/tests/check_bookmarks.py [--browser firefox].

Use a disposable context. No external network, real records or saved browser profiles.
"""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

SITE = Path(__file__).resolve().parents[2] / "site"

# Each pair must be distinguishable after navigation (not just by location.hash).
# Match a title fragment or a rendered element, as appropriate to the app.
ROUTES = {
    "agendaanchor": (("matters", "Matters"), ("settings", "Settings")),
    "batterybingo": (("saved", "Saved games"), ("help", "Help")),
    "castcrumbs": (("/people", "#main h2:has-text('Hub faces')"), ("/data", "#main h2:has-text('About this data')")),
    "chartchomp": (("help", "Help"), ("licences", "Licences")),
    "dicedigest": (("game/azul", "Azul"), ("game/carcassonne/setup", "Carcassonne")),
    "fixturefortune": (("groups", "#groups"), ("sim", "#sim")),
    "flexxfiles": (("plan", "#view-plan"), ("data", "#view-data")),
    "intelinsight": (("case", "#case"), ("analysis", "#analysis")),
    "levellore": (("guide/boonbuilder-hades", "Hades"), ("guide/boonbuilder-hades/faq", "#faq")),
    "mellowmuffle": (("relax", "Relax"), ("sleep", "Sleep")),
    "mullmatrix": (("options", "Options"), ("help", "Help")),
    "musingmug": (("assessments", "Assessments"), ("journal", "Journal")),
    "playlistprof": (("group/science-ideas", "Science & Ideas"), ("help", "Help")),
    "projectpopquiz": (("paper/stakeholder", "Stakeholder"), ("paper/team", "Team")),
    "riffready": (("tools", "#panel-tools"), ("practice", "#panel-practice")),
    "rootroutine": (("garden-plan", "#garden-plan:target"), ("frost-calendar", "#frost-calendar:target")),
    "slysolve": (("lights/3/alpha", "alpha"), ("lights/5/beta", "beta")),
    "sourcesifter": (("view/library", "Complete library"), ("view/agent", "Agent development")),
    "spoonspool": (("recipe/eggspress-egg-salad", "Instant Pot Egg Salad"), ("help", "Help")),
    "stashsensei": (("calc/mortgage", "Mortgage"), ("calc/savings-goal", "Savings goal")),
    "stepsleuth": (("activity/badminton_game", "#view-estimate"), ("factors", "#view-factors")),
    "tickletodo": (("today", "Today"), ("upcoming", "Upcoming")),
    "towertinkerer": (("section/thesis-statement", "Thesis Statement"),
                      ("section/component-selector-cost-estimator", "Component Selector")),
    "trimtuck": (("tool/pdf", "#panel-pdf"), ("tool/diagrams", "#panel-diagram")),
    "widgetwhisperer": (("c-rav-decision", "RAV4"), ("me", "My Progress")),
    "yapyard": (("prompts", "Prompt library"), ("transcripts", "Transcripts")),
}

BAD_CHILD = {
    "dicedigest": "game/constructor",
    "intelinsight": "tools/constructor",
    "riffready": "tools/constructor",
    "sourcesifter": "view/constructor",
    "spoonspool": "recipe/eggspress-egg-salad/constructor",
    "towertinkerer": "constructor/missing",
    "trimtuck": "tool/constructor",
}


def check(page):
    pages = {p.parent.name.split("-")[0]: p for p in SITE.glob("*/*/index.html")}
    assert len(pages) >= 40 and ROUTES.keys() <= pages.keys(), ROUTES.keys() - pages.keys()
    errors = []
    page.on("pageerror", lambda exc: errors.append((page.url, str(exc))))
    page.route("http**", lambda route: route.abort())
    chapters = calculators = readers = 0

    def verify(route):
        fragment, target = route
        expect(page).to_have_url(url + "#" + fragment)
        if target.startswith("#"):
            expect(page.locator(target)).to_be_visible()
        else:
            page.wait_for_function("s => document.title.includes(s)", arg=target)
        if fragment.startswith("activity/"):
            expect(page.locator("#activity")).to_have_value(fragment.split("/")[1])

    for name, path in sorted(pages.items()):
        print("Checking", name, flush=True)
        url = path.as_uri()
        page.goto(url)
        expect(page.locator("body")).not_to_be_empty()
        if name == "agendaanchor":
            page.fill("#ws-name", "Bookmark tests")
            page.fill("#ws-owner", "Test facilitator")
            page.locator("#create-workspace-form button[type=submit]").click()
            expect(page.locator("#create-workspace-form")).to_have_count(0)
        if name == "stashsensei":
            links = page.locator('a[href^="#calc/"]').evaluate_all("els=>els.map(e=>e.hash)")
            calculators = len(set(links))
            assert calculators >= 13
            for h in dict.fromkeys(links):
                page.goto(url + h)
                page.reload()
                expect(page).to_have_url(url + {"#calc/fire": "#calc/retirement-planner"}.get(h, h))
                page.wait_for_function("() => document.title !== 'StashSensei Budget'")
        reader = path.parent.parent.name == "courses" and name != "projectpopquiz"
        if reader or name == "widgetwhisperer":
            links = page.locator('a[href^="#c-"]').evaluate_all("els=>els.map(e=>e.hash.slice(1))")
            assert links, name
            for key in dict.fromkeys(links):
                page.goto(url + "#" + key)
                expect(page.locator("#main h1").first).to_be_visible()
                expect(page).to_have_url(url + "#" + key)
                chapters += 1
            if reader:
                readers += 1
                first = (links[0], "#main h1")
                second = ("me", "My Progress")
            else:
                first, second = ROUTES[name]
        else:
            first, second = ROUTES[name]
        # Start from a cold URL and check both directions through session history.
        page.goto("about:blank")
        page.goto(url + "#" + first[0])
        verify(first)
        first_title = page.title()
        page.reload()
        verify(first)
        if name == "stepsleuth":
            page.locator("#tab-factors").click()
        elif name == "fixturefortune":
            page.locator('#tabs [data-tab="sim"]').click()
        else:
            page.goto(url + "#" + second[0])
        verify(second)
        second_title = page.title()
        if reader:
            assert second_title != first_title, name
        page.reload()
        verify(second)
        page.go_back()
        verify(first)
        expect(page).to_have_title(first_title)
        page.go_forward()
        verify(second)
        expect(page).to_have_title(second_title)
        for bad in ["%E0%A4%A", "constructor", "__proto__", "toString"] + (
            [BAD_CHILD[name]] if name in BAD_CHILD else []
        ):
            page.goto(url + "#" + bad)
            # Allow both hashchange and queued rendering to run before checking.
            page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done())))")
            if name != "rootroutine":  # Plain document anchors are browser-managed.
                expect(page).not_to_have_url(url + "#" + bad)
            if reader:
                expect(page.locator("#main h1").first).to_be_visible()
            if name in ("mellowmuffle", "musingmug") and bad != "%E0%A4%A":
                expect(page).to_have_url(url)
            assert not any(t in page.title() for t in ("[object Object]", "[native code]", "undefined")), page.title()
            assert not errors, errors
        page.goto(url + "#" + first[0])
        verify(first)
    assert readers >= 15, readers
    assert not errors, errors
    print(f"OK: {len(pages)} pages, {chapters} chapter links, {calculators} calculator links, reload, Back, Forward and malformed routes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", default="chromium", choices=("chromium", "firefox", "webkit"))
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = getattr(pw, args.browser).launch()
        try:
            tab = browser.new_page(viewport={"width": 320, "height": 740})
            tab.set_default_timeout(5000)
            check(tab)
        finally:
            browser.close()
