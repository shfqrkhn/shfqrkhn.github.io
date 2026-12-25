(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumElementalEon = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var SCHEMA_VERSION = 1;
  var ENGINE_VERSION = '1.0.0';
  var GENERATOR_VERSION = '1.0.0';
  var SOLVER_VERSION = '1.0.0';
  var RULE_VERSION = '1.0.0';

  var BOARD_WIDTH = 12;
  var BOARD_HEIGHT = 12;
  var CELL_COUNT = BOARD_WIDTH * BOARD_HEIGHT;
  var MAX_SEQUENCE = 1500;
  var MAX_TICK = 1000;
  var MAX_STONE = 64;
  var CHANNEL_CAP = 16;

  var DIRS = { N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] };
  var CHANNELS = ['liquid', 'heat', 'vapor', 'wind', 'charge'];
  var PLACE_COSTS = { duct: 1, steamConverter: 2, pressureRotor: 2 };
  var OPS = { move: 1, gather: 1, place: 1, rotate: 1, step: 1, claimSupply: 1 };

  var nodeCrypto = null;
  if (typeof require === 'function' && typeof process === 'object' && process && process.versions && process.versions.node) {
    try { nodeCrypto = require('crypto'); } catch (_) { nodeCrypto = null; }
  }

  function isPlainObject(v) {
    return v !== null && typeof v === 'object' && !Array.isArray(v) &&
      Object.prototype.toString.call(v) === '[object Object]';
  }

  function compareCodePoints(a, b) {
    var i = 0, j = 0;
    while (i < a.length && j < b.length) {
      var ca = a.codePointAt(i), cb = b.codePointAt(j);
      if (ca !== cb) return ca < cb ? -1 : 1;
      i += ca > 0xFFFF ? 2 : 1;
      j += cb > 0xFFFF ? 2 : 1;
    }
    return a.length - b.length;
  }

  function canonicalEncode(val) {
    if (val === null) return 'null';
    if (typeof val === 'boolean') return val ? 'true' : 'false';
    if (typeof val === 'number') {
      if (!Number.isFinite(val) || !Number.isSafeInteger(val) || Object.is(val, -0)) {
        throw new TypeError('Non-canonical number: ' + String(val));
      }
      return String(val);
    }
    if (typeof val === 'string') {
      var out = '"';
      for (var i = 0; i < val.length; i++) {
        var cu = val.charCodeAt(i);
        if (cu >= 0xD800 && cu <= 0xDBFF) {
          if (i + 1 >= val.length) throw new TypeError('Unpaired high surrogate');
          var next = val.charCodeAt(i + 1);
          if (next < 0xDC00 || next > 0xDFFF) throw new TypeError('Unpaired high surrogate');
          out += val[i] + val[i + 1];
          i++;
        } else if (cu >= 0xDC00 && cu <= 0xDFFF) {
          throw new TypeError('Unpaired low surrogate');
        } else if (cu === 0x22) {
          out += '\\"';
        } else if (cu === 0x5C) {
          out += '\\\\';
        } else if (cu <= 0x1F) {
          var hex = cu.toString(16);
          out += '\\u' + ('0000' + hex).slice(-4);
        } else {
          out += val[i];
        }
      }
      return out + '"';
    }
    if (Array.isArray(val)) {
      var arr = new Array(val.length);
      for (var j = 0; j < val.length; j++) arr[j] = canonicalEncode(val[j]);
      return '[' + arr.join(',') + ']';
    }
    if (isPlainObject(val)) {
      var keys = Object.keys(val).sort(compareCodePoints);
      var pairs = new Array(keys.length);
      for (var k = 0; k < keys.length; k++) {
        pairs[k] = canonicalEncode(keys[k]) + ':' + canonicalEncode(val[keys[k]]);
      }
      return '{' + pairs.join(',') + '}';
    }
    throw new TypeError('Unsupported canonical value type: ' + typeof val);
  }

  function parseCanonicalJson(raw) {
    if (typeof raw !== 'string') throw new TypeError('Canonical JSON input must be a string');
    var parsed = JSON.parse(raw);
    var reencoded = canonicalEncode(parsed);
    if (reencoded !== raw) {
      throw new SyntaxError('Non-canonical or duplicate-key JSON rejected');
    }
    return parsed;
  }

  function sha256HexSync(str) {
    if (typeof str !== 'string') throw new TypeError('SHA-256 input must be a string');
    if (!nodeCrypto) throw new Error('Synchronous SHA-256 requires Node crypto; use sha256Hex in browsers');
    return nodeCrypto.createHash('sha256').update(Buffer.from(str, 'utf8')).digest('hex');
  }

  function sha256Hex(str) {
    if (typeof str !== 'string') return Promise.reject(new TypeError('SHA-256 input must be a string'));
    var g = typeof globalThis !== 'undefined' ? globalThis : null;
    if (g && g.crypto && g.crypto.subtle && typeof TextEncoder === 'function') {
      var bytes = new TextEncoder().encode(str);
      return g.crypto.subtle.digest('SHA-256', bytes).then(function (buf) {
        var view = new Uint8Array(buf);
        var hex = '';
        for (var i = 0; i < view.length; i++) {
          hex += ('0' + view[i].toString(16)).slice(-2);
        }
        return hex;
      });
    }
    if (nodeCrypto) {
      return Promise.resolve(sha256HexSync(str));
    }
    return Promise.reject(new Error('No SHA-256 implementation available'));
  }

  function normalizeSeed(seed) {
    if (typeof seed !== 'string' || !/^[0-9a-fA-F]{32}$/.test(seed)) {
      throw new TypeError('Seed must be exactly 32 hexadecimal characters');
    }
    return seed.toLowerCase();
  }

  function cellId(x, y) { return y * BOARD_WIDTH + x; }
  function xyOf(id) { return [id % BOARD_WIDTH, Math.floor(id / BOARD_WIDTH)]; }

  function isAdjacent(a, b) {
    var pa = xyOf(a), pb = xyOf(b);
    return Math.abs(pa[0] - pb[0]) + Math.abs(pa[1] - pb[1]) === 1;
  }

  function emptyCell(terrain, fixture, orientation) {
    return {
      terrain: terrain || 'floor',
      fixture: fixture || 'none',
      orientation: orientation === undefined ? null : orientation,
      liquid: 0, vapor: 0, wind: 0, heat: 0, charge: 0,
    };
  }

  function cloneState(state) {
    return JSON.parse(canonicalEncode(state));
  }

  function addDiscovery(actor, id) {
    if (actor.discovered.indexOf(id) < 0) {
      actor.discovered.push(id);
      actor.discovered.sort();
    }
  }

  function createWorldState(descriptor, spec) {
    var normSeed = normalizeSeed(descriptor.seed);
    var desc = {
      seed: normSeed,
      generatorVersion: String(descriptor.generatorVersion || GENERATOR_VERSION),
      solverVersion: String(descriptor.solverVersion || SOLVER_VERSION),
      ruleVersion: String(descriptor.ruleVersion || RULE_VERSION),
      schemaVersion: SCHEMA_VERSION,
      regionId: String(descriptor.regionId || 'root'),
      width: BOARD_WIDTH,
      height: BOARD_HEIGHT,
      candidateIndex: Number.isInteger(descriptor.candidateIndex) ? descriptor.candidateIndex : 0,
    };
    var cells = new Array(CELL_COUNT);
    for (var y = 0; y < BOARD_HEIGHT; y++) {
      for (var x = 0; x < BOARD_WIDTH; x++) {
        var border = x === 0 || y === 0 || x === BOARD_WIDTH - 1 || y === BOARD_HEIGHT - 1;
        cells[cellId(x, y)] = emptyCell(border ? 'rock' : 'floor', 'none', null);
      }
    }
    var rocks = spec.rocks || [];
    for (var i = 0; i < rocks.length; i++) {
      cells[cellId(rocks[i][0], rocks[i][1])] = emptyCell('rock', 'none', null);
    }
    var beaconCell = -1;
    var fixtures = spec.fixtures || [];
    for (var j = 0; j < fixtures.length; j++) {
      var fx = fixtures[j];
      var id = cellId(fx[0], fx[1]);
      cells[id] = emptyCell('floor', fx[2], fx[3] === undefined ? null : fx[3]);
      if (fx[2] === 'beacon') beaconCell = id;
    }
    return {
      descriptor: desc,
      tick: 0,
      lastSequence: 0,
      cells: cells,
      actor: { x: spec.actor[0], y: spec.actor[1], stone: 8, discovered: [] },
      objective: { beaconCell: beaconCell, requiredCharge: 3, complete: false, claimedSupply: false },
      resourceLedger: {
        materialInitial: 8, materialGathered: 0, materialGranted: 0, materialSpent: 0,
        waterSource: 0, waterVented: 0,
        heatSource: 0, heatConsumed: 0, heatVented: 0,
        windSource: 0, windConsumed: 0, windVented: 0,
        vaporMade: 0, vaporConsumed: 0, vaporVented: 0,
        chargeMade: 0, chargeConsumed: 0, chargeVented: 0,
      },
      status: 'active',
    };
  }

  function createP01FixtureState() {
    return createWorldState(
      {
        seed: '00000000000000000000000000000001',
        generatorVersion: GENERATOR_VERSION,
        solverVersion: SOLVER_VERSION,
        ruleVersion: RULE_VERSION,
        schemaVersion: SCHEMA_VERSION,
        regionId: 'root',
        width: BOARD_WIDTH,
        height: BOARD_HEIGHT,
        candidateIndex: 0,
      },
      {
        actor: [1, 1],
        fixtures: [
          [2, 2, 'spring', 'E'],
          [3, 3, 'heatVent', 'N'],
          [5, 4, 'windVent', 'N'],
          [5, 2, 'beacon', null],
          [6, 2, 'supply', null],
        ],
        rocks: [[3, 1], [1, 9], [2, 9], [3, 9]],
      }
    );
  }

  function hasAnyResource(cell) {
    for (var i = 0; i < CHANNELS.length; i++) {
      if (cell[CHANNELS[i]] > 0) return true;
    }
    return false;
  }

  function findSupplyCell(cells) {
    for (var i = 0; i < cells.length; i++) {
      if (cells[i].fixture === 'supply') return i;
    }
    return -1;
  }

  function applyCommand(state, cmd, opts) {
    var withHash = !opts || opts.withHash !== false;
    function finish(accepted, reason, outState) {
      return {
        accepted: accepted,
        reason: reason,
        tick: outState.tick,
        stateHash: withHash ? sha256HexSync(canonicalEncode(outState)) : null,
        state: outState,
      };
    }

    // 1. Sequence & command shape (no unknown fields)
    if (!isPlainObject(cmd) || !Number.isInteger(cmd.sequence) || cmd.sequence !== state.lastSequence + 1) {
      return finish(false, 'invalidArgument', state);
    }
    var cmdKeys = Object.keys(cmd);
    if (cmdKeys.length !== 4 || !('op' in cmd) || !('targetCell' in cmd) || !('arg' in cmd)) {
      return finish(false, 'invalidArgument', state);
    }
    // 2. Operation
    if (typeof cmd.op !== 'string' || !OPS[cmd.op]) {
      return finish(false, 'invalidArgument', state);
    }

    // 3. Argument types
    var op = cmd.op;
    var target = cmd.targetCell;
    var arg = cmd.arg;
    var needsCell = op === 'move' || op === 'gather' || op === 'place' || op === 'rotate';
    if (needsCell && !Number.isInteger(target)) {
      return finish(false, 'invalidArgument', state);
    }
    if (op === 'move' || op === 'gather') {
      if (arg !== null) return finish(false, 'invalidArgument', state);
    } else if (op === 'place') {
      if (!isPlainObject(arg) || !PLACE_COSTS[arg.fixture] || !DIRS[arg.orientation]) {
        return finish(false, 'invalidArgument', state);
      }
      var argKeys = Object.keys(arg);
      if (argKeys.length !== 2) return finish(false, 'invalidArgument', state);
    } else if (op === 'rotate') {
      if (typeof arg !== 'string' || !DIRS[arg]) return finish(false, 'invalidArgument', state);
    } else if (op === 'step') {
      if (target !== null || arg !== null) return finish(false, 'invalidArgument', state);
    } else if (op === 'claimSupply') {
      if (arg !== null || (target !== null && !Number.isInteger(target))) {
        return finish(false, 'invalidArgument', state);
      }
    }

    // 4. Bounds
    if (needsCell && (target < 0 || target >= CELL_COUNT)) {
      return finish(false, 'bounds', state);
    }
    if (op === 'claimSupply' && target !== null && (target < 0 || target >= CELL_COUNT)) {
      return finish(false, 'bounds', state);
    }

    // 5. Status / limits
    if (state.lastSequence >= MAX_SEQUENCE) {
      return finish(false, 'limit', state);
    }
    if (op === 'step' && state.tick >= MAX_TICK) {
      return finish(false, 'limit', state);
    }

    // 6. Range
    var actorId = cellId(state.actor.x, state.actor.y);
    if (needsCell && !isAdjacent(actorId, target)) {
      return finish(false, 'outOfRange', state);
    }

    // 7. Command-specific state and cost
    var next = cloneState(state);
    if (op === 'move') {
      if (next.cells[target].terrain !== 'floor') return finish(false, 'blocked', state);
      var pos = xyOf(target);
      next.actor.x = pos[0];
      next.actor.y = pos[1];
    } else if (op === 'gather') {
      var gp = xyOf(target);
      if (gp[0] === 0 || gp[1] === 0 || gp[0] === BOARD_WIDTH - 1 || gp[1] === BOARD_HEIGHT - 1) {
        return finish(false, 'blocked', state);
      }
      if (next.cells[target].terrain !== 'rock') return finish(false, 'invalidState', state);
      if (next.actor.stone >= MAX_STONE) return finish(false, 'limit', state);
      next.cells[target].terrain = 'floor';
      next.actor.stone += 1;
      next.resourceLedger.materialGathered += 1;
    } else if (op === 'place') {
      var pc = next.cells[target];
      if (target === actorId || pc.terrain !== 'floor' || pc.fixture !== 'none' || hasAnyResource(pc)) {
        return finish(false, 'occupied', state);
      }
      var cost = PLACE_COSTS[arg.fixture];
      if (next.actor.stone < cost) return finish(false, 'insufficientMaterial', state);
      next.actor.stone -= cost;
      next.resourceLedger.materialSpent += cost;
      pc.fixture = arg.fixture;
      pc.orientation = arg.orientation;
    } else if (op === 'rotate') {
      var rc = next.cells[target];
      if (!PLACE_COSTS[rc.fixture]) return finish(false, 'invalidState', state);
      rc.orientation = arg;
    } else if (op === 'claimSupply') {
      var supplyIdx = findSupplyCell(next.cells);
      if (target !== null && target !== supplyIdx) return finish(false, 'invalidArgument', state);
      if (!next.objective.complete || next.objective.claimedSupply) return finish(false, 'invalidState', state);
      if (next.actor.stone + 3 > MAX_STONE) return finish(false, 'limit', state);
      next.actor.stone += 3;
      next.resourceLedger.materialGranted += 3;
      next.objective.claimedSupply = true;
      addDiscovery(next.actor, 'supply');
    } else if (op === 'step') {
      next.tick += 1;
    }

    next.lastSequence = cmd.sequence;
    return finish(true, 'ok', next);
  }

  function applyCommandAsync(state, cmd) {
    var res = applyCommand(state, cmd, { withHash: false });
    return sha256Hex(canonicalEncode(res.state)).then(function (hash) {
      return {
        accepted: res.accepted,
        reason: res.reason,
        tick: res.tick,
        stateHash: hash,
        state: res.state,
      };
    });
  }

  return {
    SCHEMA_VERSION: SCHEMA_VERSION,
    ENGINE_VERSION: ENGINE_VERSION,
    GENERATOR_VERSION: GENERATOR_VERSION,
    SOLVER_VERSION: SOLVER_VERSION,
    RULE_VERSION: RULE_VERSION,
    BOARD_WIDTH: BOARD_WIDTH,
    BOARD_HEIGHT: BOARD_HEIGHT,
    MAX_SEQUENCE: MAX_SEQUENCE,
    MAX_TICK: MAX_TICK,
    MAX_STONE: MAX_STONE,
    CHANNEL_CAP: CHANNEL_CAP,
    canonicalEncode: canonicalEncode,
    parseCanonicalJson: parseCanonicalJson,
    sha256HexSync: sha256HexSync,
    sha256Hex: sha256Hex,
    normalizeSeed: normalizeSeed,
    cellId: cellId,
    xyOf: xyOf,
    isAdjacent: isAdjacent,
    cloneState: cloneState,
    createWorldState: createWorldState,
    createP01FixtureState: createP01FixtureState,
    applyCommand: applyCommand,
    applyCommandAsync: applyCommandAsync,
  };
});
