import json
import os
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MOD = os.path.join(REPO, "sources", "engine", "ENGN-WebRTC-Lobby.js")


def _run_node(code):
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, cwd=REPO)
    if r.returncode != 0:
        raise AssertionError(f"node failed ({r.returncode}): {r.stderr}")
    return json.loads(r.stdout.strip())


class TestAuctionLobby(unittest.TestCase):
    def test_sdp_fragment_round_trip(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-WebRTC-Lobby.js');"
            "const enc = m.encodeSdpFragment({type:'offer', sdp:'v=0\\r\\no=- 1 1 IN IP4 127.0.0.1\\r\\n'});"
            "const dec = m.decodeSdpFragment(enc);"
            "console.log(JSON.stringify({enc, dec}));"
        )
        self.assertEqual(res["dec"]["type"], "offer")
        self.assertIn("v=0", res["dec"]["sdp"])
        self.assertRegex(res["enc"], r"^[A-Za-z0-9_-]+$")

    def test_rejects_malformed_sdp_fragments(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-WebRTC-Lobby.js');"
            "const bad = [];"
            "for (const x of ['', '!!!', 'e30']) { try { m.decodeSdpFragment(x); } catch (e) { bad.push(true); } }"
            "console.log(JSON.stringify({rejected: bad.length}));"
        )
        self.assertEqual(res["rejected"], 3)

    def test_scoreboard_channel_sanitizes_room_name(self):
        res = _run_node(
            "const m = require('./sources/engine/ENGN-WebRTC-Lobby.js');"
            "const ch = m.createScoreboardChannel('Room #1!');"
            "const posted = ch.post({score: 1});"
            "ch.close();"
            "console.log(JSON.stringify({name: ch.name, posted}));"
        )
        self.assertEqual(res["name"], "omnevum-lobby-Room1")
        self.assertIsInstance(res["posted"], bool)


if __name__ == "__main__":
    unittest.main()
