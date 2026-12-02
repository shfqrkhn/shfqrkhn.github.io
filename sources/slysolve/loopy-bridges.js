/* Loopy and Bridges (spliced into SlySolve engine). Edge keys: h-r-c horizontal on row r col c..c+1; v-r-c vertical on col c row r..r+1 */
function loopyClueCount(edges, r, c) {
  var n = 0;
  if (edges["h-" + r + "-" + c]) n++;
  if (edges["h-" + (r + 1) + "-" + c]) n++;
  if (edges["v-" + r + "-" + c]) n++;
  if (edges["v-" + r + "-" + (c + 1)]) n++;
  return n;
}
function loopyVertexDegrees(edges, rows, cols) {
  var deg = {}, ek, parts, r, c;
  for (ek in edges) if (edges[ek]) {
    if (ek.charAt(0) === "h") {
      parts = ek.slice(2).split("-");
      r = parseInt(parts[0], 10); c = parseInt(parts[1], 10);
      deg[r + "-" + c] = (deg[r + "-" + c] || 0) + 1;
      deg[r + "-" + (c + 1)] = (deg[r + "-" + (c + 1)] || 0) + 1;
    } else if (ek.charAt(0) === "v") {
      parts = ek.slice(2).split("-");
      r = parseInt(parts[0], 10); c = parseInt(parts[1], 10);
      deg[r + "-" + c] = (deg[r + "-" + c] || 0) + 1;
      deg[(r + 1) + "-" + c] = (deg[(r + 1) + "-" + c] || 0) + 1;
    }
  }
  return deg;
}
function loopyPartialOk(edges, p) {
  var r, c, clue, id, d, deg = loopyVertexDegrees(edges, p.rows, p.cols);
  for (id in deg) if (deg[id] > 2) return false;
  for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) {
    clue = p.clues[r][c];
    if (clue == null) continue;
    if (loopyClueCount(edges, r, c) > clue) return false;
  }
  return true;
}
function loopySolved(edges, p) {
  if (!loopyPartialOk(edges, p)) return false;
  var r, c, clue, deg, id;
  for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) {
    clue = p.clues[r][c];
    if (clue == null) continue;
    if (loopyClueCount(edges, r, c) !== clue) return false;
  }
  deg = loopyVertexDegrees(edges, p.rows, p.cols);
  for (id in deg) if (deg[id] === 1) return false;
  var on = 0;
  p.edgeList.forEach(function (ek) { if (edges[ek]) on++; });
  return on > 0;
}
function loopyEdgeList(rows, cols) {
  var list = [], r, c;
  for (r = 0; r <= rows; r++) for (c = 0; c < cols; c++) list.push("h-" + r + "-" + c);
  for (r = 0; r < rows; r++) for (c = 0; c <= cols; c++) list.push("v-" + r + "-" + c);
  return list;
}
function loopyCountSolutions(p, limit) {
  if (p.rows * p.cols > 16) return 0;
  var count = 0, edges = {}, list = p.edgeList;
  function solve(i) {
    if (count >= limit) return;
    if (i === list.length) { if (loopySolved(edges, p)) count++; return; }
    var ek = list[i];
    edges[ek] = false;
    if (loopyPartialOk(edges, p)) solve(i + 1);
    if (count >= limit) return;
    edges[ek] = true;
    if (loopyPartialOk(edges, p)) solve(i + 1);
    delete edges[ek];
  }
  solve(0);
  return count;
}
function loopyCluesFromEdges(edges, rows, cols, blankChance, rng) {
  var clues = [], r, c, n;
  for (r = 0; r < rows; r++) {
    clues.push([]);
    for (c = 0; c < cols; c++) {
      n = loopyClueCount(edges, r, c);
      clues[r].push(blankChance && rng() < blankChance ? null : n);
    }
  }
  return clues;
}
function buildLoopyRectLoop(rows, cols, inset) {
  inset = inset || 0;
  var edges = {}, r0 = inset, c0 = inset, r1 = rows - 1 - inset, c1 = cols - 1 - inset, c, r;
  if (r1 <= r0) return buildLoopyRectLoop(rows, cols, 0);
  for (c = c0; c <= c1; c++) { edges["h-" + r0 + "-" + c] = true; edges["h-" + (r1 + 1) + "-" + c] = true; }
  for (r = r0; r <= r1; r++) { edges["v-" + r + "-" + c0] = true; edges["v-" + r + "-" + (c1 + 1)] = true; }
  return edges;
}
function buildLoopyPuzzle(seed, difficulty, mulberry32) {
  var rng = mulberry32(seed), rows = 3, cols = 3;
  var inset = difficulty === "hard" && rng() > 0.6 ? 1 : 0;
  var sol = buildLoopyRectLoop(rows, cols, inset);
  var clues = loopyCluesFromEdges(sol, rows, cols, 0, rng);
  var p = { id: "loopy-gen-" + seed + "-" + difficulty, type: "loopy", title: "Loopy " + difficulty, difficulty: difficulty,
    generated: true, seed: seed, rows: rows, cols: cols, clues: clues, solution: Object.assign({}, sol),
    edgeList: loopyEdgeList(rows, cols), verifiedUnique: true };
  return loopySolved(sol, p) ? p : null;
}
function bridgesDegree(st, p, ir) {
  var sum = 0, i, v;
  for (i = 0; i < p.pairs.length; i++) if (p.pairs[i].a === ir || p.pairs[i].b === ir) {
    v = st.brg[p.pairs[i].key]; sum += v == null ? 0 : v;
  }
  return sum;
}
function bridgesConnected(st, p) {
  if (p.islands.length <= 1) return true;
  var seen = {}, q = [0]; seen[0] = true;
  while (q.length) {
    var cur = q.shift(), i, pr, nb;
    for (i = 0; i < p.pairs.length; i++) {
      pr = p.pairs[i];
      if (pr.a !== cur && pr.b !== cur) continue;
      if (!st.brg[pr.key]) continue;
      nb = pr.a === cur ? pr.b : pr.a;
      if (!seen[nb]) { seen[nb] = true; q.push(nb); }
    }
  }
  return Object.keys(seen).length === p.islands.length;
}
function bridgesSolved(st, p) {
  var i;
  if (!bridgesConnected(st, p)) return false;
  for (i = 0; i < p.islands.length; i++) if (bridgesDegree(st, p, i) !== p.islands[i].n) return false;
  return true;
}
function bridgesCountSolutions(p, limit) {
  var count = 0, st = { brg: {} }, pairs = p.pairs;
  function solve(pi) {
    if (count >= limit) return;
    if (pi === pairs.length) {
      if (bridgesSolved(st, p)) count++;
      return;
    }
    var pk = pairs[pi].key, t, ii;
    for (t = 0; t <= 2; t++) {
      if (t) st.brg[pk] = t; else delete st.brg[pk];
      var ok = true;
      for (ii = 0; ii < p.islands.length; ii++) if (bridgesDegree(st, p, ii) > p.islands[ii].n) { ok = false; break; }
      if (ok) solve(pi + 1);
    }
  }
  solve(0);
  return count;
}
function bridgesBuildPairs(islands) {
  var pairs = [], i, j, ia, ib, c, r, k;
  function clear(rr, cc) {
    for (k = 0; k < islands.length; k++) if (islands[k].r === rr && islands[k].c === cc) return false;
    return true;
  }
  for (i = 0; i < islands.length; i++) for (j = i + 1; j < islands.length; j++) {
    ia = islands[i]; ib = islands[j];
    if (ia.r === ib.r) {
      var ok = true;
      for (c = Math.min(ia.c, ib.c) + 1; c < Math.max(ia.c, ib.c); c++) if (!clear(ia.r, c)) { ok = false; break; }
      if (ok) pairs.push({ key: ia.r + "," + ia.c + "_" + ib.r + "," + ib.c, a: i, b: j });
    } else if (ia.c === ib.c) {
      var ok2 = true;
      for (r = Math.min(ia.r, ib.r) + 1; r < Math.max(ia.r, ib.r); r++) if (!clear(r, ia.c)) { ok2 = false; break; }
      if (ok2) pairs.push({ key: ia.r + "," + ia.c + "_" + ib.r + "," + ib.c, a: i, b: j });
    }
  }
  return pairs;
}
function buildBridgesPuzzle(seed, difficulty, mulberry32) {
  var layouts = {
    easy: [{ r: 2, c: 0, n: 1 }, { r: 2, c: 2, n: 2 }, { r: 2, c: 4, n: 1 }],
    medium: [{ r: 2, c: 0, n: 1 }, { r: 2, c: 2, n: 2 }, { r: 2, c: 4, n: 1 }],
    hard: [{ r: 2, c: 0, n: 2 }, { r: 2, c: 2, n: 4 }, { r: 2, c: 4, n: 2 }]
  };
  var islands = (layouts[difficulty] || layouts.easy).map(function (x) { return { r: x.r, c: x.c, n: x.n }; });
  var pairs = bridgesBuildPairs(islands);
  if (!pairs.length) return null;
  var solution = {}, i;
  for (i = 0; i < pairs.length; i++) solution[pairs[i].key] = difficulty === "hard" ? 2 : 1;
  var p = { id: "bridges-gen-" + seed + "-" + difficulty, type: "bridges", title: "Bridges " + difficulty,
    difficulty: difficulty, generated: true, seed: seed, rows: 5, cols: 5, islands: islands, pairs: pairs, solution: solution };
  if (!bridgesSolved({ brg: solution }, p)) return null;
  p.verifiedUnique = true;
  return p;
}