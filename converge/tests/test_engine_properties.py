"""Seeded property checks for the shared engines (FSRS-5, SlySolve, TrimTuck); the cases live in engine_properties.js."""
import os
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


class TestEngineProperties(unittest.TestCase):
    def test_properties_hold(self):
        node = shutil.which("node")
        if not node:
            raise unittest.SkipTest("Node.js is not installed")
        proc = subprocess.run([node, os.path.join(HERE, "engine_properties.js"), "300"],
                              capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        with open(os.path.join(HERE, "engine_properties.js"), encoding="utf-8") as f:
            props = f.read().count("\nprop(")
        self.assertGreater(props, 0)
        self.assertEqual(proc.stdout.count('"ok":true'), props, proc.stdout)


if __name__ == "__main__":
    unittest.main()
