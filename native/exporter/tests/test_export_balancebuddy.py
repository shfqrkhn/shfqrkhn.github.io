import tempfile
import unittest
from pathlib import Path

from native.exporter.export_balancebuddy import export_balancebuddy, read_record_at


class TestExportBalanceBuddy(unittest.TestCase):
    def test_export_and_o1_seek_parity(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            info = export_balancebuddy(out)
            self.assertGreater(info["count"], 0)
            self.assertLess(info["max_record_bytes"], 16384)
            self.assertTrue((out / "balancebuddy.idx").exists())
            self.assertTrue((out / "balancebuddy.dat").exists())
            first = read_record_at(out, 0)
            self.assertEqual(first["id"], info["chapter_ids"][0])
            last = read_record_at(out, info["count"] - 1)
            self.assertEqual(last["id"], info["chapter_ids"][-1])
            with self.assertRaises(IndexError):
                read_record_at(out, info["count"])


if __name__ == "__main__":
    unittest.main()
