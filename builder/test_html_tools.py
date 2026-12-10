import unittest

from builder.html_tools import parse_html


class ParseHtmlTests(unittest.TestCase):
    def test_script_and_style_blocks_handle_case_and_end_tag_whitespace(self):
        tags, blocks = parse_html(
            '<SCRIPT TYPE="text/javascript">run()</SCRIPT   >'
            '<style>.x{color:red}</STYLE >'
            '<div onclick="bad()">text</div>'
        )

        self.assertIn(("div", {"onclick": "bad()"}), tags)
        self.assertEqual(
            [(block["tag"], block["text"]) for block in blocks],
            [("script", "run()"), ("style", ".x{color:red}")],
        )

    def test_template_capture_keeps_text_from_nested_elements(self):
        _, blocks = parse_html(
            '<template ID="page" data-encoding="gzip"> H4sIabc= \n</template>'
        )

        self.assertEqual(blocks, [{
            "tag": "template",
            "attrs": {"id": "page", "data-encoding": "gzip"},
            "text": " H4sIabc= \n",
            "line": 1,
        }])

    def test_first_duplicate_attribute_matches_browser_behavior(self):
        tags, _ = parse_html('<a href="#safe" HREF="javascript:bad()">x</a>')

        self.assertEqual(tags, [("a", {"href": "#safe"})])


if __name__ == "__main__":
    unittest.main()
