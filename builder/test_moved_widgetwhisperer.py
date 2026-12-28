"""Every part of the old WidgetWhisperer care guides is in a Library pack, or named here as left out.

The old data is frozen in fixtures/widgetwhisperer.json, so this stays true after the page is gone.
"""
import json
import re
import sys
import unittest
from pathlib import Path

OM = Path(__file__).resolve().parent
sys.path.insert(0, str(OM))
import catalogue  # noqa: E402
import moved  # noqa: E402
from test_app_defects import SITE, Browser  # noqa: E402

LIBRARY = OM.parent / "sources" / "library"
FIXTURE = json.loads((OM / "fixtures" / "widgetwhisperer.json").read_text(encoding="utf-8"))
OLD = FIXTURE["base"]
PAGE = "guides/widgetwhisperer-care-guides"
PACKS = ("car-battery-care", "camera-care", "espresso-machine-care", "quest-headset-setup", "chromecast-setup",
         "music-sync-setup", "rog-ally-care", "handheld-game-settings", "electronic-drum-care")  # old level 1 to 9
ALIASES = ["guides/setupsherpa-devices", "guides/allyace-handheld", "references/drumdeck-kit", "guides/gearguardian-care"]
CHAPTERS = [c for level in OLD["levels"] for c in level["chapters"]]

# Holds another item's id, never words for a reader. Only skipped when the value is text or a list of text,
# so the "ref" tables and the "start" and "next" blocks are still compared.
STRUCTURE = ("id", "type", "claims", "kind", "src", "ref", "start", "next", "bucket", "source", "x", "y", "input", "output")
# Parts of the old page that are not guide content.
NOT_CONTENT = {
    "meta": "build record of the old page; its disclaimers are compared separately below",
    "ai": "instruction to an online assistant; apps use no online AI",
    "log": "version history of the old page",
    "practice": "design notes of the old page template",
}
# Text inside a block that only tells a reader how to use the old page.
OLD_PAGE_HELP = {("start", k): "how to use the old single page" for k in ("what", "who", "need", "gain", "time", "use")}
OLD_PAGE_HELP[("next", "actions")] = "how to use the old single page"

LEFT_OUT = {
    "cast-stremio": "sets up a torrent add-on (rights problem); only plain device help moves",
    "cast-bootstrap": "tools that install streaming add-on sets (rights problem)",
    "Handheld games, ": "game tables; the same 739 games move from BatteryBingo",
    "S8": "source used only by the two add-on chapters",
}


def strings(value, skip=STRUCTURE):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from strings(item, skip)
    elif isinstance(value, dict):
        for key, item in value.items():
            if key in skip and (isinstance(item, str) or isinstance(item, list) and all(isinstance(i, str) for i in item)):
                continue
            yield from strings(item, skip)


def left_out_items():
    yield from (c for c in CHAPTERS if c["id"] in LEFT_OUT)
    yield from (t for t in OLD["ref"] if t["name"].startswith("Handheld games, "))
    yield from (s for s in OLD["sources"] if s["id"] in LEFT_OUT)
    yield from (f for f in OLD["fresh"] if f["source"] in LEFT_OUT)


def pack(kind, pack_id):
    folder = LIBRARY / kind / pack_id
    record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
    return record, catalogue.pack_data(record, folder)


# What each pack's intro, rights and reference list may name only if it is the pack's own subject.
SUBJECTS = {
    "car-battery-care": r"rav4|toyota|costco|car battery", "camera-care": r"canon|camera|drone",
    "espresso-machine-care": r"espresso|latte|philips", "quest-headset-setup": r"\bquest\b|headset",
    "chromecast-setup": r"chromecast", "music-sync-setup": r"music sync|sambalite|mixplorer",
    "rog-ally-care": r"rog ally(?! life)|asus|ally x", "handheld-game-settings": r"handheld (pc )?games",
    "electronic-drum-care": r"td-4|drum|roland",
}


# Old sentences that named several devices. Each is now said per guide: {guide: the words it must carry}.
_OPEN = ("Each guide trades speed for certainty. Prove the problem, confirm the exact model and stay inside the "
         "safety and legal limits before you buy, install or tune anything. ")
_BRANDS = "Brand and product names belong to %s and other owners; this guide is not a publication of any of them."
_NOT_RUN = "No procedure here was run on a real %s."
SPLIT = {
    _OPEN + "The car battery is replaced only after a test proves failure. The camera kit is the smallest useful set "
    "for each trip. The espresso machine is cleaned unplugged on a schedule. Quest and Chromecast installs stay "
    "authorized and narrow. The music sync is one-way and tested on disposable data. The ROG Ally is tuned one "
    "change at a time with a rollback. The games list is a dated shortlist. The TD-4 is fixed one symptom at a time.": {
        "car-battery-care": _OPEN + "The car battery is replaced only after a test proves failure.",
        "camera-care": _OPEN + "The camera kit is the smallest useful set for each trip.",
        "espresso-machine-care": _OPEN + "The espresso machine is cleaned unplugged on a schedule.",
        "quest-headset-setup": _OPEN + "Quest installs stay authorized and narrow.",
        "chromecast-setup": _OPEN + "Chromecast installs stay authorized and narrow.",
        "music-sync-setup": _OPEN + "The music sync is one-way and tested on disposable data.",
        "rog-ally-care": _OPEN + "The ROG Ally is tuned one change at a time with a rollback.",
        "handheld-game-settings": _OPEN + "The games list is a dated shortlist.",
        "electronic-drum-care": _OPEN + "The TD-4 is fixed one symptom at a time."},
    "Battery application and the espresso machine code.": {"car-battery-care": "Battery application."},
    "Brand and product names belong to Toyota, Costco, Canon, DJI, Philips, Meta, Google, Microsoft, Tailscale, ASUS, "
    "AMD, Valve, Roland, Steam, Metacritic, ROG Ally Life and other owners; this guide is not a publication of any of them.": {
        "car-battery-care": _BRANDS % "Toyota, Costco", "camera-care": _BRANDS % "Canon, DJI",
        "espresso-machine-care": _BRANDS % "Philips", "quest-headset-setup": _BRANDS % "Meta, Google",
        "chromecast-setup": _BRANDS % "Google", "music-sync-setup": _BRANDS % "Microsoft, Tailscale, Google",
        "rog-ally-care": _BRANDS % "ASUS, AMD, Microsoft, Valve, Steam, ROG Ally Life",
        "handheld-game-settings": _BRANDS % "Valve, Steam, Metacritic, ROG Ally Life",
        "electronic-drum-care": _BRANDS % "Roland"},
    "No battery test, installation, camera, lens, drone flight or machine service was carried out.": {
        "car-battery-care": "No battery test or installation was carried out.",
        "camera-care": "No camera, lens or drone flight was carried out.",
        "espresso-machine-care": "No machine service was carried out."},
    "Check your own LatteGo EP code and battery label.": {
        "espresso-machine-care": "Check your own LatteGo EP code.", "car-battery-care": "Check your own battery label."},
    "No procedure here was run on a real headset, Chromecast, phone or PC.": {
        "quest-headset-setup": _NOT_RUN % "headset", "chromecast-setup": _NOT_RUN % "Chromecast",
        "music-sync-setup": _NOT_RUN % "phone or PC"},
}


class OwnSubject(unittest.TestCase):
    def test_each_pack_opens_and_credits_with_its_own_subject_only(self):
        found = []
        for name in PACKS:
            data = json.loads((LIBRARY / "guide" / name / (name + ".json")).read_text(encoding="utf-8"))
            for section in data["sections"]:
                if section["id"] not in ("at-a-glance", "sources-and-rights", "rules", "table-official-references-by-name"):
                    continue
                for other, pattern in SUBJECTS.items():
                    hit = other != name and re.search(pattern, section["text"], re.I)
                    if hit:
                        found.append("%s/%s: %s" % (name, section["id"], hit.group(0)))
        self.assertEqual(found, [])


class Moved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guides = {i: pack("guide", i) for i in PACKS}
        cls.quizzes = {i: pack("quiz", i + "-check") for i in PACKS}
        cls.sections, cls.pack_text, cls.quiz_text, cls.prompts = {}, [], [], set()
        for record, data in cls.guides.values():
            cls.pack_text += [record[k] for k in ("title", "summary", "attribution", "freshness")]
            for section in data["sections"]:
                cls.sections[section["id"]] = section
                cls.pack_text += [section["title"], section["text"]]
            cls.pack_text += [s["title"] for s in data.get("sources", [])]
        for _, data in cls.quizzes.values():
            for q in data["questions"]:
                cls.prompts.add(q["prompt"])
                cls.quiz_text += [q["prompt"], q.get("explanation", "")]
                cls.quiz_text += [o["text"] for o in q.get("options", [])] or [q["answer"]]
        cls.quiz_text = "\n".join(cls.quiz_text)
        cls.pack_text = "\n".join(cls.pack_text) + "\n" + cls.quiz_text

    def kept(self, text):
        """True when the old words are still there, whole or as the split named above."""
        if text in SPLIT:
            return all(part in "\n".join(s["text"] for s in self.guides[i][1]["sections"])
                       for i, part in SPLIT[text].items())
        return text in self.pack_text

    def test_every_chapter_moved(self):
        self.assertEqual(76, len(CHAPTERS))
        for chapter in CHAPTERS:
            if chapter["id"] in LEFT_OUT:
                self.assertNotIn(chapter["id"], self.sections)
                continue
            section = self.sections[chapter["id"]]
            self.assertEqual(chapter["title"], section["title"], chapter["id"])
            for value in strings(chapter, STRUCTURE + ("title",)):
                self.assertTrue(value in section["text"] or value in self.quiz_text, (chapter["id"], value))

    def test_each_chapter_is_in_the_guide_for_its_device(self):
        for pack_id, level in zip(PACKS, OLD["levels"]):
            ids = [s["id"] for s in self.guides[pack_id][1]["sections"]]
            want = [c["id"] for c in level["chapters"] if c["id"] not in LEFT_OUT]
            self.assertEqual(want, [i for i in ids if i in want], pack_id)

    def test_every_question_moved(self):
        asked = {q["q"] for c in CHAPTERS if c["id"] not in LEFT_OUT for q in c.get("check", [])}
        self.assertEqual(set(), asked - self.prompts)

    def test_extras_accounted(self):
        left = {v for item in left_out_items() for v in strings(item)}
        missing = []
        for block, value in OLD.items():
            if block in NOT_CONTENT:
                continue
            if isinstance(value, dict):
                value = {k: v for k, v in value.items() if (block, k) not in OLD_PAGE_HELP}
            missing += [(block, v) for v in strings(value) if not self.kept(v) and v not in left]
        self.assertEqual([], missing[:20], "%d missing" % len(missing))

    def test_counts_of_extras(self):
        self.assertEqual((57, 15, 22, 43, 23, 13, 22), tuple(len(OLD[k]) for k in
                         ("glossary", "rules", "decide", "ref", "activities", "sources", "fresh")))

    def test_disclaimers_and_limits_kept(self):
        meta = OLD["meta"]
        for text in meta["assumptions"] + re.split(r"(?<=\.) ", meta["notVerifiedFor"]):
            self.assertTrue(self.kept(text), text)

    def test_add_on_setup_did_not_move(self):
        self.assertNotIn("Torrentio", self.pack_text)

    def test_every_guide_states_how_fresh_it_is(self):
        for pack_id, (record, _) in self.guides.items():
            self.assertRegex(record["freshness"], r"\d{4}-\d{2}-\d{2}", pack_id)

    def test_left_out_is_explicit(self):
        self.assertTrue(all(LEFT_OUT.values()) and all(NOT_CONTENT.values()) and all(OLD_PAGE_HELP.values()))

    def test_old_links(self):
        entry = moved.load()[PAGE]
        self.assertEqual("widgetwhisperer-care-guides", entry["id"])
        self.assertEqual("library", entry["to"])
        self.assertEqual(ALIASES, entry["aliases"])
        for number, (pack_id, level) in enumerate(zip(PACKS, OLD["levels"]), 1):
            for key in [str(number)] + [c["id"] for c in level["chapters"]]:
                self.assertEqual("library/guides/" + pack_id, entry["hash"].get(key), key)
        for activity in OLD["activities"]:  # an old quiz link lands on that activity's first question
            page, _, anchor = entry["hash"][activity["id"]].partition("#")
            self.assertRegex(page, r"^library/quizzes/[a-z0-9-]+-check$", activity["id"])
            self.assertIn(anchor, ("check-%s-%s" % (activity["id"], n) for n in ("1", "n1", "h1")), activity["id"])
            self.assertIn('id="%s"' % anchor, (SITE / page / "index.html").read_text(encoding="utf-8"), activity["id"])


class CareReminders(Browser):
    """The old care reminders are a choice in TickleTodo; nothing is added without it."""

    PATH = "apps/tickletodo-tasks/"
    TITLES = ["LatteGo descaling check", "LatteGo cleaning", "RAV4 battery age check"]

    def tasks(self):
        return self.page.evaluate("JSON.parse(localStorage.getItem('Done-Depot_v1_base') || '{\"items\":[]}').items")

    def add(self, title, days):
        if not self.page.is_visible("#careSelect"):
            self.page.click("#tools summary")
        self.page.select_option("#careSelect", label=title)
        self.page.fill("#careDays", days)
        self.page.click("#addCareBtn")

    def care(self):
        return [t for t in self.tasks() if t["text"] in self.TITLES]

    def test_nothing_is_added_until_chosen(self):
        self.open(self.PATH)
        self.assertEqual(self.TITLES, self.page.eval_on_selector_all("#careSelect option[value]:not([value=''])", "o => o.map(x => x.textContent)"))
        self.assertEqual("", self.page.input_value("#careDays"))
        self.assertEqual([], self.care())

    def test_chosen_interval_and_link_survive_a_reload(self):
        page = self.open(self.PATH)
        self.add("RAV4 battery age check", "3650")
        page.reload()
        task, = self.care()
        self.assertEqual(("daily", 3650), (task["repeat"], task["interval"]))
        self.assertEqual(page.evaluate("(() => { const d = new Date(); d.setDate(d.getDate() + 3650); return d.toLocaleDateString('en-CA'); })()"), task["dueDate"])
        href = page.get_attribute(".item-links a", "href")
        self.assertEqual("../../library/guides/car-battery-care/#rav-age", href)
        page.goto(self.base + self.PATH + href)
        page.wait_for_load_state("load")
        heading = page.evaluate("document.getElementById('rav-age').previousElementSibling.getBoundingClientRect().top")
        self.assertGreaterEqual(heading, 0)
        self.assertLess(heading, 400)
        self.assertEqual([], self.errors)

    def test_each_title_links_to_its_section(self):
        self.open(self.PATH)
        for title in self.TITLES:
            self.add(title, "30")
        links = {t["text"]: t["references"][0] for t in self.care()}
        for title, reference in links.items():
            path, section = reference.replace("../../", "").split("#")
            page = SITE / path / "index.html"
            self.assertIn('id="%s"' % section, page.read_text(encoding="utf-8"), title)
        self.assertEqual(3, len(links))

    def test_an_interval_outside_the_range_adds_nothing(self):
        self.open(self.PATH)
        for days in ("", "0", "3651", "1.5"):
            self.add("LatteGo cleaning", days)
        self.assertEqual([], self.care())


if __name__ == "__main__":
    unittest.main()
