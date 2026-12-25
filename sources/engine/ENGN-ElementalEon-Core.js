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
  var DIR_NAMES = ['N', 'E', 'S', 'W'];
  var CHANNELS = ['liquid', 'heat', 'vapor', 'wind', 'charge'];
  var PLACE_COSTS = { duct: 1, steamConverter: 2, pressureRotor: 2 };
  var OPS = { move: 1, gather: 1, place: 1, rotate: 1, step: 1, claimSupply: 1 };
  var MAX_CANDIDATES = 64;
  var CORPUS_V1_COUNT = 1000;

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

  function sha256BytesSync(str) {
    if (!nodeCrypto) throw new Error('Synchronous SHA-256 requires Node crypto; use async stream in browsers');
    var buf = nodeCrypto.createHash('sha256').update(Buffer.from(str, 'utf8')).digest();
    return new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength);
  }

  function sha256BytesAsync(str) {
    var g = typeof globalThis !== 'undefined' ? globalThis : null;
    if (g && g.crypto && g.crypto.subtle && typeof TextEncoder === 'function') {
      return g.crypto.subtle.digest('SHA-256', new TextEncoder().encode(str)).then(function (buf) {
        return new Uint8Array(buf);
      });
    }
    if (nodeCrypto) return Promise.resolve(sha256BytesSync(str));
    return Promise.reject(new Error('No SHA-256 implementation available'));
  }

  function validateStreamArgs(domain, genVer, seed, regionId, candidateIndex) {
    if (typeof domain !== 'string' || !/^[A-Za-z0-9_-]+$/.test(domain)) {
      throw new TypeError('Invalid PRNG domain');
    }
    if (typeof genVer !== 'string' || !/^[0-9]+(\.[0-9]+)*$/.test(genVer)) {
      throw new TypeError('Invalid generator version');
    }
    var normSeed = normalizeSeed(seed);
    var reg = String(regionId || 'root');
    var fullDomain = candidateIndex === undefined || candidateIndex === null
      ? domain
      : (function () {
          if (!Number.isInteger(candidateIndex) || candidateIndex < 0 || candidateIndex >= MAX_CANDIDATES) {
            throw new RangeError('candidateIndex out of range 0..63');
          }
          return domain + ':' + String(candidateIndex);
        })();
    return fullDomain + '|' + genVer + '|' + normSeed + '|' + reg + '|';
  }

  function checkBound(n) {
    if (!Number.isInteger(n) || n < 1 || n > 0x100000000) {
      throw new RangeError('Bounded choice n must be integer in [1, 2^32]');
    }
  }

  function wordsFromDigest(bytes) {
    var dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    var words = new Array(8);
    for (var i = 0; i < 8; i++) words[i] = dv.getUint32(i * 4, false);
    return words;
  }

  function createPrngStream(domain, genVer, seed, regionId, candidateIndex) {
    var prefix = validateStreamArgs(domain, genVer, seed, regionId, candidateIndex);
    var counter = 0;
    var words = [];
    var idx = 0;
    function nextWord() {
      if (idx >= words.length) {
        words = wordsFromDigest(sha256BytesSync(prefix + String(counter)));
        counter += 1;
        idx = 0;
      }
      return words[idx++];
    }
    return {
      nextInt: function (n) {
        checkBound(n);
        if (n === 1) return 0;
        var limit = Math.floor(0x100000000 / n) * n;
        for (;;) {
          var w = nextWord();
          if (w < limit) return w % n;
        }
      },
    };
  }

  function createPrngStreamAsync(domain, genVer, seed, regionId, candidateIndex) {
    var prefix = validateStreamArgs(domain, genVer, seed, regionId, candidateIndex);
    var counter = 0;
    var words = [];
    var idx = 0;
    function nextWord() {
      if (idx < words.length) return Promise.resolve(words[idx++]);
      var c = counter;
      counter += 1;
      return sha256BytesAsync(prefix + String(c)).then(function (bytes) {
        words = wordsFromDigest(bytes);
        idx = 1;
        return words[0];
      });
    }
    return {
      nextInt: function (n) {
        try { checkBound(n); } catch (e) { return Promise.reject(e); }
        if (n === 1) return Promise.resolve(0);
        var limit = Math.floor(0x100000000 / n) * n;
        function pull() {
          return nextWord().then(function (w) {
            return w < limit ? (w % n) : pull();
          });
        }
        return pull();
      },
    };
  }

  function corpusSeed(index) {
    if (!Number.isInteger(index) || index < 0 || index >= CORPUS_V1_COUNT) {
      throw new RangeError('Corpus seed index must be integer 0..999');
    }
    var label = 'corpus-v1:' + ('0000' + String(index)).slice(-4);
    return sha256HexSync(label).slice(0, 32);
  }

  function corpusSeedAsync(index) {
    if (!Number.isInteger(index) || index < 0 || index >= CORPUS_V1_COUNT) {
      return Promise.reject(new RangeError('Corpus seed index must be integer 0..999'));
    }
    var label = 'corpus-v1:' + ('0000' + String(index)).slice(-4);
    return sha256Hex(label).then(function (h) { return h.slice(0, 32); });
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

  function createP04ReferenceState() {
    return createWorldState(
      {
        seed: '00000000000000000000000000000004',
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
          [3, 1, 'heatVent', 'S'],
          [5, 4, 'windVent', 'N'],
          [5, 2, 'beacon', null],
          [6, 2, 'supply', null],
        ],
        rocks: [[1, 9], [2, 9], [3, 9]],
      }
    );
  }

  function fixtureAccepts(fixture, ch) {
    if (fixture === 'duct') return true;
    if (fixture === 'steamConverter') return ch === 'liquid' || ch === 'heat';
    if (fixture === 'pressureRotor') return ch === 'vapor' || ch === 'wind';
    if (fixture === 'beacon') return ch === 'charge';
    return false;
  }

  function fixtureOutputs(fixture, ch) {
    if (fixture === 'spring') return ch === 'liquid';
    if (fixture === 'heatVent') return ch === 'heat';
    if (fixture === 'windVent') return ch === 'wind';
    if (fixture === 'duct') return true;
    if (fixture === 'steamConverter') return ch === 'vapor';
    if (fixture === 'pressureRotor') return ch === 'charge';
    return false;
  }

  function runStepSimulation(next) {
    var L = next.resourceLedger;
    var i, c, ch, k;

    // Phase 1: source emission (row-major)
    for (i = 0; i < CELL_COUNT; i++) {
      c = next.cells[i];
      if (c.fixture === 'spring' && c.liquid < CHANNEL_CAP) {
        c.liquid += 1;
        L.waterSource += 1;
      } else if (c.fixture === 'heatVent' && c.heat < CHANNEL_CAP) {
        c.heat += 1;
        L.heatSource += 1;
      } else if (c.fixture === 'windVent' && c.wind < CHANNEL_CAP) {
        c.wind += 1;
        L.windSource += 1;
      }
    }

    // Phase 2: simultaneous transport from post-emission snapshot
    var snap = new Array(CELL_COUNT);
    var incoming = new Array(CELL_COUNT);
    var outgoing = new Array(CELL_COUNT);
    for (i = 0; i < CELL_COUNT; i++) {
      c = next.cells[i];
      snap[i] = {
        fixture: c.fixture, orientation: c.orientation,
        liquid: c.liquid, heat: c.heat, vapor: c.vapor, wind: c.wind, charge: c.charge,
      };
      incoming[i] = { liquid: 0, heat: 0, vapor: 0, wind: 0, charge: 0 };
      outgoing[i] = { liquid: 0, heat: 0, vapor: 0, wind: 0, charge: 0 };
    }
    for (i = 0; i < CELL_COUNT; i++) {
      var s = snap[i];
      if (!s.orientation || !DIRS[s.orientation]) continue;
      var pos = xyOf(i);
      var delta = DIRS[s.orientation];
      var nx = pos[0] + delta[0], ny = pos[1] + delta[1];
      if (!inBoundsXY(nx, ny)) continue;
      var dstIdx = cellId(nx, ny);
      var dst = snap[dstIdx];
      for (k = 0; k < CHANNELS.length; k++) {
        ch = CHANNELS[k];
        if (s[ch] > 0 && fixtureOutputs(s.fixture, ch) && fixtureAccepts(dst.fixture, ch)) {
          if (dst[ch] + incoming[dstIdx][ch] < CHANNEL_CAP) {
            outgoing[i][ch] += 1;
            incoming[dstIdx][ch] += 1;
          }
        }
      }
    }
    for (i = 0; i < CELL_COUNT; i++) {
      for (k = 0; k < CHANNELS.length; k++) {
        ch = CHANNELS[k];
        next.cells[i][ch] = snap[i][ch] - outgoing[i][ch] + incoming[i][ch];
      }
    }

    // Phase 3: conversion in row-major order using post-transport state
    for (i = 0; i < CELL_COUNT; i++) {
      c = next.cells[i];
      if (c.fixture === 'steamConverter' && c.liquid >= 1 && c.heat >= 1 && c.vapor < CHANNEL_CAP) {
        c.liquid -= 1;
        c.heat -= 1;
        c.vapor += 1;
        L.vaporMade += 1;
        L.heatConsumed += 1;
        addDiscovery(next.actor, 'heat-water');
      } else if (c.fixture === 'pressureRotor' && c.charge < CHANNEL_CAP) {
        if (c.vapor >= 1) {
          c.vapor -= 1;
          c.charge += 1;
          L.vaporConsumed += 1;
          L.chargeMade += 1;
        } else if (c.wind >= 1) {
          c.wind -= 1;
          c.charge += 1;
          L.windConsumed += 1;
          L.chargeMade += 1;
          addDiscovery(next.actor, 'wind-charge');
        }
      }
    }

    // Phase 4: beacon collection & monotonic objective completion
    var bc = next.cells[next.objective.beaconCell];
    if (bc && !next.objective.complete && bc.charge >= next.objective.requiredCharge) {
      bc.charge -= next.objective.requiredCharge;
      L.chargeConsumed += next.objective.requiredCharge;
      next.objective.complete = true;
      next.status = 'completed';
      addDiscovery(next.actor, 'beacon');
    }
  }

  function verifyConservation(state) {
    var errors = [];
    var L = state.resourceLedger;
    var ledgerKeys = Object.keys(L);
    for (var li = 0; li < ledgerKeys.length; li++) {
      var lv = L[ledgerKeys[li]];
      if (!Number.isInteger(lv) || lv < 0 || lv > 1000000) errors.push('ledgerBounds:' + ledgerKeys[li]);
    }
    if (!Number.isInteger(state.actor.stone) || state.actor.stone < 0 || state.actor.stone > MAX_STONE) {
      errors.push('stoneBounds');
    }
    var liq = 0, vap = 0, heat = 0, wind = 0, ch = 0;
    for (var i = 0; i < state.cells.length; i++) {
      var c = state.cells[i];
      for (var k = 0; k < CHANNELS.length; k++) {
        var cname = CHANNELS[k];
        if (!Number.isInteger(c[cname]) || c[cname] < 0 || c[cname] > CHANNEL_CAP) {
          errors.push('cellCap:' + i + ':' + cname);
        }
      }
      liq += c.liquid; vap += c.vapor; heat += c.heat; wind += c.wind; ch += c.charge;
    }
    if (L.waterVented !== 0 || L.heatVented !== 0 || L.windVented !== 0 || L.vaporVented !== 0 || L.chargeVented !== 0) {
      errors.push('nonzeroM0Vent');
    }
    if (L.materialInitial + L.materialGathered + L.materialGranted !== state.actor.stone + L.materialSpent) {
      errors.push('materialConservation');
    }
    if (L.waterSource !== liq + vap + L.vaporConsumed + L.waterVented + L.vaporVented) {
      errors.push('waterConservation');
    }
    if (L.vaporMade !== vap + L.vaporConsumed + L.vaporVented) {
      errors.push('vaporConservation');
    }
    if (L.heatSource !== heat + L.heatConsumed + L.heatVented) {
      errors.push('heatConservation');
    }
    if (L.windSource !== wind + L.windConsumed + L.windVented) {
      errors.push('windConservation');
    }
    if (L.chargeMade !== ch + L.chargeConsumed + L.chargeVented) {
      errors.push('chargeConservation');
    }
    if (L.heatConsumed !== L.vaporMade) {
      errors.push('heatConsumedMatchesVaporMade');
    }
    if (L.chargeMade !== L.vaporConsumed + L.windConsumed) {
      errors.push('chargeMadeMatchesRotorInputs');
    }
    var expectedStatus = state.objective.complete ? 'completed' : 'active';
    if (state.status !== expectedStatus) {
      errors.push('statusObjectiveMismatch');
    }
    return { ok: errors.length === 0, errors: errors };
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

  function isInterior(x, y) {
    return x >= 1 && x <= BOARD_WIDTH - 2 && y >= 1 && y <= BOARD_HEIGHT - 2;
  }

  function inBoundsXY(x, y) {
    return x >= 0 && x < BOARD_WIDTH && y >= 0 && y < BOARD_HEIGHT;
  }

  function floorConnected(cells, startId) {
    if (cells[startId].terrain !== 'floor') return false;
    var totalFloor = 0;
    for (var i = 0; i < CELL_COUNT; i++) {
      if (cells[i].terrain === 'floor') totalFloor += 1;
    }
    var seen = new Uint8Array(CELL_COUNT);
    var queue = [startId];
    seen[startId] = 1;
    var head = 0;
    while (head < queue.length) {
      var cur = queue[head++];
      var p = xyOf(cur);
      for (var d = 0; d < 4; d++) {
        var delta = DIRS[DIR_NAMES[d]];
        var nx = p[0] + delta[0], ny = p[1] + delta[1];
        if (!inBoundsXY(nx, ny)) continue;
        var nid = cellId(nx, ny);
        if (!seen[nid] && cells[nid].terrain === 'floor') {
          seen[nid] = 1;
          queue.push(nid);
        }
      }
    }
    return queue.length === totalFloor;
  }

  function validateStructuralCandidate(state) {
    var errors = [];
    if (!isPlainObject(state) || !Array.isArray(state.cells) || state.cells.length !== CELL_COUNT) {
      return { ok: false, errors: ['invalidStateShape'] };
    }
    if (!isPlainObject(state.descriptor) || state.descriptor.width !== BOARD_WIDTH || state.descriptor.height !== BOARD_HEIGHT) {
      errors.push('invalidDescriptorDimensions');
    }
    if (!Number.isInteger(state.descriptor.candidateIndex) || state.descriptor.candidateIndex < 0 || state.descriptor.candidateIndex >= MAX_CANDIDATES) {
      errors.push('invalidCandidateIndex');
    }
    if (state.tick !== 0 || state.lastSequence !== 0 || state.status !== 'active') {
      errors.push('nonInitialTimeline');
    }
    if (!state.actor || state.actor.stone !== 8 || !Array.isArray(state.actor.discovered) || state.actor.discovered.length !== 0) {
      errors.push('invalidInitialActor');
    }
    var L = state.resourceLedger;
    if (!L || L.materialInitial !== 8 || L.materialGathered !== 0 || L.materialGranted !== 0 || L.materialSpent !== 0 ||
        L.waterSource !== 0 || L.waterVented !== 0 || L.heatSource !== 0 || L.heatConsumed !== 0 || L.heatVented !== 0 ||
        L.windSource !== 0 || L.windConsumed !== 0 || L.windVented !== 0 || L.vaporMade !== 0 || L.vaporConsumed !== 0 ||
        L.vaporVented !== 0 || L.chargeMade !== 0 || L.chargeConsumed !== 0 || L.chargeVented !== 0) {
      errors.push('nonInitialLedger');
    }
    if (!state.objective || state.objective.complete !== false || state.objective.claimedSupply !== false || state.objective.requiredCharge !== 3) {
      errors.push('nonInitialObjective');
    }

    var counts = { spring: 0, heatVent: 0, windVent: 0, beacon: 0, supply: 0 };
    var beaconIdx = -1;
    var interiorRocks = [];
    for (var y = 0; y < BOARD_HEIGHT; y++) {
      for (var x = 0; x < BOARD_WIDTH; x++) {
        var id = cellId(x, y);
        var c = state.cells[id];
        var border = !isInterior(x, y);
        if (hasAnyResource(c)) errors.push('nonzeroStartingToken:' + id);
        if (border) {
          if (c.terrain !== 'rock' || c.fixture !== 'none' || c.orientation !== null) {
            errors.push('brokenBorder:' + id);
          }
          continue;
        }
        if (c.terrain === 'rock') {
          if (c.fixture !== 'none' || c.orientation !== null) errors.push('rockWithFixture:' + id);
          interiorRocks.push(id);
          continue;
        }
        if (c.terrain !== 'floor') { errors.push('badTerrain:' + id); continue; }
        if (c.fixture === 'none') {
          if (c.orientation !== null) errors.push('floorWithOrientation:' + id);
        } else if (PLACE_COSTS[c.fixture]) {
          errors.push('playerFixtureAtStart:' + id);
        } else if (c.fixture in counts) {
          counts[c.fixture] += 1;
          if (c.fixture === 'beacon') {
            beaconIdx = id;
            if (c.orientation !== null) errors.push('beaconHasOrientation:' + id);
          } else if (c.fixture === 'supply') {
            if (c.orientation !== null) errors.push('supplyHasOrientation:' + id);
          } else {
            if (!DIRS[c.orientation]) {
              errors.push('badSourceOrientation:' + id);
            } else {
              var dd = DIRS[c.orientation];
              var ox = x + dd[0], oy = y + dd[1];
              if (!isInterior(ox, oy) || state.cells[cellId(ox, oy)].terrain !== 'floor') {
                errors.push('sourcePointsIntoRock:' + id);
              }
            }
          }
        } else {
          errors.push('unknownFixture:' + id);
        }
      }
    }
    var reqFixtures = ['spring', 'heatVent', 'windVent', 'beacon', 'supply'];
    for (var k = 0; k < reqFixtures.length; k++) {
      if (counts[reqFixtures[k]] !== 1) errors.push('fixtureCount:' + reqFixtures[k] + '=' + counts[reqFixtures[k]]);
    }
    if (state.objective && state.objective.beaconCell !== beaconIdx) {
      errors.push('beaconCellMismatch');
    }
    if (!state.actor || !isInterior(state.actor.x, state.actor.y)) {
      errors.push('actorOutOfInterior');
    } else {
      var aId = cellId(state.actor.x, state.actor.y);
      if (state.cells[aId].terrain !== 'floor') errors.push('actorOnRock');
      if (!floorConnected(state.cells, aId)) errors.push('disconnectedInteriorFloor');
    }
    var gatherable = 0;
    for (var r = 0; r < interiorRocks.length; r++) {
      var rp = xyOf(interiorRocks[r]);
      var adjFloor = false;
      for (var rd = 0; rd < 4; rd++) {
        var rdel = DIRS[DIR_NAMES[rd]];
        var rx = rp[0] + rdel[0], ry = rp[1] + rdel[1];
        if (isInterior(rx, ry) && state.cells[cellId(rx, ry)].terrain === 'floor') { adjFloor = true; break; }
      }
      if (adjFloor) gatherable += 1;
    }
    if (gatherable < 3) errors.push('insufficientGatherableRocks:' + gatherable);
    return { ok: errors.length === 0, errors: errors };
  }

  function* structuralLayoutCoroutine(normSeed, candidateIndex) {
    // Domain-separated draws: goals -> beacon, supply, actor; features -> spring, heatVent, windVent; terrain -> rocks.
    var used = {};
    function mark(x, y) { used[cellId(x, y)] = true; }
    function isUsed(x, y) { return !!used[cellId(x, y)]; }

    // Pick beacon on interior ring (2..9, 2..9) so it has open orthogonal neighbors for both routes
    var bx = 2 + (yield { stream: 'goals', n: 8 });
    var by = 2 + (yield { stream: 'goals', n: 8 });
    mark(bx, by);

    // Pick supply on a distinct interior cell (prefer nearby or across board)
    var sx, sy;
    for (;;) {
      sx = 1 + (yield { stream: 'goals', n: 10 });
      sy = 1 + (yield { stream: 'goals', n: 10 });
      if (!isUsed(sx, sy)) break;
    }
    mark(sx, sy);

    // Pick actor on a distinct interior cell
    var ax, ay;
    for (;;) {
      ax = 1 + (yield { stream: 'goals', n: 10 });
      ay = 1 + (yield { stream: 'goals', n: 10 });
      if (!isUsed(ax, ay)) break;
    }
    mark(ax, ay);

    // Helper: pick an unused interior cell + valid orientation whose output cell is an unused interior cell
    var protectedFloor = {};
    protectedFloor[cellId(bx, by)] = true;
    protectedFloor[cellId(sx, sy)] = true;
    protectedFloor[cellId(ax, ay)] = true;

    // Place a virtual thermal converter junction (cx, cy) on interior (2..9, 2..9) not equal to beacon/supply/actor
    var cx, cy;
    for (;;) {
      cx = 2 + (yield { stream: 'features', n: 8 });
      cy = 2 + (yield { stream: 'features', n: 8 });
      if (!isUsed(cx, cy)) break;
    }
    protectedFloor[cellId(cx, cy)] = true;

    // Pick two distinct orthogonal neighbors of (cx, cy) for spring and heatVent pointing toward (cx, cy)
    var dSpringIdx = yield { stream: 'features', n: 4 };
    var dHeatIdx = (dSpringIdx + 1 + (yield { stream: 'features', n: 3 })) % 4;
    var opp = { N: 'S', S: 'N', E: 'W', W: 'E' };
    var spDir = DIR_NAMES[dSpringIdx];
    var hvDir = DIR_NAMES[dHeatIdx];
    var spX = cx + DIRS[spDir][0], spY = cy + DIRS[spDir][1];
    var hvX = cx + DIRS[hvDir][0], hvY = cy + DIRS[hvDir][1];

    // If either collides with an already-placed fixture/actor, pick free interior source cells with valid inward dirs
    var spOrient = opp[spDir], hvOrient = opp[hvDir];
    if (isUsed(spX, spY) || isUsed(hvX, hvY)) {
      var pickSource = function* () {
        for (;;) {
          var fx = 1 + (yield { stream: 'features', n: 10 });
          var fy = 1 + (yield { stream: 'features', n: 10 });
          if (isUsed(fx, fy)) continue;
          var validDirs = [];
          for (var di = 0; di < 4; di++) {
            var dn = DIR_NAMES[di];
            var ox = fx + DIRS[dn][0], oy = fy + DIRS[dn][1];
            if (isInterior(ox, oy) && !isUsed(ox, oy)) validDirs.push(dn);
          }
          if (validDirs.length > 0) {
            var chosen = validDirs[yield { stream: 'features', n: validDirs.length }];
            return [fx, fy, chosen];
          }
        }
      };
      var spPicked = yield* pickSource();
      spX = spPicked[0]; spY = spPicked[1]; spOrient = spPicked[2];
      mark(spX, spY);
      protectedFloor[cellId(spX + DIRS[spOrient][0], spY + DIRS[spOrient][1])] = true;
      var hvPicked = yield* pickSource();
      hvX = hvPicked[0]; hvY = hvPicked[1]; hvOrient = hvPicked[2];
      mark(hvX, hvY);
      protectedFloor[cellId(hvX + DIRS[hvOrient][0], hvY + DIRS[hvOrient][1])] = true;
    } else {
      mark(spX, spY);
      mark(hvX, hvY);
      protectedFloor[cellId(spX, spY)] = true;
      protectedFloor[cellId(hvX, hvY)] = true;
    }

    // Place windVent on an unused interior cell with orientation pointing into an open interior floor cell
    var wvX, wvY, wvOrient;
    for (;;) {
      var wx = 1 + (yield { stream: 'features', n: 10 });
      var wy = 1 + (yield { stream: 'features', n: 10 });
      if (isUsed(wx, wy) || (wx === cx && wy === cy)) continue;
      var wDirs = [];
      for (var wi = 0; wi < 4; wi++) {
        var wd = DIR_NAMES[wi];
        var wox = wx + DIRS[wd][0], woy = wy + DIRS[wd][1];
        if (isInterior(wox, woy) && !isUsed(wox, woy)) wDirs.push(wd);
      }
      if (wDirs.length > 0) {
        wvX = wx; wvY = wy;
        wvOrient = wDirs[yield { stream: 'features', n: wDirs.length }];
        break;
      }
    }
    mark(wvX, wvY);
    protectedFloor[cellId(wvX, wvY)] = true;
    protectedFloor[cellId(wvX + DIRS[wvOrient][0], wvY + DIRS[wvOrient][1])] = true;

    // Build initial floor-only board, then place 6..13 interior rocks preserving full floor connectivity
    var state = createWorldState(
      {
        seed: normSeed,
        generatorVersion: GENERATOR_VERSION,
        solverVersion: SOLVER_VERSION,
        ruleVersion: RULE_VERSION,
        schemaVersion: SCHEMA_VERSION,
        regionId: 'root',
        width: BOARD_WIDTH,
        height: BOARD_HEIGHT,
        candidateIndex: candidateIndex,
      },
      {
        actor: [ax, ay],
        fixtures: [
          [spX, spY, 'spring', spOrient],
          [hvX, hvY, 'heatVent', hvOrient],
          [wvX, wvY, 'windVent', wvOrient],
          [bx, by, 'beacon', null],
          [sx, sy, 'supply', null],
        ],
        rocks: [],
      }
    );

    var targetRocks = 6 + (yield { stream: 'terrain', n: 8 });
    var placedRocks = 0;
    var actorId = cellId(ax, ay);
    for (var attempt = 0; attempt < 40 && placedRocks < targetRocks; attempt++) {
      var rx = 1 + (yield { stream: 'terrain', n: 10 });
      var ry = 1 + (yield { stream: 'terrain', n: 10 });
      var rid = cellId(rx, ry);
      if (protectedFloor[rid] || state.cells[rid].terrain !== 'floor' || state.cells[rid].fixture !== 'none') continue;
      state.cells[rid].terrain = 'rock';
      if (floorConnected(state.cells, actorId)) {
        placedRocks += 1;
      } else {
        state.cells[rid].terrain = 'floor';
      }
    }
    if (placedRocks < 3) {
      for (var fy = 1; fy <= BOARD_HEIGHT - 2 && placedRocks < 3; fy++) {
        for (var fx = 1; fx <= BOARD_WIDTH - 2 && placedRocks < 3; fx++) {
          var fid = cellId(fx, fy);
          if (protectedFloor[fid] || state.cells[fid].terrain !== 'floor' || state.cells[fid].fixture !== 'none') continue;
          state.cells[fid].terrain = 'rock';
          if (floorConnected(state.cells, actorId)) placedRocks += 1;
          else state.cells[fid].terrain = 'floor';
        }
      }
    }
    return state;
  }

  function buildStructuralCandidateSync(normSeed, candidateIndex) {
    var streams = {
      goals: createPrngStream('goals', GENERATOR_VERSION, normSeed, 'root', candidateIndex),
      features: createPrngStream('features', GENERATOR_VERSION, normSeed, 'root', candidateIndex),
      terrain: createPrngStream('terrain', GENERATOR_VERSION, normSeed, 'root', candidateIndex),
    };
    var gen = structuralLayoutCoroutine(normSeed, candidateIndex);
    var step = gen.next();
    while (!step.done) {
      step = gen.next(streams[step.value.stream].nextInt(step.value.n));
    }
    return step.value;
  }

  function buildStructuralCandidateAsync(normSeed, candidateIndex) {
    var streams = {
      goals: createPrngStreamAsync('goals', GENERATOR_VERSION, normSeed, 'root', candidateIndex),
      features: createPrngStreamAsync('features', GENERATOR_VERSION, normSeed, 'root', candidateIndex),
      terrain: createPrngStreamAsync('terrain', GENERATOR_VERSION, normSeed, 'root', candidateIndex),
    };
    var gen = structuralLayoutCoroutine(normSeed, candidateIndex);
    function advance(step) {
      if (step.done) return Promise.resolve(step.value);
      return streams[step.value.stream].nextInt(step.value.n).then(function (val) {
        return advance(gen.next(val));
      });
    }
    return advance(gen.next());
  }

  function generateStructuralCandidate(seed, opts) {
    var normSeed = normalizeSeed(seed);
    var o = opts || {};
    var maxCandidates = o.maxCandidates === undefined ? MAX_CANDIDATES : o.maxCandidates;
    var startCandidate = o.startCandidate === undefined ? 0 : o.startCandidate;
    if (!Number.isInteger(maxCandidates) || maxCandidates < 0 || maxCandidates > MAX_CANDIDATES) {
      throw new RangeError('maxCandidates must be integer 0..64');
    }
    if (!Number.isInteger(startCandidate) || startCandidate < 0 || startCandidate >= MAX_CANDIDATES) {
      throw new RangeError('startCandidate must be integer 0..63');
    }
    if (maxCandidates === 0 || startCandidate >= maxCandidates) {
      return { ok: false, status: 'EXHAUSTED', reason: 'candidateLimitZero', seed: normSeed, candidateCount: 0, state: null };
    }
    var tried = 0;
    for (var candIdx = startCandidate; candIdx < maxCandidates; candIdx++) {
      if (typeof o.shouldInterrupt === 'function' && o.shouldInterrupt(candIdx)) {
        return {
          ok: false, status: 'INTERRUPTED', reason: 'interrupted', seed: normSeed,
          nextCandidateIndex: candIdx, candidateCount: tried, state: null,
        };
      }
      var state = buildStructuralCandidateSync(normSeed, candIdx);
      tried += 1;
      var structural = validateStructuralCandidate(state);
      if (!structural.ok) continue;
      if (typeof o.validateCandidate === 'function' && !o.validateCandidate(state)) continue;
      return {
        ok: true, status: 'STRUCTURAL_CANDIDATE', seed: normSeed,
        candidateIndex: candIdx, candidateCount: tried, state: state,
      };
    }
    return { ok: false, status: 'EXHAUSTED', reason: 'noValidCandidate', seed: normSeed, candidateCount: tried, state: null };
  }

  function generateStructuralCandidateAsync(seed, opts) {
    var normSeed;
    try { normSeed = normalizeSeed(seed); } catch (e) { return Promise.reject(e); }
    var o = opts || {};
    var maxCandidates = o.maxCandidates === undefined ? MAX_CANDIDATES : o.maxCandidates;
    var startCandidate = o.startCandidate === undefined ? 0 : o.startCandidate;
    if (!Number.isInteger(maxCandidates) || maxCandidates < 0 || maxCandidates > MAX_CANDIDATES) {
      return Promise.reject(new RangeError('maxCandidates must be integer 0..64'));
    }
    if (!Number.isInteger(startCandidate) || startCandidate < 0 || startCandidate >= MAX_CANDIDATES) {
      return Promise.reject(new RangeError('startCandidate must be integer 0..63'));
    }
    if (maxCandidates === 0 || startCandidate >= maxCandidates) {
      return Promise.resolve({ ok: false, status: 'EXHAUSTED', reason: 'candidateLimitZero', seed: normSeed, candidateCount: 0, state: null });
    }
    var tried = 0;
    function loop(candIdx) {
      if (candIdx >= maxCandidates) {
        return Promise.resolve({ ok: false, status: 'EXHAUSTED', reason: 'noValidCandidate', seed: normSeed, candidateCount: tried, state: null });
      }
      if (typeof o.shouldInterrupt === 'function' && o.shouldInterrupt(candIdx)) {
        return Promise.resolve({
          ok: false, status: 'INTERRUPTED', reason: 'interrupted', seed: normSeed,
          nextCandidateIndex: candIdx, candidateCount: tried, state: null,
        });
      }
      return buildStructuralCandidateAsync(normSeed, candIdx).then(function (state) {
        tried += 1;
        var structural = validateStructuralCandidate(state);
        if (structural.ok && (typeof o.validateCandidate !== 'function' || o.validateCandidate(state))) {
          return {
            ok: true, status: 'STRUCTURAL_CANDIDATE', seed: normSeed,
            candidateIndex: candIdx, candidateCount: tried, state: state,
          };
        }
        return loop(candIdx + 1);
      });
    }
    return loop(startCandidate);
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
      runStepSimulation(next);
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
    MAX_CANDIDATES: MAX_CANDIDATES,
    CORPUS_V1_COUNT: CORPUS_V1_COUNT,
    canonicalEncode: canonicalEncode,
    parseCanonicalJson: parseCanonicalJson,
    sha256HexSync: sha256HexSync,
    sha256Hex: sha256Hex,
    normalizeSeed: normalizeSeed,
    createPrngStream: createPrngStream,
    createPrngStreamAsync: createPrngStreamAsync,
    corpusSeed: corpusSeed,
    corpusSeedAsync: corpusSeedAsync,
    validateStructuralCandidate: validateStructuralCandidate,
    generateStructuralCandidate: generateStructuralCandidate,
    generateStructuralCandidateAsync: generateStructuralCandidateAsync,
    cellId: cellId,
    xyOf: xyOf,
    isAdjacent: isAdjacent,
    cloneState: cloneState,
    createWorldState: createWorldState,
    createP01FixtureState: createP01FixtureState,
    createP04ReferenceState: createP04ReferenceState,
    verifyConservation: verifyConservation,
    applyCommand: applyCommand,
    applyCommandAsync: applyCommandAsync,
  };
});
