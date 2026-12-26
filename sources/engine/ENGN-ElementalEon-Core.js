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

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function makeMap(obj) {
    var out = Object.create(null);
    var ks = Object.keys(obj);
    for (var i = 0; i < ks.length; i++) out[ks[i]] = obj[ks[i]];
    return out;
  }

  var DIRS = makeMap({ N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] });
  var DIR_NAMES = ['N', 'E', 'S', 'W'];
  var CHANNELS = ['liquid', 'heat', 'vapor', 'wind', 'charge'];
  var PLACE_COSTS = makeMap({ duct: 1, steamConverter: 2, pressureRotor: 2 });
  var OPS = makeMap({ move: 1, gather: 1, place: 1, rotate: 1, step: 1, claimSupply: 1 });
  var MAX_CANDIDATES = 64;
  var CORPUS_V1_COUNT = 1000;
  var MAX_ENVELOPE_BYTES = 262144;
  var ENVELOPE_FORMAT = 'elementaleon-run';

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
    var srcCells = state.cells;
    var cells = new Array(srcCells.length);
    for (var i = 0; i < srcCells.length; i++) {
      var c = srcCells[i];
      cells[i] = {
        terrain: c.terrain, fixture: c.fixture, orientation: c.orientation,
        liquid: c.liquid, vapor: c.vapor, wind: c.wind, heat: c.heat, charge: c.charge,
      };
    }
    var d = state.descriptor;
    var a = state.actor;
    var o = state.objective;
    var L = state.resourceLedger;
    return {
      descriptor: {
        seed: d.seed, generatorVersion: d.generatorVersion, solverVersion: d.solverVersion,
        ruleVersion: d.ruleVersion, schemaVersion: d.schemaVersion, regionId: d.regionId,
        width: d.width, height: d.height, candidateIndex: d.candidateIndex,
      },
      tick: state.tick,
      lastSequence: state.lastSequence,
      cells: cells,
      actor: { x: a.x, y: a.y, stone: a.stone, discovered: a.discovered.slice() },
      objective: { beaconCell: o.beaconCell, requiredCharge: o.requiredCharge, complete: o.complete, claimedSupply: o.claimedSupply },
      resourceLedger: {
        materialInitial: L.materialInitial, materialGathered: L.materialGathered,
        materialGranted: L.materialGranted, materialSpent: L.materialSpent,
        waterSource: L.waterSource, waterVented: L.waterVented,
        heatSource: L.heatSource, heatConsumed: L.heatConsumed, heatVented: L.heatVented,
        windSource: L.windSource, windConsumed: L.windConsumed, windVented: L.windVented,
        vaporMade: L.vaporMade, vaporConsumed: L.vaporConsumed, vaporVented: L.vaporVented,
        chargeMade: L.chargeMade, chargeConsumed: L.chargeConsumed, chargeVented: L.chargeVented,
      },
      status: state.status,
    };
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

  function findFixtureCell(cells, fixture) {
    for (var i = 0; i < cells.length; i++) {
      if (cells[i].fixture === fixture) return i;
    }
    return -1;
  }

  function outputCellOf(state, id) {
    if (id < 0 || id >= CELL_COUNT) return -1;
    var c = state.cells[id];
    if (!c.orientation || !DIRS[c.orientation]) return -1;
    var p = xyOf(id), d = DIRS[c.orientation];
    var nx = p[0] + d[0], ny = p[1] + d[1];
    return inBoundsXY(nx, ny) ? cellId(nx, ny) : -1;
  }

  function dirBetween(fromId, toId) {
    var a = xyOf(fromId), b = xyOf(toId);
    var dx = b[0] - a[0], dy = b[1] - a[1];
    if (dx === 0 && dy === -1) return 'N';
    if (dx === 1 && dy === 0) return 'E';
    if (dx === 0 && dy === 1) return 'S';
    if (dx === -1 && dy === 0) return 'W';
    return null;
  }

  function bfsActorPath(state, startId, goalSet) {
    if (goalSet[startId]) return [];
    var prev = {};
    prev[startId] = -1;
    var queue = [startId];
    var head = 0;
    while (head < queue.length) {
      var cur = queue[head++];
      var p = xyOf(cur);
      for (var d = 0; d < 4; d++) {
        var del = DIRS[DIR_NAMES[d]];
        var nx = p[0] + del[0], ny = p[1] + del[1];
        if (!inBoundsXY(nx, ny)) continue;
        var nid = cellId(nx, ny);
        if (nid in prev || state.cells[nid].terrain !== 'floor') continue;
        prev[nid] = cur;
        if (goalSet[nid]) {
          var path = [];
          for (var x = nid; x !== startId; x = prev[x]) path.push(x);
          path.reverse();
          return path;
        }
        queue.push(nid);
      }
    }
    return null;
  }

  function adjFloorMap(state, targetId) {
    var p = xyOf(targetId);
    var out = {};
    for (var d = 0; d < 4; d++) {
      var del = DIRS[DIR_NAMES[d]];
      var nx = p[0] + del[0], ny = p[1] + del[1];
      if (!inBoundsXY(nx, ny)) continue;
      var nid = cellId(nx, ny);
      if (state.cells[nid].terrain === 'floor') out[nid] = true;
    }
    return out;
  }

  function findShortestOpenPath(state, startId, goalGoalId, blockedSet, minLen, maxNodes) {
    // Finds shortest open-floor path [startId, ..., lastCell] where lastCell is orthogonally adjacent to goalGoalId
    // and path.length >= minLen. All cells in path must be interior floor with fixture==='none' and not in blockedSet.
    if (startId < 0 || startId >= CELL_COUNT) return { path: null, expanded: 0 };
    var sc = state.cells[startId];
    if (sc.terrain !== 'floor' || sc.fixture !== 'none' || blockedSet[startId]) return { path: null, expanded: 0 };
    var prev = {};
    var depth = {};
    prev[startId] = -1;
    depth[startId] = 1;
    var queue = [startId];
    var head = 0;
    var expanded = 0;
    while (head < queue.length) {
      if (expanded >= maxNodes) return { path: null, expanded: expanded, exhausted: true };
      var cur = queue[head++];
      expanded += 1;
      if (depth[cur] >= minLen && isAdjacent(cur, goalGoalId)) {
        var path = [];
        for (var x = cur; x !== -1; x = prev[x]) path.push(x);
        path.reverse();
        return { path: path, expanded: expanded };
      }
      var p = xyOf(cur);
      for (var d = 0; d < 4; d++) {
        var del = DIRS[DIR_NAMES[d]];
        var nx = p[0] + del[0], ny = p[1] + del[1];
        if (!isInterior(nx, ny)) continue;
        var nid = cellId(nx, ny);
        if (nid in prev || blockedSet[nid]) continue;
        var c = state.cells[nid];
        if (c.terrain !== 'floor' || c.fixture !== 'none') continue;
        prev[nid] = cur;
        depth[nid] = depth[cur] + 1;
        queue.push(nid);
      }
    }
    return { path: null, expanded: expanded };
  }

  function findShortestOpenCellPath(state, startId, endId, blockedSet, maxNodes) {
    if (startId === endId) return { path: [startId], expanded: 1 };
    if (startId < 0 || endId < 0 || blockedSet[startId] || blockedSet[endId]) return { path: null, expanded: 0 };
    var sc = state.cells[startId], ec = state.cells[endId];
    if (sc.terrain !== 'floor' || sc.fixture !== 'none' || ec.terrain !== 'floor' || ec.fixture !== 'none') {
      return { path: null, expanded: 0 };
    }
    var prev = {};
    prev[startId] = -1;
    var queue = [startId];
    var head = 0;
    var expanded = 0;
    while (head < queue.length) {
      if (expanded >= maxNodes) return { path: null, expanded: expanded, exhausted: true };
      var cur = queue[head++];
      expanded += 1;
      var p = xyOf(cur);
      for (var d = 0; d < 4; d++) {
        var del = DIRS[DIR_NAMES[d]];
        var nx = p[0] + del[0], ny = p[1] + del[1];
        if (!isInterior(nx, ny)) continue;
        var nid = cellId(nx, ny);
        if (nid in prev || blockedSet[nid]) continue;
        var c = state.cells[nid];
        if (c.terrain !== 'floor' || c.fixture !== 'none') continue;
        prev[nid] = cur;
        if (nid === endId) {
          var path = [];
          for (var x = nid; x !== -1; x = prev[x]) path.push(x);
          path.reverse();
          return { path: path, expanded: expanded };
        }
        queue.push(nid);
      }
    }
    return { path: null, expanded: expanded };
  }

  function compilePlacementWitness(initialState, placements, maxCommands, maxTicks) {
    var s = cloneState(initialState);
    var log = [];
    var stoneNeeded = 0;
    var reserved = {};
    for (var i = 0; i < placements.length; i++) {
      stoneNeeded += PLACE_COSTS[placements[i][1]];
      reserved[placements[i][0]] = true;
    }
    function pushCmd(op, targetCell, arg) {
      if (log.length >= maxCommands) return false;
      var cmd = { sequence: s.lastSequence + 1, op: op, targetCell: targetCell, arg: arg };
      var r = applyCommand(s, cmd, { withHash: false });
      if (!r.accepted) return false;
      s = r.state;
      log.push(cmd);
      return true;
    }
    // Gather interior rocks if stoneNeeded > starting stone
    while (s.actor.stone < stoneNeeded) {
      var bestRock = -1, bestPath = null;
      var curActorId = cellId(s.actor.x, s.actor.y);
      for (var rid = 0; rid < CELL_COUNT; rid++) {
        var rp = xyOf(rid);
        if (!isInterior(rp[0], rp[1]) || s.cells[rid].terrain !== 'rock' || reserved[rid]) continue;
        var adj = adjFloorMap(s, rid);
        var path = bfsActorPath(s, curActorId, adj);
        if (path !== null && (bestPath === null || path.length < bestPath.length)) {
          bestRock = rid;
          bestPath = path;
        }
      }
      if (bestRock < 0) return null;
      for (var mp = 0; mp < bestPath.length; mp++) {
        if (!pushCmd('move', bestPath[mp], null)) return null;
      }
      if (!pushCmd('gather', bestRock, null)) return null;
    }
    // Walk adjacent to each placement target and place fixture
    for (var pi = 0; pi < placements.length; pi++) {
      var target = placements[pi][0];
      var fixture = placements[pi][1];
      var orientation = placements[pi][2];
      var adjMap = adjFloorMap(s, target);
      var aPath = bfsActorPath(s, cellId(s.actor.x, s.actor.y), adjMap);
      if (aPath === null) return null;
      for (var k = 0; k < aPath.length; k++) {
        if (!pushCmd('move', aPath[k], null)) return null;
      }
      if (!pushCmd('place', target, { fixture: fixture, orientation: orientation })) return null;
    }
    // Run STEP ticks until beacon completes or cap reached
    while (!s.objective.complete && s.tick < maxTicks && log.length < maxCommands) {
      if (!pushCmd('step', null, null)) return null;
    }
    if (!s.objective.complete) return null;
    return { log: log, finalState: s };
  }

  function hasActiveVaporEdge(finalState) {
    // Independent simplified flow-graph check: confirms a steamConverter connects via vapor-compatible chain to a pressureRotor
    for (var i = 0; i < CELL_COUNT; i++) {
      if (finalState.cells[i].fixture !== 'steamConverter') continue;
      var seen = {};
      var cur = outputCellOf(finalState, i);
      while (cur >= 0 && !seen[cur]) {
        seen[cur] = true;
        var fx = finalState.cells[cur].fixture;
        if (fx === 'pressureRotor') return true;
        if (fx === 'duct') cur = outputCellOf(finalState, cur);
        else break;
      }
    }
    return false;
  }

  function verifyRouteWitness(initialState, family, commandLog) {
    if (family !== 'thermal' && family !== 'wind') {
      return { ok: false, reason: 'invalidFamily' };
    }
    if (!Array.isArray(commandLog) || commandLog.length === 0 || commandLog.length > 500) {
      return { ok: false, reason: 'commandBudget' };
    }
    var s = cloneState(initialState);
    var placedConverter = false, placedRotor = false;
    var placements = 0, rotations = 0, gathers = 0, steps = 0;
    for (var i = 0; i < commandLog.length; i++) {
      var cmd = commandLog[i];
      if (!cmd || cmd.sequence !== i + 1) return { ok: false, reason: 'sequenceMismatch' };
      var r = applyCommand(s, cmd, { withHash: false });
      if (!r.accepted) return { ok: false, reason: 'rejected:' + r.reason };
      if (cmd.op === 'place') {
        placements += 1;
        if (cmd.arg.fixture === 'steamConverter') placedConverter = true;
        if (cmd.arg.fixture === 'pressureRotor') placedRotor = true;
      } else if (cmd.op === 'rotate') {
        rotations += 1;
      } else if (cmd.op === 'gather') {
        gathers += 1;
      } else if (cmd.op === 'step') {
        steps += 1;
      }
      s = r.state;
    }
    if (s.tick > 200) return { ok: false, reason: 'tickBudget' };
    if (!s.objective.complete || s.status !== 'completed') return { ok: false, reason: 'notCompleted' };
    var cons = verifyConservation(s);
    if (!cons.ok) return { ok: false, reason: 'conservation:' + cons.errors.join(',') };
    var L = s.resourceLedger;
    if (family === 'thermal') {
      if (!placedConverter || !placedRotor) return { ok: false, reason: 'missingThermalFixtures' };
      if (L.windConsumed !== 0) return { ok: false, reason: 'windContamination' };
      if (L.vaporMade < 3 || L.vaporConsumed < 3) return { ok: false, reason: 'insufficientVapor' };
      if (!hasActiveVaporEdge(s)) return { ok: false, reason: 'noVaporTransportEdge' };
    } else {
      if (!placedRotor || placedConverter) return { ok: false, reason: 'invalidWindFixtures' };
      if (L.vaporMade !== 0 || L.vaporConsumed !== 0) return { ok: false, reason: 'vaporContamination' };
      if (L.windConsumed < 3) return { ok: false, reason: 'insufficientWind' };
    }
    return {
      ok: true,
      reason: 'ok',
      finalState: s,
      stoneSpent: L.materialSpent,
      gatheredRocks: gathers,
      placements: placements,
      rotations: rotations,
      steps: steps,
      commandCount: commandLog.length,
      effort: steps + placements + rotations + gathers,
    };
  }

  function solveRouteWitness(initialState, family, opts) {
    var o = opts || {};
    var maxNodes = o.maxNodes === undefined ? 50000 : o.maxNodes;
    var maxCommands = o.maxCommands === undefined ? 500 : o.maxCommands;
    var maxTicks = o.maxTicks === undefined ? 200 : o.maxTicks;
    var beacon = initialState.objective.beaconCell;
    var windIdx = findFixtureCell(initialState.cells, 'windVent');
    var springIdx = findFixtureCell(initialState.cells, 'spring');
    var heatIdx = findFixtureCell(initialState.cells, 'heatVent');
    var wOut = outputCellOf(initialState, windIdx);
    var sOut = outputCellOf(initialState, springIdx);
    var hOut = outputCellOf(initialState, heatIdx);
    var totalExpanded = 0;

    if (family === 'wind') {
      var wSearch = findShortestOpenPath(initialState, wOut, beacon, {}, 1, maxNodes);
      totalExpanded += wSearch.expanded;
      if (!wSearch.path) {
        return { ok: false, reason: wSearch.exhausted ? 'exhausted' : 'unsatisfiable', expandedNodes: totalExpanded, log: null };
      }
      var wPlacements = [];
      for (var i = 0; i < wSearch.path.length; i++) {
        var nextId = i + 1 < wSearch.path.length ? wSearch.path[i + 1] : beacon;
        var fix = i + 1 < wSearch.path.length ? 'duct' : 'pressureRotor';
        wPlacements.push([wSearch.path[i], fix, dirBetween(wSearch.path[i], nextId)]);
      }
      var wBuilt = compilePlacementWitness(initialState, wPlacements, maxCommands, maxTicks);
      if (!wBuilt) return { ok: false, reason: 'compileFailed', expandedNodes: totalExpanded, log: null };
      var wVer = verifyRouteWitness(initialState, 'wind', wBuilt.log);
      if (!wVer.ok) return { ok: false, reason: wVer.reason, expandedNodes: totalExpanded, log: null };
      return { ok: true, reason: 'ok', expandedNodes: totalExpanded, log: wBuilt.log, summary: wVer };
    }

    // Thermal route: avoid windVent output cell wOut so thermal never consumes wind
    var blockWind = {};
    if (wOut >= 0) blockWind[wOut] = true;

    // Case A: direct junction sOut === hOut
    if (sOut >= 0 && sOut === hOut && !blockWind[sOut]) {
      var tSearch = findShortestOpenPath(initialState, sOut, beacon, blockWind, 2, maxNodes);
      totalExpanded += tSearch.expanded;
      if (tSearch.path) {
        var tPlacements = [];
        for (var ti = 0; ti < tSearch.path.length; ti++) {
          var tNext = ti + 1 < tSearch.path.length ? tSearch.path[ti + 1] : beacon;
          var tFix = ti === 0 ? 'steamConverter' : (ti + 1 < tSearch.path.length ? 'duct' : 'pressureRotor');
          tPlacements.push([tSearch.path[ti], tFix, dirBetween(tSearch.path[ti], tNext)]);
        }
        var tBuilt = compilePlacementWitness(initialState, tPlacements, maxCommands, maxTicks);
        if (tBuilt) {
          var tVer = verifyRouteWitness(initialState, 'thermal', tBuilt.log);
          if (tVer.ok) return { ok: true, reason: 'ok', expandedNodes: totalExpanded, log: tBuilt.log, summary: tVer };
        }
      }
    }

    // Case B: routed junction via interior converter cell
    if (sOut >= 0 && hOut >= 0 && sOut !== hOut && !blockWind[sOut] && !blockWind[hOut]) {
      var sc = initialState.cells[sOut], hc = initialState.cells[hOut];
      if (sc.terrain === 'floor' && sc.fixture === 'none' && hc.terrain === 'floor' && hc.fixture === 'none') {
        var convCandidates = [];
        var sp = xyOf(sOut), hp = xyOf(hOut), bp = xyOf(beacon);
        for (var cid = 0; cid < CELL_COUNT; cid++) {
          var cp = xyOf(cid);
          if (!isInterior(cp[0], cp[1]) || blockWind[cid]) continue;
          if (initialState.cells[cid].terrain !== 'floor' || initialState.cells[cid].fixture !== 'none') continue;
          var score = Math.abs(cp[0] - sp[0]) + Math.abs(cp[1] - sp[1]) +
            Math.abs(cp[0] - hp[0]) + Math.abs(cp[1] - hp[1]) +
            Math.abs(cp[0] - bp[0]) + Math.abs(cp[1] - bp[1]);
          convCandidates.push([score, cid]);
        }
        convCandidates.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
        var bestB = null;
        for (var ci = 0; ci < Math.min(16, convCandidates.length) && totalExpanded < maxNodes; ci++) {
          var convId = convCandidates[ci][1];
          var rem = maxNodes - totalExpanded;
          if (rem <= 0) break;
          var pLiq = findShortestOpenCellPath(initialState, sOut, convId, blockWind, rem);
          totalExpanded += pLiq.expanded;
          if (!pLiq.path || totalExpanded >= maxNodes) continue;
          var block1 = {};
          if (wOut >= 0) block1[wOut] = true;
          for (var li = 0; li < pLiq.path.length - 1; li++) block1[pLiq.path[li]] = true;
          var pHeat = findShortestOpenCellPath(initialState, hOut, convId, block1, maxNodes - totalExpanded);
          totalExpanded += pHeat.expanded;
          if (!pHeat.path || totalExpanded >= maxNodes) continue;
          var block2 = {};
          if (wOut >= 0) block2[wOut] = true;
          for (var lj = 0; lj < pLiq.path.length - 1; lj++) block2[pLiq.path[lj]] = true;
          for (var hj = 0; hj < pHeat.path.length - 1; hj++) block2[pHeat.path[hj]] = true;
          var pVap = findShortestOpenPath(initialState, convId, beacon, block2, 2, maxNodes - totalExpanded);
          totalExpanded += pVap.expanded;
          if (!pVap.path) continue;
          var pls = [];
          for (var a = 0; a < pLiq.path.length - 1; a++) pls.push([pLiq.path[a], 'duct', dirBetween(pLiq.path[a], pLiq.path[a + 1])]);
          for (var b = 0; b < pHeat.path.length - 1; b++) pls.push([pHeat.path[b], 'duct', dirBetween(pHeat.path[b], pHeat.path[b + 1])]);
          for (var v = 0; v < pVap.path.length; v++) {
            var vn = v + 1 < pVap.path.length ? pVap.path[v + 1] : beacon;
            var vf = v === 0 ? 'steamConverter' : (v + 1 < pVap.path.length ? 'duct' : 'pressureRotor');
            pls.push([pVap.path[v], vf, dirBetween(pVap.path[v], vn)]);
          }
          var bBuilt = compilePlacementWitness(initialState, pls, maxCommands, maxTicks);
          if (bBuilt) {
            var bVer = verifyRouteWitness(initialState, 'thermal', bBuilt.log);
            if (bVer.ok) {
              var bCanon = canonicalEncode(bBuilt.log);
              if (!bestB ||
                  bVer.stoneSpent < bestB.summary.stoneSpent ||
                  (bVer.stoneSpent === bestB.summary.stoneSpent && bBuilt.log.length < bestB.log.length) ||
                  (bVer.stoneSpent === bestB.summary.stoneSpent && bBuilt.log.length === bestB.log.length && bVer.steps < bestB.summary.steps) ||
                  (bVer.stoneSpent === bestB.summary.stoneSpent && bBuilt.log.length === bestB.log.length && bVer.steps === bestB.summary.steps && compareCodePoints(bCanon, bestB.canon) < 0)) {
                bestB = { log: bBuilt.log, summary: bVer, canon: bCanon };
              }
            }
          }
        }
        if (bestB) return { ok: true, reason: 'ok', expandedNodes: totalExpanded, log: bestB.log, summary: bestB.summary };
      }
    }
    return { ok: false, reason: 'unsatisfiable', expandedNodes: totalExpanded, log: null };
  }

  function certifyDualRouteWorld(initialState, opts) {
    var thermal = solveRouteWitness(initialState, 'thermal', opts);
    var wind = solveRouteWitness(initialState, 'wind', opts);
    var expandedNodes = (thermal.expandedNodes || 0) + (wind.expandedNodes || 0);
    if (!thermal.ok || !wind.ok) {
      return { ok: false, thermal: thermal, wind: wind, grantChecked: false, expandedNodes: expandedNodes };
    }
    // Verify post-completion supply claim succeeds once and duplicate rejects
    var fState = thermal.summary.finalState;
    var c1 = applyCommand(fState, { sequence: fState.lastSequence + 1, op: 'claimSupply', targetCell: null, arg: null }, { withHash: false });
    var c2 = applyCommand(c1.state, { sequence: c1.state.lastSequence + 1, op: 'claimSupply', targetCell: null, arg: null }, { withHash: false });
    var grantChecked = c1.accepted && !c2.accepted && c2.reason === 'invalidState' && verifyConservation(c1.state).ok;
    return {
      ok: grantChecked,
      thermal: thermal,
      wind: wind,
      grantChecked: grantChecked,
      expandedNodes: expandedNodes,
    };
  }

  function generateAdmittedWorld(seed, opts) {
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
      if (!validateStructuralCandidate(state).ok) continue;
      var cert = certifyDualRouteWorld(state, o);
      if (!cert.ok) continue;
      return {
        ok: true,
        status: 'ADMITTED',
        seed: normSeed,
        candidateIndex: candIdx,
        candidateCount: tried,
        state: state,
        evidence: {
          thermalWitness: cert.thermal.log,
          windWitness: cert.wind.log,
          thermalSummary: cert.thermal.summary,
          windSummary: cert.wind.summary,
          expandedNodes: cert.expandedNodes,
          grantChecked: cert.grantChecked,
        },
      };
    }
    return { ok: false, status: 'EXHAUSTED', reason: 'noAdmittedCandidate', seed: normSeed, candidateCount: tried, state: null };
  }

  function generateAdmittedWorldAsync(seed, opts) {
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
        return Promise.resolve({ ok: false, status: 'EXHAUSTED', reason: 'noAdmittedCandidate', seed: normSeed, candidateCount: tried, state: null });
      }
      if (typeof o.shouldInterrupt === 'function' && o.shouldInterrupt(candIdx)) {
        return Promise.resolve({
          ok: false, status: 'INTERRUPTED', reason: 'interrupted', seed: normSeed,
          nextCandidateIndex: candIdx, candidateCount: tried, state: null,
        });
      }
      return buildStructuralCandidateAsync(normSeed, candIdx).then(function (state) {
        tried += 1;
        if (validateStructuralCandidate(state).ok) {
          var cert = certifyDualRouteWorld(state, o);
          if (cert.ok) {
            return {
              ok: true,
              status: 'ADMITTED',
              seed: normSeed,
              candidateIndex: candIdx,
              candidateCount: tried,
              state: state,
              evidence: {
                thermalWitness: cert.thermal.log,
                windWitness: cert.wind.log,
                thermalSummary: cert.thermal.summary,
                windSummary: cert.wind.summary,
                expandedNodes: cert.expandedNodes,
                grantChecked: cert.grantChecked,
              },
            };
          }
        }
        return loop(candIdx + 1);
      });
    }
    return loop(startCandidate);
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

    var counts = makeMap({ spring: 0, heatVent: 0, windVent: 0, beacon: 0, supply: 0 });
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
        } else if (hasOwn(PLACE_COSTS, c.fixture)) {
          errors.push('playerFixtureAtStart:' + id);
        } else if (hasOwn(counts, c.fixture)) {
          counts[c.fixture] += 1;
          if (c.fixture === 'beacon') {
            beaconIdx = id;
            if (c.orientation !== null) errors.push('beaconHasOrientation:' + id);
          } else if (c.fixture === 'supply') {
            if (c.orientation !== null) errors.push('supplyHasOrientation:' + id);
          } else {
            if (typeof c.orientation !== 'string' || !hasOwn(DIRS, c.orientation)) {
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

  function renumberLog(log) {
    var out = new Array(log.length);
    for (var i = 0; i < log.length; i++) {
      out[i] = { sequence: i + 1, op: log[i].op, targetCell: log[i].targetCell, arg: log[i].arg };
    }
    return out;
  }

  function pruneWitness(initialState, family, commandLog) {
    var best = renumberLog(commandLog);
    var bestVer = verifyRouteWitness(initialState, family, best);
    if (!bestVer.ok) return { ok: false, log: best, summary: bestVer };
    var changed = true;
    while (changed) {
      changed = false;
      // Single-command deletion from last to first
      for (var i = best.length - 1; i >= 0; i--) {
        var cand = renumberLog(best.slice(0, i).concat(best.slice(i + 1)));
        var v = verifyRouteWitness(initialState, family, cand);
        if (v.ok && v.stoneSpent <= bestVer.stoneSpent && cand.length <= best.length && v.steps <= bestVer.steps) {
          best = cand;
          bestVer = v;
          changed = true;
          break;
        }
      }
      if (changed) continue;
      // Adjacent 2-command out-and-back move pair pruning
      for (var j = best.length - 2; j >= 0; j--) {
        if (best[j].op !== 'move' || best[j + 1].op !== 'move') continue;
        var cand2 = renumberLog(best.slice(0, j).concat(best.slice(j + 2)));
        var v2 = verifyRouteWitness(initialState, family, cand2);
        if (v2.ok && v2.stoneSpent <= bestVer.stoneSpent && cand2.length <= best.length && v2.steps <= bestVer.steps) {
          best = cand2;
          bestVer = v2;
          changed = true;
          break;
        }
      }
    }
    return { ok: true, log: best, summary: bestVer };
  }

  function extractActiveFlowGraph(finalState, family) {
    // Walk backward from beacon along active directed transport edges for this route family
    var beacon = finalState.objective.beaconCell;
    var activeNodes = {};
    var edges = [];
    var edgeSeen = {};
    activeNodes[beacon] = true;
    var allowedChannels = family === 'thermal'
      ? { charge: 1, vapor: 1, liquid: 1, heat: 1 }
      : { charge: 1, wind: 1 };
    var expanded = true;
    while (expanded) {
      expanded = false;
      for (var src = 0; src < CELL_COUNT; src++) {
        var dst = outputCellOf(finalState, src);
        if (dst < 0 || !activeNodes[dst]) continue;
        var sc = finalState.cells[src], dc = finalState.cells[dst];
        for (var k = 0; k < CHANNELS.length; k++) {
          var ch = CHANNELS[k];
          if (!allowedChannels[ch]) continue;
          if (fixtureOutputs(sc.fixture, ch) && fixtureAccepts(dc.fixture, ch)) {
            var ek = src + ':' + dst + ':' + ch;
            if (!edgeSeen[ek]) {
              edgeSeen[ek] = true;
              edges.push([src, dst, ch]);
              if (!activeNodes[src]) {
                activeNodes[src] = true;
                expanded = true;
              }
            }
          }
        }
      }
    }
    var nodeIds = Object.keys(activeNodes).map(Number);
    return {
      nodes: nodeIds.map(function (id) {
        var p = xyOf(id);
        return { id: id, x: p[0], y: p[1], fixture: finalState.cells[id].fixture };
      }),
      edges: edges,
    };
  }

  function dihedralTransform(x, y, t) {
    // 8 symmetries of the square: 4 rotations x optional horizontal mirror
    var rx = x, ry = y;
    var rot = t % 4;
    for (var r = 0; r < rot; r++) {
      var nx = BOARD_WIDTH - 1 - ry;
      var ny = rx;
      rx = nx; ry = ny;
    }
    if (t >= 4) rx = BOARD_WIDTH - 1 - rx;
    return [rx, ry];
  }

  function canonicalizeDualGraphs(gThermal, gWind) {
    // Choose lexically smallest canonical JSON across all 8 dihedral symmetries (applied jointly to both routes
    // so relative orientation and shared edges between routes are preserved while absolute board position is stripped)
    var best = null;
    for (var t = 0; t < 8; t++) {
      var allPts = [];
      var i;
      for (i = 0; i < gThermal.nodes.length; i++) allPts.push(dihedralTransform(gThermal.nodes[i].x, gThermal.nodes[i].y, t));
      for (i = 0; i < gWind.nodes.length; i++) allPts.push(dihedralTransform(gWind.nodes[i].x, gWind.nodes[i].y, t));
      var minX = 999, minY = 999;
      for (i = 0; i < allPts.length; i++) {
        if (allPts[i][0] < minX) minX = allPts[i][0];
        if (allPts[i][1] < minY) minY = allPts[i][1];
      }
      var encGraph = function (g) {
        var idToPos = {};
        var normNodes = g.nodes.map(function (n) {
          var p = dihedralTransform(n.x, n.y, t);
          var nx = p[0] - minX, ny = p[1] - minY;
          idToPos[n.id] = nx + ',' + ny;
          return [nx, ny, n.fixture];
        }).sort(function (a, b) { return a[0] - b[0] || a[1] - b[1] || compareCodePoints(a[2], b[2]); });
        var normEdges = g.edges.map(function (e) {
          return [idToPos[e[0]], idToPos[e[1]], e[2]];
        }).sort(function (a, b) {
          return compareCodePoints(a[0], b[0]) || compareCodePoints(a[1], b[1]) || compareCodePoints(a[2], b[2]);
        });
        return { nodes: normNodes, edges: normEdges };
      };
      var repr = canonicalEncode({ thermal: encGraph(gThermal), wind: encGraph(gWind) });
      if (best === null || repr < best) best = repr;
    }
    return best;
  }

  function computeStrategicFingerprint(initialState, thermalLog, windLog) {
    var pt = pruneWitness(initialState, 'thermal', thermalLog);
    var pw = pruneWitness(initialState, 'wind', windLog);
    if (!pt.ok || !pw.ok) {
      throw new Error('Cannot fingerprint invalid witness: thermal=' + pt.summary.reason + ', wind=' + pw.summary.reason);
    }
    var gT = extractActiveFlowGraph(pt.summary.finalState, 'thermal');
    var gW = extractActiveFlowGraph(pw.summary.finalState, 'wind');
    var canonGraphs = canonicalizeDualGraphs(gT, gW);
    var tVec = {
      stoneSpent: pt.summary.stoneSpent,
      gatheredRocks: pt.summary.gatheredRocks,
      placements: pt.summary.placements,
      rotations: pt.summary.rotations,
      steps: pt.summary.steps,
      effort: pt.summary.effort,
    };
    var wVec = {
      stoneSpent: pw.summary.stoneSpent,
      gatheredRocks: pw.summary.gatheredRocks,
      placements: pw.summary.placements,
      rotations: pw.summary.rotations,
      steps: pw.summary.steps,
      effort: pw.summary.effort,
    };
    var materialPreference = tVec.stoneSpent < wVec.stoneSpent ? 'thermal'
      : (wVec.stoneSpent < tVec.stoneSpent ? 'wind' : 'tie');
    var hasDifference = tVec.stoneSpent !== wVec.stoneSpent || tVec.effort !== wVec.effort;
    var payload = {
      graphs: canonGraphs,
      thermal: tVec,
      wind: wVec,
      materialPreference: materialPreference,
    };
    var encoded = canonicalEncode(payload);
    return {
      fingerprintHash: sha256HexSync(encoded),
      thermal: tVec,
      wind: wVec,
      materialPreference: materialPreference,
      hasDifference: hasDifference,
    };
  }

  function evaluateDiversityCorpus(items) {
    var counts = {};
    var diffCount = 0;
    var thermalFavored = 0;
    var windFavored = 0;
    var ties = 0;
    var admittedCount = 0;
    for (var i = 0; i < items.length; i++) {
      var w = typeof items[i] === 'string' ? generateAdmittedWorld(items[i]) : items[i];
      if (!w || !w.ok) continue;
      admittedCount += 1;
      var fp = computeStrategicFingerprint(w.state, w.evidence.thermalWitness, w.evidence.windWitness);
      counts[fp.fingerprintHash] = (counts[fp.fingerprintHash] || 0) + 1;
      if (fp.hasDifference) diffCount += 1;
      if (fp.materialPreference === 'thermal') thermalFavored += 1;
      else if (fp.materialPreference === 'wind') windFavored += 1;
      else ties += 1;
    }
    var distinct = Object.keys(counts).length;
    var maxBucket = 0;
    for (var k in counts) {
      if (counts[k] > maxBucket) maxBucket = counts[k];
    }
    var reasons = [];
    if (admittedCount !== items.length) reasons.push('unadmitted:' + (items.length - admittedCount));
    if (distinct < 20) reasons.push('distinct<20:' + distinct);
    if (maxBucket > 15) reasons.push('maxBucket>15:' + maxBucket);
    if (diffCount < 80) reasons.push('diffCount<80:' + diffCount);
    if (thermalFavored < 10) reasons.push('thermalFavored<10:' + thermalFavored);
    if (windFavored < 10) reasons.push('windFavored<10:' + windFavored);
    return {
      ok: reasons.length === 0,
      total: admittedCount,
      distinctFingerprints: distinct,
      maxFingerprintCount: maxBucket,
      diffCount: diffCount,
      thermalFavored: thermalFavored,
      windFavored: windFavored,
      ties: ties,
      reasons: reasons,
    };
  }

  function utf8ByteLength(str) {
    if (typeof TextEncoder === 'function') return new TextEncoder().encode(str).length;
    if (typeof Buffer === 'function') return Buffer.byteLength(str, 'utf8');
    return str.length;
  }

  function replayLogFromState(initialState, commandLog) {
    if (!Array.isArray(commandLog) || commandLog.length > MAX_SEQUENCE) {
      return { ok: false, reason: 'commandLogLimit' };
    }
    var s = cloneState(initialState);
    for (var i = 0; i < commandLog.length; i++) {
      var cmd = commandLog[i];
      if (!isPlainObject(cmd) || cmd.sequence !== i + 1) return { ok: false, reason: 'sequenceMismatch' };
      var r = applyCommand(s, cmd, { withHash: false });
      if (!r.accepted) return { ok: false, reason: 'commandRejected:' + r.reason };
      s = r.state;
    }
    return { ok: true, state: s };
  }

  function isSafeLabel(str) {
    if (typeof str !== 'string') return false;
    if (Array.from(str).length > 80) return false;
    if (/[\u0000-\u001F\u007F<>]/.test(str)) return false;
    if (/(?:javascript|vbscript|data)\s*:/i.test(str)) return false;
    return true;
  }

  function buildEnvelopePayload(initialState, finalState, initialHash, finalHash, commandLog, opts) {
    var o = opts || {};
    var env = {
      format: ENVELOPE_FORMAT,
      schemaVersion: SCHEMA_VERSION,
      engineVersion: ENGINE_VERSION,
      descriptor: cloneState(initialState).descriptor,
      initialHash: initialHash,
      commandLog: renumberLog(commandLog),
      finalHash: finalHash,
    };
    if (typeof o.label === 'string' && o.label.length > 0) {
      var cleanLabel = Array.from(o.label.replace(/[\u0000-\u001F\u007F<>]/g, '')).slice(0, 80).join('');
      if (isSafeLabel(cleanLabel) && cleanLabel.length > 0) {
        env.metadata = { label: cleanLabel };
      }
    }
    if (o.includeCheckpoint) {
      env.checkpoint = { sequence: finalState.lastSequence, hash: finalHash, state: cloneState(finalState) };
    }
    var encoded = canonicalEncode(env);
    if (utf8ByteLength(encoded) > MAX_ENVELOPE_BYTES && env.checkpoint) {
      delete env.checkpoint;
      encoded = canonicalEncode(env);
    }
    if (utf8ByteLength(encoded) > MAX_ENVELOPE_BYTES) {
      throw new RangeError('RunEnvelope exceeds 256 KiB uncompressed limit');
    }
    return encoded;
  }

  function exportRunEnvelope(initialState, commandLog, opts) {
    var rep = replayLogFromState(initialState, commandLog);
    if (!rep.ok) throw new Error('Cannot export invalid replay: ' + rep.reason);
    var initHash = sha256HexSync(canonicalEncode(initialState));
    var finalHash = sha256HexSync(canonicalEncode(rep.state));
    return buildEnvelopePayload(initialState, rep.state, initHash, finalHash, commandLog, opts);
  }

  function exportRunEnvelopeAsync(initialState, commandLog, opts) {
    var rep = replayLogFromState(initialState, commandLog);
    if (!rep.ok) return Promise.reject(new Error('Cannot export invalid replay: ' + rep.reason));
    return Promise.all([
      sha256Hex(canonicalEncode(initialState)),
      sha256Hex(canonicalEncode(rep.state)),
    ]).then(function (hashes) {
      return buildEnvelopePayload(initialState, rep.state, hashes[0], hashes[1], commandLog, opts);
    });
  }

  function validateEnvelopeSchema(rawUtf8) {
    if (typeof rawUtf8 !== 'string') return { ok: false, reason: 'notString' };
    if (utf8ByteLength(rawUtf8) > MAX_ENVELOPE_BYTES) return { ok: false, reason: 'oversize' };
    var env;
    try { env = parseCanonicalJson(rawUtf8); } catch (e) { return { ok: false, reason: 'nonCanonicalOrCorrupt' }; }
    if (!isPlainObject(env)) return { ok: false, reason: 'notObject' };
    var allowed = makeMap({
      format: 1, schemaVersion: 1, engineVersion: 1, descriptor: 1,
      initialHash: 1, commandLog: 1, checkpoint: 1, finalHash: 1, metadata: 1,
    });
    var keys = Object.keys(env);
    for (var i = 0; i < keys.length; i++) {
      if (!hasOwn(allowed, keys[i])) return { ok: false, reason: 'unknownField:' + keys[i] };
    }
    if (env.format !== ENVELOPE_FORMAT || env.schemaVersion !== SCHEMA_VERSION || env.engineVersion !== ENGINE_VERSION) {
      return { ok: false, reason: 'unsupportedVersion' };
    }
    if (!isPlainObject(env.descriptor) || typeof env.initialHash !== 'string' || typeof env.finalHash !== 'string') {
      return { ok: false, reason: 'missingFields' };
    }
    if (!/^[0-9a-f]{64}$/.test(env.initialHash) || !/^[0-9a-f]{64}$/.test(env.finalHash)) {
      return { ok: false, reason: 'invalidHashFormat' };
    }
    if (!Array.isArray(env.commandLog) || env.commandLog.length > MAX_SEQUENCE) {
      return { ok: false, reason: 'invalidCommandLog' };
    }
    if (env.checkpoint !== undefined) {
      if (!isPlainObject(env.checkpoint)) return { ok: false, reason: 'invalidCheckpoint' };
      var ckAllowed = makeMap({ sequence: 1, hash: 1, state: 1 });
      var cks = Object.keys(env.checkpoint);
      for (var ci = 0; ci < cks.length; ci++) {
        if (!hasOwn(ckAllowed, cks[ci])) return { ok: false, reason: 'unknownCheckpointField:' + cks[ci] };
      }
      if (!Number.isInteger(env.checkpoint.sequence) || typeof env.checkpoint.hash !== 'string' || !isPlainObject(env.checkpoint.state)) {
        return { ok: false, reason: 'invalidCheckpoint' };
      }
    }
    if (env.metadata !== undefined) {
      if (!isPlainObject(env.metadata)) return { ok: false, reason: 'invalidMetadata' };
      var mk = Object.keys(env.metadata);
      for (var j = 0; j < mk.length; j++) {
        if (mk[j] !== 'label') return { ok: false, reason: 'unknownMetadataField' };
      }
      if (env.metadata.label !== undefined && !isSafeLabel(env.metadata.label)) {
        return { ok: false, reason: 'invalidLabel' };
      }
    }
    return { ok: true, env: env };
  }

  function importRunEnvelope(rawUtf8) {
    var sc = validateEnvelopeSchema(rawUtf8);
    if (!sc.ok) return sc;
    var env = sc.env;
    var gen;
    try { gen = generateAdmittedWorld(env.descriptor.seed); } catch (e) { return { ok: false, reason: 'badSeed' }; }
    if (!gen.ok || gen.candidateIndex !== env.descriptor.candidateIndex) {
      return { ok: false, reason: 'descriptorCandidateMismatch' };
    }
    if (canonicalEncode(gen.state.descriptor) !== canonicalEncode(env.descriptor)) {
      return { ok: false, reason: 'descriptorMismatch' };
    }
    var initHash = sha256HexSync(canonicalEncode(gen.state));
    if (initHash !== env.initialHash) return { ok: false, reason: 'initialHashMismatch' };
    var s = cloneState(gen.state);
    var ckptSeq = env.checkpoint ? env.checkpoint.sequence : -1;
    var ckptState = ckptSeq === 0 ? cloneState(s) : null;
    for (var i = 0; i < env.commandLog.length; i++) {
      var cmd = env.commandLog[i];
      if (!isPlainObject(cmd) || cmd.sequence !== i + 1) return { ok: false, reason: 'sequenceMismatch' };
      var r = applyCommand(s, cmd, { withHash: false });
      if (!r.accepted) return { ok: false, reason: 'replayRejected:' + r.reason };
      s = r.state;
      if (s.lastSequence === ckptSeq) ckptState = cloneState(s);
    }
    if (env.checkpoint !== undefined) {
      if (!isPlainObject(env.checkpoint) || !ckptState || !isPlainObject(env.checkpoint.state)) {
        return { ok: false, reason: 'invalidCheckpoint' };
      }
      var ckptCanon = canonicalEncode(ckptState);
      var ckptHash = sha256HexSync(ckptCanon);
      if (env.checkpoint.hash !== ckptHash || canonicalEncode(env.checkpoint.state) !== ckptCanon) {
        return { ok: false, reason: 'checkpointMismatch' };
      }
    }
    var finalHash = sha256HexSync(canonicalEncode(s));
    if (finalHash !== env.finalHash) return { ok: false, reason: 'finalHashMismatch' };
    return {
      ok: true,
      reason: 'ok',
      initialState: gen.state,
      state: s,
      initialHash: initHash,
      finalHash: finalHash,
      commandLog: env.commandLog,
      descriptor: env.descriptor,
      metadata: env.metadata || null,
    };
  }

  function importRunEnvelopeAsync(rawUtf8) {
    var sc = validateEnvelopeSchema(rawUtf8);
    if (!sc.ok) return Promise.resolve(sc);
    var env = sc.env;
    return generateAdmittedWorldAsync(env.descriptor.seed).then(function (gen) {
      if (!gen.ok || gen.candidateIndex !== env.descriptor.candidateIndex) {
        return { ok: false, reason: 'descriptorCandidateMismatch' };
      }
      if (canonicalEncode(gen.state.descriptor) !== canonicalEncode(env.descriptor)) {
        return { ok: false, reason: 'descriptorMismatch' };
      }
      return sha256Hex(canonicalEncode(gen.state)).then(function (initHash) {
        if (initHash !== env.initialHash) return { ok: false, reason: 'initialHashMismatch' };
        var s = cloneState(gen.state);
        var ckptSeq = env.checkpoint ? env.checkpoint.sequence : -1;
        var ckptState = ckptSeq === 0 ? cloneState(s) : null;
        for (var i = 0; i < env.commandLog.length; i++) {
          var cmd = env.commandLog[i];
          if (!isPlainObject(cmd) || cmd.sequence !== i + 1) return { ok: false, reason: 'sequenceMismatch' };
          var r = applyCommand(s, cmd, { withHash: false });
          if (!r.accepted) return { ok: false, reason: 'replayRejected:' + r.reason };
          s = r.state;
          if (s.lastSequence === ckptSeq) ckptState = cloneState(s);
        }
        return sha256Hex(canonicalEncode(s)).then(function (finalHash) {
          if (finalHash !== env.finalHash) return { ok: false, reason: 'finalHashMismatch' };
          if (env.checkpoint !== undefined) {
            if (!isPlainObject(env.checkpoint) || !ckptState || !isPlainObject(env.checkpoint.state)) {
              return { ok: false, reason: 'invalidCheckpoint' };
            }
            var ckptCanon = canonicalEncode(ckptState);
            return sha256Hex(ckptCanon).then(function (ckptHash) {
              if (env.checkpoint.hash !== ckptHash || canonicalEncode(env.checkpoint.state) !== ckptCanon) {
                return { ok: false, reason: 'checkpointMismatch' };
              }
              return {
                ok: true, reason: 'ok', initialState: gen.state, state: s,
                initialHash: initHash, finalHash: finalHash,
                commandLog: env.commandLog, descriptor: env.descriptor, metadata: env.metadata || null,
              };
            });
          }
          return {
            ok: true, reason: 'ok', initialState: gen.state, state: s,
            initialHash: initHash, finalHash: finalHash,
            commandLog: env.commandLog, descriptor: env.descriptor, metadata: env.metadata || null,
          };
        });
      });
    }, function () { return { ok: false, reason: 'badSeed' }; });
  }

  function makeLO01Board(fixtures) {
    return createWorldState(
      {
        seed: '00000000000000000000000000000010',
        generatorVersion: GENERATOR_VERSION, solverVersion: SOLVER_VERSION,
        ruleVersion: RULE_VERSION, schemaVersion: SCHEMA_VERSION,
        regionId: 'root', width: BOARD_WIDTH, height: BOARD_HEIGHT, candidateIndex: 0,
      },
      { actor: [1, 10], fixtures: fixtures, rocks: [[9, 9], [9, 8], [8, 9]] }
    );
  }

  var LEARNING_FIXTURES = [
    {
      id: 'LO01-A', outcome: 'LO-01', kind: 'transfer',
      prompt: 'Wind vent at (1,1) faces E; duct at (2,1) faces N; pressure rotor at (3,1) faces E; beacon at (4,1). Does charge reach the beacon, and which rotation enables it?',
      answer: 'No; rotate duct at (2,1) to E so wind reaches the rotor, whose charge then reaches the beacon.',
      buildState: function (fixed) {
        return makeLO01Board([
          [1, 1, 'windVent', 'E'], [2, 1, 'duct', fixed ? 'E' : 'N'],
          [3, 1, 'pressureRotor', 'E'], [4, 1, 'beacon', null], [5, 1, 'supply', null],
          [8, 8, 'spring', 'E'], [8, 6, 'heatVent', 'E'],
        ]);
      },
    },
    {
      id: 'LO01-B', outcome: 'LO-01', kind: 'transfer',
      prompt: 'Wind vent at (6,3) faces S; duct at (6,4) faces W; pressure rotor at (6,5) faces S; beacon at (6,6). Does charge reach the beacon, and which rotation enables it?',
      answer: 'No; rotate duct at (6,4) to S so wind reaches the rotor and charge reaches the beacon.',
      buildState: function (fixed) {
        return makeLO01Board([
          [6, 3, 'windVent', 'S'], [6, 4, 'duct', fixed ? 'S' : 'W'],
          [6, 5, 'pressureRotor', 'S'], [6, 6, 'beacon', null], [7, 6, 'supply', null],
          [2, 2, 'spring', 'E'], [2, 4, 'heatVent', 'E'],
        ]);
      },
    },
    {
      id: 'LO02-A', outcome: 'LO-02', kind: 'transfer',
      prompt: 'Thermal route costs 4 stone, wind route costs 2 stone, and your stone budget is 3. Which route is viable and what is the stone difference?',
      answer: 'Wind route is viable (2 <= 3); difference is 2 stone.',
      viable: 'wind', difference: 2,
    },
    {
      id: 'LO02-B', outcome: 'LO-02', kind: 'transfer',
      prompt: 'Thermal route costs 4 stone, wind route costs 5 stone, and your stone budget is 4. Which route is viable and what is the stone difference?',
      answer: 'Thermal route is viable (4 <= 4); difference is 1 stone.',
      viable: 'thermal', difference: 1,
    },
    {
      id: 'CTRL-TRADE', outcome: 'LO-02', kind: 'control',
      prompt: 'Budget is 5 stone; thermal costs 4 stone with fewer steps, wind costs 2 stone with more steps. Which route is valid?',
      answer: 'Either route is valid when justified by saving stone (wind) or saving ticks (thermal).',
      viable: 'either', difference: 2,
    },
    {
      id: 'CTRL-NONE', outcome: 'LO-02', kind: 'control',
      prompt: 'Budget is 1 stone; thermal costs 4 stone and wind costs 2 stone. Which route is viable without gathering?',
      answer: 'Neither route is viable on 1 stone without gathering more rock first.',
      viable: 'neither', difference: 2,
    },
  ];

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
    if (cmdKeys.length !== 4 || !hasOwn(cmd, 'sequence') || !hasOwn(cmd, 'op') || !hasOwn(cmd, 'targetCell') || !hasOwn(cmd, 'arg')) {
      return finish(false, 'invalidArgument', state);
    }
    // 2. Operation
    if (typeof cmd.op !== 'string' || !hasOwn(OPS, cmd.op)) {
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
      if (!isPlainObject(arg)) return finish(false, 'invalidArgument', state);
      var argKeys = Object.keys(arg);
      if (argKeys.length !== 2 || !hasOwn(arg, 'fixture') || !hasOwn(arg, 'orientation')) {
        return finish(false, 'invalidArgument', state);
      }
      if (typeof arg.fixture !== 'string' || !hasOwn(PLACE_COSTS, arg.fixture) ||
          typeof arg.orientation !== 'string' || !hasOwn(DIRS, arg.orientation)) {
        return finish(false, 'invalidArgument', state);
      }
    } else if (op === 'rotate') {
      if (typeof arg !== 'string' || !hasOwn(DIRS, arg)) return finish(false, 'invalidArgument', state);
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
      var supplyIdx = findFixtureCell(next.cells, 'supply');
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
    solveRouteWitness: solveRouteWitness,
    verifyRouteWitness: verifyRouteWitness,
    certifyDualRouteWorld: certifyDualRouteWorld,
    generateAdmittedWorld: generateAdmittedWorld,
    generateAdmittedWorldAsync: generateAdmittedWorldAsync,
    pruneWitness: pruneWitness,
    computeStrategicFingerprint: computeStrategicFingerprint,
    evaluateDiversityCorpus: evaluateDiversityCorpus,
    exportRunEnvelope: exportRunEnvelope,
    exportRunEnvelopeAsync: exportRunEnvelopeAsync,
    importRunEnvelope: importRunEnvelope,
    importRunEnvelopeAsync: importRunEnvelopeAsync,
    LEARNING_FIXTURES: LEARNING_FIXTURES,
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
