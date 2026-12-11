import json
import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENGINE = os.path.join(ROOT, "sources", "engine", "ENGN-AuctionLobby-Core.js")


def run_node(expr):
    script = f"const M = require({json.dumps(ENGINE)}); console.log(JSON.stringify((() => {{ {expr} }})()));"
    r = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    return json.loads(r.stdout.strip())


def test_sdp_qr_payload_round_trip():
    out = run_node(
        """
        const offer = { type: "offer", sdp: "v=0\\r\\no=- 1 2 IN IP4 127.0.0.1\\r\\ns=-\\r\\n" };
        const encO = M.encodeSdpFragment(offer);
        const decO = M.decodeSdpFragment(encO);
        const ans = { type: "answer", sdp: "v=0\\no=- 3 4 IN IP4 127.0.0.1\\n" };
        const encA = M.encodeSdpFragment(ans);
        const decA = M.decodeSdpFragment(encA);
        return { encO, decO, decA };
        """
    )
    assert out["encO"].startswith("OMN-SDP1:")
    assert out["decO"]["type"] == "offer"
    assert out["decO"]["sdp"].startswith("v=0\r\n")
    assert out["decA"]["type"] == "answer"
    assert out["decA"]["sdp"].endswith("\r\n")


def test_sdp_rejects_malformed_and_oversized():
    out = run_node(
        """
        const cases = [
          () => M.encodeSdpFragment({ type: "pranswer", sdp: "v=0\\r\\n" }),
          () => M.encodeSdpFragment({ type: "offer", sdp: "not-sdp" }),
          () => M.decodeSdpFragment("BAD:abc"),
          () => M.decodeSdpFragment("OMN-SDP1:!!!"),
          () => M.decodeSdpFragment("OMN-SDP1:" + "A".repeat(40000)),
        ];
        return cases.map(fn => { try { fn(); return false; } catch { return true; } });
        """
    )
    assert all(out), out


def test_peer_config_is_lan_only():
    out = run_node("return { cfg: M.createPeerConfig(), notice: M.LAN_NOTICE };")
    assert out["cfg"] == {"iceServers": []}
    assert "LAN only, no relay" in out["notice"]


def test_lobby_message_round_trip():
    out = run_node(
        """
        const raw = M.createLobbyMessage("bid", { lot: "ACC-A", amount: 120 }, "Team Alpha");
        const parsed = M.parseLobbyMessage(raw);
        let badRejected = false;
        try { M.createLobbyMessage("exec", {}, "x"); } catch { badRejected = true; }
        return { parsed, badRejected };
        """
    )
    assert out["parsed"] == {"kind": "bid", "sender": "Team Alpha", "payload": {"lot": "ACC-A", "amount": 120}}
    assert out["badRejected"] is True
