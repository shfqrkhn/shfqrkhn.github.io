"""A page may only say it carries a font when it does."""
import pathlib
import re
import unittest

SOURCES = pathlib.Path(__file__).resolve().parent.parent / "sources" / "apps"
# Real font data or a real rule; library code that only names the API does not count.
CARRIES = re.compile(r"@font-face *\{|new FontFace *\(|d09GMg|d09GRg|data:font")
CLAIMS = re.compile(
    r"(?i)SIL Open Font|OFL-1\.1|\bembedded (\w+ )?fonts?\b|\bfonts? (are )?embedded|"
    r"typefaces are embedded|embedded as (a )?(latin |subset)|"
    r"embeds (one font|spectral)")


class FontClaims(unittest.TestCase):
    def test_no_page_claims_a_font_it_does_not_carry(self):
        wrong = []
        for page in sorted(SOURCES.glob("*.html")):
            text = page.read_text(encoding="utf-8")
            found = CLAIMS.search(text)
            if found and not CARRIES.search(text):
                wrong.append(f"{page.name}: {found.group(0)!r}")
        self.assertEqual(wrong, [])


if __name__ == "__main__":
    unittest.main()
