"""C1: the Library directory and its search files, on 10,000 synthetic records in a real browser."""
import functools
import gzip
import http.server
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from builder import search_index

sys.path.insert(0, str(Path(__file__).resolve().parent))  # search_index imports its neighbour catalogue

ICON = "<svg></svg>"
APPS = [
    {"title": "SpoonSpool Recipes", "dir": "recipes/spoonspool-recipes", "kind": "recipes", "former_names": ["EggspressEats"],
     "aliases": [], "blurb": "Cook from a recipe.", "keywords": "cooking kitchen", "tagline": "", "archived": False, "sensitive": False},
    {"title": "Deadline Timer", "dir": "tools/deadline-timer", "kind": "tools", "former_names": [], "aliases": ["tools/eggclock"],
     "blurb": "Count down.", "keywords": "countdown", "tagline": "", "archived": False, "sensitive": False},
    {"title": "Hidden Workbench", "dir": "tools/hidden", "kind": "tools", "former_names": ["SecretName"], "aliases": [],
     "blurb": "private", "keywords": "", "tagline": "", "archived": False, "sensitive": True},
]


def record(n, language, title, subjects, summary, **more):
    return dict({"id": "r%d" % n, "kind": "recipe", "language": language, "title": title, "subjects": subjects,
                 "summary": summary, "relations": [{"verb": "uses", "id": "spoonspool-recipes"}]}, **more)


def synthetic(count=10000):
    dishes = ("soup", "salad", "bread", "stew", "tart", "rice", "noodles", "beans", "cake", "sauce")
    out = [record(i, "en", "Synthetic %s %05d" % (dishes[i % 10], i), [dishes[i % 10], "dinner" if i % 3 else "lunch"],
                  "Made-up %s for the scale test." % dishes[i % 10]) for i in range(count - 3)]
    out += [record(count - 3, "fr", "Crème brûlée à l'érable", ["dessert"], "Une crème cuite au four."),
            record(count - 2, "fr", "Soupe à l'œuf", ["soupe"], "Bouillon et œuf."),
            record(count - 1, "en", "Zucchini fritters", ["snack"], "Grated courgette, fried.",
                   answer="ANSWER-NEVER-INDEXED", spoiler="SPOILER-NEVER-INDEXED", notes="NOTE-NEVER-INDEXED")]
    return out


http.server.ThreadingHTTPServer.request_queue_size = 128  # why: test_offline_packs.Server

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class GuideWords(unittest.TestCase):
    def test_a_guides_legal_block_is_not_searchable(self):
        folder = Path(__file__).resolve().parents[1] / "sources/library/guide/camera-care"
        record = json.loads((folder / "camera-care.json").read_text("utf8"))
        legal = [s for s in record["sections"] if s["title"] == "Sources and rights"]
        self.assertTrue(legal)
        words = search_index.record_words(json.loads((folder / "record.json").read_text("utf8")), folder)
        self.assertNotIn("metronome", words)
        self.assertIn(record["sections"][0]["title"], words)


class Directory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out = Path(cls.tmp.name) / "library"
        cls.files = search_index.write(cls.out, APPS, synthetic(), css="", home_icon=ICON, look_icon=ICON, look_js="")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=cls.tmp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/library/" % server.server_address[1]
        play = sync_playwright().start()
        cls.addClassCleanup(play.stop)
        cls.browser = play.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def open(self, block=None):
        page = self.browser.new_page()
        self.addCleanup(page.close)
        self.errors, self.asked = [], []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: self.asked.append(r.url))
        if block:
            page.route(block, lambda route: route.abort())
        page.goto(self.url)
        page.wait_for_load_state("load")
        return page

    def search(self, page, query):
        page.fill("#q", query)
        page.wait_for_function("q=>document.body.dataset.done===q", arg=query)
        return page.locator("#results a").all_inner_texts()

    def test_directory_is_small_and_loads_nothing_else_until_asked(self):
        page = self.open()
        self.assertLess((self.out / "index.html").stat().st_size, 25_000)
        self.assertEqual([u for u in self.asked if "/index/" in u], [])
        self.assertEqual(page.evaluate("localStorage.length+sessionStorage.length"), 0)

    def test_old_names_and_exact_titles_come_first(self):
        page = self.open()
        self.assertEqual(self.search(page, "eggspresseats")[0], "SpoonSpool Recipes")
        self.assertEqual(self.search(page, "eggclock")[0], "Deadline Timer")
        self.assertEqual(self.search(page, "timer")[0], "Deadline Timer")
        self.assertEqual(self.search(page, "synthetic stew 00013")[0], "Synthetic stew 00013")
        self.assertEqual(self.errors, [])

    def test_bilingual_accents_and_one_typo(self):
        page = self.open()
        self.assertEqual(self.search(page, "creme brulee erable")[0], "Crème brûlée à l'érable")
        self.assertEqual(self.search(page, "oeuf")[0], "Soupe à l'œuf")
        self.assertEqual(self.search(page, "zuchini")[0], "Zucchini fritters")
        self.assertEqual(self.search(page, "courgette")[0], "Zucchini fritters")

    def test_private_apps_and_unlisted_fields_are_never_indexed(self):
        text = "".join(f.read_text(encoding="utf-8") for f in self.out.rglob("*.json"))
        for word in ("NEVER-INDEXED", "SecretName", "Hidden Workbench"):
            self.assertNotIn(word, text)

    def test_type_and_subject_filters_intersect(self):
        page = self.open()
        page.select_option("#type", "recipes")
        page.select_option("#subject", "dessert")
        page.wait_for_selector("#results li:only-child a")
        self.assertEqual(page.locator("#results a").inner_text(), "Crème brûlée à l'érable")

    def test_a_missing_shard_leaves_title_search_working(self):
        page = self.open(block="**/words-recipes-en.json")
        self.assertEqual(self.search(page, "zucchini")[0], "Zucchini fritters")
        self.assertIn("titles", page.locator("#status").inner_text())
        self.assertEqual(self.errors, [])
        page.unroute("**/words-recipes-en.json")
        self.assertEqual(self.search(page, "courgette")[0], "Zucchini fritters")

    def test_missing_title_file_says_so_and_retries(self):
        page = self.open(block="**/titles.json")
        page.fill("#q", "soup")
        page.wait_for_function("() => document.getElementById('status').textContent.includes('could not load')")
        page.unroute("**/titles.json")
        self.assertTrue(self.search(page, "zucchini"))

    def test_speed_and_bytes_at_ten_thousand_records(self):
        page = self.open()
        page.context.new_cdp_session(page).send("Emulation.setCPUThrottlingRate", {"rate": 4})
        self.search(page, "soup")
        times = page.evaluate("""()=>{const words=['soup','salad','dinner','synthetic stew','creme','zuchini','timer',
            'eggspresseats','00013','nothinghere'];const out=[];for(let i=0;i<50;i++){const t=performance.now();
            OmnevumSearch.find(window.OmnevumLibrary.entries,words[i%words.length]+(i>=10?' '.repeat(i/10|0):''),{});
            out.push(performance.now()-t)}return out.sort((a,b)=>a-b)}""")
        packed = {f: len(gzip.compress((self.out / f).read_bytes())) for f in self.files}
        print("\np95 %.0f ms at 4x CPU slowdown; compressed bytes %s" % (times[47], packed))
        self.assertLessEqual(times[47], 150)


ENGINE = Path(__file__).resolve().parents[1] / "sources" / "engine" / "ENGN-Search.js"


class Shelves(unittest.TestCase):
    def test_a_course_left_off_every_shelf_is_listed_under_more(self):
        courses = [{"id": "a", "href": "c/a/", "title": "Placed"}, {"id": "b", "href": "c/b/", "title": "Loose"}]
        found = [(["Placed", "c/a/", "courses", "", [], "", False], ""), (["Loose", "c/b/", "courses", "", [], "", False], "")]
        out = search_index._shelves(found, courses, [("s", "Shelf", ["a"])], {})
        self.assertIn('id="shelf-more"', out)
        self.assertIn("Loose", out.split('id="shelf-more"')[1])
        self.assertEqual(1, out.count("Placed"))


class Fold(unittest.TestCase):
    """Search matches what was typed: symbols match nothing, accents and non-Latin text match their own letters."""

    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        play = sync_playwright().start()
        cls.addClassCleanup(play.stop)
        cls.browser = play.chromium.launch()
        cls.addClassCleanup(cls.browser.close)
        cls.page = cls.browser.new_page()
        cls.addClassCleanup(cls.page.close)
        cls.page.set_content("<!doctype html><html><body></body></html>")
        cls.page.add_script_tag(content=ENGINE.read_text(encoding="utf-8"))

    def found(self, query, titles):
        rows = [[t, "tools/%d" % i] for i, t in enumerate(titles)]
        return self.page.evaluate("""([rows,q])=>OmnevumSearch.find(rows.map(([title,href])=>OmnevumSearch.prepare(
            {title:title,href:href,type:'tools',subjects:[]})),q,{}).shown.map(e=>e.title)""", [rows, query])

    def test_a_query_of_only_symbols_matches_nothing_and_empty_lists_all(self):
        titles = ["Deadline Timer", "Crème brûlée à l'érable"]
        self.assertEqual(self.found("++", titles), [])
        self.assertEqual(self.found("!?", titles), [])
        self.assertEqual(self.found(" - ", titles), [])
        self.assertEqual(self.found("++ timer", titles), ["Deadline Timer"])
        self.assertEqual(sorted(self.found("", titles)), sorted(titles))
        self.assertEqual(sorted(self.found("   ", titles)), sorted(titles))

    def test_accents_match_without_them_and_the_reverse(self):
        titles = ["Café Ōmni", "Crème brûlée à l'érable", "Łódź Ølsen Đorđe Straße"]
        self.assertEqual(self.found("cafe", titles), ["Café Ōmni"])
        self.assertEqual(self.found("café", titles), ["Café Ōmni"])
        self.assertEqual(self.found("creme brulee erable", titles), ["Crème brûlée à l'érable"])
        self.assertEqual(self.found("lodz", titles), ["Łódź Ølsen Đorđe Straße"])
        self.assertEqual(self.found("strasse", titles), ["Łódź Ølsen Đorđe Straße"])

    def test_a_non_latin_title_is_found_by_its_own_text(self):
        titles = ["Привет таймер", "Καλημέρα", "Deadline Timer"]
        self.assertEqual(self.found("привет", titles), ["Привет таймер"])
        self.assertEqual(self.found("таймер", titles), ["Привет таймер"])
        self.assertEqual(self.found("καλημερα", titles), ["Καλημέρα"])
        self.assertEqual(self.found("timer", titles), ["Deadline Timer"])

    def test_builder_and_engine_fold_the_same_text(self):
        samples = ["++", "Café Ōmni", "Crème brûlée à l'érable", "Soupe à l'œuf", "Ærø Łódź Đorđe Straße", "Привет, мир!",
                   "Καλημέρα", "  spaced   out  ", "COVID-19 v2.0", "½ and Ⅻ", "日本語 タイトル", "e\u0301 combining"]
        js = self.page.evaluate("t=>t.map(s=>OmnevumSearch.fold(s))", samples)
        self.assertEqual(js, [search_index.fold(s) for s in samples])


class BuiltSite(unittest.TestCase):
    """The directory as built: real names, and offline after one visit to the home page and the recipe app."""

    def test_every_former_name_and_title_finds_its_app_online_and_offline(self):
        from playwright.sync_api import sync_playwright
        root = Path(__file__).resolve().parents[1]
        pages = json.loads((root / "builder" / "registry.json").read_text(encoding="utf-8"))["pages"]
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root / "site")))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d/" % server.server_address[1]
        with sync_playwright() as play:
            browser = play.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            refused = []
            page.context.on("requestfailed", lambda r: refused.append((r.url, r.failure)))
            page.set_default_timeout(10000)
            page.goto(url)
            try:
                page.evaluate("()=>Promise.race([navigator.serviceWorker.ready.then(()=>1),"
                              "new Promise((_,fail)=>setTimeout(()=>fail(new Error('service worker not ready')),60000))])")
            except Exception as error:  # say why, for a failure that will not repeat on its own
                state = page.evaluate("()=>navigator.serviceWorker.getRegistrations().then(l=>l.map(r=>"
                                      "[r.scope,r.installing&&r.installing.state,r.waiting&&r.waiting.state,r.active&&r.active.state]))")
                raise AssertionError("%s\nregistrations: %s\nfailed requests: %s\npage errors: %s"
                                     % (error, state, refused[:20], errors[:5])) from error
            page.goto(url + "library/cook/")  # one visit saves the app that a recipe opens in
            page.wait_for_load_state("load")
            server.shutdown()
            server.server_close()  # no network from here on
            page.goto(url + "library/")
            page.fill("#q", "egg")
            page.wait_for_selector('body[data-done="egg"]')
            asked = [(p["title"], name) for p in pages if not p.get("private")
                     for name in [p["title"]] + p.get("former_names", [])]
            missed = page.evaluate("""asked=>asked.filter(([title,name])=>!OmnevumSearch
                .find(OmnevumLibrary.entries,name,{}).shown.slice(0,3).some(e=>e.title===title))""", asked)
            self.assertEqual(missed, [])
            for p in pages:
                if p.get("form") == "remote":  # an app hosted elsewhere opens at its own address, marked as leaving
                    page.fill("#q", p["title"])
                    page.wait_for_selector('body[data-done="%s"]' % p["title"])
                    link = page.locator("#results a").first
                    self.assertEqual((link.get_attribute("href"), link.get_attribute("target")), (p["url"], "_blank"))
            self.assertEqual(page.locator("#status").inner_text().count("could not"), 0)
            page.fill("#q", "Quick toast")
            page.wait_for_selector('body[data-done="Quick toast"]')
            page.locator("#results a").first.click()
            page.wait_for_load_state("load")
            self.assertIn("Quick toast", page.title())
            self.assertEqual(errors, [])
            browser.close()
        print("\n%d names checked" % len(asked))


# Written before the first run, as a person might type them. The intended result must be in the first three.
QUERIES = """egg salad=SpoonSpool,Instant Pot|recipe=SpoonSpool|breakfast=Quick toast|toast=Quick toast|lunch=Instant Pot
GainzGoblin=FlexxFiles|workout=FlexxFiles|budget=StashSensei|retirement=StashSensei|journal=MusingMug
todo list=TickleTodo|pomodoro=TickleTodo|csv chart=ChartChomp|radio=MellowMuffle|metronome=RiffReady
puzzle=DiceDigest|board game rules=DiceDigest|planting=RootRoutine|negotiation=BargainBout|ethics=Scruple
pmp exam=ProjectPopQuiz|github=SourceSifter|youtube=PlaylistProf|rotate photo=TrimTuck|meeting minutes=AgendaAnchor
decision=MullMatrix|ai chat=PromptPantry|PromptPantry=PromptPantry|world cup=FixtureFortune|wacc=DebtDial
hades=LevelLore|trendtracker=ChartChomp"""


class Home(unittest.TestCase):
    """C2: search on the built home page."""

    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        root = Path(__file__).resolve().parents[1]
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root / "site")))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        play = sync_playwright().start()
        cls.addClassCleanup(play.stop)
        cls.browser = play.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def apps(self, width=390):
        context = self.browser.new_context(viewport={"width": width, "height": 640}, service_workers="block")
        self.addCleanup(context.close)
        page = context.new_page()
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.goto(self.url)
        page.wait_for_load_state("load")
        page.locator('[data-omn-panel-target="apps"]:visible').first.click()
        return page

    def search(self, page, query):
        page.fill("#appFilter", query)
        page.wait_for_function("q=>document.getElementById('omnMore').dataset.done===q", arg=query)

    def stored(self, page):
        return page.evaluate("JSON.stringify([Object.entries(localStorage),Object.entries(sessionStorage)])")

    def test_old_names_and_recipes_are_found_and_nothing_is_stored(self):
        page = self.apps()
        before = self.stored(page)
        self.search(page, "eggspresseats")
        self.assertIn("SpoonSpool", page.locator("#omnMore a").first.inner_text())
        self.search(page, "quick toast")
        self.assertIn("Quick toast", page.locator("#omnMore a").first.inner_text())
        self.search(page, "")
        self.assertFalse(page.locator("#omnMore").is_visible())
        self.assertEqual(self.stored(page), before)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"), 0)
        self.assertEqual(self.errors, [])

    def test_back_returns_to_the_same_search_and_link(self):
        for width in (390, 1280):
            with self.subTest(width):
                page = self.apps(width)
                self.search(page, "toast")
                page.locator("#omnMore a").first.click()
                page.wait_for_load_state("load")
                page.go_back()
                page.wait_for_load_state("load")
                page.wait_for_timeout(300)
                page.reload()  # also covers a return with no in-memory copy of the page
                page.wait_for_function("() => document.activeElement&&document.activeElement.closest('#omnMore')!==null")
                self.assertTrue(page.locator("#appFilter").is_visible())
                self.assertEqual(page.input_value("#appFilter"), "toast")
                self.assertEqual(self.errors, [])

    def test_rotate_photo_finds_the_image_tool(self):
        page = self.apps()
        self.search(page, "rotate photo")
        top = page.evaluate("""OmnevumSearch.find(window.omnevumEntries,'rotate photo',{}).shown.slice(0,3).map(e=>e.title)""")
        self.assertIn("TrimTuck Tools", top)

    def test_thirty_queries(self):
        page = self.apps()
        cases = [c.split("=") for line in QUERIES.splitlines() for c in line.split("|")]
        missed = []
        for query, wanted in cases:
            self.search(page, query)
            top = page.evaluate("""q=>OmnevumSearch.find(window.omnevumEntries,q,{}).shown.slice(0,3).map(e=>e.title)""", query)
            if not any(t.startswith(w) for t in top for w in wanted.split(",")):
                missed.append((query, wanted, top))
        print("\n%d of %d queries in the first three; missed %s" % (len(cases) - len(missed), len(cases), missed))
        self.assertGreaterEqual(len(cases), 30)
        self.assertLessEqual(len(missed), len(cases) // 10)


if __name__ == "__main__":
    unittest.main()
