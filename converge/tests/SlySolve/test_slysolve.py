import json
import os
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def _run_node(code):
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, cwd=REPO)
    if r.returncode != 0:
        raise AssertionError(f"node failed ({r.returncode}): {r.stderr}")
    return json.loads(r.stdout.strip())


class TestSlySolveCore(unittest.TestCase):
    def test_puzzle_generation_is_deterministic_and_solvable(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-SlySolve-Core.js');"
            "const p1 = m.generateLightsOut('2026-12-10', 5, 6);"
            "const p2 = m.generateLightsOut('2026-12-10', 5, 6);"
            "let g = p1.grid.slice();"
            "for (const [r, c] of p1.solution) g = m.toggleLightsOut(g, p1.size, r, c);"
            "console.log(JSON.stringify({same: JSON.stringify(p1) === JSON.stringify(p2), solved: m.isSolvedLightsOut(g)}));"
        )
        self.assertTrue(res["same"])
        self.assertTrue(res["solved"])


if __name__ == "__main__":
    unittest.main()
