import unittest

from converge.control_chars import has_forbidden_control


class ForbiddenControlTests(unittest.TestCase):
    def test_detects_only_the_existing_forbidden_c0_ranges(self):
        for codepoint in list(range(0, 9)) + [11, 12] + list(range(14, 32)):
            with self.subTest(codepoint=codepoint):
                self.assertTrue(has_forbidden_control("before" + chr(codepoint) + "after"))

    def test_allows_tab_line_feed_carriage_return_and_printable_text(self):
        self.assertFalse(has_forbidden_control("tab\tline\nreturn\r space"))
        self.assertFalse(has_forbidden_control("unicode: café —"))


if __name__ == "__main__":
    unittest.main()
