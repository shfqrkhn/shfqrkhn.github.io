"""The online AI helper taken out of AgendaAnchor stays out."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AgendaAnchorHasNoOnlineAI(unittest.TestCase):
    def test_the_removed_helper_stays_removed(self):
        source = next((ROOT / "sources/apps").glob("APPS-WORK-AgendaAnchor-v*.html")).read_text(encoding="utf-8")
        for gone in ("api.openai.com", "generativelanguage.googleapis.com", "byoai-toggle", "function callAI("):
            self.assertNotIn(gone, source)


if __name__ == "__main__":
    unittest.main()
