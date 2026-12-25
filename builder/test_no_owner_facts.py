"""Pages are for any user: no page describes the publisher's own devices, purchases, decisions or notes.

Owner statement (2026-12-22): apps are not personalised, because that risks leaking personal details.
"""
import json, pathlib, re, subprocess, unittest

SOURCES = pathlib.Path(__file__).resolve().parents[1] / "sources" / "apps"
PERSONAL = re.compile(r"\bowner(?:'?s)? (?:(?:reference|inventory|vault) )?notes?\b|\bvault note\b|\bowner decisions? \d|\bowner decisions?:"
                      r"|\bowner kit\b|\bwhen the owner revisits\b|\bbought in (?:19|20)\d\d\b|\bused in [A-Z][a-z]+\. This guide"
                      r"|\([A-Z][a-z]+ market\)|\(component \| present \| ideal\)", re.I)


LIBRARY = SOURCES.parent / "library"
CARE_PACKS = ("car-battery-care", "camera-care", "espresso-machine-care", "quest-headset-setup", "chromecast-setup",
              "music-sync-setup", "rog-ally-care", "handheld-game-settings", "electronic-drum-care")


def guide(name):
    text = next(SOURCES.glob(name)).read_text(encoding="utf-8")
    return json.loads(re.search(r'<template data-kd="base">(.*?)</template>', text, re.S).group(1))


def pack(kind, name):
    return json.loads((LIBRARY / kind / name / (name + ".json")).read_text(encoding="utf-8"))


class NoOwnerFacts(unittest.TestCase):
    def test_no_page_describes_its_publisher(self):
        bad = {}
        for page in sorted(SOURCES.glob("*.html")):
            found = PERSONAL.findall(page.read_text(encoding="utf-8"))
            if found:
                bad[page.name] = sorted(set(found))
        self.assertEqual({}, bad)

    def test_care_guides_hold_no_device_inventory(self):
        data = guide("APPS-TECH-WidgetWhisperer-v*.html")
        self.assertEqual([], [level["name"] for level in data["levels"] if "snapshot" in level["name"].lower()])
        self.assertEqual([], [table["name"] for table in data["ref"] if "Device:" in table["name"]])

    def test_care_guides_links_resolve(self):
        data = guide("APPS-TECH-WidgetWhisperer-v*.html")
        chapters = {chapter["id"] for level in data["levels"] for chapter in level["chapters"]}
        sources = {source["id"] for source in data["sources"]}
        used = {source for level in data["levels"] for chapter in level["chapters"] for source in chapter["src"]}
        used |= {item["source"] for item in data["fresh"]}
        claims = {claim.split(":")[0] for activity in data["activities"] for claim in activity["claims"]}
        self.assertEqual(set(), claims - chapters)
        self.assertEqual(set(), used - sources)

    def test_care_packs_describe_no_publisher_or_device_inventory(self):
        for name in CARE_PACKS:
            for kind, pack_id in (("guide", name), ("quiz", name + "-check")):
                self.assertEqual([], PERSONAL.findall(json.dumps(pack(kind, pack_id))), pack_id)
            titles = [section["title"] for section in pack("guide", name)["sections"]]
            self.assertEqual([], [t for t in titles if "snapshot" in t.lower() or "Device:" in t], name)

    def test_care_pack_web_links_are_whole(self):
        for name in CARE_PACKS:
            for source in pack("guide", name).get("sources", []):
                self.assertRegex(source.get("href", "https://ok.example"), r"^https://[^\s]+$", name)

    def test_catalogue_holds_no_browser_export(self):
        """SourceSifter lists public projects; nothing in it comes from a person's saved links."""
        text = max((SOURCES.parent / "method").glob("TECH-AINT-GH-SourceSifter-v*.html"),
                   key=lambda p: [int(n) for n in re.findall(r"\d+", p.name)]).read_text(encoding="utf-8")
        found = re.findall(r"original_bookmark|browser_bookmark|bookmark_title|source_folder_path|edge_folder_tree|edge_only"
                           r"|add_date=|<DT><A HREF=.http|Edge bookmark|your bookmarks|\bOmni (?!nevum)\w+|\bMPES\b|\b(?:our|my|the owner's) vault\b", text, re.I)
        self.assertEqual([], sorted(set(found)))
        data = json.loads(re.search(r'<script id="omniData" type="application/json">(.*?)</script>', text, re.S).group(1))
        self.assertGreaterEqual(len(data["repositories"]), 662)

    def test_tracked_text_names_no_private_working_system(self):
        """Public files describe the project, not the private notes or method behind it."""
        words = re.compile(r"\bOmni(?:Work|Plan|Converge)?\b(?! Resource Catalogue|-)|\bMPES\b|\bADIS\b|\b(?:our|my|owner's) vault\b"
                           r"|\bowner (?:works on|uses|is on) \w+|\bvault notes\b")
        root = SOURCES.parent.parent
        names = subprocess.run(["git", "ls-files", "-z", "*.md", "*.py", "*.json", "*.toml", "*.yml", "*.txt"], cwd=root,
                               capture_output=True, text=True, encoding="utf-8", check=True).stdout.split("\0")
        hits = []
        for name in filter(None, names):
            path = root / name
            if not path.is_file() or path.name in ("test_no_owner_facts.py", "core.b64.txt"):
                continue
            hits += ["%s: %s" % (name, m) for m in words.findall(path.read_text(encoding="utf-8", errors="ignore"))]
        self.assertEqual([], hits)


if __name__ == "__main__":
    unittest.main()
