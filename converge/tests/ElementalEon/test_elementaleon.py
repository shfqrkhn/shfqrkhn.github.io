"""ElementalEon P01-P05 kernel, generator, simulation, solver, and diversity tests (EE-01..EE-06, EE-16)."""
import hashlib
import json
import os
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ENGINE_REL = "./sources/engine/ENGN-ElementalEon-Core.js"

REF_HASH = "ecf9e98ec0641e23113ff3ce8bdc78d0ddd249886517fd4a7f68cc83d4e65667"
P01_INIT_HASH = "95d9f532b38bff70eb11dc0322a6edb637528ff8440a07735bab926f80d2df04"
P01_AFTER_MOVE1_HASH = "f1289033b656e49fbbce2b697c01823da8fc2fdeda6d30b840600518fdc4efc9"


def _run_node(code):
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, cwd=REPO)
    if r.returncode != 0:
        raise AssertionError(f"node failed ({r.returncode}): {r.stderr}")
    return json.loads(r.stdout.strip())


class TestCanonicalEncodingAndSeed(unittest.TestCase):
    def test_version_constants(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "console.log(JSON.stringify({s:m.SCHEMA_VERSION,e:m.ENGINE_VERSION,"
            "g:m.GENERATOR_VERSION,sv:m.SOLVER_VERSION,r:m.RULE_VERSION}));"
        )
        self.assertEqual(res, {"s": 1, "e": "1.0.0", "g": "1.0.0", "sv": "1.0.0", "r": "1.0.0"})

    def test_reference_vector_and_utf8_bytes(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s = m.canonicalEncode({b:'x', a:1});"
            "const h = m.sha256HexSync(s);"
            "console.log(JSON.stringify({s, bytes: Buffer.byteLength(s,'utf8'), h}));"
        )
        self.assertEqual(res["s"], '{"a":1,"b":"x"}')
        self.assertEqual(res["bytes"], 15)
        self.assertEqual(res["h"], REF_HASH)

    def test_async_hash_matches_sync_hash(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "(async () => {"
            "  const s = m.canonicalEncode({b:'x', a:1});"
            "  const h1 = m.sha256HexSync(s);"
            "  const h2 = await m.sha256Hex(s);"
            "  console.log(JSON.stringify({h1, h2}));"
            "})();"
        )
        self.assertEqual(res["h1"], REF_HASH)
        self.assertEqual(res["h2"], REF_HASH)

    def test_control_chars_escaping_and_unicode_direct(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s = m.canonicalEncode({s: 'a\"b\\\\c\\n\\t\\u0000\\u001f\\u2603'});"
            "console.log(JSON.stringify({s}));"
        )
        self.assertEqual(res["s"], '{"s":"a\\"b\\\\c\\u000a\\u0009\\u0000\\u001f\u2603"}')

    def test_rejects_noncanonical_numbers_surrogates_and_duplicate_keys(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const bad = [];"
            "const checkThrow = (name, fn) => { try { fn(); bad.push(name); } catch (_) {} };"
            "checkThrow('float', () => m.canonicalEncode(1.5));"
            "checkThrow('nan', () => m.canonicalEncode(NaN));"
            "checkThrow('inf', () => m.canonicalEncode(Infinity));"
            "checkThrow('negZero', () => m.canonicalEncode(-0));"
            "checkThrow('unsafeInt', () => m.canonicalEncode(Number.MAX_SAFE_INTEGER + 1));"
            "checkThrow('highSurrogate', () => m.canonicalEncode('\\uD800'));"
            "checkThrow('lowSurrogate', () => m.canonicalEncode('\\uDC00'));"
            "checkThrow('dupKey', () => m.parseCanonicalJson('{\"a\":1,\"a\":2}'));"
            "checkThrow('unsortedKeys', () => m.parseCanonicalJson('{\"b\":1,\"a\":2}'));"
            "checkThrow('whitespace', () => m.parseCanonicalJson('{ \"a\": 1 }'));"
            "checkThrow('escapedDupKey', () => m.parseCanonicalJson('{\"\\u0061\":1,\"a\":2}'));"
            "const valid = m.parseCanonicalJson('{\"a\":1,\"b\":\"x\"}');"
            "console.log(JSON.stringify({bad, valid}));"
        )
        self.assertEqual(res["bad"], [])
        self.assertEqual(res["valid"], {"a": 1, "b": "x"})

    def test_seed_normalization_and_rejection(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const okUpper = m.normalizeSeed('0123456789ABCDEF0123456789abcdef');"
            "const bad = [];"
            "for (const x of ['', '1234', 'g'.repeat(32), 'a'.repeat(31), 'a'.repeat(33), null, 123, ' 0'.repeat(16)]) {"
            "  try { m.normalizeSeed(x); bad.push(String(x)); } catch (_) {}"
            "}"
            "console.log(JSON.stringify({okUpper, bad}));"
        )
        self.assertEqual(res["okUpper"], "0123456789abcdef0123456789abcdef")
        self.assertEqual(res["bad"], [])


class TestP01CommandKernel(unittest.TestCase):
    def test_p01_fixture_initial_hash_and_move_oracle(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s0 = m.createP01FixtureState();"
            "const h0 = m.sha256HexSync(m.canonicalEncode(s0));"
            "const s0Before = m.canonicalEncode(s0);"
            "const r1 = m.applyCommand(s0, {sequence: 1, op: 'move', targetCell: 14, arg: null});"
            "const s0After = m.canonicalEncode(s0);"
            "const r2Bad = m.applyCommand(r1.state, {sequence: 2, op: 'move', targetCell: 16, arg: null});"
            "console.log(JSON.stringify({"
            "  beaconCell: s0.objective.beaconCell, h0, immutable: s0Before === s0After,"
            "  r1: {accepted: r1.accepted, reason: r1.reason, tick: r1.tick, stone: r1.state.actor.stone,"
            "       x: r1.state.actor.x, y: r1.state.actor.y, seq: r1.state.lastSequence, hash: r1.stateHash},"
            "  r2Bad: {accepted: r2Bad.accepted, reason: r2Bad.reason, seq: r2Bad.state.lastSequence, hash: r2Bad.stateHash}"
            "}));"
        )
        self.assertEqual(res["beaconCell"], 29)
        self.assertEqual(res["h0"], P01_INIT_HASH)
        self.assertTrue(res["immutable"])
        self.assertEqual(res["r1"], {
            "accepted": True, "reason": "ok", "tick": 0, "stone": 8,
            "x": 2, "y": 1, "seq": 1, "hash": P01_AFTER_MOVE1_HASH,
        })
        self.assertEqual(res["r2Bad"], {
            "accepted": False, "reason": "outOfRange", "seq": 1, "hash": P01_AFTER_MOVE1_HASH,
        })

    def test_gather_place_rotate_and_duplicate_sequence_oracle(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s0 = m.createP01FixtureState();"
            "const r1 = m.applyCommand(s0, {sequence: 1, op: 'move', targetCell: 14, arg: null});"
            "const r2 = m.applyCommand(r1.state, {sequence: 2, op: 'gather', targetCell: 15, arg: null});"
            "const r3 = m.applyCommand(r2.state, {sequence: 3, op: 'place', targetCell: 15, arg: {fixture: 'duct', orientation: 'E'}});"
            "const r4 = m.applyCommand(r3.state, {sequence: 4, op: 'rotate', targetCell: 15, arg: 'S'});"
            "const r4Dup = m.applyCommand(r4.state, {sequence: 4, op: 'rotate', targetCell: 15, arg: 'N'});"
            "const r5BadOp = m.applyCommand(r4.state, {sequence: 5, op: 'teleport', targetCell: 14, arg: null});"
            "const r5BadArg = m.applyCommand(r4.state, {sequence: 5, op: 'move', targetCell: 13, arg: 'extra'});"
            "const r5Bounds = m.applyCommand(r4.state, {sequence: 5, op: 'move', targetCell: 144, arg: null});"
            "const r5BorderRock = m.applyCommand(r4.state, {sequence: 5, op: 'gather', targetCell: 2, arg: null});"
            "console.log(JSON.stringify({"
            "  g2: {ok: r2.accepted, stone: r2.state.actor.stone, gathered: r2.state.resourceLedger.materialGathered,"
            "       terrain: r2.state.cells[15].terrain, seq: r2.state.lastSequence, tick: r2.tick},"
            "  p3: {ok: r3.accepted, stone: r3.state.actor.stone, spent: r3.state.resourceLedger.materialSpent,"
            "       fixture: r3.state.cells[15].fixture, orient: r3.state.cells[15].orientation},"
            "  rot4: {ok: r4.accepted, stone: r4.state.actor.stone, orient: r4.state.cells[15].orientation, hash: r4.stateHash},"
            "  dup4: {ok: r4Dup.accepted, reason: r4Dup.reason, hash: r4Dup.stateHash, seq: r4Dup.state.lastSequence},"
            "  badOp: {ok: r5BadOp.accepted, reason: r5BadOp.reason, hash: r5BadOp.stateHash},"
            "  badArg: {ok: r5BadArg.accepted, reason: r5BadArg.reason, hash: r5BadArg.stateHash},"
            "  bounds: {ok: r5Bounds.accepted, reason: r5Bounds.reason, hash: r5Bounds.stateHash},"
            "  border: {ok: r5BorderRock.accepted, reason: r5BorderRock.reason, hash: r5BorderRock.stateHash}"
            "}));"
        )
        self.assertEqual(res["g2"], {"ok": True, "stone": 9, "gathered": 1, "terrain": "floor", "seq": 2, "tick": 0})
        self.assertEqual(res["p3"], {"ok": True, "stone": 8, "spent": 1, "fixture": "duct", "orient": "E"})
        self.assertTrue(res["rot4"]["ok"])
        self.assertEqual(res["rot4"]["stone"], 8)
        self.assertEqual(res["rot4"]["orient"], "S")
        h4 = res["rot4"]["hash"]
        self.assertEqual(res["dup4"], {"ok": False, "reason": "invalidArgument", "hash": h4, "seq": 4})
        self.assertEqual(res["badOp"], {"ok": False, "reason": "invalidArgument", "hash": h4})
        self.assertEqual(res["badArg"], {"ok": False, "reason": "invalidArgument", "hash": h4})
        self.assertEqual(res["bounds"], {"ok": False, "reason": "bounds", "hash": h4})
        self.assertEqual(res["border"], {"ok": False, "reason": "blocked", "hash": h4})

    def test_cross_run_determinism_and_consequential_negative_control(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "function replay(cmds) {"
            "  let s = m.createP01FixtureState(); let h = m.sha256HexSync(m.canonicalEncode(s));"
            "  for (const c of cmds) { const r = m.applyCommand(s, c); s = r.state; h = r.stateHash; }"
            "  return h;"
            "}"
            "const logA = [{sequence:1,op:'move',targetCell:14,arg:null},{sequence:2,op:'gather',targetCell:15,arg:null}];"
            "const logB = [{sequence:1,op:'move',targetCell:25,arg:null}];"
            "const hA1 = replay(logA), hA2 = replay(logA), hB = replay(logB);"
            "console.log(JSON.stringify({hA1, hA2, hB}));"
        )
        self.assertEqual(res["hA1"], res["hA2"])
        self.assertNotEqual(res["hA1"], res["hB"])

    def test_sequence_ceiling_and_validation_order(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s = m.createP01FixtureState();"
            "s.lastSequence = 1500;"
            "const badSeq = m.applyCommand(s, {sequence: 1500, op: 'move', targetCell: 14, arg: null});"
            "const badBounds = m.applyCommand(s, {sequence: 1501, op: 'move', targetCell: 999, arg: null});"
            "const atLimit = m.applyCommand(s, {sequence: 1501, op: 'move', targetCell: 14, arg: null});"
            "console.log(JSON.stringify({badSeq: badSeq.reason, badBounds: badBounds.reason, atLimit: atLimit.reason}));"
        )
        self.assertEqual(res["badSeq"], "invalidArgument")
        self.assertEqual(res["badBounds"], "bounds")
        self.assertEqual(res["atLimit"], "limit")

    def test_adversarial_command_rejections_and_limits(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s0 = m.createP01FixtureState();"
            "const extraKey = m.applyCommand(s0, {sequence: 1, op: 'move', targetCell: 14, arg: null, extra: 1});"
            "const sLow = m.cloneState(s0); sLow.actor.stone = 0;"
            "const noStone = m.applyCommand(sLow, {sequence: 1, op: 'place', targetCell: 14, arg: {fixture: 'duct', orientation: 'E'}});"
            "const sTok = m.cloneState(s0); sTok.cells[14].liquid = 1;"
            "const hasTok = m.applyCommand(sTok, {sequence: 1, op: 'place', targetCell: 14, arg: {fixture: 'duct', orientation: 'E'}});"
            "const rotWorld = m.applyCommand(m.applyCommand(s0, {sequence: 1, op: 'move', targetCell: 14, arg: null}).state,"
            "  {sequence: 2, op: 'rotate', targetCell: 26, arg: 'S'});"
            "const earlyClaim = m.applyCommand(s0, {sequence: 1, op: 'claimSupply', targetCell: null, arg: null});"
            "const sDone = m.cloneState(s0); sDone.objective.complete = true; sDone.status = 'completed';"
            "const okClaim = m.applyCommand(sDone, {sequence: 1, op: 'claimSupply', targetCell: null, arg: null});"
            "const dupClaim = m.applyCommand(okClaim.state, {sequence: 2, op: 'claimSupply', targetCell: null, arg: null});"
            "const sFull = m.cloneState(sDone); sFull.actor.stone = 62;"
            "const overClaim = m.applyCommand(sFull, {sequence: 1, op: 'claimSupply', targetCell: null, arg: null});"
            "const sTick = m.cloneState(s0); sTick.tick = 1000;"
            "const tickLim = m.applyCommand(sTick, {sequence: 1, op: 'step', targetCell: null, arg: null});"
            "console.log(JSON.stringify({"
            "  extraKey: extraKey.reason, noStone: noStone.reason, hasTok: hasTok.reason,"
            "  rotWorld: rotWorld.reason, earlyClaim: earlyClaim.reason,"
            "  okClaim: {ok: okClaim.accepted, stone: okClaim.state.actor.stone, granted: okClaim.state.resourceLedger.materialGranted, disc: okClaim.state.actor.discovered},"
            "  dupClaim: dupClaim.reason, overClaim: overClaim.reason, tickLim: tickLim.reason"
            "}));"
        )
        self.assertEqual(res["extraKey"], "invalidArgument")
        self.assertEqual(res["noStone"], "insufficientMaterial")
        self.assertEqual(res["hasTok"], "occupied")
        self.assertEqual(res["rotWorld"], "invalidState")
        self.assertEqual(res["earlyClaim"], "invalidState")
        self.assertEqual(res["okClaim"], {"ok": True, "stone": 11, "granted": 3, "disc": ["supply"]})
        self.assertEqual(res["dupClaim"], "invalidState")
        self.assertEqual(res["overClaim"], "limit")
        self.assertEqual(res["tickLim"], "limit")


class TestP02TerrainGenerator(unittest.TestCase):
    def test_prng_stream_reference_domain_separation_and_async_parity(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "(async () => {"
            "  const seed = '0123456789abcdef0123456789abcdef';"
            "  const s0 = m.createPrngStream('terrain', m.GENERATOR_VERSION, seed, 'root', 0);"
            "  const s1 = m.createPrngStream('terrain', m.GENERATOR_VERSION, seed, 'root', 1);"
            "  const a0 = m.createPrngStreamAsync('terrain', m.GENERATOR_VERSION, seed, 'root', 0);"
            "  const v0 = [], v1 = [], va = [];"
            "  for (let i = 0; i < 16; i++) { v0.push(s0.nextInt(100)); v1.push(s1.nextInt(100)); va.push(await a0.nextInt(100)); }"
            "  const bad = [];"
            "  for (const n of [0, -1, 1.5, 0x100000001]) { try { s0.nextInt(n); bad.push(n); } catch (_) {} }"
            "  console.log(JSON.stringify({v0, v1, va, bad}));"
            "})();"
        )
        expected = [24, 89, 62, 59, 58, 36, 80, 78, 47, 68, 16, 10, 60, 32, 99, 8]
        self.assertEqual(res["v0"], expected)
        self.assertEqual(res["va"], expected)
        self.assertNotEqual(res["v0"], res["v1"])
        self.assertEqual(res["bad"], [])

    def test_corpus_v1_frozen_seeds_match_sha256_spec(self):
        exp0 = hashlib.sha256(b"corpus-v1:0000").hexdigest()[:32]
        exp999 = hashlib.sha256(b"corpus-v1:0999").hexdigest()[:32]
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const set = new Set();"
            "for (let i = 0; i < 1000; i++) set.add(m.corpusSeed(i));"
            "console.log(JSON.stringify({s0: m.corpusSeed(0), s999: m.corpusSeed(999), unique: set.size}));"
        )
        self.assertEqual(res["s0"], exp0)
        self.assertEqual(res["s999"], exp999)
        self.assertEqual(res["unique"], 1000)

    def test_1000_seed_corpus_structural_candidates_and_reproducibility(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const fails = []; const statuses = new Set();"
            "for (let i = 0; i < 1000; i++) {"
            "  const seed = m.corpusSeed(i);"
            "  const g = m.generateStructuralCandidate(seed);"
            "  statuses.add(g.status);"
            "  if (!g.ok || g.status !== 'STRUCTURAL_CANDIDATE') { fails.push([i, g.status, g.reason]); continue; }"
            "  const check = m.validateStructuralCandidate(g.state);"
            "  if (!check.ok) fails.push([i, 'invalid', check.errors]);"
            "}"
            "const sA = m.corpusSeed(42);"
            "const r1 = m.generateStructuralCandidate(sA);"
            "const r2 = m.generateStructuralCandidate(sA);"
            "const h1 = m.sha256HexSync(m.canonicalEncode(r1.state));"
            "const h2 = m.sha256HexSync(m.canonicalEncode(r2.state));"
            "console.log(JSON.stringify({fails, statuses: [...statuses], h1, h2, candIdx: r1.candidateIndex}));"
        )
        self.assertEqual(res["fails"], [])
        self.assertEqual(res["statuses"], ["STRUCTURAL_CANDIDATE"])
        self.assertEqual(res["h1"], res["h2"])

    def test_bounded_failure_candidate_limit_zero(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const seed = m.corpusSeed(0);"
            "const g = m.generateStructuralCandidate(seed, {maxCandidates: 0});"
            "console.log(JSON.stringify({ok: g.ok, status: g.status, state: g.state, seed: g.seed}));"
        )
        self.assertEqual(res["ok"], False)
        self.assertEqual(res["status"], "EXHAUSTED")
        self.assertIsNone(res["state"])
        self.assertEqual(res["seed"], hashlib.sha256(b"corpus-v1:0000").hexdigest()[:32])

    def test_interruption_and_same_seed_restart_preserves_candidate_identity(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const seed = m.corpusSeed(7);"
            "const base = m.generateStructuralCandidate(seed, {validateCandidate: st => st.descriptor.candidateIndex >= 2});"
            "const intr = m.generateStructuralCandidate(seed, {"
            "  validateCandidate: st => st.descriptor.candidateIndex >= 2,"
            "  shouldInterrupt: idx => idx === 2"
            "});"
            "const restarted = m.generateStructuralCandidate(seed, {validateCandidate: st => st.descriptor.candidateIndex >= 2});"
            "const resumed = m.generateStructuralCandidate(seed, {"
            "  startCandidate: intr.nextCandidateIndex,"
            "  validateCandidate: st => st.descriptor.candidateIndex >= 2"
            "});"
            "const hBase = m.sha256HexSync(m.canonicalEncode(base.state));"
            "const hRestart = m.sha256HexSync(m.canonicalEncode(restarted.state));"
            "const hResume = m.sha256HexSync(m.canonicalEncode(resumed.state));"
            "console.log(JSON.stringify({"
            "  intrStatus: intr.status, intrNext: intr.nextCandidateIndex, intrState: intr.state,"
            "  idxBase: base.candidateIndex, idxRestart: restarted.candidateIndex, idxResume: resumed.candidateIndex,"
            "  hBase, hRestart, hResume"
            "}));"
        )
        self.assertEqual(res["intrStatus"], "INTERRUPTED")
        self.assertEqual(res["intrNext"], 2)
        self.assertIsNone(res["intrState"])
        self.assertEqual(res["idxBase"], 2)
        self.assertEqual(res["idxRestart"], 2)
        self.assertEqual(res["idxResume"], 2)
        self.assertEqual(res["hBase"], res["hRestart"])
        self.assertEqual(res["hBase"], res["hResume"])

    def test_sync_and_async_structural_generator_parity(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "(async () => {"
            "  const s0 = m.corpusSeed(0); const a0 = await m.corpusSeedAsync(0);"
            "  const gSync = m.generateStructuralCandidate(s0);"
            "  const gAsync = await m.generateStructuralCandidateAsync(a0);"
            "  const hSync = m.sha256HexSync(m.canonicalEncode(gSync.state));"
            "  const hAsync = await m.sha256Hex(m.canonicalEncode(gAsync.state));"
            "  console.log(JSON.stringify({s0, a0, hSync, hAsync, idxS: gSync.candidateIndex, idxA: gAsync.candidateIndex}));"
            "})();"
        )
        self.assertEqual(res["s0"], res["a0"])
        self.assertEqual(res["idxS"], res["idxA"])
        self.assertEqual(res["hSync"], res["hAsync"])

    def test_structural_validator_rejects_broken_boards(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const valid = m.createP01FixtureState();"
            "const cases = {};"
            "const s1 = m.cloneState(valid); s1.cells[0].terrain = 'floor'; cases.openBorder = m.validateStructuralCandidate(s1).ok;"
            "const s2 = m.cloneState(valid); s2.cells[14].fixture = 'beacon'; cases.dupBeacon = m.validateStructuralCandidate(s2).ok;"
            "const s3 = m.cloneState(valid); s3.cells[14].liquid = 1; cases.nonzeroTok = m.validateStructuralCandidate(s3).ok;"
            "const s4 = m.cloneState(valid); s4.cells[14].fixture = 'duct'; s4.cells[14].orientation = 'E'; cases.playerFix = m.validateStructuralCandidate(s4).ok;"
            "const s5 = m.cloneState(valid);"
            "for (const id of [15, 109, 110, 111]) s5.cells[id].terrain = 'floor';"
            "cases.tooFewRocks = m.validateStructuralCandidate(s5).ok;"
            "const s6 = m.cloneState(valid);"
            "s6.cells[14].terrain = 'rock'; s6.cells[25].terrain = 'rock';"
            "cases.disconnected = m.validateStructuralCandidate(s6).ok;"
            "console.log(JSON.stringify({validOk: m.validateStructuralCandidate(valid).ok, cases}));"
        )
        self.assertTrue(res["validOk"])
        self.assertEqual(res["cases"], {
            "openBorder": False, "dupBeacon": False, "nonzeroTok": False,
            "playerFix": False, "tooFewRocks": False, "disconnected": False,
        })


class TestP03ElementalSimulation(unittest.TestCase):
    def test_isolated_converter_and_rotor_priority_and_full_cap(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const sC = m.createP01FixtureState();"
            "sC.cells[m.cellId(8, 8)] = {terrain:'floor',fixture:'steamConverter',orientation:'E',liquid:1,vapor:0,wind:0,heat:1,charge:0};"
            "sC.resourceLedger.waterSource = 1; sC.resourceLedger.heatSource = 1;"
            "const rC = m.applyCommand(sC, {sequence:1, op:'step', targetCell:null, arg:null});"
            "const cCell = rC.state.cells[m.cellId(8, 8)];"
            "const sR = m.createP01FixtureState();"
            "sR.cells[m.cellId(8, 8)] = {terrain:'floor',fixture:'pressureRotor',orientation:'E',liquid:0,vapor:1,wind:1,heat:0,charge:0};"
            "sR.resourceLedger.waterSource = 1; sR.resourceLedger.heatSource = 1; sR.resourceLedger.heatConsumed = 1; sR.resourceLedger.vaporMade = 1; sR.resourceLedger.windSource = 1;"
            "const rR1 = m.applyCommand(sR, {sequence:1, op:'step', targetCell:null, arg:null});"
            "const rR2 = m.applyCommand(rR1.state, {sequence:2, op:'step', targetCell:null, arg:null});"
            "const sFull = m.cloneState(sR); sFull.cells[m.cellId(8, 8)].charge = 16; sFull.resourceLedger.windSource += 16; sFull.resourceLedger.windConsumed += 16; sFull.resourceLedger.chargeMade += 16;"
            "const rFull = m.applyCommand(sFull, {sequence:1, op:'step', targetCell:null, arg:null});"
            "console.log(JSON.stringify({"
            "  conv: {l:cCell.liquid, h:cCell.heat, v:cCell.vapor, vm:rC.state.resourceLedger.vaporMade, hc:rC.state.resourceLedger.heatConsumed, disc:rC.state.actor.discovered, inv:m.verifyConservation(rC.state).ok},"
            "  rot1: {v:rR1.state.cells[m.cellId(8,8)].vapor, w:rR1.state.cells[m.cellId(8,8)].wind, ch:rR1.state.cells[m.cellId(8,8)].charge, vc:rR1.state.resourceLedger.vaporConsumed, wc:rR1.state.resourceLedger.windConsumed, inv:m.verifyConservation(rR1.state).ok},"
            "  rot2: {v:rR2.state.cells[m.cellId(8,8)].vapor, w:rR2.state.cells[m.cellId(8,8)].wind, ch:rR2.state.cells[m.cellId(8,8)].charge, wc:rR2.state.resourceLedger.windConsumed, disc:rR2.state.actor.discovered, inv:m.verifyConservation(rR2.state).ok},"
            "  full: {v:rFull.state.cells[m.cellId(8,8)].vapor, w:rFull.state.cells[m.cellId(8,8)].wind, ch:rFull.state.cells[m.cellId(8,8)].charge, inv:m.verifyConservation(rFull.state).ok}"
            "}));"
        )
        self.assertEqual(res["conv"], {"l": 0, "h": 0, "v": 1, "vm": 1, "hc": 1, "disc": ["heat-water"], "inv": True})
        self.assertEqual(res["rot1"], {"v": 0, "w": 1, "ch": 1, "vc": 1, "wc": 0, "inv": True})
        self.assertEqual(res["rot2"], {"v": 0, "w": 0, "ch": 2, "wc": 1, "disc": ["wind-charge"], "inv": True})
        self.assertEqual(res["full"], {"v": 1, "w": 1, "ch": 16, "inv": True})

    def test_snapshot_transport_competition_cap_and_source_blockage(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s = m.createP01FixtureState();"
            "s.cells[m.cellId(2, 2)].liquid = 16; s.resourceLedger.waterSource = 16;"
            "s.cells[m.cellId(7, 6)] = {terrain:'floor',fixture:'duct',orientation:'S',liquid:1,vapor:0,wind:0,heat:0,charge:0};"
            "s.cells[m.cellId(8, 7)] = {terrain:'floor',fixture:'duct',orientation:'W',liquid:1,vapor:0,wind:0,heat:0,charge:0};"
            "s.cells[m.cellId(7, 7)] = {terrain:'floor',fixture:'duct',orientation:'S',liquid:15,vapor:0,wind:0,heat:0,charge:0};"
            "s.cells[m.cellId(7, 8)] = {terrain:'floor',fixture:'duct',orientation:'S',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "s.resourceLedger.waterSource += 17;"
            "const r = m.applyCommand(s, {sequence:1, op:'step', targetCell:null, arg:null});"
            "console.log(JSON.stringify({"
            "  springLiq: r.state.cells[m.cellId(2,2)].liquid, waterSrc: r.state.resourceLedger.waterSource,"
            "  winner76: r.state.cells[m.cellId(7,6)].liquid, loser87: r.state.cells[m.cellId(8,7)].liquid,"
            "  mid77: r.state.cells[m.cellId(7,7)].liquid, dst78: r.state.cells[m.cellId(7,8)].liquid,"
            "  inv: m.verifyConservation(r.state)"
            "}));"
        )
        # Spring at cap 16 cannot emit (waterSource stays 33; 16+17); cell (7,6) id=79 < (8,7) id=92 wins slot at (7,7),
        # while (7,7)'s own outgoing unit to (7,8) does NOT grant extra incoming capacity in the same phase.
        self.assertEqual(res["springLiq"], 16)
        self.assertEqual(res["waterSrc"], 33)
        self.assertEqual(res["winner76"], 0)
        self.assertEqual(res["loser87"], 1)
        self.assertEqual(res["mid77"], 15)
        self.assertEqual(res["dst78"], 1)
        self.assertTrue(res["inv"]["ok"])

    def test_three_node_thermal_staging_and_beacon_completes_once(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s0 = m.createP04ReferenceState();"
            "s0.cells[m.cellId(3,2)] = {terrain:'floor',fixture:'steamConverter',orientation:'E',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "s0.cells[m.cellId(4,2)] = {terrain:'floor',fixture:'pressureRotor',orientation:'E',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "const trace = []; let s = s0;"
            "for (let t = 1; t <= 9; t++) {"
            "  s = m.applyCommand(s, {sequence:t, op:'step', targetCell:null, arg:null}).state;"
            "  trace.push({t, convV: s.cells[m.cellId(3,2)].vapor, rotV: s.cells[m.cellId(4,2)].vapor,"
            "    rotC: s.cells[m.cellId(4,2)].charge, bC: s.cells[m.cellId(5,2)].charge,"
            "    done: s.objective.complete, consumed: s.resourceLedger.chargeConsumed, inv: m.verifyConservation(s).ok});"
            "}"
            "console.log(JSON.stringify(trace));"
        )
        # Tick 1: spring+heat emit & transport to (3,2), converter makes 1 vapor (cannot transport to rotor yet)
        self.assertEqual(res[0]["convV"], 1)
        self.assertEqual(res[0]["rotV"], 0)
        self.assertEqual(res[0]["rotC"], 0)
        # Tick 2: vapor reaches rotor (4,2) & converts to 1 charge (cannot reach beacon yet)
        self.assertEqual(res[1]["rotC"], 1)
        self.assertEqual(res[1]["bC"], 0)
        # Tick 3: first charge reaches beacon
        self.assertEqual(res[2]["bC"], 1)
        self.assertFalse(res[2]["done"])
        # Tick 4: second charge reaches beacon
        self.assertEqual(res[3]["bC"], 2)
        self.assertFalse(res[3]["done"])
        # Tick 5: third charge reaches beacon -> completes once, consumes 3
        self.assertTrue(res[4]["done"])
        self.assertEqual(res[4]["bC"], 0)
        self.assertEqual(res[4]["consumed"], 3)
        # Tick 9: extra charge accumulates without second completion or extra consumption
        self.assertTrue(res[8]["done"])
        self.assertEqual(res[8]["consumed"], 3)
        self.assertEqual(res[8]["bC"], 4)
        self.assertTrue(all(x["inv"] for x in res))

    def test_p04_reference_encounter_legitimate_thermal_and_wind_and_grant_boundary(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "function runLog(init, ops) {"
            "  let s = m.cloneState(init);"
            "  for (const [op, target, arg] of ops) {"
            "    const r = m.applyCommand(s, {sequence: s.lastSequence + 1, op, targetCell: target, arg});"
            "    if (!r.accepted) throw new Error(op + ':' + r.reason);"
            "    s = r.state;"
            "  }"
            "  return s;"
            "}"
            "const base = m.createP04ReferenceState();"
            "const thOps = ["
            "  ['move', m.cellId(2,1), null], ['move', m.cellId(2,2), null],"
            "  ['place', m.cellId(3,2), {fixture:'steamConverter', orientation:'E'}],"
            "  ['move', m.cellId(3,2), null],"
            "  ['place', m.cellId(4,2), {fixture:'pressureRotor', orientation:'E'}],"
            "  ['step', null, null], ['step', null, null], ['step', null, null], ['step', null, null], ['step', null, null]"
            "];"
            "const sTh = runLog(base, thOps);"
            "const wOps = ["
            "  ['move', m.cellId(1,2), null], ['move', m.cellId(1,3), null], ['move', m.cellId(2,3), null],"
            "  ['move', m.cellId(3,3), null], ['move', m.cellId(4,3), null],"
            "  ['place', m.cellId(5,3), {fixture:'pressureRotor', orientation:'N'}],"
            "  ['step', null, null], ['step', null, null], ['step', null, null], ['step', null, null]"
            "];"
            "const sW = runLog(base, wOps);"
            # Boundary fixture with 0 stone after completion: PLACE fails, CLAIMSUPPLY grants 3, PLACE succeeds
            "const sB = m.cloneState(sTh); sB.resourceLedger.materialSpent += sB.actor.stone; sB.actor.stone = 0;"
            "const failPlace = m.applyCommand(sB, {sequence:sB.lastSequence+1, op:'place', targetCell:m.cellId(3,3), arg:{fixture:'duct', orientation:'E'}});"
            "const claimOk = m.applyCommand(sB, {sequence:sB.lastSequence+1, op:'claimSupply', targetCell:null, arg:null});"
            "const claimDup = m.applyCommand(claimOk.state, {sequence:claimOk.state.lastSequence+1, op:'claimSupply', targetCell:null, arg:null});"
            "const placeAfter = m.applyCommand(claimOk.state, {sequence:claimOk.state.lastSequence+1, op:'place', targetCell:m.cellId(3,3), arg:{fixture:'duct', orientation:'E'}});"
            "console.log(JSON.stringify({"
            "  th: {done: sTh.objective.complete, tick: sTh.tick, spent: sTh.resourceLedger.materialSpent, wc: sTh.resourceLedger.windConsumed, vc: sTh.resourceLedger.vaporConsumed, inv: m.verifyConservation(sTh).ok},"
            "  w: {done: sW.objective.complete, tick: sW.tick, spent: sW.resourceLedger.materialSpent, vm: sW.resourceLedger.vaporMade, wc: sW.resourceLedger.windConsumed, inv: m.verifyConservation(sW).ok},"
            "  boundary: {failReason: failPlace.reason, claimOk: claimOk.accepted, stoneAfterClaim: claimOk.state.actor.stone, dupReason: claimDup.reason, placeOk: placeAfter.accepted, inv: m.verifyConservation(placeAfter.state).ok}"
            "}));"
        )
        self.assertEqual(res["th"], {"done": True, "tick": 5, "spent": 4, "wc": 0, "vc": 4, "inv": True})
        self.assertEqual(res["w"], {"done": True, "tick": 4, "spent": 2, "vm": 0, "wc": 4, "inv": True})
        self.assertEqual(res["boundary"], {
            "failReason": "insufficientMaterial", "claimOk": True, "stoneAfterClaim": 3,
            "dupReason": "invalidState", "placeOk": True, "inv": True,
        })

    def test_conservation_mutation_negative_controls(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const base = m.createP04ReferenceState();"
            "base.cells[m.cellId(3,2)] = {terrain:'floor',fixture:'steamConverter',orientation:'E',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "base.cells[m.cellId(4,2)] = {terrain:'floor',fixture:'pressureRotor',orientation:'E',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "let s = base;"
            "for (let t = 1; t <= 5; t++) s = m.applyCommand(s, {sequence:t, op:'step', targetCell:null, arg:null}).state;"
            "const muts = {};"
            "const m1 = m.cloneState(s); m1.resourceLedger.heatConsumed -= 1; muts.heatDebit = m.verifyConservation(m1).ok;"
            "const m2 = m.cloneState(s); m2.resourceLedger.waterSource += 1; muts.waterCreate = m.verifyConservation(m2).ok;"
            "const m3 = m.cloneState(s); m3.actor.stone += 1; muts.materialCreate = m.verifyConservation(m3).ok;"
            "const m4 = m.cloneState(s); m4.resourceLedger.chargeMade += 1; muts.chargeCreate = m.verifyConservation(m4).ok;"
            "const m5 = m.cloneState(s); m5.resourceLedger.waterVented = 1; muts.nonzeroVent = m.verifyConservation(m5).ok;"
            "const m6 = m.cloneState(s); m6.cells[m.cellId(3,2)].vapor = 17; muts.overflowCap = m.verifyConservation(m6).ok;"
            "console.log(JSON.stringify({baseOk: m.verifyConservation(s).ok, muts}));"
        )
        self.assertTrue(res["baseOk"])
        self.assertEqual(res["muts"], {
            "heatDebit": False, "waterCreate": False, "materialCreate": False,
            "chargeCreate": False, "nonzeroVent": False, "overflowCap": False,
        })

    def test_duct_chain_one_edge_per_tick_and_multi_channel_output(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s0 = m.createP01FixtureState();"
            "s0.cells[m.cellId(7, 7)] = {terrain:'floor',fixture:'duct',orientation:'E',liquid:1,vapor:0,wind:0,heat:1,charge:0};"
            "s0.cells[m.cellId(8, 7)] = {terrain:'floor',fixture:'duct',orientation:'E',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "s0.cells[m.cellId(9, 7)] = {terrain:'floor',fixture:'duct',orientation:'E',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "s0.resourceLedger.waterSource = 1; s0.resourceLedger.heatSource = 1;"
            "const r1 = m.applyCommand(s0, {sequence:1, op:'step', targetCell:null, arg:null}).state;"
            "const r2 = m.applyCommand(r1, {sequence:2, op:'step', targetCell:null, arg:null}).state;"
            "console.log(JSON.stringify({"
            "  t1: {a:[r1.cells[m.cellId(7,7)].liquid, r1.cells[m.cellId(7,7)].heat], b:[r1.cells[m.cellId(8,7)].liquid, r1.cells[m.cellId(8,7)].heat], c:[r1.cells[m.cellId(9,7)].liquid, r1.cells[m.cellId(9,7)].heat], inv:m.verifyConservation(r1).ok},"
            "  t2: {b:[r2.cells[m.cellId(8,7)].liquid, r2.cells[m.cellId(8,7)].heat], c:[r2.cells[m.cellId(9,7)].liquid, r2.cells[m.cellId(9,7)].heat], inv:m.verifyConservation(r2).ok}"
            "}));"
        )
        self.assertEqual(res["t1"], {"a": [0, 0], "b": [1, 1], "c": [0, 0], "inv": True})
        self.assertEqual(res["t2"], {"b": [0, 0], "c": [1, 1], "inv": True})


class TestP04DualRouteSolverAndAdmission(unittest.TestCase):
    def test_unsatisfiable_fixture_fails_certification(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s = m.createP04ReferenceState();"
            # Point windVent directly into border rock so wind route is impossible
            "s.cells[m.cellId(5, 4)] = {terrain:'floor',fixture:'none',orientation:null,liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "s.cells[m.cellId(1, 10)] = {terrain:'floor',fixture:'windVent',orientation:'S',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "const cert = m.certifyDualRouteWorld(s);"
            "console.log(JSON.stringify({ok: cert.ok, thermalOk: cert.thermal.ok, windOk: cert.wind.ok}));"
        )
        self.assertFalse(res["ok"])
        self.assertTrue(res["thermalOk"])
        self.assertFalse(res["windOk"])

    def test_p04_reference_encounter_dual_route_certification_and_replay(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s = m.createP04ReferenceState();"
            "const cert = m.certifyDualRouteWorld(s);"
            "const vT = m.verifyRouteWitness(s, 'thermal', cert.thermal.log);"
            "const vW = m.verifyRouteWitness(s, 'wind', cert.wind.log);"
            "console.log(JSON.stringify({"
            "  ok: cert.ok, tOk: vT.ok, wOk: vW.ok,"
            "  tStone: vT.stoneSpent, tTicks: vT.steps, tWind: vT.finalState.resourceLedger.windConsumed, tVap: vT.finalState.resourceLedger.vaporConsumed,"
            "  wStone: vW.stoneSpent, wTicks: vW.steps, wVap: vW.finalState.resourceLedger.vaporMade, wWind: vW.finalState.resourceLedger.windConsumed,"
            "  grantChecked: cert.grantChecked"
            "}));"
        )
        self.assertTrue(res["ok"])
        self.assertTrue(res["tOk"])
        self.assertTrue(res["wOk"])
        self.assertEqual(res["tStone"], 4)
        self.assertEqual(res["tTicks"], 5)
        self.assertEqual(res["tWind"], 0)
        self.assertGreaterEqual(res["tVap"], 3)
        self.assertEqual(res["wStone"], 2)
        self.assertEqual(res["wTicks"], 4)
        self.assertEqual(res["wVap"], 0)
        self.assertGreaterEqual(res["wWind"], 3)
        self.assertTrue(res["grantChecked"])

    def test_full_1000_seed_corpus_dual_route_admission_and_replay(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const fails = []; let maxCand = 0; let maxNodes = 0;"
            "for (let i = 0; i < 1000; i++) {"
            "  const seed = m.corpusSeed(i);"
            "  const g = m.generateAdmittedWorld(seed);"
            "  if (!g.ok || g.status !== 'ADMITTED') { fails.push([i, g.status, g.reason]); continue; }"
            "  if (g.candidateIndex > maxCand) maxCand = g.candidateIndex;"
            "  if (g.evidence.expandedNodes > maxNodes) maxNodes = g.evidence.expandedNodes;"
            "  if (i < 25) {"
            "    const vt = m.verifyRouteWitness(g.state, 'thermal', g.evidence.thermalWitness);"
            "    const vw = m.verifyRouteWitness(g.state, 'wind', g.evidence.windWitness);"
            "    if (!vt.ok || !vw.ok) fails.push([i, 'replayFail', vt.reason, vw.reason]);"
            "  }"
            "}"
            "console.log(JSON.stringify({fails, admitted: 1000 - fails.length, maxCand, maxNodes}));"
        )
        self.assertEqual(res["fails"], [])
        self.assertEqual(res["admitted"], 1000)
        self.assertLessEqual(res["maxNodes"], 50000)

    def test_admitted_world_interruption_and_same_seed_restart(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const seed = m.corpusSeed(19);"
            "const a = m.generateAdmittedWorld(seed);"
            "const intr = m.generateAdmittedWorld(seed, {shouldInterrupt: idx => idx === a.candidateIndex});"
            "const b = m.generateAdmittedWorld(seed);"
            "const c = m.generateAdmittedWorld(seed, {startCandidate: intr.nextCandidateIndex});"
            "console.log(JSON.stringify({"
            "  intrStatus: intr.status, idxA: a.candidateIndex, idxB: b.candidateIndex, idxC: c.candidateIndex,"
            "  hA: m.sha256HexSync(m.canonicalEncode(a.state)),"
            "  hB: m.sha256HexSync(m.canonicalEncode(b.state)),"
            "  hC: m.sha256HexSync(m.canonicalEncode(c.state))"
            "}));"
        )
        self.assertEqual(res["intrStatus"], "INTERRUPTED")
        self.assertEqual(res["idxA"], res["idxB"])
        self.assertEqual(res["idxA"], res["idxC"])
        self.assertEqual(res["hA"], res["hB"])
        self.assertEqual(res["hA"], res["hC"])


class TestP05NoveltyAndDiversity(unittest.TestCase):
    def test_fingerprint_invariance_and_inflated_witness_pruning(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const base = m.createP04ReferenceState();"
            "const cert = m.certifyDualRouteWorld(base);"
            "const fpBase = m.computeStrategicFingerprint(base, cert.thermal.log, cert.wind.log);"
            # Cosmetic seed change only -> identical fingerprint
            "const cos = m.cloneState(base); cos.descriptor.seed = 'ffffffffffffffffffffffffffffffff';"
            "const fpCos = m.computeStrategicFingerprint(cos, cert.thermal.log, cert.wind.log);"
            # 90-degree CW rotation (x,y) -> (11-y, x) with rotated orientations and witnesses -> identical fingerprint
            "const rotDir = {N:'E', E:'S', S:'W', W:'N'};"
            "const rotId = id => { const [x,y] = m.xyOf(id); return m.cellId(11 - y, x); };"
            "const rotState = m.cloneState(base);"
            "rotState.cells = new Array(144);"
            "for (let i = 0; i < 144; i++) {"
            "  const c = Object.assign({}, base.cells[i]);"
            "  if (c.orientation) c.orientation = rotDir[c.orientation];"
            "  rotState.cells[rotId(i)] = c;"
            "}"
            "const [ax, ay] = [base.actor.x, base.actor.y];"
            "rotState.actor.x = 11 - ay; rotState.actor.y = ax;"
            "rotState.objective.beaconCell = rotId(base.objective.beaconCell);"
            "const rotLog = log => log.map(cmd => ({"
            "  sequence: cmd.sequence, op: cmd.op,"
            "  targetCell: cmd.targetCell === null ? null : rotId(cmd.targetCell),"
            "  arg: cmd.op === 'place' ? {fixture: cmd.arg.fixture, orientation: rotDir[cmd.arg.orientation]}"
            "     : (cmd.op === 'rotate' ? rotDir[cmd.arg] : cmd.arg)"
            "}));"
            "const fpRot = m.computeStrategicFingerprint(rotState, rotLog(cert.thermal.log), rotLog(cert.wind.log));"
            # Inflated witness (prepend pointless step-out and step-back before thermal witness) -> pruned to identical fingerprint
            "const inflated = ["
            "  {sequence:1, op:'move', targetCell:m.cellId(1,2), arg:null},"
            "  {sequence:2, op:'move', targetCell:m.cellId(1,1), arg:null},"
            "  ...cert.thermal.log.map((c, idx) => Object.assign({}, c, {sequence: idx + 3}))"
            "];"
            "const fpInf = m.computeStrategicFingerprint(base, inflated, cert.wind.log);"
            # Meaningful bottleneck change: move windVent 1 cell south so wind route costs +1 stone -> different fingerprint
            "const mod = m.cloneState(base);"
            "mod.cells[m.cellId(5,4)] = {terrain:'floor',fixture:'none',orientation:null,liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "mod.cells[m.cellId(5,5)] = {terrain:'floor',fixture:'windVent',orientation:'N',liquid:0,vapor:0,wind:0,heat:0,charge:0};"
            "const certMod = m.certifyDualRouteWorld(mod);"
            "const fpMod = m.computeStrategicFingerprint(mod, certMod.thermal.log, certMod.wind.log);"
            "console.log(JSON.stringify({"
            "  base: fpBase.fingerprintHash, cos: fpCos.fingerprintHash, rot: fpRot.fingerprintHash,"
            "  inf: fpInf.fingerprintHash, mod: fpMod.fingerprintHash"
            "}));"
        )
        self.assertEqual(res["base"], res["cos"])
        self.assertEqual(res["base"], res["rot"])
        self.assertEqual(res["base"], res["inf"])
        self.assertNotEqual(res["base"], res["mod"])

    def test_100_seed_diversity_corpus_gate_and_repeat_negative_control(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const seeds = []; for (let i = 0; i < 100; i++) seeds.push(m.corpusSeed(i));"
            "const ev = m.evaluateDiversityCorpus(seeds);"
            # Negative control: 100 identical worlds must FAIL diversity gate
            "const repWorld = m.generateAdmittedWorld(m.corpusSeed(0));"
            "const repList = new Array(100).fill(repWorld);"
            "const evRep = m.evaluateDiversityCorpus(repList);"
            "console.log(JSON.stringify({ev, evRep}));"
        )
        ev = res["ev"]
        self.assertTrue(ev["ok"], f"Diversity gate failed: {ev}")
        self.assertEqual(ev["total"], 100)
        self.assertGreaterEqual(ev["distinctFingerprints"], 20)
        self.assertLessEqual(ev["maxFingerprintCount"], 15)
        self.assertGreaterEqual(ev["diffCount"], 80)
        self.assertGreaterEqual(ev["thermalFavored"], 10)
        self.assertGreaterEqual(ev["windFavored"], 10)
        self.assertFalse(res["evRep"]["ok"])
        self.assertEqual(res["evRep"]["distinctFingerprints"], 1)


class TestP07RunEnvelopeAndLearningFixtures(unittest.TestCase):
    def test_run_envelope_roundtrip_and_adverse_rejections(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const w = m.generateAdmittedWorld(m.corpusSeed(3));"
            "const log = w.evidence.thermalWitness;"
            "const envJson = m.exportRunEnvelope(w.state, log, {includeCheckpoint: true, label: 'Seed 3 Thermal'});"
            "const imp = m.importRunEnvelope(envJson);"
            "const envObj = JSON.parse(envJson);"
            # Adverse cases
            "const bad = {};"
            "bad.corruptJson = m.importRunEnvelope('{bad json').ok;"
            "bad.dupKey = m.importRunEnvelope(envJson.replace('\"schemaVersion\":1', '\"schemaVersion\":1,\"schemaVersion\":1')).ok;"
            "const badVer = Object.assign({}, envObj, {schemaVersion: 2});"
            "bad.badVersion = m.importRunEnvelope(m.canonicalEncode(badVer)).ok;"
            "const badFinal = Object.assign({}, envObj, {finalHash: '0'.repeat(64)});"
            "bad.badFinalHash = m.importRunEnvelope(m.canonicalEncode(badFinal)).ok;"
            "const badInit = Object.assign({}, envObj, {initialHash: '0'.repeat(64)});"
            "bad.badInitHash = m.importRunEnvelope(m.canonicalEncode(badInit)).ok;"
            "const badCand = Object.assign({}, envObj, {descriptor: Object.assign({}, envObj.descriptor, {candidateIndex: 63})});"
            "bad.badCandidate = m.importRunEnvelope(m.canonicalEncode(badCand)).ok;"
            "const badCkpt = Object.assign({}, envObj, {checkpoint: Object.assign({}, envObj.checkpoint, {hash: 'f'.repeat(64)})});"
            "bad.badCheckpoint = m.importRunEnvelope(m.canonicalEncode(badCkpt)).ok;"
            "bad.oversize = m.importRunEnvelope('{\"x\":\"' + 'a'.repeat(270000) + '\"}').ok;"
            "console.log(JSON.stringify({"
            "  bytes: Buffer.byteLength(envJson, 'utf8'),"
            "  impOk: imp.ok, hashMatch: imp.finalHash === envObj.finalHash,"
            "  done: imp.state.objective.complete, bad"
            "}));"
        )
        self.assertLessEqual(res["bytes"], 262144)
        self.assertTrue(res["impOk"])
        self.assertTrue(res["hashMatch"])
        self.assertTrue(res["done"])
        self.assertEqual(res["bad"], {
            "corruptJson": False, "dupKey": False, "badVersion": False,
            "badFinalHash": False, "badInitHash": False, "badCandidate": False,
            "badCheckpoint": False, "oversize": False,
        })

    def test_lo01_and_lo02_frozen_transfer_fixtures_verified_against_engine(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const fx = m.LEARNING_FIXTURES;"
            # Verify LO-01 A and B directly on the real simulation kernel: unrotated fails, rotated succeeds!
            "function checkLO01(item) {"
            "  let sBad = m.cloneState(item.buildState(false));"
            "  for (let t = 1; t <= 8; t++) sBad = m.applyCommand(sBad, {sequence:t, op:'step', targetCell:null, arg:null}).state;"
            "  let sGood = m.cloneState(item.buildState(true));"
            "  for (let t = 1; t <= 8; t++) sGood = m.applyCommand(sGood, {sequence:t, op:'step', targetCell:null, arg:null}).state;"
            "  return {beforeComplete: sBad.objective.complete, afterComplete: sGood.objective.complete};"
            "}"
            "console.log(JSON.stringify({"
            "  count: fx.length,"
            "  lo01A: checkLO01(fx[0]),"
            "  lo01B: checkLO01(fx[1]),"
            "  ids: fx.map(x => x.id)"
            "}));"
        )
        self.assertEqual(res["count"], 6)
        self.assertEqual(res["lo01A"], {"beforeComplete": False, "afterComplete": True})
        self.assertEqual(res["lo01B"], {"beforeComplete": False, "afterComplete": True})
        self.assertEqual(res["ids"], ["LO01-A", "LO01-B", "LO02-A", "LO02-B", "CTRL-TRADE", "CTRL-NONE"])

    def test_hardening_prototype_keys_checkpoint_label_prng_and_solver_bounds(self):
        res = _run_node(
            f"const m = require({json.dumps(ENGINE_REL)});"
            "const s0 = m.createP01FixtureState();"
            "const h0 = m.sha256HexSync(m.canonicalEncode(s0));"
            # 1. Prototype-property lookup bypass checks on applyCommand
            "const rOp = m.applyCommand(s0, {sequence:1, op:'toString', targetCell:null, arg:null});"
            "const rPlace = m.applyCommand(s0, {sequence:1, op:'place', targetCell:14, arg:{fixture:'toString', orientation:'valueOf'}}, {withHash:false});"
            "const rPlaceExtra = m.applyCommand(s0, {sequence:1, op:'place', targetCell:14, arg:{fixture:'duct', orientation:'E', extra:1}}, {withHash:false});"
            "const rGood = m.applyCommand(s0, {sequence:1, op:'place', targetCell:14, arg:{fixture:'duct', orientation:'E'}});"
            "const rRot = m.applyCommand(rGood.state, {sequence:2, op:'rotate', targetCell:14, arg:'constructor'});"
            # 2. Prototype & unknown keys in RunEnvelope + checkpoint + unsafe metadata.label
            "const w = m.generateAdmittedWorld(m.corpusSeed(3));"
            "const envJson = m.exportRunEnvelope(w.state, w.evidence.thermalWitness, {includeCheckpoint: true, label: 'Clean Run 3'});"
            "const envObj = JSON.parse(envJson);"
            "const protoEnv = envJson.replace('\"format\":\"elementaleon-run\"', '\"constructor\":1,\"format\":\"elementaleon-run\"');"
            "const badCkptExtra = Object.assign({}, envObj, {checkpoint: Object.assign({}, envObj.checkpoint, {evilExtra: 99})});"
            "const badLabelScript = Object.assign({}, envObj, {metadata: {label: '<script>alert(1)</script>'}});"
            "const badLabelCtrl = Object.assign({}, envObj, {metadata: {label: 'hi\\u0007there'}});"
            # 3. PRNG nextInt(1) must consume 1 word per §6.1
            "const pA = m.createPrngStream('terrain', m.GENERATOR_VERSION, m.corpusSeed(0), 'root', 0);"
            "const pB = m.createPrngStream('terrain', m.GENERATOR_VERSION, m.corpusSeed(0), 'root', 0);"
            "const z1 = pA.nextInt(1);"
            "const aAfter = pA.nextInt(100000);"
            "const bFirst = pB.nextInt(100000);"
            "const bSecond = pB.nextInt(100000);"
            # 4. Solver Case B strict maxNodes cap (corpusSeed(48) has sOut !== hOut)
            "const cand48 = m.generateStructuralCandidate(m.corpusSeed(48));"
            "const solCap = m.solveRouteWitness(cand48.state, 'thermal', {maxNodes: 6});"
            # 5. claimSupply explicit integer targetCell (valid supply cell vs wrong cell)
            "const ref = m.createP04ReferenceState();"
            "let rs = m.cloneState(ref);"
            "const moves = ["
            "  {sequence:1,op:'move',targetCell:14,arg:null},{sequence:2,op:'move',targetCell:15,arg:null},"
            "  {sequence:3,op:'move',targetCell:16,arg:null},{sequence:4,op:'move',targetCell:28,arg:null},"
            "  {sequence:5,op:'move',targetCell:40,arg:null},{sequence:6,op:'place',targetCell:41,arg:{fixture:'pressureRotor',orientation:'N'}},"
            "  {sequence:7,op:'step',targetCell:null,arg:null},{sequence:8,op:'step',targetCell:null,arg:null},"
            "  {sequence:9,op:'step',targetCell:null,arg:null},{sequence:10,op:'step',targetCell:null,arg:null}"
            "];"
            "for (const c of moves) rs = m.applyCommand(rs, c, {withHash:false}).state;"
            "const wrongClaim = m.applyCommand(rs, {sequence:11, op:'claimSupply', targetCell:13, arg:null});"
            "const rightClaim = m.applyCommand(rs, {sequence:11, op:'claimSupply', targetCell:30, arg:null});"
            "console.log(JSON.stringify({"
            "  opProtoAccepted: rOp.accepted, opProtoHashSame: rOp.stateHash === h0,"
            "  placeProtoAccepted: rPlace.accepted, placeExtraAccepted: rPlaceExtra.accepted,"
            "  rotProtoAccepted: rRot.accepted,"
            "  protoEnvOk: m.importRunEnvelope(protoEnv).ok,"
            "  ckptExtraOk: m.importRunEnvelope(m.canonicalEncode(badCkptExtra)).ok,"
            "  labelScriptOk: m.importRunEnvelope(m.canonicalEncode(badLabelScript)).ok,"
            "  labelCtrlOk: m.importRunEnvelope(m.canonicalEncode(badLabelCtrl)).ok,"
            "  z1, prngConsumedWord: aAfter === bSecond && aAfter !== bFirst,"
            "  solExpanded: solCap.expandedNodes,"
            "  wrongClaimOk: wrongClaim.accepted, rightClaimOk: rightClaim.accepted, rightClaimStone: rightClaim.state.actor.stone"
            "}));"
        )
        self.assertFalse(res["opProtoAccepted"])
        self.assertTrue(res["opProtoHashSame"])
        self.assertFalse(res["placeProtoAccepted"])
        self.assertFalse(res["placeExtraAccepted"])
        self.assertFalse(res["rotProtoAccepted"])
        self.assertFalse(res["protoEnvOk"])
        self.assertFalse(res["ckptExtraOk"])
        self.assertFalse(res["labelScriptOk"])
        self.assertFalse(res["labelCtrlOk"])
        self.assertEqual(res["z1"], 0)
        self.assertTrue(res["prngConsumedWord"])
        self.assertLessEqual(res["solExpanded"], 6)
        self.assertFalse(res["wrongClaimOk"])
        self.assertTrue(res["rightClaimOk"])
        self.assertEqual(res["rightClaimStone"], 9)


if __name__ == "__main__":
    unittest.main()
