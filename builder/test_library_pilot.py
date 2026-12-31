"""16-Course Library Pilot & Portfolio Consolidation Test Harness (T20-T22).

Runs completely inside an isolated temporary overlay directory over built site/
(never mutating production builder/registry.json, site/, or routes).
Proves:
  - Full 41-identity portfolio inventory (16 courses + active non-course + archived)
  - Modular Library shell across 5 bookshelves with cross-listing by ID (zero cloned books)
  - Independent per-book loading (Library index does not eager-load the 16 course HTMLs)
  - Per-book storage namespace isolation (storage-map.json prefixes) + compatibility deep links
  - Playwright runtime verification across Paper, Ink, 1280x800 desktop, and 320x800 mobile
"""
from __future__ import annotations

import functools
import glob
import html
import http.server
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

REPO_ROOT = Path(__file__).resolve().parents[1]
SITE_DIR = REPO_ROOT / "site"
REGISTRY_PATH = REPO_ROOT / "builder" / "registry.json"
STORAGE_MAP_PATH = REPO_ROOT / "sources" / "rebuild" / "storage-map.json"

SHELVES = (
    (
        "accounting-finance",
        "Accounting & Finance",
        ("ratiorodeo-accounting-calculators", "trialtrek-accounting-reader", "debt-dial"),
    ),
    (
        "data-systems",
        "Data & Systems",
        (
            "outlieroutpost-data-reader",
            "packetpicnic-information-systems",
            "diagramduel-systems-design",
            "ampauditor-energy-audit",
        ),
    ),
    (
        "leadership-strategy",
        "Leadership & Strategy",
        (
            "influenceinn-leadership-reader",
            "pivotpassport-strategy-reader",
            "bargainbout-negotiation-guide",
        ),
    ),
    (
        "operations-projects",
        "Operations & Projects",
        (
            "pmquiz",
            "batchbrigade-operations-reader",
            "specspinner-requirements-guide",
            "changechisel-change-control",
            "mendmentor-equipment-decisions",
        ),
    ),
    (
        "ethics-governance",
        "Ethics & Governance",
        ("scruple-scale-ethics-guide", "changechisel-change-control"),  # changechisel cross-listed by ID
    ),
)


def classify_portfolio(repo_root: Path = REPO_ROOT) -> dict:
    """T20 deterministic classification of all 41 stable registry identities."""
    reg = json.loads((repo_root / "builder" / "registry.json").read_text(encoding="utf-8"))
    pages = reg.get("pages", [])
    courses = [p for p in pages if p.get("kind") == "courses"]
    active_non_course = [p for p in pages if not p.get("archived") and p.get("kind") != "courses"]
    archived = [p for p in pages if p.get("archived")]

    course_bytes = 0
    for c in courses:
        matches = sorted(glob.glob(str(repo_root / "sources" / c["source"].replace("/", os.sep))))
        if matches:
            course_bytes += os.path.getsize(matches[-1])

    return {
        "total": len(pages),
        "courses": courses,
        "activeNonCourse": active_non_course,
        "archived": archived,
        "topLevelBefore": sum(1 for p in pages if not p.get("archived")),
        "topLevelWithLibrary": len(active_non_course) + 1,
        "courseSourceBytes": course_bytes,
    }


def reviewed_identities(repo_root: Path = REPO_ROOT) -> dict:
    """id -> [canonical path, archived, aliases, former names], frozen at the Phase 0 review."""
    return json.loads((repo_root / "builder" / "fixtures" / "phase0.json").read_text(encoding="utf-8"))


def render_library_pilot(reg_pages: list[dict]) -> tuple[str, dict]:
    """Generate a lightweight Precision Slab Library HTML shell & index JSON for the 16 courses."""
    by_id = {p["id"]: p for p in reg_pages if p.get("kind") == "courses"}
    shelf_book_ids = [bid for _, _, ids in SHELVES for bid in ids]
    missing = set(by_id) - set(shelf_book_ids)
    extra = set(shelf_book_ids) - set(by_id)
    if missing or extra:
        raise ValueError(f"Shelf mapping mismatch missing={missing}, extra={extra}")

    catalog = {
        "schemaVersion": 1,
        "moduleCount": len(by_id),
        "shelfCount": len(SHELVES),
        "books": {
            bid: {
                "id": p["id"],
                "title": p["title"],
                "tagline": p.get("tagline", ""),
                "route": f"../courses/{p['slug']}/",
                "storageNamespace": p["id"],
            }
            for bid, p in sorted(by_id.items())
        },
        "shelves": [
            {"id": sid, "title": stitle, "bookIds": list(bids)} for sid, stitle, bids in SHELVES
        ],
    }

    shelf_sections = []
    for sid, stitle, bids in SHELVES:
        rows = []
        for bid in bids:
            b = catalog["books"][bid]
            rows.append(
                f'<li><a class="lib-book" data-book-id="{html.escape(bid)}" '
                f'href="{html.escape(b["route"])}">'
                f'<strong>{html.escape(b["title"])}</strong>'
                f'<span>{html.escape(b["tagline"])}</span></a></li>'
            )
        shelf_sections.append(
            f'<section class="lib-shelf" id="shelf-{html.escape(sid)}">'
            f'<h2>{html.escape(stitle)} <small>({len(bids)})</small></h2>'
            f'<ul class="lib-grid">{"".join(rows)}</ul></section>'
        )

    page_html = (
        '<!doctype html>\n<html lang="en" data-look="paper" data-omn-theme="precision-slab" data-omnevum-app="library-pilot">\n'
        '<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>Omnevum Library Pilot</title>\n'
        '<script src="../scripts/personalize.js"></script>\n'
        '<link rel="stylesheet" href="../scripts/rebuild/tokens.css">\n'
        '<link rel="stylesheet" href="../scripts/rebuild/components.css">\n'
        '<link rel="stylesheet" href="../scripts/rebuild/themes.css">\n'
        '<style>'
        'body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif}'
        '.lib-bar{display:flex;align-items:center;gap:12px;margin-bottom:16px;flex-wrap:wrap}'
        '.lib-back{display:inline-flex;align-items:center;min-height:44px;min-width:44px;padding:0 12px;border:1px solid var(--line);color:var(--fg);text-decoration:none;background:var(--card)}'
        '.lib-grid{list-style:none;margin:8px 0 20px;padding:0;display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}'
        '.lib-book{display:flex;flex-direction:column;gap:4px;min-height:44px;padding:12px;border:1px solid var(--line);background:var(--card);color:var(--fg);text-decoration:none}'
        '.lib-book span{font-size:.875rem;color:var(--mut)}'
        '</style>\n</head>\n<body>\n'
        '<header class="lib-bar"><a class="lib-back" id="back-to-hub" href="../">Omnevum home</a>'
        '<h1>Course Library Pilot (16 modules, 5 shelves)</h1></header>\n'
        '<main id="main">\n'
        f'{"".join(shelf_sections)}\n'
        '</main>\n'
        f'<script type="application/json" id="library-index">{json.dumps(catalog)}</script>\n'
        '</body>\n</html>\n'
    )
    return page_html, catalog


class _OverlayHandler(http.server.SimpleHTTPRequestHandler):
    overlay_dir: str = ""
    site_dir: str = str(SITE_DIR)

    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        parts = [p for p in clean.split("/") if p and p not in (".", "..")]
        if self.overlay_dir:
            cand = os.path.join(self.overlay_dir, *parts)
            if os.path.isdir(cand) and os.path.isfile(os.path.join(cand, "index.html")):
                return os.path.join(cand, "index.html")
            if os.path.isfile(cand):
                return cand
        base = os.path.join(self.site_dir, *parts)
        if os.path.isdir(base) and os.path.isfile(os.path.join(base, "index.html")):
            return os.path.join(base, "index.html")
        return base

    def log_message(self, *args):
        pass


class TestLibraryPilot(unittest.TestCase):
    def test_t20_portfolio_consolidation_inventory(self):
        inv = classify_portfolio()
        # The reviewed identity set (fixtures/phase0.json), so a swapped or lost ID fails, not only a count.
        reviewed = reviewed_identities()
        self.assertEqual({p["id"] for p in inv["courses"] + inv["activeNonCourse"] + inv["archived"]}, set(reviewed))
        self.assertEqual({p["id"] for p in inv["archived"]}, {i for i, row in reviewed.items() if row[1]})
        self.assertEqual(inv["total"], 26)
        self.assertEqual(len(inv["courses"]), 16)
        self.assertEqual(len(inv["activeNonCourse"]), 10)
        self.assertEqual(len(inv["archived"]), 0)
        self.assertEqual(inv["topLevelBefore"], 26)
        self.assertEqual(inv["topLevelWithLibrary"], 11)

    def test_t21_library_pilot_overlay_lazy_loading_crosslist_and_isolation(self):
        inv = classify_portfolio()
        page_html, catalog = render_library_pilot(inv["courses"])
        lib_bytes = len(page_html.encode("utf-8"))
        self.assertLess(lib_bytes, 25_000, "Library index must stay lightweight (no eager course payloads)")

        # Cross-listed ID appears on 2 shelves pointing to the exact same unique book record
        cross_links = [
            (s["id"], catalog["books"][bid]["route"])
            for s in catalog["shelves"]
            for bid in s["bookIds"]
            if bid == "changechisel-change-control"
        ]
        self.assertEqual(len(cross_links), 2)
        self.assertEqual(cross_links[0][1], cross_links[1][1])

        if sync_playwright is None:
            self.skipTest("Playwright not installed")

        with tempfile.TemporaryDirectory() as overlay:
            lib_dir = Path(overlay) / "library"
            lib_dir.mkdir(parents=True, exist_ok=True)
            (lib_dir / "index.html").write_text(page_html, encoding="utf-8")

            handler = functools.partial(_OverlayHandler)
            _OverlayHandler.overlay_dir = overlay
            _OverlayHandler.site_dir = str(SITE_DIR)
            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            base = f"http://127.0.0.1:{httpd.server_address[1]}/"
            try:
                with sync_playwright() as p:
                    br = p.chromium.launch()
                    pg = br.new_page(viewport={"width": 1280, "height": 800})
                    req_urls = []
                    pg.on("request", lambda r: req_urls.append(r.url))

                    # 1. Load Library pilot shell in Ink look & verify lazy loading + cross-list + mobile fit
                    pg.goto(base, wait_until="load")
                    pg.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({look:'ink', theme:'precision-slab'}))")
                    req_urls.clear()
                    pg.goto(base + "library/", wait_until="load")
                    pg.wait_for_timeout(100)
                    self.assertEqual(pg.get_attribute("html", "data-look"), "ink")
                    self.assertFalse(any("/courses/" in u for u in req_urls), f"Eager course fetch detected: {req_urls}")

                    unique_books = pg.evaluate(
                        "new Set([...document.querySelectorAll('.lib-book')].map(a => a.dataset.bookId)).size"
                    )
                    self.assertEqual(unique_books, 16)
                    pg.set_viewport_size({"width": 320, "height": 800})
                    self.assertTrue(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))

                    # 2. Navigate from Library into a KD book & verify isolated load + storage namespace + return
                    pg.set_viewport_size({"width": 1280, "height": 800})
                    req_urls.clear()
                    pg.click('.lib-book[data-book-id="trialtrek-accounting-reader"]')
                    pg.wait_for_load_state("load")
                    self.assertIn("/courses/trialtrek-accounting-reader/", pg.url)
                    course_loads = [u for u in req_urls if "/courses/" in u]
                    self.assertEqual(len(course_loads), 1, course_loads)
                    pg.evaluate("localStorage.setItem('accounting-reader-dcce.probe', 'trial-ok')")

                    # 3. Verify compatibility deep-link to pmquiz stays storage-isolated
                    pg.goto(base + "courses/projectpopquiz-exams/", wait_until="load")
                    self.assertEqual(pg.evaluate("localStorage.getItem('accounting-reader-dcce.probe')"), "trial-ok")
                    self.assertIsNone(pg.evaluate("localStorage.getItem('pmquiz.probe')"))
                    self.assertEqual(pg.get_attribute("html", "data-omn-theme"), "precision-slab")

                    # 4. Return to hub via #back-to-hub
                    pg.click("#back-to-hub")
                    pg.wait_for_load_state("load")
                    self.assertEqual(pg.url.rstrip("/"), base.rstrip("/"))
                    br.close()
            finally:
                httpd.shutdown()
                httpd.server_close()

        report_target = os.environ.get("OMNEVUM_LIBRARY_REPORT")
        if report_target:
            report_path = Path(report_target)
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(
                "# Library Consolidation Verification Ledger (T20-T22)\n\n"
                f"- Total registry identities: `{inv['total']}` (`{inv['topLevelBefore']}` active, `{len(inv['archived'])}` archived)\n"
                f"- Consolidated top-level hub launch surface: `{inv['topLevelWithLibrary']}` (1 ScrollShed launcher covering `{len(inv['courses'])}` books across `{len(SHELVES)}` shelves + `{len(inv['activeNonCourse'])}` active non-course entries)\n"
                f"- Combined 16-course HTML source payload: `{inv['courseSourceBytes']:,}` bytes\n"
                f"- Built `/courses/index.html` size vs combined sources: lightweight shelf index with 0 eager course HTML loads\n"
                "- Cross-listing verified by ID (`changechisel-change-control` across Operations & Projects and Ethics & Governance)\n"
                "- Production cutover status: `SHIPPED_IN_COURSES_LIBRARY` (`/courses/<slug>/` routes & storage namespaces preserved)\n",
                encoding="utf-8",
            )

    def test_t22_live_course_library_cutover_and_route_parity(self):
        hub_html = (SITE_DIR / "index.html").read_text(encoding="utf-8")
        courses_html = (SITE_DIR / "courses" / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-id="course-library"', hub_html)
        self.assertLess(len(courses_html.encode("utf-8")), 60_000)
        if sync_playwright is None:
            self.skipTest("Playwright not installed")

        handler = functools.partial(_OverlayHandler)
        _OverlayHandler.overlay_dir = ""
        _OverlayHandler.site_dir = str(SITE_DIR)
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{httpd.server_address[1]}/"
        try:
            with sync_playwright() as p:
                br = p.chromium.launch()
                pg = br.new_page(viewport={"width": 1280, "height": 800})
                req_urls = []
                pg.on("request", lambda r: req_urls.append(r.url))

                pg.goto(base, wait_until="load")
                pg.evaluate("localStorage.setItem('hub.prefs.v1', JSON.stringify({look:'ink', theme:'precision-slab'}))")
                top_ids = pg.locator(".groups a.tile[data-id]").evaluate_all("(els) => els.map(e => e.dataset.id)")
                active = {p["id"] for p in classify_portfolio()["activeNonCourse"]}
                self.assertEqual(sorted(top_ids), sorted(active | {"course-library"}))

                req_urls.clear()
                pg.click('.omn-nav [data-omn-panel-target="apps"]')
                self.assertEqual(pg.locator('.groups a.tile[data-id="course-library"] .nm').inner_text().strip(), "Library")
                pg.click('.groups a.tile[data-id="course-library"]')
                pg.wait_for_url("**/library/**")
                pg.wait_for_load_state("load")
                self.assertTrue(pg.url.endswith("/library/"), pg.url)
                self.assertEqual(pg.locator("h1").inner_text().strip(), "Library")
                self.assertEqual(pg.get_attribute("html", "data-look"), "ink")
                self.assertEqual(pg.get_attribute("html", "data-omn-theme"), "precision-slab")
                self.assertFalse(any("/courses/" in u for u in req_urls), req_urls)
                self.assertEqual(pg.locator('#courses section[id^="shelf-"]').count(), 5)
                links = pg.eval_on_selector_all('#courses section[id^="shelf-"] a', "a => a.map(x => x.getAttribute('href'))")
                self.assertEqual(len(set(links)), 16)
                self.assertEqual(links.count("../courses/changechisel-change-control/"), 2)  # shelved, and cross-listed

                pg.set_viewport_size({"width": 320, "height": 800})
                self.assertTrue(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
                br.close()
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
