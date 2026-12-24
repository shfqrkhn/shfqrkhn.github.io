"""The LAN lobby program belongs only to the page that shows a lobby, and no page promises a QR code it cannot draw.

Reads the built site, so run it after builder/build.py.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOBBY_PAGE = ROOT / "sources" / "apps" / "APPS-EDUC-DiagramDuel-v1.6.0.html"


class LobbyScopeTests(unittest.TestCase):
    def test_only_the_lobby_page_carries_the_lobby_program(self):
        pages = list((ROOT / "site" / "courses").glob("*/index.html")) + list((ROOT / "site" / "guides").glob("*/index.html"))
        self.assertTrue(pages)
        with_program = [p.parent.name for p in pages if b'"OMN-SDP1:";' in p.read_bytes()]
        self.assertEqual(with_program, ["diagramduel-systems-design"])

    def test_the_lobby_page_does_not_promise_a_qr_code(self):
        self.assertNotIn(b"QR", LOBBY_PAGE.read_bytes())


if __name__ == "__main__":
    unittest.main()
