(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumSlySolve = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function hashSeed(seedStr) {
    var s = String(seedStr || 'default');
    var h = 2166136261 >>> 0;
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  }

  function mulberry32(a) {
    var state = a >>> 0;
    return function () {
      state = (state + 0x6d2b79f5) >>> 0;
      var t = Math.imul(state ^ (state >>> 15), 1 | state);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function toggleLightsOut(grid, size, row, col) {
    var next = grid.slice();
    var dirs = [[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1]];
    for (var i = 0; i < dirs.length; i++) {
      var r = row + dirs[i][0];
      var c = col + dirs[i][1];
      if (r >= 0 && r < size && c >= 0 && c < size) {
        var idx = r * size + c;
        next[idx] = next[idx] ? 0 : 1;
      }
    }
    return next;
  }

  function generateLightsOut(seedStr, size, moves) {
    var n = Math.max(3, Math.min(7, Number(size) || 5));
    var steps = Math.max(1, Math.min(n * n, Number(moves) || n + 2));
    var rng = mulberry32(hashSeed(seedStr));
    var grid = new Array(n * n).fill(0);
    var solution = [];
    for (var i = 0; i < steps; i++) {
      var r = Math.floor(rng() * n);
      var c = Math.floor(rng() * n);
      grid = toggleLightsOut(grid, n, r, c);
      solution.push([r, c]);
    }
    return {
      game: 'lights-out',
      seed: String(seedStr || 'default'),
      size: n,
      grid: grid,
      solution: solution
    };
  }

  function isSolvedLightsOut(grid) {
    for (var i = 0; i < grid.length; i++) {
      if (grid[i] !== 0) return false;
    }
    return true;
  }

  // Parity of presses: index i is 1 when cell i was pressed an odd number of times.
  // Presses commute, so only the parity matters.
  function parityOf(indices, size) {
    var p = new Array(size * size).fill(0);
    for (var i = 0; i < indices.length; i++) {
      p[indices[i]] ^= 1;
    }
    return p;
  }

  // Replay a move log (cell indices, row * size + col) from the seeded start position.
  function currentGridFromLog(seedStr, size, log) {
    var puzzle = generateLightsOut(seedStr, size, size + 2);
    var grid = puzzle.grid.slice();
    for (var i = 0; i < log.length; i++) {
      grid = toggleLightsOut(grid, puzzle.size, Math.floor(log[i] / puzzle.size), log[i] % puzzle.size);
    }
    return grid;
  }

  // Next press that is guaranteed to stay on a solution path, or -1 when no press is needed.
  // The solution set S satisfies start = A*S; after the log P, the remaining presses are S xor P.
  function hintCell(seedStr, size, log) {
    var puzzle = generateLightsOut(seedStr, size, size + 2);
    var solved = parityOf(puzzle.solution.map(function (rc) { return rc[0] * puzzle.size + rc[1]; }), puzzle.size);
    var pressed = parityOf(log, puzzle.size);
    for (var i = 0; i < solved.length; i++) {
      if ((solved[i] ^ pressed[i]) === 1) return i;
    }
    return -1;
  }

  return {
    hashSeed: hashSeed,
    mulberry32: mulberry32,
    toggleLightsOut: toggleLightsOut,
    generateLightsOut: generateLightsOut,
    isSolvedLightsOut: isSolvedLightsOut,
    parityOf: parityOf,
    currentGridFromLog: currentGridFromLog,
    hintCell: hintCell
  };
});
