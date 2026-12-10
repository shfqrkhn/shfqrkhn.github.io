"""Guard the generated next-themes inline script against HTML parser breakout."""
from pathlib import Path
import json
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "sources/apps/APPS-FINA-PennyPlanner-v1.4.28.html"


class ThemeScriptSafetyTests(unittest.TestCase):
    def test_dynamic_script_values_use_html_safe_json(self):
        source = SOURCE.read_text(encoding="utf-8")
        start = source.index("b.memo(({forcedTheme")
        end = source.index('return b.createElement("script"', start)
        generator = source[start:end]

        self.assertIn("safeScriptJson=v=>JSON.stringify(v)", generator)
        self.assertIn("replace(/[<>&\\u2028\\u2029]/g", generator)
        self.assertEqual(generator.count("JSON.stringify("), 1)
        self.assertGreaterEqual(generator.count("safeScriptJson("), 9)


    def test_script_serializer_escapes_breakout_without_changing_plain_text(self):
        source = SOURCE.read_text(encoding="utf-8")
        start = source.index("b.memo(({forcedTheme")
        end = source.index('return b.createElement("script"', start)
        generator = source[start:end]
        helper_start = generator.index("let safeScriptJson=")
        helper_end = generator.index(";let m2", helper_start) + 1
        serializer = generator[helper_start:helper_end]
        payload = "</script> keep \u2028u2"
        program = serializer + "\nconsole.log(safeScriptJson(" + json.dumps(payload) + "))"

        result = subprocess.run(["node", "-e", program], check=True, text=True, capture_output=True)
        self.assertEqual(json.loads(result.stdout), payload)
        self.assertNotIn("</script>", result.stdout.lower())
        self.assertNotIn("\u2028", result.stdout)
        self.assertIn(r"\u003c/script\u003e", result.stdout)
        self.assertIn("u2", result.stdout)

if __name__ == "__main__":
    unittest.main()
