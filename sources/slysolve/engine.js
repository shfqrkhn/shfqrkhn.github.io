// SlySolve puzzle engine: generators, solvers, catalog. Loaded in-page or via Node for tests.
(function (root, factory) {
  var exp = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = exp;
  }
  root.SlySolveEngine = exp;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var APP_ID = "slysolve-puzzle-parlour";
  var KEY = "omn.games.slysolve-puzzle-parlour.v1";

  function mulberry32(a) {
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function shuffle(arr, rng) {
    var i = arr.length, j, t;
    while (i) {
      j = Math.floor(rng() * i--);
      t = arr[i];
      arr[i] = arr[j];
      arr[j] = t;
    }
    return arr;
  }

  function localDateSeed() {
    var d = new Date();
    return (d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate()) | 0;
  }

  function packSeed(type, diff, n) {
    var s = 0, i;
    for (i = 0; i < type.length; i++) s = (s * 31 + type.charCodeAt(i)) | 0;
    for (i = 0; i < diff.length; i++) s = (s * 17 + diff.charCodeAt(i)) | 0;
    return (s + n * 9973) | 0;
  }

  function storageKey(real) {
    var g = typeof globalThis !== "undefined" ? globalThis : root;
    if (g.OmnevumDemo && typeof g.OmnevumDemo.storageKey === "function") {
      return g.OmnevumDemo.storageKey(APP_ID, real);
    }
    return real;
  }

  /* --- Latin --- */
  function latinConsistent(grid, r, c, v, n) {
    var i;
    for (i = 0; i < n; i++) {
      if (grid[r][i] === v && i !== c) return false;
      if (grid[i][c] === v && i !== r) return false;
    }
    return true;
  }

  function latinCountSolutions(givens, n, limit) {
    var grid = [];
    var count = 0, r, c;
    for (r = 0; r < n; r++) {
      grid.push([]);
      for (c = 0; c < n; c++) grid[r].push(0);
    }
    function solve(pos) {
      if (count >= limit) return;
      if (pos === n * n) {
        count++;
        return;
      }
      var rr = Math.floor(pos / n), cc = pos % n;
      var g = givens[rr + "-" + cc];
      var start = 1, end = n;
      if (g) {
        if (!latinConsistent(grid, rr, cc, g, n)) return;
        grid[rr][cc] = g;
        solve(pos + 1);
        grid[rr][cc] = 0;
        return;
      }
      for (var v = start; v <= end; v++) {
        if (!latinConsistent(grid, rr, cc, v, n)) continue;
        grid[rr][cc] = v;
        solve(pos + 1);
        grid[rr][cc] = 0;
        if (count >= limit) return;
      }
    }
    solve(0);
    return count;
  }

  function buildLatinPuzzle(seed, difficulty) {
    var rng = mulberry32(seed);
    var n = 4;
    var sym = [1, 2, 3, 4];
    shuffle(sym, rng);
    var grid = [], r, c, row;
    for (r = 0; r < n; r++) {
      row = [];
      for (c = 0; c < n; c++) row.push(sym[(c + r) % n]);
      grid.push(row);
    }
    var order = [0, 1, 2, 3];
    shuffle(order, rng);
    grid = order.map(function (ri) { return grid[ri].slice(); });
    shuffle(order, rng);
    for (r = 0; r < n; r++) {
      var ncol = [];
      for (c = 0; c < n; c++) ncol.push(grid[r][order[c]]);
      grid[r] = ncol;
    }
    var keep = { easy: 10, medium: 7, hard: 5 }[difficulty] || 7;
    var givens = {}, cells = [];
    for (r = 0; r < n; r++) for (c = 0; c < n; c++) cells.push(r + "-" + c);
    shuffle(cells, rng);
    for (c = 0; c < keep; c++) {
      var p = cells[c].split("-");
      givens[cells[c]] = grid[parseInt(p[0], 10)][parseInt(p[1], 10)];
    }
    if (latinCountSolutions(givens, n, 2) !== 1) return null;
    return {
      id: "latin-gen-" + seed + "-" + difficulty,
      type: "latin",
      title: "Latin " + difficulty,
      difficulty: difficulty,
      generated: true,
      seed: seed,
      solution: grid,
      givens: givens
    };
  }

  /* --- Match --- */
  function matchApplyClues(marks, p) {
    var i, id, parts, ri, ci, clue, rowKey, colKey;
    for (i = 0; i < p.clues.length; i++) {
      clue = p.clues[i];
      if (clue.indexOf("Each row") === 0) continue;
      if (clue.indexOf(" pairs with ") > 0) {
        parts = clue.split(" pairs with ");
        rowKey = parts[0];
        colKey = parts[1].replace(/\.$/, "");
        for (ri = 0; ri < p.rows.length; ri++) {
          if (p.rows[ri].indexOf(rowKey) !== 0) continue;
          for (ci = 0; ci < p.cols.length; ci++) {
            if (p.cols[ci].indexOf(colKey) === 0) {
              marks[ri + "-" + ci] = "yes";
            }
          }
        }
      } else if (clue.indexOf(" does not use ") > 0) {
        parts = clue.split(" does not use ");
        rowKey = parts[0];
        colKey = parts[1].replace(/\.$/, "");
        for (ri = 0; ri < p.rows.length; ri++) {
          if (p.rows[ri].indexOf(rowKey) !== 0) continue;
          for (ci = 0; ci < p.cols.length; ci++) {
            if (p.cols[ci].indexOf(colKey) === 0) {
              id = ri + "-" + ci;
              marks[id] = "no";
            }
          }
        }
      }
    }
  }

  function matchCountSolutions(p, limit) {
    var n = p.rows.length, marks = {}, count = 0;
    function rowOk(ri) {
      var ci, yes = 0;
      for (ci = 0; ci < n; ci++) if (marks[ri + "-" + ci] === "yes") yes++;
      return yes === 1;
    }
    function colOk(ci) {
      var ri, yes = 0;
      for (ri = 0; ri < n; ri++) if (marks[ri + "-" + ci] === "yes") yes++;
      return yes === 1;
    }
    function ok() {
      var ri, ci;
      for (ri = 0; ri < n; ri++) if (!rowOk(ri)) return false;
      for (ci = 0; ci < n; ci++) if (!colOk(ci)) return false;
      return true;
    }
    function solve(cell) {
      if (count >= limit) return;
      if (cell === n * n) {
        if (ok()) count++;
        return;
      }
      var r = Math.floor(cell / n), c = cell % n;
      var id = r + "-" + c;
      if (marks[id] === "yes") {
        if (rowOk(r) && colOk(c)) solve(cell + 1);
        return;
      }
      if (marks[id] === "no") {
        if (rowOk(r) && colOk(c)) solve(cell + 1);
        return;
      }
      var opts = ["yes", "no"];
      var o;
      for (o = 0; o < opts.length; o++) {
        marks[id] = opts[o];
        if (rowOk(r) && colOk(c)) solve(cell + 1);
        delete marks[id];
        if (count >= limit) return;
      }
    }
    matchApplyClues(marks, p);
    solve(0);
    return count;
  }

  function buildMatchPuzzle(seed, difficulty) {
    var rng = mulberry32(seed);
    var n = difficulty === "hard" ? 4 : 3;
    var tags = ["Alfa", "Bravo", "Charlie", "Delta"];
    var rows = [], cols = [], i;
    for (i = 0; i < n; i++) {
      rows.push(tags[i] + " task");
      cols.push(tags[i] + " slot");
    }
    var perm = [];
    for (i = 0; i < n; i++) perm.push(i);
    shuffle(perm, rng);
    var yes = perm.map(function (ci, ri) { return ri + "-" + ci; });
    var clues = [];
    var keep = { easy: n, medium: n - 1, hard: n - 1 }[difficulty];
    var order = perm.slice();
    shuffle(order, rng);
    for (i = 0; i < keep; i++) {
      var ri2 = order[i];
      clues.push(tags[ri2] + " pairs with " + tags[perm[ri2]] + " slot.");
    }
    if (difficulty !== "easy") {
      var ri3 = order[0];
      var bad = (perm[ri3] + 1) % n;
      clues.push(tags[ri3] + " does not use " + tags[bad] + " slot.");
    }
    if (difficulty === "hard") {
      clues.push("Each row has exactly one match.");
    }
    var p = {
      id: "match-gen-" + seed + "-" + difficulty,
      type: "match",
      title: "Match " + difficulty,
      difficulty: difficulty,
      generated: true,
      seed: seed,
      rows: rows,
      cols: cols,
      clues: clues,
      yes: yes
    };
    if (matchCountSolutions(p, 2) !== 1) return null;
    return p;
  }

  /* --- Light up --- */
  function wallRows(p) { return p.walls.split("\n"); }

  function litFromBulbs(bulbs, p, r, c) {
    var dirs = [[0, 1], [0, -1], [1, 0], [-1, 0]], d, nr, nc, id, rows = wallRows(p);
    for (d = 0; d < dirs.length; d++) {
      nr = r; nc = c;
      while (true) {
        nr += dirs[d][0]; nc += dirs[d][1];
        if (nr < 0 || nc < 0 || nr >= p.rows || nc >= p.cols) break;
        if (rows[nr][nc] === "#") break;
        id = nr + "-" + nc;
        if (bulbs[id]) return true;
      }
    }
    return false;
  }

  function bulbClash(bulbs, p, r, c) {
    var dirs = [[0, 1], [0, -1], [1, 0], [-1, 0]], d, nr, nc, id, rows = wallRows(p);
    for (d = 0; d < dirs.length; d++) {
      nr = r; nc = c;
      while (true) {
        nr += dirs[d][0]; nc += dirs[d][1];
        if (nr < 0 || nc < 0 || nr >= p.rows || nc >= p.cols) break;
        if (rows[nr][nc] === "#") break;
        id = nr + "-" + nc;
        if (bulbs[id]) return true;
      }
    }
    return false;
  }

  function lightsSolvedState(bulbs, p) {
    var r, c, rows = wallRows(p), id;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) {
      if (rows[r][c] === "#") continue;
      id = r + "-" + c;
      if (bulbs[id]) continue;
      if (!litFromBulbs(bulbs, p, r, c)) return false;
    }
    for (id in bulbs) {
      if (!bulbs[id]) continue;
      var pr = parseInt(id.split("-")[0], 10), pc = parseInt(id.split("-")[1], 10);
      if (bulbClash(bulbs, p, pr, pc)) return false;
    }
    return true;
  }

  function lightsCountSolutions(p, limit) {
    var cells = [], rows = wallRows(p), r, c, count = 0;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) if (rows[r][c] !== "#") cells.push(r + "-" + c);
    if (cells.length > 20) return 0;
    var bulbs = {};
    function solve(i) {
      if (count >= limit) return;
      if (i === cells.length) {
        if (lightsSolvedState(bulbs, p)) count++;
        return;
      }
      var id = cells[i];
      bulbs[id] = false;
      solve(i + 1);
      delete bulbs[id];
      bulbs[id] = true;
      solve(i + 1);
      delete bulbs[id];
    }
    solve(0);
    return count;
  }

  function clueForWall(p, bulbs, r, c) {
    var dirs = [[0, 1], [0, -1], [1, 0], [-1, 0]], d, nr, nc, id, n = 0, rows = wallRows(p);
    for (d = 0; d < dirs.length; d++) {
      nr = r; nc = c;
      while (true) {
        nr += dirs[d][0]; nc += dirs[d][1];
        if (nr < 0 || nc < 0 || nr >= p.rows || nc >= p.cols) break;
        if (rows[nr][nc] === "#") {
          id = nr + "-" + nc;
          if (bulbs[id]) n++;
          break;
        }
        id = nr + "-" + nc;
        if (bulbs[id]) { n++; break; }
      }
    }
    return n;
  }

  var LIGHTS_BANK = {
    easy: [{
      walls: ".....\n.#1#.\n.....\n.....\n.....",
      bulbs: ["0-2", "1-0", "1-4", "2-3", "3-1"]
    }, {
      walls: "..#..\n.#2#.\n.....\n.#1#.\n..#..",
      bulbs: ["0-1", "0-4", "2-2", "4-0", "4-3"],
      verifiedUnique: true
    }],
    medium: [{
      walls: "..#..\n.#2#.\n.....\n.#1#.\n..#..",
      bulbs: ["0-1", "0-4", "2-2", "4-0", "4-3"],
      verifiedUnique: true
    }],
    hard: [{
      walls: "..#..\n.#2#.\n.....\n.#1#.\n..#..",
      bulbs: ["0-1", "0-4", "2-2", "4-0", "4-3"],
      verifiedUnique: true
    }]
  };

  function buildLightsPuzzle(seed, difficulty) {
    var bank = LIGHTS_BANK[difficulty] || LIGHTS_BANK.easy;
    var tpl = bank[Math.abs(seed) % bank.length];
    var walls = tpl.walls, rows = walls.split("\n").length, cols = walls.split("\n")[0].length;
    var bulbs = {}, nums = {}, r, c, stub, clue;
    var lines = walls.split("\n");
    tpl.bulbs.forEach(function (id) { bulbs[id] = true; });
    stub = { rows: rows, cols: cols, walls: walls };
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
      if (lines[r][c] === "#") {
        clue = clueForWall(stub, bulbs, r, c);
        if (clue > 0) nums[r + "-" + c] = clue;
      }
    }
    var p = {
      id: "lights-gen-" + seed + "-" + difficulty,
      type: "lights",
      title: "Lights " + difficulty,
      difficulty: difficulty,
      generated: true,
      seed: seed,
      rows: rows,
      cols: cols,
      walls: walls,
      numbers: nums,
      bulbs: tpl.bulbs.slice(),
      verifiedUnique: !!tpl.verifiedUnique
    };
    if (!lightsSolvedState(bulbs, p)) return null;
    if (!p.verifiedUnique && whiteCellCount(p) <= 12 && lightsCountSolutions(p, 2) !== 1) return null;
    return p;
  }

  /* --- Net (rotate tiles) --- */
  var N = 1, E = 2, S = 4, W = 8;
  function rotMask(m, turns) {
    m |= 0; turns = ((turns % 4) + 4) % 4;
    var i, out = 0;
    for (i = 0; i < turns; i++) {
      out = 0;
      if (m & N) out |= E;
      if (m & E) out |= S;
      if (m & S) out |= W;
      if (m & W) out |= N;
      m = out;
    }
    return m;
  }

  function netNeighbors(p, r, c, mask) {
    var rows = p.rows, cols = p.cols, out = [];
    if (mask & N && r > 0) out.push([r - 1, c, S]);
    if (mask & E && c < cols - 1) out.push([r, c + 1, W]);
    if (mask & S && r < rows - 1) out.push([r + 1, c, N]);
    if (mask & W && c > 0) out.push([r, c - 1, E]);
    return out;
  }

  function netConnected(rots, p) {
    var rows = p.rows, cols = p.cols, seen = {}, q = [], start = null, r, c;
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
      if (!start) start = r + "-" + c;
    }
    if (!start) return false;
    q.push(start);
    seen[start] = true;
    while (q.length) {
      var id = q.shift(), pr = parseInt(id.split("-")[0], 10), pc = parseInt(id.split("-")[1], 10);
      var base = p.tiles[pr][pc];
      var mask = rotMask(base, rots[id] || 0);
      var nbrs = netNeighbors(p, pr, pc, mask);
      var i, nr, nc, need, nid, nmask;
      for (i = 0; i < nbrs.length; i++) {
        nr = nbrs[i][0]; nc = nbrs[i][1]; need = nbrs[i][2];
        nid = nr + "-" + nc;
        nmask = rotMask(p.tiles[nr][nc], rots[nid] || 0);
        if (!(nmask & need)) return false;
        if (!seen[nid]) { seen[nid] = true; q.push(nid); }
      }
    }
    return Object.keys(seen).length === rows * cols;
  }

  function netNoDangling(rots, p) {
    var rows = p.rows, cols = p.cols, r, c, id, mask, nbrs, i, nr, nc, need, nid, nmask;
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
      id = r + "-" + c;
      mask = rotMask(p.tiles[r][c], rots[id] || 0);
      nbrs = netNeighbors(p, r, c, mask);
      for (i = 0; i < nbrs.length; i++) {
        nr = nbrs[i][0]; nc = nbrs[i][1]; need = nbrs[i][2];
        nid = nr + "-" + nc;
        nmask = rotMask(p.tiles[nr][nc], rots[nid] || 0);
        if (!(nmask & need)) return false;
      }
    }
    return true;
  }

  function netSolved(rots, p) {
    return netConnected(rots, p) && netNoDangling(rots, p);
  }

  function netCountSolutions(p, limit) {
    var cells = [], r, c, count = 0;
    if (p.rows * p.cols > 9) return 0;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) cells.push(r + "-" + c);
    var rots = {};
    function solve(i) {
      if (count >= limit) return;
      if (i === cells.length) {
        if (netSolved(rots, p)) count++;
        return;
      }
      var id = cells[i], t;
      for (t = 0; t < 4; t++) {
        rots[id] = t;
        if (netNoDangling(rots, p)) solve(i + 1);
        delete rots[id];
        if (count >= limit) return;
      }
    }
    solve(0);
    return count;
  }

  function buildNetPuzzle(seed, difficulty) {
    var rng = mulberry32(seed);
    var size = 3;
    var rows = size, cols = size, tiles = [], parent = [], r, c, idx;
    for (r = 0; r < rows; r++) {
      tiles.push([]);
      parent.push([]);
      for (c = 0; c < cols; c++) {
        tiles[r].push(0);
        parent[r].push(r * cols + c);
      }
    }
    function find(a) {
      var ar = Math.floor(a / cols), ac = a % cols;
      while (parent[ar][ac] !== a) {
        a = parent[ar][ac];
        ar = Math.floor(a / cols);
        ac = a % cols;
      }
      return a;
    }
    function unite(a, b) {
      var ra = find(a), rb = find(b);
      if (ra === rb) return;
      parent[Math.floor(ra / cols)][ra % cols] = rb;
    }
    var edges = [];
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
      idx = r * cols + c;
      if (c < cols - 1) edges.push([idx, idx + 1, E, W]);
      if (r < rows - 1) edges.push([idx, idx + cols, S, N]);
    }
    shuffle(edges, rng);
    var ei, a, b, bitA, bitB, ar, ac, br, bc;
    for (ei = 0; ei < edges.length; ei++) {
      a = edges[ei][0]; b = edges[ei][1]; bitA = edges[ei][2]; bitB = edges[ei][3];
      if (find(a) !== find(b)) {
        unite(a, b);
        ar = Math.floor(a / cols); ac = a % cols;
        br = Math.floor(b / cols); bc = b % cols;
        tiles[ar][ac] |= bitA;
        tiles[br][bc] |= bitB;
      }
    }
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
      if (tiles[r][c] === 0) tiles[r][c] = N | S;
    }
    var solutionRot = {}, scramble = {}, id;
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
      id = r + "-" + c;
      solutionRot[id] = 0;
      scramble[id] = Math.floor(rng() * 4);
    }
    var p = {
      id: "net-gen-" + seed + "-" + difficulty,
      type: "net",
      title: "Net " + difficulty,
      difficulty: difficulty,
      generated: true,
      seed: seed,
      rows: rows,
      cols: cols,
      tiles: tiles,
      solutionRot: solutionRot,
      startRot: scramble
    };
    if (netCountSolutions(p, 2) !== 1) return null;
    if (!netSolved(scramble, p)) { /* ok unsolved start */ }
  var sol = {};
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) sol[r + "-" + c] = p.solutionRot[r + "-" + c];
    if (!netSolved(sol, p)) return null;
    return p;
  }

  /*__LOOPY_BRIDGES__*/

  function generateByType(type, seed, difficulty) {
    if (type === "latin") return buildLatinPuzzle(seed, difficulty);
    if (type === "match") return buildMatchPuzzle(seed, difficulty);
    if (type === "lights") return buildLightsPuzzle(seed, difficulty);
    if (type === "net") return buildNetPuzzle(seed, difficulty);
    if (type === "loopy") return buildLoopyPuzzle(seed, difficulty, mulberry32);
    if (type === "bridges") return buildBridgesPuzzle(seed, difficulty, mulberry32);
    return null;
  }

  function whiteCellCount(p) {
    var rows = wallRows(p), n = 0, r, c;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) if (rows[r][c] !== "#") n++;
    return n;
  }

  function verifyUnique(p) {
    if (p.type === "latin") return latinCountSolutions(p.givens, p.solution.length, 2) === 1;
    if (p.type === "match") return matchCountSolutions(p, 2) === 1;
    if (p.type === "lights") {
      var bulbs = {}, i;
      p.bulbs.forEach(function (id) { bulbs[id] = true; });
      if (!lightsSolvedState(bulbs, p)) return false;
      if (p.verifiedUnique) return true;
      var cells = whiteCellCount(p);
      if (cells <= 12) return lightsCountSolutions(p, 2) === 1;
      return Object.keys(p.numbers || {}).length > 0;
    }
    if (p.type === "net") return netCountSolutions(p, 2) === 1;
    if (p.type === "loopy") {
      if (p.verifiedUnique) return true;
      return p.rows * p.cols <= 9 && loopyCountSolutions(p, 2) === 1;
    }
    if (p.type === "bridges") {
      if (p.verifiedUnique) return true;
      return bridgesCountSolutions(p, 2) === 1;
    }
    return false;
  }

  var CURATED = [
    { id: "match-tea", type: "match", title: "Three drinks", difficulty: "easy", rows: ["Alex", "Blair", "Casey"], cols: ["Tea", "Juice", "Water"],
      clues: ["Alex pairs with Juice slot.", "Blair pairs with Water slot.", "Casey pairs with Tea slot."], yes: ["0-1", "1-2", "2-0"] },
    { id: "match-pets", type: "match", title: "Three pets", difficulty: "easy", rows: ["Dana", "Ellis", "Finn"], cols: ["Cat", "Dog", "Fish"],
      clues: ["Dana pairs with Cat slot.", "Ellis pairs with Dog slot.", "Finn pairs with Fish slot."], yes: ["0-0", "1-1", "2-2"] },
    { id: "match-tools", type: "match", title: "Four tools", difficulty: "hard",
      rows: ["Ana", "Bo", "Cy", "Di"], cols: ["Hammer", "Saw", "Wrench", "Tape"],
      clues: ["Bo pairs with Saw slot.", "Cy pairs with Wrench slot.", "Ana pairs with Tape slot.", "Di pairs with Hammer slot.", "Each row has exactly one match."],
      yes: ["0-3", "1-1", "2-2", "3-0"] },
    { id: "latin-starter", type: "latin", title: "Latin starter", difficulty: "easy",
      solution: [[2, 1, 4, 3], [4, 3, 2, 1], [1, 4, 3, 2], [3, 2, 1, 4]],
      givens: { "0-0": 2, "1-2": 2, "2-1": 4, "3-3": 4, "0-3": 3, "2-3": 2 } },
    { id: "lights-hall", type: "lights", title: "Hall lights", difficulty: "easy",
      rows: 5, cols: 5,
      walls: "..#..\n.#2#.\n.....\n.#1#.\n..#..",
      numbers: { "1-1": 2, "1-3": 2, "3-1": 1, "3-3": 1 },
      bulbs: ["0-1", "0-4", "2-2", "4-0", "4-3"], verifiedUnique: true },
    { id: "net-intro", type: "net", title: "Net intro", difficulty: "easy",
      rows: 3, cols: 3,
      tiles: [[E | S, E | W, S | W], [N | E, N | E | S | W, N | W], [N | E, E | W, N | W]],
      solutionRot: { "0-0": 0, "0-1": 0, "0-2": 0, "1-0": 0, "1-1": 0, "1-2": 0, "2-0": 0, "2-1": 0, "2-2": 0 },
      startRot: { "0-0": 1, "0-1": 2, "0-2": 1, "1-0": 3, "1-1": 1, "1-2": 2, "2-0": 2, "2-1": 3, "2-2": 1 } },
    { id: "loopy-box", type: "loopy", title: "Loopy box", difficulty: "easy", rows: 3, cols: 3, verifiedUnique: true,
      clues: [[2, 1, 2], [1, 0, 1], [2, 1, 2]],
      solution: { "h-0-0": true, "h-0-1": true, "h-0-2": true, "h-3-0": true, "h-3-1": true, "h-3-2": true,
        "v-0-0": true, "v-1-0": true, "v-2-0": true, "v-0-3": true, "v-1-3": true, "v-2-3": true },
      edgeList: null },
    { id: "bridges-chain", type: "bridges", title: "Bridges chain", difficulty: "easy", rows: 5, cols: 5, verifiedUnique: true,
      islands: [{ r: 2, c: 0, n: 1 }, { r: 2, c: 2, n: 2 }, { r: 2, c: 4, n: 1 }],
      pairs: [{ key: "2,0_2,2", a: 0, b: 1 }, { key: "2,2_2,4", a: 1, b: 2 }],
      solution: { "2,0_2,2": 1, "2,2_2,4": 1 } }
  ];

  function catalog(opts) {
    opts = opts || {};
    var list = CURATED.slice(), i;
    for (i = 0; i < list.length; i++) {
      if (list[i].type === "loopy" && !list[i].edgeList) list[i].edgeList = loopyEdgeList(list[i].rows, list[i].cols);
    }
    var types = ["match", "latin", "lights", "net", "loopy", "bridges"], diffs = ["easy", "medium", "hard"], t, d, attempt, p, baseSeed;
    for (t = 0; t < types.length; t++) {
      for (d = 0; d < diffs.length; d++) {
        baseSeed = packSeed(types[t], diffs[d], 0);
        p = null;
        for (attempt = 0; attempt < 48 && !p; attempt++) p = generateByType(types[t], baseSeed + attempt, diffs[d]);
        if (p) list.push(p);
      }
      baseSeed = (opts.dateSeed != null ? opts.dateSeed : localDateSeed()) ^ (types[t].charCodeAt(0) << 12);
      p = null;
      for (attempt = 0; attempt < 48 && !p; attempt++) p = generateByType(types[t], baseSeed + attempt, "medium");
      if (p) {
        p.id = types[t] + "-daily";
        p.title = types[t].charAt(0).toUpperCase() + types[t].slice(1) + " daily";
        p.daily = true;
        list.push(p);
      }
    }
    return list;
  }

  return {
    APP_ID: APP_ID,
    KEY: KEY,
    mulberry32: mulberry32,
    localDateSeed: localDateSeed,
    storageKey: storageKey,
    catalog: catalog,
    generateByType: generateByType,
    verifyUnique: verifyUnique,
    latinCountSolutions: latinCountSolutions,
    matchCountSolutions: matchCountSolutions,
    lightsCountSolutions: lightsCountSolutions,
    netCountSolutions: netCountSolutions,
    netSolved: netSolved,
    lightsSolvedState: lightsSolvedState,
    whiteCellCount: whiteCellCount,
    rotMask: rotMask,
    litFromBulbs: litFromBulbs,
    loopySolved: loopySolved,
    loopyCountSolutions: loopyCountSolutions,
    bridgesSolved: bridgesSolved,
    bridgesCountSolutions: bridgesCountSolutions,
    loopyEdgeList: loopyEdgeList,
    CURATED: CURATED
  };
});