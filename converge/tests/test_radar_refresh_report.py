"""RepoRadar refresh report fields (fixture only; no live API)."""
import os
import sys
import unittest

CONV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if CONV not in sys.path:
    sys.path.insert(0, CONV)
import radar_report as rr


class RadarRefreshReportTests(unittest.TestCase):
    def test_dedupe_across_providers(self):
        reg = rr.lead_registry()
        a = rr.RadarLead("Acme/Tool", "github-search:q1", "2026-12-02", "metadata only")
        b = rr.RadarLead("acme/tool", "reddit:r/test", "2026-12-02", "reddit text only")
        first = rr.register_lead(reg, a)
        second = rr.register_lead(reg, b)
        self.assertEqual(first.status, "ok")
        self.assertEqual(second.status, "duplicate")
        self.assertEqual(len(reg), 1)

    def test_hostile_text_sanitized(self):
        raw = "desc\x00with`newline\nand " + ("x" * 400)
        out = rr.sanitize_text(raw, 80)
        self.assertNotIn("\x00", out)
        self.assertNotIn("`", out)
        self.assertLessEqual(len(out), 80)

    def test_unavailable_is_explicit(self):
        line = rr.format_unavailable("gone/repo", "drift:ledger", "HTTP 404", "2026-12-01")
        self.assertIn("UNAVAILABLE", line)
        self.assertIn("gone/repo", line)
        self.assertIn("2026-12-01", line)

    def test_provider_error_not_empty(self):
        line = rr.format_provider_error("github-search:foo", "rate limit", "2026-12-02")
        self.assertIn("PROVIDER_ERROR", line)
        self.assertIn("rate limit", line)

    def test_stale_drift_lead_fields(self):
        lead = rr.RadarLead(
            "pingdotgg/t3code",
            "drift:ledger",
            "2026-12-02",
            "No push within 548 days; pin and limits may be stale.",
            note="last push 2024-01-01",
        )
        line = rr.format_lead_line(lead)
        self.assertIn("retrieved 2026-12-02", line)
        self.assertIn("limitation:", line)
        self.assertIn("pingdotgg/t3code", line)


if __name__ == "__main__":
    unittest.main()