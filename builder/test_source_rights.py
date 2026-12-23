"""Course and guide pages state their source and licence, not an unresolved status.

Owner statement (2026-12-22): the course materials are published public resources, and the apps are MIT.
"""
import pathlib, re, unittest

SOURCES = pathlib.Path(__file__).resolve().parents[1] / "sources" / "apps"
UNRESOLVED = re.compile(r"RIGHTS_UNKNOWN|non-?public|PRIVATE_STUDY|private study notes?|redistribution not cleared|"
                        r"rights (to the underlying|status)[^.\"]{0,60}unresolved|rights are unresolved:|rights remain (unverified|unresolved|unconfirmed)|no (claim of )?open[- ]licen[cs]", re.I)


class SourceRights(unittest.TestCase):
    def test_no_page_calls_its_rights_unresolved(self):
        bad = {}
        for page in sorted(SOURCES.glob("*.html")):
            found = UNRESOLVED.findall(page.read_text(encoding="utf-8"))
            if found:
                bad[page.name] = len(found)
        self.assertEqual({}, bad)


if __name__ == "__main__":
    unittest.main()
