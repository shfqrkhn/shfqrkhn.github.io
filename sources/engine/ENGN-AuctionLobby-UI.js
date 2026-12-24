// Lobby controls for the one reader that shows them; build.inline_engine appends this program to that page.
(function () {
  var PREFIX = "OMN-SDP1:";
  var MAX_LEN = 32768;
  var $ = function (id) { return document.getElementById(id); };
  var statusEl = $("aa-status"), outEl = $("aa-out"), inEl = $("aa-in"), logEl = $("aa-log");
  if (!statusEl || !outEl || !inEl || !logEl) return;
  var pc = null, dc = null;
  var bc = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("omn-auction-lobby") : null;
  function toB64u(s) {
    var b = new TextEncoder().encode(s), bin = "";
    for (var i = 0; i < b.length; i++) bin += String.fromCharCode(b[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function fromB64u(u) {
    if (!/^[A-Za-z0-9_-]+$/.test(u)) throw new Error("Invalid code");
    var b = u.replace(/-/g, "+").replace(/_/g, "/");
    while (b.length % 4) b += "=";
    var bin = atob(b), arr = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    return new TextDecoder().decode(arr);
  }
  function encSdp(d) {
    var lines = d.sdp.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n").filter(Boolean);
    return PREFIX + toB64u(JSON.stringify({ t: d.type === "offer" ? "o" : "a", s: lines.join("\n") }));
  }
  function decSdp(tok) {
    var c = (tok || "").trim();
    if (c.length > MAX_LEN || c.indexOf(PREFIX) !== 0) throw new Error("Expected OMN-SDP1: code");
    var o = JSON.parse(fromB64u(c.slice(PREFIX.length)));
    if (!o || (o.t !== "o" && o.t !== "a") || typeof o.s !== "string" || o.s.indexOf("v=0") !== 0) throw new Error("Invalid SDP");
    return { type: o.t === "o" ? "offer" : "answer", sdp: o.s.replace(/\r\n/g, "\n").split("\n").join("\r\n") + "\r\n" };
  }
  function addLog(who, text) {
    var li = document.createElement("li");
    li.textContent = who + ": " + text;
    logEl.prepend(li);
  }
  function setStatus(s) { statusEl.textContent = s; }
  function wireDc(ch) {
    dc = ch;
    dc.onopen = function () { setStatus("Connected (LAN WebRTC)"); };
    dc.onclose = function () { setStatus("Peer closed"); };
    dc.onmessage = function (ev) {
      try {
        var m = JSON.parse(ev.data);
        if (m && m.v === 1 && typeof m.sender === "string") addLog(m.sender, String(m.payload || ""));
      } catch (e) {}
    };
  }
  function waitIce(conn) {
    return new Promise(function (res) {
      if (conn.iceGatheringState === "complete") return res();
      var done = function () { if (conn.iceGatheringState === "complete") { conn.removeEventListener("icegatheringstatechange", done); res(); } };
      conn.addEventListener("icegatheringstatechange", done);
      setTimeout(res, 2500);
    });
  }
  if (bc) {
    bc.onmessage = function (ev) {
      var m = ev.data;
      if (m && m.v === 1 && typeof m.sender === "string") addLog(m.sender + " (tab)", String(m.payload || ""));
    };
  }
  $("aa-host").addEventListener("click", function () {
    if (typeof RTCPeerConnection === "undefined") { setStatus("WebRTC unavailable in this browser"); return; }
    if (pc) pc.close();
    pc = new RTCPeerConnection({ iceServers: [] });
    wireDc(pc.createDataChannel("auction-lobby"));
    setStatus("Gathering LAN candidates...");
    pc.createOffer().then(function (o) { return pc.setLocalDescription(o); }).then(function () { return waitIce(pc); }).then(function () {
      outEl.value = encSdp(pc.localDescription);
      setStatus("Offer ready — share code, then paste guest answer");
    }).catch(function (e) { setStatus("Offer failed: " + e.message); });
  });
  $("aa-join").addEventListener("click", function () {
    if (typeof RTCPeerConnection === "undefined") { setStatus("WebRTC unavailable in this browser"); return; }
    try {
      var offer = decSdp(inEl.value);
      if (offer.type !== "offer") throw new Error("Code is not an offer");
      if (pc) pc.close();
      pc = new RTCPeerConnection({ iceServers: [] });
      pc.ondatachannel = function (ev) { wireDc(ev.channel); };
      setStatus("Gathering LAN candidates...");
      pc.setRemoteDescription(offer).then(function () { return pc.createAnswer(); }).then(function (a) { return pc.setLocalDescription(a); }).then(function () { return waitIce(pc); }).then(function () {
        outEl.value = encSdp(pc.localDescription);
        setStatus("Answer ready — share code back to host");
      }).catch(function (e) { setStatus("Answer failed: " + e.message); });
    } catch (e) { setStatus(e.message); }
  });
  $("aa-accept").addEventListener("click", function () {
    if (!pc) { setStatus("Create a LAN offer first"); return; }
    try {
      var ans = decSdp(inEl.value);
      if (ans.type !== "answer") throw new Error("Code is not an answer");
      pc.setRemoteDescription(ans).then(function () { setStatus("Connecting on LAN..."); }).catch(function (e) { setStatus("Connect failed: " + e.message); });
    } catch (e) { setStatus(e.message); }
  });
  $("aa-send").addEventListener("click", function () {
    var msgEl = $("aa-msg");
    var txt = (msgEl.value || "").trim();
    if (!txt) return;
    var team = (($("aa-team").value || "Team").trim()).slice(0, 40) || "Team";
    var pkt = { v: 1, kind: "note", sender: team, payload: txt };
    if (dc && dc.readyState === "open") dc.send(JSON.stringify(pkt));
    if (bc) bc.postMessage(pkt);
    addLog(team, txt);
    msgEl.value = "";
  });
})();
