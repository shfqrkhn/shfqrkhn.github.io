"""Tests for the Omnevum Precision Slab portable native contract (T11 / V-06 / V-10)."""
import json
import pathlib
import tempfile
import unittest

from native.exporter.export_portable_contract import (
    CAPABILITY_BITS,
    MAX_RAM_BYTES,
    build_portable_contract,
    check_record_budget,
    export_portable_contract,
    parse_ink_tokens,
    render_c_header,
    resolve_capabilities,
)


class TestPortableContract(unittest.TestCase):
    def test_deterministic_export_and_header_guards(self):
        with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
            res_a = export_portable_contract(pathlib.Path(tmp_a))
            res_b = export_portable_contract(pathlib.Path(tmp_b))

            json_a = pathlib.Path(res_a["json_path"]).read_text(encoding="utf-8")
            json_b = pathlib.Path(res_b["json_path"]).read_text(encoding="utf-8")
            hdr_a = pathlib.Path(res_a["header_path"]).read_text(encoding="utf-8")
            hdr_b = pathlib.Path(res_b["header_path"]).read_text(encoding="utf-8")

            self.assertEqual(json_a, json_b)
            self.assertEqual(hdr_a, hdr_b)
            self.assertIn("#ifndef OMN_PORTABLE_CONTRACT_H", hdr_a)
            self.assertIn("#endif /* OMN_PORTABLE_CONTRACT_H */", hdr_a)
            self.assertIn("OMN_PORTABLE_MAX_RAM_BYTES 32768U", hdr_a)
            self.assertIn("OMN_PORTABLE_MIN_HIT_PX 44U", hdr_a)

    def test_ink_tokens_match_pure_monochrome_contract(self):
        ink = parse_ink_tokens()
        self.assertEqual(ink["bgHex"], "#ffffff")
        self.assertEqual(ink["fgHex"], "#000000")
        self.assertEqual(ink["mutedHex"], "#000000")
        self.assertEqual(ink["borderHex"], "#000000")
        self.assertEqual(ink["accentHex"], "#000000")
        self.assertEqual(ink["onAccentHex"], "#ffffff")
        self.assertEqual(ink["bitsPerPixel"], 1)
        self.assertTrue(ink["zeroShadow"])
        self.assertTrue(ink["zeroMotion"])
        self.assertEqual(ink["minHitTargetPx"], 44)

    def test_p1_apps_rollout_order_and_hw_not_run(self):
        c = build_portable_contract()
        self.assertEqual(c["hardwareQualification"], "NOT_RUN")
        self.assertEqual(c["theme"], "precision-slab")
        self.assertEqual(c["displayConstraints"]["maxRuntimeRamBytes"], MAX_RAM_BYTES)
        ids = [a["id"] for a in c["apps"]]
        self.assertEqual(
            ids,
            [
                "pmquiz",
                "trialtrek-accounting-reader",
                "done-depot",
                "strength-tracker",
                "spoonspool-recipes",
            ],
        )
        for app in c["apps"]:
            self.assertEqual(app["hardwareQualification"], "NOT_RUN")
            self.assertLessEqual(app["maxRecordBytes"], 4096)
            self.assertTrue(app["capabilityMask"] > 0)

    def test_icons_include_ui_actions_and_text_fallbacks(self):
        c = build_portable_contract()
        keys = {ic["key"]: ic for ic in c["icons"]}
        for required in ("ui.more", "ui.about", "ui.help", "ui.export", "ui.import", "ui.print", "ui.settings"):
            self.assertIn(required, keys)
            self.assertTrue(keys[required]["textFallback"])
            self.assertEqual(len(keys[required]["sha256"]), 64)

    def test_fail_closed_capability_and_budget_checks(self):
        self.assertEqual(resolve_capabilities(None), [])
        self.assertEqual(resolve_capabilities(["bogus", "hack"]), [])
        self.assertEqual(resolve_capabilities(["about", "bogus", "reset"], ["about"]), ["about"])
        self.assertEqual(resolve_capabilities(["about", "export"], None), ["export", "about"])
        self.assertEqual(resolve_capabilities(["about"], "bad-grant"), [])

        self.assertTrue(check_record_budget(4096))
        self.assertFalse(check_record_budget(0))
        self.assertFalse(check_record_budget(-1))
        self.assertFalse(check_record_budget(MAX_RAM_BYTES + 1))
        self.assertFalse(check_record_budget(True))
        self.assertIn("OMN_CAP_ABOUT", render_c_header(build_portable_contract()))
        self.assertTrue(all(v > 0 for v in CAPABILITY_BITS.values()))


if __name__ == "__main__":
    unittest.main()
