"""UNSLOP-05 (hub scope): literal border-radius over 8px on container/control selectors fails; tokens and small radii pass; non-hub files are out of scope for this rule."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_design_slop", ROOT / "site" / "scripts" / "check_design_slop.py")
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def scan(html_text, label="hub"):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "index.html"
        p.write_text(html_text, encoding="utf-8")
        errs, _warns = GATE.scan_file(str(p), label, [])
        return errs


class RadiusRule(unittest.TestCase):
    def test_big_radius_on_card_fails_hub_scope(self):
        errs = scan("<html><head><style>.card{border-radius:22px}</style></head><body></body></html>")
        self.assertTrue(any("radius-over-8px" in e for e in errs), errs)

    def test_small_radius_and_token_pass(self):
        errs = scan("<html><head><style>.card{border-radius:6px}.tile{border-radius:var(--r)}</style></head><body></body></html>")
        self.assertFalse(any("radius-over-8px" in e for e in errs), errs)

    def test_circle_dot_exempt_selector(self):
        errs = scan("<html><head><style>.dot{width:10px;height:10px;border-radius:50%}</style></head><body></body></html>")
        self.assertFalse(any("radius-over-8px" in e for e in errs), errs)

    def test_app_scope_not_flagged_by_this_rule(self):
        errs = scan("<html><head><style>.card{border-radius:22px}</style></head><body></body></html>", label="sources/APPS-X.html")
        self.assertFalse(any("radius-over-8px" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
