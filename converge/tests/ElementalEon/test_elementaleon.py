"""ElementalEon P01 canonical state and command kernel tests (EE-01, EE-16)."""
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


if __name__ == "__main__":
    unittest.main()
