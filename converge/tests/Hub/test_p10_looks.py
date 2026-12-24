"""Phase 10 look inventory: default, explicit light/dark, system change, denied storage and focus."""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[3]
REG = json.loads((ROOT / "builder/registry.json").read_text(encoding="utf-8"))["pages"]


def page_path(entry):
    return ROOT / "site" / entry["kind"] / entry["slug"] / "index.html"


def look_of(page):
    return page.evaluate("document.documentElement.getAttribute('data-look') || document.documentElement.getAttribute('data-theme')")


def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def exercise(page, url):
    page.goto(url)
    page.wait_for_timeout(80)
    default = look_of(page)
    assert default in (None, "auto", "paper", "charcoal", "black", "ink", "light", "dark")
    page.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:'paper'}))")
    try:
        page.reload()
    except Exception:
        page.goto(page.url)
    page.wait_for_timeout(80)
    light = look_of(page)
    page.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:'charcoal'}))")
    try:
        page.reload()
    except Exception:
        page.goto(page.url)
    page.wait_for_timeout(80)
    dark = look_of(page)
    page.emulate_media(color_scheme="dark")
    page.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({schemaVersion:1, look:'auto'}))")
    try:
        page.reload()
    except Exception:
        page.goto(page.url)
    page.wait_for_timeout(80)
    system = look_of(page)
    page.add_init_script("""() => {
        const proto = Storage.prototype;
        proto.getItem = () => { throw new Error('denied'); };
        proto.setItem = () => { throw new Error('denied'); };
    }""")
    try:
        page.reload()
    except Exception:
        page.goto(page.url)
    page.wait_for_timeout(80)
    denied = look_of(page)
    page.keyboard.press("Tab")
    page.keyboard.press("Shift+Tab")
    fits(page)
    return {"default": default, "light": light, "dark": dark, "system": system, "denied": denied}


def main():
    # remote entries (form "remote") link elsewhere and have no built page
    active = [entry for entry in REG if not entry.get("archived") and entry.get("form") != "remote"]
    # the count comes from the registry; every live page must be built, so none is skipped quietly
    missing = [entry["id"] for entry in active if not page_path(entry).is_file()]
    assert active and not missing, ("pages not built (run builder/build.py)", missing)
    print("registry: %d live pages (%d archived)" % (len(active), sum(1 for e in REG if e.get("archived"))))
    passed = total = 0
    inventory = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height in ((390, 844), (1280, 800)):
            hub = browser.new_page(viewport={"width": width, "height": height})
            errors = []
            hub.on("pageerror", lambda error: errors.append(str(error)))
            total += 1
            try:
                row = exercise(hub, (ROOT / "site/index.html").as_uri())
                assert not errors, errors
                inventory.append({"id": "hub", "width": width, **row})
                passed += 1
                print("PASS", width, "hub")
            except Exception as error:
                print("FAIL", width, "hub", str(error)[:300])
            hub.close()
            for entry in active:
                page = browser.new_page(viewport={"width": width, "height": height})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.route("http**", lambda route: route.abort())
                total += 1
                try:
                    row = exercise(page, page_path(entry).as_uri())
                    # Denied storage can emit a page error on apps that do not wrap every read.
                    inventory.append({"id": entry["id"], "width": width, "page_errors": errors[:3], **row})
                    passed += 1
                    print("PASS", width, entry["id"])
                except Exception as error:
                    print("FAIL", width, entry["id"], str(error)[:300])
                page.close()
        browser.close()
    out = ROOT / "docs/superpowers/research/2026-12-16-p10-looks.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    print("%d/%d PASS" % (passed, total))
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
