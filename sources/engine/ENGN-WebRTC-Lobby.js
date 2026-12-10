(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumLobby = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var MAX_FRAGMENT_CHARS = 32768;

  function toBase64Url(str) {
    var bytes = typeof TextEncoder !== 'undefined'
      ? new TextEncoder().encode(str)
      : Buffer.from(str, 'utf8');
    var b64;
    if (typeof Buffer !== 'undefined' && typeof btoa === 'undefined') {
      b64 = Buffer.from(bytes).toString('base64');
    } else {
      var bin = '';
      for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
      b64 = btoa(bin);
    }
    return b64.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  function fromBase64Url(encoded) {
    if (typeof encoded !== 'string' || !encoded || encoded.length > MAX_FRAGMENT_CHARS) {
      throw new Error('Invalid SDP fragment length');
    }
    if (!/^[A-Za-z0-9_-]+$/.test(encoded)) {
      throw new Error('Invalid base64url characters');
    }
    var b64 = encoded.replace(/-/g, '+').replace(/_/g, '/');
    while (b64.length % 4) b64 += '=';
    if (typeof Buffer !== 'undefined' && typeof atob === 'undefined') {
      return Buffer.from(b64, 'base64').toString('utf8');
    }
    var bin = atob(b64);
    var bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder().decode(bytes);
  }

  function encodeSdpFragment(desc) {
    if (!desc || typeof desc !== 'object') throw new Error('SDP description required');
    var type = String(desc.type || '');
    var sdp = String(desc.sdp || '');
    if (type !== 'offer' && type !== 'answer') throw new Error('SDP type must be offer or answer');
    if (!sdp || sdp.indexOf('v=') === -1) throw new Error('Invalid SDP payload');
    return toBase64Url(JSON.stringify({ v: 1, type: type, sdp: sdp }));
  }

  function decodeSdpFragment(encoded) {
    var raw = fromBase64Url(String(encoded || '').trim());
    var obj = JSON.parse(raw);
    if (!obj || typeof obj !== 'object' || obj.v !== 1) throw new Error('Unsupported SDP fragment version');
    if (obj.type !== 'offer' && obj.type !== 'answer') throw new Error('Invalid SDP type');
    if (typeof obj.sdp !== 'string' || obj.sdp.indexOf('v=') === -1) throw new Error('Invalid SDP body');
    return { type: obj.type, sdp: obj.sdp };
  }

  function createScoreboardChannel(roomId, onMessage) {
    var cleanRoom = String(roomId || 'default').replace(/[^A-Za-z0-9_-]/g, '').slice(0, 32) || 'default';
    var name = 'omnevum-lobby-' + cleanRoom;
    if (typeof BroadcastChannel === 'undefined') {
      return {
        name: name,
        post: function () { return false; },
        close: function () {}
      };
    }
    var ch = new BroadcastChannel(name);
    if (typeof onMessage === 'function') {
      ch.onmessage = function (ev) { onMessage(ev.data); };
    }
    return {
      name: name,
      post: function (payload) { ch.postMessage(payload); return true; },
      close: function () { ch.close(); }
    };
  }

  function createPeerLobby(options) {
    var opts = options || {};
    if (typeof RTCPeerConnection === 'undefined') {
      throw new Error('RTCPeerConnection unavailable in this environment');
    }
    // LAN-only, zero cloud signalling or STUN/TURN relays (P-07)
    var pc = new RTCPeerConnection({ iceServers: [] });
    var channel = null;

    function wireChannel(dc) {
      channel = dc;
      dc.onmessage = function (ev) {
        if (typeof opts.onMessage === 'function') opts.onMessage(ev.data);
      };
      dc.onopen = function () {
        if (typeof opts.onOpen === 'function') opts.onOpen();
      };
    }

    pc.ondatachannel = function (ev) { wireChannel(ev.channel); };

    return {
      pc: pc,
      createHostOffer: function () {
        wireChannel(pc.createDataChannel('lobby', { ordered: true }));
        return pc.createOffer().then(function (offer) {
          return pc.setLocalDescription(offer).then(function () {
            return encodeSdpFragment(pc.localDescription || offer);
          });
        });
      },
      acceptHostOffer: function (offerFragment) {
        var offer = decodeSdpFragment(offerFragment);
        return pc.setRemoteDescription(offer).then(function () {
          return pc.createAnswer();
        }).then(function (answer) {
          return pc.setLocalDescription(answer).then(function () {
            return encodeSdpFragment(pc.localDescription || answer);
          });
        });
      },
      acceptGuestAnswer: function (answerFragment) {
        var answer = decodeSdpFragment(answerFragment);
        return pc.setRemoteDescription(answer);
      },
      send: function (msg) {
        if (!channel || channel.readyState !== 'open') return false;
        channel.send(typeof msg === 'string' ? msg : JSON.stringify(msg));
        return true;
      },
      close: function () {
        try { if (channel) channel.close(); } catch (e) {}
        try { pc.close(); } catch (e) {}
      }
    };
  }

  return {
    encodeSdpFragment: encodeSdpFragment,
    decodeSdpFragment: decodeSdpFragment,
    createScoreboardChannel: createScoreboardChannel,
    createPeerLobby: createPeerLobby
  };
});
