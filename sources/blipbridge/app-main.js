(function () {
  "use strict";
  var APP_ID = "blipbridge-device-companion";
  var KEY = "omn.apps.blipbridge-device-companion.v1";
  var STATE_KEY = "omn.apps.blipbridge-device-companion.state.v1";
  var HUB = "hub.prefs.v1";
  var L = ["auto", "paper", "charcoal", "black"];
  var transport = null;

  function sk(k) {
    var D = globalThis.OmnevumDemo;
    return D && D.storageKey ? D.storageKey(APP_ID, k) : k;
  }

  function r(k) {
    try {
      return JSON.parse(localStorage.getItem(sk(k)) || "null");
    } catch (e) {
      return null;
    }
  }

  function w(k, v) {
    try {
      localStorage.setItem(sk(k), JSON.stringify(v));
    } catch (e) {}
  }

  function readState() {
    return r(STATE_KEY);
  }

  function writeState(v) {
    w(STATE_KEY, v);
  }

  function makeTransport() {
    return new BlipBridgeSimTransport(readState, writeState);
  }

  function view(id) {
    ["remote", "mesh", "deck"].forEach(function (v) {
      document.getElementById("panel-" + v).hidden = v !== id;
      document.getElementById("view-" + v).setAttribute("aria-current", v === id ? "page" : "false");
    });
  }

  function renderCaps() {
    var caps = transport.capabilities();
    var bits = [];
    bits.push(caps.file ? "File export or import: ready" : "File: unavailable");
    bits.push(caps.qrExport ? "QR payload copy: ready" : "QR export: unavailable");
    bits.push("QR camera scan: held until owner spike (lazy)");
    bits.push("Sound transfer: held until owner spike (lazy)");
    ["webrtc", "lan", "bluetooth", "serial", "nfc"].forEach(function (name) {
      bits.push(name.toUpperCase() + ": disabled until live transport test passes");
    });
    document.getElementById("cap-honesty").textContent = bits.join(". ");
    var send = document.getElementById("ir-send");
    if (send) {
      send.disabled = !caps.liveEnabled;
      send.setAttribute("aria-disabled", caps.liveEnabled ? "false" : "true");
    }
  }

  function renderConn() {
    var s = transport.getState();
    var el = document.getElementById("conn-line");
    if (!el) return;
    el.textContent = s.paired
      ? "Paired with " + s.deviceName + ". Battery " + (s.batteryPct || "?") + "%. Last seen " + s.lastSeen + "."
      : "Not paired. Use simulated pairing or import a package file.";
  }

  function renderRemote() {
    var list = document.getElementById("ir-list");
    list.textContent = "";
    var selId = null;
    transport.getState().irProfiles.forEach(function (p, i) {
      var li = document.createElement("li");
      var bt = document.createElement("button");
      bt.type = "button";
      bt.className = "btn";
      bt.textContent = p.label + " (" + p.code + ")";
      if (i === 0) selId = p.id;
      bt.onclick = function () {
        selId = p.id;
        Array.prototype.forEach.call(list.querySelectorAll("button"), function (b) {
          b.classList.remove("pri");
        });
        bt.classList.add("pri");
      };
      if (i === 0) bt.classList.add("pri");
      li.appendChild(bt);
      list.appendChild(li);
    });
    document.getElementById("ir-send").onclick = function () {
      var prof = transport.getState().irProfiles.find(function (p) {
        return p.id === selId;
      });
      if (!prof) return;
      var res = transport.sendIr(prof.code);
      document.getElementById("conn-line").textContent =
        "Simulated send at " + res.at + ". Live IR waits for owner transport test.";
      renderConn();
      renderDeck();
    };
  }

  function renderMesh() {
    var s = transport.getState();
    var sel = document.getElementById("mesh-channel");
    sel.textContent = "";
    s.meshChannels.forEach(function (c) {
      var opt = document.createElement("option");
      opt.value = c.id;
      opt.textContent = c.label + " (" + c.nodes + " nodes)";
      sel.appendChild(opt);
    });
    var out = document.getElementById("mesh-out");
    out.textContent = "";
    (s.outbox || []).forEach(function (m) {
      var li = document.createElement("li");
      li.textContent = m.at + " " + m.channel + ": " + m.body + " [" + m.status + "]";
      out.appendChild(li);
    });
  }

  function renderDeck() {
    var s = transport.getState();
    document.getElementById("deck-status").textContent = s.paired
      ? "Battery " + s.batteryPct + "%. Read-only rooted list."
      : "Pair a device to load deck status.";
    var ul = document.getElementById("deck-files");
    ul.textContent = "";
    (s.files || []).forEach(function (f) {
      var li = document.createElement("li");
      li.textContent = f.path + " (" + f.size + " bytes, " + f.mtime + ")";
      ul.appendChild(li);
    });
  }

  function paint() {
    renderCaps();
    renderConn();
    renderRemote();
    renderMesh();
    renderDeck();
  }

  function factoryReset() {
    localStorage.removeItem(sk(KEY));
    localStorage.removeItem(sk(STATE_KEY));
    transport = makeTransport();
    paint();
    document.getElementById("conn-line").textContent = "App data cleared.";
  }

  function reloadFromStore() {
    transport = makeTransport();
    paint();
    return Promise.resolve();
  }

  globalThis.BlipBridge = {
    APP_ID: APP_ID,
    KEY: KEY,
    STATE_KEY: STATE_KEY,
    reloadFromStore: reloadFromStore,
    transport: function () {
      return transport;
    },
    paint: paint
  };

  document.getElementById("view-remote").onclick = function () {
    view("remote");
  };
  document.getElementById("view-mesh").onclick = function () {
    view("mesh");
  };
  document.getElementById("view-deck").onclick = function () {
    view("deck");
  };
  document.getElementById("pair-sim").onclick = function () {
    transport.pairSimulated();
    paint();
  };
  document.getElementById("export-pkg").onclick = function () {
    var js = JSON.stringify(transport.exportPackage(), null, 2);
    var a = document.createElement("a");
    a.download = "blipbridge-package.json";
    a.href = URL.createObjectURL(new Blob([js], { type: "application/json" }));
    a.click();
  };
  document.getElementById("import-pkg").onclick = function () {
    document.getElementById("file-import").click();
  };
  document.getElementById("file-import").onchange = function (e) {
    var f = e.target.files[0];
    if (!f) return;
    f.text().then(function (txt) {
      transport.importPackage(JSON.parse(txt));
      paint();
    });
    e.target.value = "";
  };
  document.getElementById("copy-qr").onclick = function () {
    var payload = transport.pairingPayload();
    var box = document.getElementById("pair-payload");
    box.hidden = false;
    box.textContent = JSON.stringify(payload, null, 2);
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(JSON.stringify(payload)).catch(function () {});
    }
  };
  document.getElementById("look").onclick = function () {
    var c = document.documentElement.getAttribute("data-look") || "auto";
    var n = L[(L.indexOf(c) + 1) % L.length];
    var p = r(HUB) || { schemaVersion: 1 };
    p.look = n;
    w(HUB, p);
    document.documentElement.setAttribute("data-look", n);
  };

  transport = makeTransport();
  if (!readState()) writeState(transport.getState());
  w(KEY, { schema: 1 });
  view("remote");
  paint();
})();