"""A page beside index.html is its own document with its own policy, so the page gate must judge its inline scripts too."""
import contextlib, importlib.util, io, os, tempfile, unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))


def gate():
    spec = importlib.util.spec_from_file_location("check_pages_sidecar", os.path.join(HERE, "..", "site", "scripts", "check_pages.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


class SidecarPolicy(unittest.TestCase):
    def test_blocked_script_in_a_sidecar_page_fails_the_gate(self):
        page = ('<!doctype html><html lang="en"><head><meta http-equiv="Content-Security-Policy" '
                'content="default-src \'none\'; script-src \'sha256-47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWG3hSuFU=\'">'
                '</head><body><script>start()</script></body></html>')
        mod = gate()
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "courses", "x"))
            Path(root, "courses", "x", "game.html").write_text(page, encoding="utf-8")
            mod.ROOT = root
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                mod.main()
        self.assertIn("courses/x/game.html: script of 7 bytes is not covered by script-src", out.getvalue())


if __name__ == "__main__":
    unittest.main()
