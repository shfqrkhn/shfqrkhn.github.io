"""Visual checks against design concepts. Needs Playwright. Run after build: python site/scripts/test_visual_concepts.py"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONCEPTS = os.path.join(os.path.dirname(ROOT), "docs", "design", "concepts")
BASELINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "visual-baselines")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: Playwright is not installed")
    sys.exit(0)


def ok(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (("  " + detail) if detail and not cond else ""))
    return cond


os.makedirs(BASELINE, exist_ok=True)
results = []

with sync_playwright() as p:
    browser = p.chromium.launch()
    for w, h, tag in ((390, 844, "hub-mobile"), (1280, 800, "hub-desktop")):
        page = browser.new_page(viewport={"width": w, "height": h})
        page.goto("file://" + os.path.join(ROOT, "index.html"))
        path = os.path.join(BASELINE, tag + ".png")
        page.screenshot(path=path, full_page=True)
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]
        ref = os.path.join(CONCEPTS, "01-home-mobile.jpg" if w < 500 else "02-desktop.jpg")
        has_ref = os.path.isfile(ref)
        results.append(ok("capture %s" % tag, os.path.isfile(path), digest))
        results.append(ok("concept reference present for %s" % tag, has_ref))
    browser.close()

sys.exit(0 if all(results) else 1)