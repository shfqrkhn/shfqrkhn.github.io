"""One vocabulary and true documents (Task 13). Needs a built site/ for the About tests. Synthetic data only.

Whole-state copy is "Back up" / "Restore backup"; single-format files are "Export <format>" / "Import <format>";
the whole-app wipe is "Reset app data". Labels only: storage keys, IDs, file names and formats are untouched.
"""
import json
import re
import sys
import unittest
from pathlib import Path

from builder.browser_harness import ORIGIN, OfflineFiles

ROOT = Path(__file__).resolve().parents[1]
APPS = ROOT / "sources" / "apps"
RESET_UI = ROOT / "site" / "scripts" / "rebuild" / "reset-ui.js"

# slug, registry title
ABOUT_APPS = [("musingmug-journal", "MusingMug Journal"), ("stashsensei-budget", "StashSensei Budget"),
              ("flexxfiles-workout-log", "FlexxFiles Workout Log")]

# app source glob, labels that must be gone, labels that must be there. Text is matched as written in the source.
LABELS = [
    ("APPS-FINA-StashSensei-*.html",
     ['"Export backup"', '"Import backup"', '"Erase all data"', "<h3>Erase</h3>"],
     ['"Back up"', '"Restore backup"', '"Reset app data"', "<h3>Reset app data</h3>"]),
    ("APPS-GAME-AuctionAcademy-*.html", ['"Export backup"', '"Import backup"'], ['"Back up"', '"Restore backup"']),
    ("APPS-GAME-SlySolve-*.html", ['aria-label="Save a copy"'], ['aria-label="Back up"']),
    ("APPS-GUID-PlaylistProf-*.html", [">Export JSON backup<", ">Restore JSON backup<"], [">Back up<", ">Restore backup<"]),
    ("APPS-GUID-RootRoutine-*.html", ["<h3>Backup</h3>", "Restore from file</label>", "Delete saved data</button>"],
     ["<h3>Back up</h3>", "Restore backup</label>", "Reset app data</button>"]),
    ("APPS-GUID-SpoonSpool-*.html", ["</svg>Export</button>", "</svg>Restore</button>"],
     ["</svg>Back up</button>", "</svg>Restore backup</button>"]),
    ("APPS-LIFE-FlexxFiles-*.html", [">Import backup</label>", " Erase all data</button>", "Erase all local data?"],
     [">Restore backup</label>", " Reset app data</button>", "Reset app data?"]),
    ("APPS-LIFE-MusingMug-*.html", ["<span>Backup</span>", 'settingsTitle: "Backup"'],
     ["<span>Back up</span>", 'settingsTitle: "Back up"']),
    ("APPS-TOOL-ChartChomp-*.html", ['children:"Clear All Data"'], ['children:"Reset app data"']),
    ("APPS-TOOL-IntelInsight-*.html", [">Save case file<"], [">Back up<"]),
    ("APPS-TOOL-YapYard-*.html", [">Wipe all<", "Restore a copy", "Save a copy"],
     [">Reset app data<", "Restore backup", 'aria-label="Back up"']),
    ("APPS-WORK-MullMatrix-*.html", ["<li><a href=\"#copies\">Backup</a></li>", "<h2 id=\"copies-h\">Backup</h2>"],
     ["<li><a href=\"#copies\">Back up</a></li>", "<h2 id=\"copies-h\">Back up</h2>"]),
]


def read(pattern):
    found = sorted(p for p in APPS.glob(pattern) if "mellowmuffle" not in p.name.lower())
    assert len(found) == 1, (pattern, found)
    return found[0].read_text("utf-8")


class AppLabels(unittest.TestCase):
    def test_apps_use_one_vocabulary(self):
        problems = []
        for pattern, gone, there in LABELS:
            text = read(pattern)
            problems += ["%s still has %s" % (pattern, g) for g in gone if g in text]
            problems += ["%s lacks %s" % (pattern, t) for t in there if t not in text]
        self.assertEqual([], problems)


class AboutDialog(OfflineFiles):
    def about(self, slug):
        p = self.tab()
        p.goto(ORIGIN + "/apps/" + slug + "/")
        self.wait(p, "typeof OmnevumReset === 'object' && !!document.querySelector('[data-omnevum-about]')")
        p.evaluate("document.querySelector('[data-omnevum-about]').click()")
        self.wait(p, "!!document.getElementById('omnAbout') && document.getElementById('omnAbout').open")
        return p

    def test_about_is_titled_with_the_app_name(self):
        for slug, title in ABOUT_APPS:
            p = self.about(slug)
            self.assertEqual("About " + title, p.inner_text("#omnAboutTitle"), slug)
            p.close()

    def test_about_names_the_restore_path_and_drops_the_theme_name(self):
        p = self.about("musingmug-journal")
        text = p.inner_text("#omnAbout")
        self.assertIn("Omnevum home, Settings, Restore backup", text)
        self.assertNotIn("Precision Slab", text)
        buttons = p.eval_on_selector_all("#omnAbout button", "els => els.map(e => e.textContent.trim())")
        self.assertIn("Back up", buttons)
        self.assertIn("Reset app data", buttons)
        self.assertNotIn("Export data", buttons)

    def test_reset_dialog_offers_back_up_first(self):
        p = self.about("musingmug-journal")
        p.evaluate("document.querySelector('#omnAbout button.danger').click()")
        self.wait(p, "!!document.getElementById('omnFactoryReset') && document.getElementById('omnFactoryReset').open")
        buttons = p.eval_on_selector_all("#omnFactoryReset button", "els => els.map(e => e.textContent.trim())")
        self.assertIn("Back up first", buttons)
        self.assertNotIn("Export first", buttons)

    def test_the_build_gives_every_framed_page_its_name(self):
        for slug, title in ABOUT_APPS:
            html = (ROOT / "site" / "apps" / slug / "index.html").read_text("utf-8")
            self.assertRegex(html[:4096], r'<html[^>]*\sdata-omnevum-title="%s"' % re.escape(title), slug)


class HubLabels(unittest.TestCase):
    def test_hub_data_block_uses_the_same_words(self):
        text = RESET_UI.read_text("utf-8")
        for old in ('"Export all data"', '"Import data"', '"Export data"', '"Export first"'):
            self.assertNotIn(old, text)
        for new in ('"Back up all apps"', '"Restore backup"', '"Back up first"', '"Reset app data"'):
            self.assertIn(new, text)


class SourceSifterIsOneVersion(unittest.TestCase):
    def test_title_meta_and_data_agree(self):
        page = next((ROOT / "sources" / "method").glob("TECH-AINT-GH-SourceSifter-v*.html"))
        text = page.read_text("utf-8")
        file_version = re.search(r"-v(\d+\.\d+\.\d+)\.html$", page.name).group(1)
        meta = re.search(r'<meta name="catalogue-version" content="([^"]+)"', text).group(1)
        title = re.search(r"<title>SourceSifter GitHub Catalogue v([^<]+)</title>", text).group(1)
        data = json.loads(re.search(r'<script id="omniData" type="application/json">(.*?)</script>', text, re.S).group(1))
        parent = re.search(r'<meta name="catalogue-parent-version" content="([^"]+)"', text).group(1)
        self.assertEqual(file_version, meta)
        self.assertEqual(file_version, title)
        self.assertEqual(file_version, data["artifact_version"])
        self.assertEqual(data["parent_artifact_version"], parent)
        self.assertEqual(file_version, data["release_manifest"]["version"])

    def test_the_add_script_moves_title_and_meta_with_the_data(self):
        sys.path.insert(0, str(ROOT / "converge"))
        try:
            import sourcesifter_add
        finally:
            sys.path.pop(0)
        page = (
            '<meta name="catalogue-version" content="1.0.0"><meta name="catalogue-parent-version" content="0.9.0">\n'
            "<title>SourceSifter GitHub Catalogue v1.0.0</title>\n"
            '<div class="topmeta"><span>v1.0.0 · 2026-01-01</span></div>\n'
            "<footer><span>RESOURCE CATALOGUE v1.0.0</span></footer>\n")
        out = sourcesifter_add.restamp(page, "1.0.0", "1.1.0", "2026-02-02")
        self.assertIn('<meta name="catalogue-version" content="1.1.0">', out)
        self.assertIn('<meta name="catalogue-parent-version" content="1.0.0">', out)
        self.assertIn("<title>SourceSifter GitHub Catalogue v1.1.0</title>", out)
        self.assertIn("<span>v1.1.0 · 2026-02-02</span>", out)
        self.assertIn("RESOURCE CATALOGUE v1.1.0", out)
        self.assertNotIn("1.0.0 ·", out)


class RiffReadyBuildGuard(unittest.TestCase):
    def test_a_differing_page_is_not_overwritten_without_force(self):
        sys.path.insert(0, str(ROOT / "sources" / "riffready"))
        try:
            import build_page
        finally:
            sys.path.pop(0)
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "page.html"
            dest.write_text("shipped fix", "utf-8")
            with self.assertRaises(SystemExit) as stop:
                build_page.guard_overwrite(str(dest), "older build", force=False)
            self.assertNotEqual(0, stop.exception.code)
            self.assertIn("--force", str(stop.exception.code))
            self.assertEqual("shipped fix", dest.read_text("utf-8"))
            build_page.guard_overwrite(str(dest), "older build", force=True)
            build_page.guard_overwrite(str(dest), "shipped fix", force=False)
            build_page.guard_overwrite(str(Path(tmp) / "none.html"), "new", force=False)


class GoalsAgreeWithRegistry(unittest.TestCase):
    def test_every_goal_row_agrees_on_title_kind_and_archive(self):
        registry = {p["id"]: p for p in json.loads((ROOT / "builder" / "registry.json").read_text("utf-8"))["pages"]}
        goals = json.loads((ROOT / "converge" / "app-goals.json").read_text("utf-8"))["apps"]
        problems = []
        for row in goals:
            page = registry.get(row["id"])
            if not page:
                problems.append(row["id"] + " not in the registry")
                continue
            for key in ("title", "kind"):
                if row[key] != page[key]:
                    problems.append("%s %s: %r vs %r" % (row["id"], key, row[key], page[key]))
            if bool(row["archived"]) != bool(page.get("archived")):
                problems.append("%s archived: %r vs %r" % (row["id"], row["archived"], page.get("archived")))
        self.assertEqual([], problems)

    def test_an_archived_goal_row_has_the_archived_priority(self):
        for row in json.loads((ROOT / "converge" / "app-goals.json").read_text("utf-8"))["apps"]:
            self.assertEqual(bool(row["archived"]), row["device_priority"] == "P5_archived", row["id"])


if __name__ == "__main__":
    unittest.main()
