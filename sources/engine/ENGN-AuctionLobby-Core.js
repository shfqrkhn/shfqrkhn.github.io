"use strict";
// Serverless WebRTC + QR/manual SDP lobby core for AuctionAcademy (LAN only, no relay).
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.AuctionLobbyCore = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  var PREFIX = "OMN-SDP1:";
  var MAX_TOKEN_LEN = 32768;
  var LAN_NOTICE = "LAN only, no relay";
  var VALID_MSG_KINDS = { join: true, bid: true, state: true, note: true };

  function toBase64Url(str) {
    if (typeof Buffer !== "undefined") {
      return Buffer.from(str, "utf8").toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    }
    var bytes = new TextEncoder().encode(str);
    var bin = "";
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  function fromBase64Url(b64u) {
    if (typeof b64u !== "string" || !/^[A-Za-z0-9_-]+$/.test(b64u)) {
      throw new Error("Invalid base64url payload");
    }
    var b64 = b64u.replace(/-/g, "+").replace(/_/g, "/");
    while (b64.length % 4) b64 += "=";
    if (typeof Buffer !== "undefined") {
      return Buffer.from(b64, "base64").toString("utf8");
    }
    var bin = atob(b64);
    var bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder().decode(bytes);
  }

  function encodeSdpFragment(desc) {
    if (!desc || typeof desc !== "object") throw new Error("SDP descriptor must be an object");
    var type = desc.type;
    if (type !== "offer" && type !== "answer") throw new Error("SDP type must be offer or answer");
    if (typeof desc.sdp !== "string" || !desc.sdp.trim()) throw new Error("SDP body is required");
    var lines = desc.sdp.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n").filter(function (l) {
      return l.length > 0;
    });
    if (!lines.length || lines[0].indexOf("v=0") !== 0) {
      throw new Error("SDP must start with v=0");
    }
    var payload = JSON.stringify({ t: type === "offer" ? "o" : "a", s: lines.join("\n") });
    var token = PREFIX + toBase64Url(payload);
    if (token.length > MAX_TOKEN_LEN) throw new Error("SDP token exceeds size limit");
    return token;
  }

  function decodeSdpFragment(token) {
    if (typeof token !== "string") throw new Error("SDP token must be a string");
    var clean = token.trim();
    if (clean.length > MAX_TOKEN_LEN) throw new Error("SDP token exceeds size limit");
    if (clean.indexOf(PREFIX) !== 0) throw new Error("Missing OMN-SDP1 prefix");
    var obj;
    try {
      obj = JSON.parse(fromBase64Url(clean.slice(PREFIX.length)));
    } catch (e) {
      throw new Error("Malformed SDP payload");
    }
    if (!obj || (obj.t !== "o" && obj.t !== "a") || typeof obj.s !== "string") {
      throw new Error("Invalid SDP payload fields");
    }
    if (obj.s.indexOf("v=0") !== 0) throw new Error("Decoded SDP must start with v=0");
    var sdp = obj.s.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n").join("\r\n") + "\r\n";
    return { type: obj.t === "o" ? "offer" : "answer", sdp: sdp };
  }

  function createPeerConfig() {
    return { iceServers: [] };
  }

  function createLobbyMessage(kind, payload, sender) {
    if (!VALID_MSG_KINDS[kind]) throw new Error("Unsupported lobby message kind");
    var from = typeof sender === "string" ? sender.trim().slice(0, 40) : "Team";
    return JSON.stringify({
      v: 1,
      kind: kind,
      sender: from || "Team",
      payload: payload === undefined ? null : payload
    });
  }

  function parseLobbyMessage(raw) {
    if (typeof raw !== "string" || raw.length > 8192) throw new Error("Invalid lobby message");
    var obj;
    try {
      obj = JSON.parse(raw);
    } catch (e) {
      throw new Error("Malformed lobby message JSON");
    }
    if (!obj || obj.v !== 1 || !VALID_MSG_KINDS[obj.kind] || typeof obj.sender !== "string") {
      throw new Error("Invalid lobby message structure");
    }
    return { kind: obj.kind, sender: obj.sender.slice(0, 40), payload: obj.payload };
  }

  return {
    PREFIX: PREFIX,
    MAX_TOKEN_LEN: MAX_TOKEN_LEN,
    LAN_NOTICE: LAN_NOTICE,
    encodeSdpFragment: encodeSdpFragment,
    decodeSdpFragment: decodeSdpFragment,
    createPeerConfig: createPeerConfig,
    createLobbyMessage: createLobbyMessage,
    parseLobbyMessage: parseLobbyMessage
  };
});
