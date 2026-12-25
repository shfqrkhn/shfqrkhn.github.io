"""The hub's backup still holds a retired page's saved data once its rules leave the storage map."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_harness import ORIGIN, SITE, OfflineFiles  # noqa: E402
import moved  # noqa: E402

# page id -> localStorage keys it writes. A phase adds its keys here before it retires a page.
RETIRING = {
    "widgetwhisperer-care-guides": ["gear-and-care-guides-9a25.progress"],
    "batterybingo-pc-games": ["rog.shortlist.v1", "rog.views"],
    "towertinkerer-pc-workstation-guide": ["towertinkerer.builds.v1"],
    "slysolve-puzzle-parlour": ["omn.games.slysolve-puzzle-parlour.v1"],
    "levellore-game-guides": ["hades-eris-protocol.ticks", "hades-eris-protocol.spoilers"],
    "spoonspool-recipes": ["egg-salad-user-notes", "spoon.cooklog", "spoon.favs"],
    "playlistprof-youtube-channels": ["playlistprof.library.v1", "playlistprof.notes.v1", "ytsubs.look"],
    "stepsleuth-steps": ["stepsleuth.day.v1"],
    "rootroutine-planting-calendar": ["garden.bed"],
    "agendaanchor-sessions": ["commonground.resume"],
    "mullmatrix-briefs": ["ledgersuite.look"],
    "intelinsight-workbench": ["omn.tools.intelinsight-workbench.v1"],
    "chartchomp-charts": ["tsdash.look"],
    "castcrumbs-atlas": ["cc-recent"],
    "fixturefortune-predictions": ["wc26_data", "wc26_picks", "fifawcsim.look"],
    "yapyard-ai-chat": ["omn.apps.promptpantry-library.v1", "omn.apps.promptpantry-library.v1_backup_1", "byok-chat-state-v1", "modeltab-state-v1"],
    "sourcesifter-github-catalogue": ["sourcesifter.trials.v1", "ghOmniTheme"],
}
SERVICE_KEYS = ["modeltab-key-vault-v1", "byok-chat-key-vault-v1"]
EXPORT = "async () => await OmnevumReset.exportVaultComplete()"


def without_rules(storage_map, pages):
    """The map as it will be after removal: no rule points at a retired page."""
    def keep(value):
        if isinstance(value, dict):
            return {k: keep(v) for k, v in value.items()
                    if not (isinstance(v, str) and v in pages) and k not in pages}
        if isinstance(value, list):
            return [keep(v) for v in value if not (isinstance(v, dict) and v.get("namespace") in pages)]
        return value
    return keep(storage_map)


class RetiredSaves(OfflineFiles):
    def backup(self):
        page = self.tab()
        real = json.loads((SITE / "scripts/rebuild/storage-map.json").read_text("utf-8"))
        gone = json.dumps(without_rules(real, set(RETIRING)))
        page.route(ORIGIN + "/scripts/rebuild/storage-map.json",
                   lambda route: route.fulfill(content_type="application/json", body=gone))
        page.add_script_tag(url=ORIGIN + "/scripts/rebuild/vault.js")
        keys = [k for group in RETIRING.values() for k in group] + SERVICE_KEYS
        page.evaluate("ks => ks.forEach(k => localStorage.setItem(k, 'seeded:' + k))", keys)
        return page.evaluate(EXPORT)

    def test_the_pages_named_here_exist(self):
        """A misspelled id would leave its storage rules in place and prove nothing."""
        registry = json.loads((Path(__file__).with_name("registry.json")).read_text("utf-8"))["pages"]
        known = {p["id"] for p in registry} | {e["id"] for e in moved.load().values()}
        self.assertEqual(sorted(set(RETIRING) - known), [])

    def test_backup_after_removal(self):
        saved = json.loads(self.backup())["localStorage"]
        for page_id, keys in RETIRING.items():
            for key in keys:
                self.assertEqual(saved.get(key), "seeded:" + key, (page_id, key))

    def test_backup_never_holds_service_keys(self):
        text = self.backup()
        for key in SERVICE_KEYS:
            self.assertNotIn("seeded:" + key, text)


if __name__ == "__main__":
    unittest.main()
