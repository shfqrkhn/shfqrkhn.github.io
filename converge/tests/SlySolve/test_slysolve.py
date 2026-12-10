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

    def test_hints_always_reach_solved_from_any_partial_log(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-SlySolve-Core.js');"
            "const out = {failures: [], runs: 0};"
            "for (const size of [3, 4, 5, 6, 7]) {"
            "  for (const seed of ['2026-12-10', 'alpha', 'omnevum-1', 'x']) {"
            "    for (let k = 0; k < 6; k++) {"
            "      const n = size * size;"
            "      const log = [];"
            "      for (let j = 0; j < k * 2 % n; j++) log.push((j * 7 + k) % n);"
            "      let steps = 0;"
            "      let grid = m.currentGridFromLog(seed, size, log);"
            "      while (!m.isSolvedLightsOut(grid) && steps <= n) {"
            "        const h = m.hintCell(seed, size, log);"
            "        if (h < 0) break;"
            "        log.push(h);"
            "        grid = m.currentGridFromLog(seed, size, log);"
            "        steps++;"
            "      }"
            "      out.runs++;"
            "      if (!m.isSolvedLightsOut(grid)) out.failures.push([size, seed, k]);"
            "    }"
            "  }"
            "}"
            "console.log(JSON.stringify(out));"
        )
        self.assertGreater(res["runs"], 0)
        self.assertEqual(res["failures"], [])

    def test_log_replay_matches_generated_start_position(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-SlySolve-Core.js');"
            "const p = m.generateLightsOut('omnevum-1', 5, 7);"
            "const replay = m.currentGridFromLog('omnevum-1', 5, []);"
            "const twice = m.currentGridFromLog('omnevum-1', 5, [3, 3]);"
            "console.log(JSON.stringify({start: JSON.stringify(p.grid) === JSON.stringify(replay), undone: JSON.stringify(twice) === JSON.stringify(p.grid)}));"
        )
        self.assertTrue(res["start"])
        self.assertTrue(res["undone"])


if __name__ == "__main__":
    unittest.main()
