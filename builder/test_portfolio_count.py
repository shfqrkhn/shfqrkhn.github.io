"""The page count only goes down, and only the owner's delete word lowers it. The plan's phase ledger gives the targets.

ALLOWED is lowered in the same commit as each owner-approved removal and is never raised. BASELINE_IDS is every page
that existed when the consolidation began, so a new page needs a deliberate change here.
"""
import json
import unittest
from pathlib import Path

OM = Path(__file__).resolve().parent
ROOT = OM.parent
PAGES = json.loads((OM / "registry.json").read_text(encoding="utf-8"))["pages"]
ALLOWED = 26
# Idea 35, a size limit per host app. Raise one only on purpose, in the phase that needs it.
SIZE_LIMITS = {"sources/apps/APPS-GUID-DiceDigest-v*.html": 400 * 1024}
BASELINE_IDS = set("""
agendaanchor-sessions ampauditor-energy-audit bargainbout-negotiation-guide batchbrigade-operations-reader
batterybingo-pc-games castcrumbs-atlas changechisel-change-control chartchomp-charts debt-dial
diagramduel-systems-design dicedigest-board-game-guides done-depot drizzlediva-weather
fixturefortune-predictions influenceinn-leadership-reader intelinsight-workbench levellore-game-guides
mellowmuffle-radio mendmentor-equipment-decisions mullmatrix-briefs musingmug-journal
outlieroutpost-data-reader packetpicnic-information-systems pivotpassport-strategy-reader
planepeeper-flight-map playlistprof-youtube-channels pmquiz ratiorodeo-accounting-calculators
riffready-music-practice rootroutine-planting-calendar scruple-scale-ethics-guide slysolve-puzzle-parlour
sourcesifter-github-catalogue specspinner-requirements-guide spoonspool-recipes stashsensei-budget
stepsleuth-steps strength-tracker towertinkerer-pc-workstation-guide trialtrek-accounting-reader
trimtuck-tools widgetwhisperer-care-guides yapyard-ai-chat
""".split())


class Count(unittest.TestCase):
    def test_count(self):
        self.assertLessEqual(len(PAGES), ALLOWED)

    def test_no_new_page(self):
        self.assertEqual(set(), {p["id"] for p in PAGES} - BASELINE_IDS)

    def test_embedded_game_kept(self):  # DiagramDuel embeds it, so it is not an unused old file
        self.assertTrue(list(ROOT.glob("sources/apps/APPS-GAME-AuctionAcademy-*.html")))

    def test_host_size_limits(self):
        for pattern, limit in SIZE_LIMITS.items():
            files = list(ROOT.glob(pattern))
            self.assertTrue(files, pattern)
            self.assertLessEqual(max(f.stat().st_size for f in files), limit, pattern)

    def test_lobby_kept(self):
        for name in ("ENGN-AuctionLobby-Core.js", "ENGN-AuctionLobby-UI.js"):
            self.assertTrue((ROOT / "sources" / "engine" / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
