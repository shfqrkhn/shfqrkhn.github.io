(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumSlySolve = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  // FAMILIES:BEGIN
  // The page has no copy: the build inlines this whole file where the page holds its SLYSOLVE-CORE build marker.
  // To add a puzzle family, add one entry to FAMILIES and its id to ORDER. The contract test then checks it on every size.
  //   id        short lowercase word, used in links (#<id>/<size>/<seed>) and saves; never rename one that has shipped
  //   name      shown in the Puzzle list;  rules: one plain sentence on how to win
  //   sizes     board widths offered;  size: the default;  daily: the Daily board width
  //   start(seed, n) -> { cells: n*n numbers, solution: cell indices that solve it }; same seed, same start; never already solved
  //   move(cells, n, i) -> new cells after pressing cell i (the input is not changed)
  //   solved(cells, n) -> true when the puzzle is won
  //   hint(seed, n, log) -> a cell index that keeps the puzzle solvable after the presses in log, or -1
  //   par(seed, n) -> the fewest presses that solve the start (the hint chain from the start takes exactly this many)
  //   view(cells, n, i) -> { on: true or false, text: "" or a short label } for drawing cell i
  // A move is a cell index (row * n + col). The board is the start replayed with the move log, so saves stay small.
  function hashSeed(s) { s = String(s); var h = 2166136261 >>> 0; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h >>> 0; }
  function mulberry32(a) { var st = a >>> 0; return function () { st = (st + 0x6d2b79f5) >>> 0; var t = Math.imul(st ^ (st >>> 15), 1 | st); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function parity(list, n) { var p = new Array(n * n).fill(0); for (var i = 0; i < list.length; i++) p[list[i]] ^= 1; return p; }
  function allZero(cells) { for (var i = 0; i < cells.length; i++) if (cells[i] !== 0) return false; return true; }
  // A linear puzzle: a press adds 1 (mod p) to the cells at its offsets, presses commute, and p presses of one cell undo it.
  // So what is still to press is (-(dealt presses + presses made)) mod p per cell, plus any "quiet" pattern (a press set that
  // changes nothing). The fewest presses come from trying every quiet pattern, found once per size by Gaussian elimination.
  function linear(p, offsets) {
    var quiet = {};
    function press(cells, n, i) {
      var next = cells.slice(), r = Math.floor(i / n), c = i % n;
      for (var k = 0; k < offsets.length; k++) { var rr = r + offsets[k][0], cc = c + offsets[k][1]; if (rr >= 0 && rr < n && cc >= 0 && cc < n) next[rr * n + cc] = (next[rr * n + cc] + 1) % p; }
      return next;
    }
    function basis(n) {                                 // null space of the press matrix mod p (p is prime, so every non-zero has an inverse)
      if (quiet[n]) return quiet[n];
      var N = n * n, A = [], zero = new Array(N).fill(0), piv = [], row = 0, i, j, k;
      for (i = 0; i < N; i++) A.push(zero.slice());
      for (j = 0; j < N; j++) { var e = press(zero, n, j); for (i = 0; i < N; i++) A[i][j] = e[i]; }
      for (var col = 0; col < N && row < N; col++) {
        for (i = row; i < N && A[i][col] === 0; i++);
        if (i === N) continue;
        var t = A[i]; A[i] = A[row]; A[row] = t;
        var inv = 1; while ((A[row][col] * inv) % p !== 1) inv++;
        for (j = 0; j < N; j++) A[row][j] = (A[row][j] * inv) % p;
        for (i = 0; i < N; i++) if (i !== row && A[i][col] !== 0) { var f = A[i][col]; for (j = 0; j < N; j++) A[i][j] = ((A[i][j] - f * A[row][j]) % p + p) % p; }
        piv.push(col); row++;
      }
      var B = [];
      for (j = 0; j < N; j++) if (piv.indexOf(j) < 0) { var v = zero.slice(); v[j] = 1; for (k = 0; k < piv.length; k++) v[piv[k]] = (p - A[k][j]) % p; B.push(v); }
      return (quiet[n] = B);
    }
    function weight(v) { var w = 0; for (var i = 0; i < v.length; i++) w += v[i]; return w; }
    function fewest(rem, n) {                           // rem plus the quiet pattern that leaves the fewest presses (capped at 4096 tries)
      var B = basis(n), all = Math.pow(p, B.length), best = rem, bw = weight(rem);
      if (all > 4096) return rem;
      for (var m = 1; m < all; m++) {
        var v = rem.slice(), x = m;
        for (var k = 0; k < B.length; k++, x = Math.floor(x / p)) { var co = x % p; if (co) for (var i = 0; i < v.length; i++) v[i] = (v[i] + co * B[k][i]) % p; }
        var w = weight(v); if (w < bw) { best = v; bw = w; }
      }
      return best;
    }
    function toPress(dealt, log, n) {                   // fewest presses still needed, per cell
      var cnt = new Array(n * n).fill(0), i;
      for (i = 0; i < dealt.length; i++) cnt[dealt[i]]++;
      for (i = 0; i < log.length; i++) cnt[log[i]]++;
      for (i = 0; i < cnt.length; i++) cnt[i] = (p - cnt[i] % p) % p;
      return fewest(cnt, n);
    }
    return { press: press, toPress: toPress, weight: weight };
  }
  // A deal presses seeded cells, so it is always solvable; it keeps pressing while the board is still blank.
  function deal(L, seed, n) {
    var rng = mulberry32(hashSeed(seed)), cells = new Array(n * n).fill(0), presses = [];
    while (presses.length < n + 2 || allZero(cells)) {
      var i = presses.length < n * n * 4 ? Math.floor(rng() * n) * n + Math.floor(rng() * n) : 0;
      cells = L.press(cells, n, i); presses.push(i);
    }
    return { cells: cells, presses: presses };
  }
  function family(o, L) {                              // the shared parts of a linear family; o holds id, name, rules, sizes, view
    o.move = L.press;
    o.solved = function (cells) { return allZero(cells); };
    o.start = function (seed, n) {
      var d = deal(L, seed, n), rem = L.toPress(d.presses, [], n), sol = [];
      for (var i = 0; i < rem.length; i++) for (var k = 0; k < rem[i]; k++) sol.push(i);
      return { cells: d.cells, solution: sol };
    };
    o.hint = function (seed, n, log) { var rem = L.toPress(deal(L, seed, n).presses, log, n); for (var i = 0; i < rem.length; i++) if (rem[i]) return i; return -1; };
    o.par = function (seed, n) { return L.weight(L.toPress(deal(L, seed, n).presses, [], n)); };
    return o;
  }
  var PLUS = [[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1]], CROSS = [[0, 0], [-1, -1], [-1, 1], [1, -1], [1, 1]];
  var FAMILIES = {
    lights: family({
      id: "lights", name: "Lights", sizes: [3, 4, 5, 6, 7], size: 5, daily: 5,
      rules: "Press a square to flip it and the squares next to it. Turn every light off to win.",
      view: function (cells, n, i) { return { on: cells[i] === 1, text: "" }; }
    }, linear(2, PLUS)),
    dials: family({
      id: "dials", name: "Dials", sizes: [3, 4, 5, 6], size: 4, daily: 4,
      rules: "Press a dial to turn it and the dials on its four corners up by one; after 2 comes 0. Turn every dial to 0 to win.",
      view: function (cells, n, i) { return { on: cells[i] !== 0, text: String(cells[i]) }; }
    }, linear(3, CROSS))
  };
  var ORDER = ["lights", "dials"];
  function boardOf(f, g) { var cells = f.start(g.seed, g.size).cells; for (var i = 0; i < g.log.length; i++) cells = f.move(cells, g.size, g.log[i]); return cells; }
  // FAMILIES:END

  // RULES_VERSION names the rules that make a board from a seed and that replay a move log. Raise it, never edit the frozen boards in
  // builder/test_seeded_boards.py, when a change would make an old seed or an old log give another board.
  var RULES_VERSION = 1;
  return { RULES_VERSION: RULES_VERSION, hashSeed: hashSeed, mulberry32: mulberry32, parity: parity, FAMILIES: FAMILIES, ORDER: ORDER, boardOf: boardOf };
});
