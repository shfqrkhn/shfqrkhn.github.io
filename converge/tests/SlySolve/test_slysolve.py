import glob
import json
import os
import subprocess
import unittest
from pathlib import Path

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ENGINE = os.path.join(REPO, "sources", "engine", "ENGN-SlySolve-Core.js")
SEEDS = ["a", "daily-2026-12-13", "Zz_9-x", "omnevum-1", "2026-12-10", "x"]


def _run_node(code):
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, cwd=REPO)
    if r.returncode != 0:
        raise AssertionError(f"node failed ({r.returncode}): {r.stderr}")
    return json.loads(r.stdout.strip())


class TestFamilyContract(unittest.TestCase):
    """Every family in ORDER must keep the contract written at the top of the FAMILIES block."""

    def test_every_family_keeps_the_contract(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-SlySolve-Core.js');"
            "const seeds = " + json.dumps(SEEDS) + "; const bad = []; let runs = 0;"
            "const ids = Object.keys(m.FAMILIES);"
            "if (JSON.stringify(ids.slice().sort()) !== JSON.stringify(m.ORDER.slice().sort())) bad.push(['order', ids, m.ORDER]);"
            "for (const id of m.ORDER) { const f = m.FAMILIES[id];"
            "  if (f.id !== id || !/^[a-z]{1,20}$/.test(id) || id === 'puzzle' || id === 'daily') bad.push([id, 'id']);"
            "  if (!f.name || !f.rules || !f.sizes.includes(f.size) || !f.sizes.includes(f.daily)) bad.push([id, 'fields']);"
            "  for (const n of f.sizes) for (const seed of seeds) { runs++;"
            "    const s1 = f.start(seed, n), s2 = f.start(seed, n);"
            "    if (JSON.stringify(s1) !== JSON.stringify(s2)) bad.push([id, n, seed, 'not deterministic']);"
            "    if (s1.cells.length !== n * n) bad.push([id, n, seed, 'cell count']);"
            "    if (f.solved(s1.cells, n)) bad.push([id, n, seed, 'starts solved']);"
            "    let c = s1.cells.slice(); for (const i of s1.solution) c = f.move(c, n, i);"
            "    if (!f.solved(c, n)) bad.push([id, n, seed, 'solution fails']);"
            "    const before = JSON.stringify(s1.cells); f.move(s1.cells, n, 0);"
            "    if (JSON.stringify(s1.cells) !== before) bad.push([id, n, seed, 'move changed its input']);"
            "    for (let k = 0; k < 4; k++) {"
            "      const log = []; for (let j = 0; j < (k * 3) % (n * n); j++) log.push((j * 7 + k) % (n * n));"
            "      let steps = 0; let g = m.boardOf(f, {seed, size: n, log});"
            "      while (!f.solved(g, n) && steps <= n * n * 4) { const h = f.hint(seed, n, log); if (h < 0) break; log.push(h); g = m.boardOf(f, {seed, size: n, log}); steps++; }"
            "      if (!f.solved(g, n)) bad.push([id, n, seed, k, 'hints do not finish']);"
            "    }"
            "    const par = f.par(seed, n); if (!Number.isInteger(par) || par < 1 || s1.solution.length !== par) bad.push([id, n, seed, 'par', par]);"
            "    const v = f.view(s1.cells, n, 0); if (typeof v.on !== 'boolean' || typeof v.text !== 'string') bad.push([id, n, seed, 'view']);"
            "  }"
            "}"
            "console.log(JSON.stringify({bad, runs}));"
        )
        self.assertGreater(res["runs"], 0)
        self.assertEqual(res["bad"], [])


class TestLights(unittest.TestCase):
    def test_no_start_is_already_solved(self):
        # Version 1.1 dealt a dark 4 by 4 board for 7 of 5,000 seeds.
        res = _run_node(
            "const f = require('./sources/engine/ENGN-SlySolve-Core.js').FAMILIES.lights; let dark = 0;"
            "for (const n of f.sizes) for (let i = 0; i < 5000; i++) if (f.solved(f.start('s' + i, n).cells, n)) dark++;"
            "console.log(JSON.stringify({dark}));"
        )
        self.assertEqual(res["dark"], 0)

    def test_saved_games_from_version_1_1_replay_the_same_board(self):
        # The start for a seed that was not dark is unchanged, so old saves and links show the same puzzle.
        res = _run_node(
            "const m = require('./sources/engine/ENGN-SlySolve-Core.js'), f = m.FAMILIES.lights;"
            "const s = f.start('omnevum-1', 5);"
            "console.log(JSON.stringify({cells: s.cells.join(''), presses: s.solution.length}));"
        )
        self.assertEqual(res["presses"], 7)
        self.assertEqual(res["cells"], "0011101000100101010101110")


class TestDials(unittest.TestCase):
    def test_par_is_the_fewest_presses_on_three_by_three(self):
        # Every press count 0..2 on each of the 9 cells (3^9 sets) is tried; par must equal the smallest that solves.
        res = _run_node(
            "const f = require('./sources/engine/ENGN-SlySolve-Core.js').FAMILIES.dials, n = 3; const bad = [];"
            "for (let k = 0; k < 12; k++) { const seed = 'd' + k, st = f.start(seed, n).cells; let best = 99;"
            "  for (let m = 0; m < 19683; m++) { let c = st.slice(), w = 0, x = m;"
            "    for (let i = 0; i < 9; i++, x = Math.floor(x / 3)) for (let j = 0; j < x % 3; j++) { c = f.move(c, n, i); w++; }"
            "    if (w < best && c.every(v => v === 0)) best = w; }"
            "  if (best !== f.par(seed, n)) bad.push([seed, best, f.par(seed, n)]); }"
            "console.log(JSON.stringify({bad}));"
        )
        self.assertEqual(res["bad"], [])


class TestPageUsesEngine(unittest.TestCase):
    """The page holds no copy of the rules: the build inlines ENGN-SlySolve-Core.js where the page has its marker."""

    def test_source_has_marker_not_copy(self):
        page = glob.glob(os.path.join(REPO, "sources", "apps", "APPS-GUID-DiceDigest-v*.html"))
        self.assertEqual(len(page), 1)
        text = Path(page[0]).read_text(encoding="utf8")
        self.assertEqual(text.count("@@SLYSOLVE-CORE@@"), 1)
        self.assertNotIn("FAMILIES:BEGIN", text)
        self.assertIn("window.OmnevumSlySolve", text)

    def test_built_page_holds_engine(self):
        built = os.path.join(REPO, "site", "games", "dicedigest-board-game-guides", "index.html")
        if not os.path.isfile(built):
            self.skipTest("site not built")
        engine = Path(ENGINE).read_text(encoding="utf8").replace("\r\n", "\n").rstrip("\n")
        text = Path(built).read_text(encoding="utf8").replace("\r\n", "\n")
        self.assertIn("<script>\n" + engine + "\n</script>", text)
        self.assertNotIn("@@SLYSOLVE-CORE@@", text)


if __name__ == "__main__":
    unittest.main()
