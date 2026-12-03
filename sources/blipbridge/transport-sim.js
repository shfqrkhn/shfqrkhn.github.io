(function (g) {
  "use strict";

  function defaultState() {
    return {
      paired: false,
      deviceName: "Simulated bridge",
      batteryPct: 88,
      lastSeen: new Date().toISOString(),
      irProfiles: [
        { id: "tv-power", label: "TV power", code: "NEC:0x20DF10EF" },
        { id: "amp-mute", label: "Amp mute", code: "NEC:0x20DF906F" }
      ],
      meshChannels: [
        { id: "local", label: "Local", nodes: 3 },
        { id: "workshop", label: "Workshop", nodes: 1 }
      ],
      outbox: [],
      inbox: [],
      files: [
        { path: "/var/log/bridge.log", size: 4096, mtime: "2026-12-01T12:00:00Z" },
        { path: "/etc/bridge/config.json", size: 512, mtime: "2026-11-28T09:00:00Z" }
      ]
    };
  }

  function clone(o) {
    return JSON.parse(JSON.stringify(o));
  }

  function SimTransport(readState, writeState) {
    this.read = readState;
    this.write = writeState;
  }

  SimTransport.prototype.capabilities = function () {
    return {
      file: true,
      qrExport: true,
      qrScan: false,
      sound: false,
      webrtc: false,
      lan: false,
      bluetooth: false,
      serial: false,
      nfc: false,
      liveEnabled: false
    };
  };

  SimTransport.prototype.getState = function () {
    var s = this.read() || defaultState();
    if (!s.irProfiles) s = defaultState();
    return clone(s);
  };

  SimTransport.prototype.setState = function (s) {
    this.write(clone(s));
  };

  SimTransport.prototype.pairSimulated = function () {
    var s = this.getState();
    s.paired = true;
    s.lastSeen = new Date().toISOString();
    this.setState(s);
    return s;
  };

  SimTransport.prototype.sendIr = function (code) {
    var s = this.getState();
    s.lastSeen = new Date().toISOString();
    s.batteryPct = Math.max(5, (s.batteryPct || 88) - 1);
    this.setState(s);
    return { ok: true, echoed: code, at: s.lastSeen };
  };

  SimTransport.prototype.meshSend = function (channelId, body) {
    var s = this.getState();
    var row = {
      id: "m" + Math.random().toString(36).slice(2, 8),
      channel: channelId,
      body: body,
      at: new Date().toISOString(),
      status: "queued"
    };
    s.outbox = s.outbox || [];
    s.outbox.unshift(row);
  s.lastSeen = row.at;
    this.setState(s);
    return row;
  };

  SimTransport.prototype.exportPackage = function () {
    return {
      format: "blipbridge-package",
      schema: 1,
      exportedAt: new Date().toISOString(),
      state: this.getState()
    };
  };

  SimTransport.prototype.importPackage = function (pack) {
    if (!pack || pack.format !== "blipbridge-package" || !pack.state) throw new Error("Invalid package");
    this.setState(pack.state);
  };

  SimTransport.prototype.pairingPayload = function () {
    var s = this.getState();
    return {
      v: 1,
      origin: "sim",
      device: s.deviceName,
      fingerprint: "sim:demo:" + (s.deviceName || "bridge").slice(0, 12),
      secretOnce: "sim-" + Math.random().toString(36).slice(2, 10),
      expires: new Date(Date.now() + 5 * 60 * 1000).toISOString()
    };
  };

  g.BlipBridgeSimTransport = SimTransport;
})(typeof window !== "undefined" ? window : globalThis);