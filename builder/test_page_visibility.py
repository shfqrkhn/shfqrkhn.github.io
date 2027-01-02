"""The page checker only counts headings exposed in the current static view."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site" / "scripts"))
import check_pages


class VisibleHeadings(unittest.TestCase):
    def test_hidden_views_and_templates_do_not_add_headings(self):
        scan = check_pages.Scan()
        scan.feed("""<main><h1>Index</h1><section hidden><h1>Inactive recipe</h1></section>
                    <template><h1>Example</h1></template><h2>Visible section</h2></main>""")
        self.assertEqual(scan.headings, [1, 2])


if __name__ == "__main__":
    unittest.main()
