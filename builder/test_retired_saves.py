"""The hub's backup still holds a retired page's saved data once its rules leave the storage map."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_harness import ORIGIN, SITE, OfflineFiles  # noqa: E402

# page id -> localStorage keys it writes. A phase adds its keys here before it retires a page.
RETIRING = {
    "widgetwhisperer-care-guides": ["gear-and-care-guides-9a25.progress"],
    "batterybingo-pc-games": ["rog.shortlist.v1", "rog.views"],
    "towertinkerer-pc-workstation-guide": ["towertinkerer.builds.v1"],
    "slysolve-puzzle-parlour": ["omn.games.slysolve-puzzle-parlour.v1"],
    "levellore-hades-guide": ["hades-eris-protocol.ticks"],
    "spoonspool-recipes": ["egg-salad-user-notes", "spoon.cooklog"],
    "playlistprof": ["playlistprof.library.v1"],
    "stepsleuth": ["stepsleuth.day.v1"],
    "rootroutine": ["garden.bed"],
    "agendaanchor": ["commonground.resume"],
    "mullmatrix": ["ledgersuite.look"],
    "intelinsight-workbench": ["omn.tools.intelinsight-workbench.v1"],
    "chartchomp-charts": ["tsdash.look"],
    "castcrumbs": ["cc-recent"],
    "fixturefortune": ["wc26_picks", "fifawcsim.look"],
    "yapyard": ["omn.apps.promptpantry-library.v1", "byok-chat-state-v1", "modeltab-state-v1"],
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
