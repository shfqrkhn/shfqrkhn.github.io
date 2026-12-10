(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumIntelInsight = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function sha256Hex(str) {
    var bytes = typeof TextEncoder !== 'undefined'
      ? new TextEncoder().encode(String(str || ''))
      : new Uint8Array(Buffer.from(String(str || ''), 'utf8'));
    if (typeof crypto !== 'undefined' && crypto.subtle && typeof crypto.subtle.digest === 'function') {
      return crypto.subtle.digest('SHA-256', bytes).then(function (buf) {
        var arr = new Uint8Array(buf);
        var out = '';
        for (var i = 0; i < arr.length; i++) out += arr[i].toString(16).padStart(2, '0');
        return out;
      });
    }
    if (typeof require === 'function') {
      var nodeCrypto = require('crypto');
      return Promise.resolve(nodeCrypto.createHash('sha256').update(bytes).digest('hex'));
    }
    return Promise.reject(new Error('SHA-256 unavailable'));
  }

  function appendCustody(chain, action, payloadDigest, nowIso) {
    var list = Array.isArray(chain) ? chain.slice() : [];
    var prevHash = list.length ? list[list.length - 1].hash : '0'.repeat(64);
    var entry = {
      seq: list.length + 1,
      time: nowIso || new Date().toISOString(),
      action: String(action || 'note'),
      digest: String(payloadDigest || ''),
      prevHash: prevHash
    };
    var canonical = JSON.stringify([entry.seq, entry.time, entry.action, entry.digest, entry.prevHash]);
    return sha256Hex(canonical).then(function (hash) {
      entry.hash = hash;
      list.push(entry);
      return list;
    });
  }

  function verifyCustodyChain(chain) {
    if (!Array.isArray(chain)) return Promise.resolve(false);
    var p = Promise.resolve(true);
    var expectedPrev = '0'.repeat(64);
    chain.forEach(function (entry, idx) {
      p = p.then(function (ok) {
        if (!ok || !entry || entry.seq !== idx + 1 || entry.prevHash !== expectedPrev) return false;
        var canonical = JSON.stringify([entry.seq, entry.time, entry.action, entry.digest, entry.prevHash]);
        return sha256Hex(canonical).then(function (hash) {
          expectedPrev = entry.hash;
          return hash === entry.hash;
        });
      });
    });
    return p;
  }

  function requirePurposeLog(step) {
    if (!step || typeof step !== 'object') throw new Error('Step object required');
    if (step.involvesPerson) {
      var purpose = String(step.purpose || '').trim();
      if (purpose.length < 10) {
        throw new Error('Steps involving a person require an explicit purpose log entry (>= 10 chars)');
      }
    }
    return {
      ok: true,
      recordedAt: new Date().toISOString(),
      involvesPerson: Boolean(step.involvesPerson),
      purpose: String(step.purpose || '').trim()
    };
  }

  return {
    sha256Hex: sha256Hex,
    appendCustody: appendCustody,
    verifyCustodyChain: verifyCustodyChain,
    requirePurposeLog: requirePurposeLog
  };
});
