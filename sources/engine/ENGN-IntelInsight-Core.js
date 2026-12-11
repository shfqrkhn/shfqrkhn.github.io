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

  // SHA-256 of raw bytes (files), same output format as sha256Hex.
  function sha256HexBytes(bytes) {
    var u8 = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes || 0);
    if (typeof crypto !== 'undefined' && crypto.subtle && typeof crypto.subtle.digest === 'function') {
      return crypto.subtle.digest('SHA-256', u8).then(function (buf) {
        var arr = new Uint8Array(buf);
        var out = '';
        for (var i = 0; i < arr.length; i++) out += arr[i].toString(16).padStart(2, '0');
        return out;
      });
    }
    if (typeof require === 'function') {
      var nodeCrypto = require('crypto');
      return Promise.resolve(nodeCrypto.createHash('sha256').update(u8).digest('hex'));
    }
    return Promise.reject(new Error('SHA-256 unavailable'));
  }

  // Structural check for a case package restored from a file. Never executes content; only checks shape and bounds.
  var LIMITS = { title: 200, question: 2000, label: 300, source: 2000, text: 20000, records: 2000, observations: 2000, purposes: 2000, custody: 4000 };
  var KINDS = ['note', 'file', 'reference'];
  function isStr(v, max) { return typeof v === 'string' && v.length <= max; }
  function validateCasePackage(pkg) {
    var errors = [];
    if (!pkg || typeof pkg !== 'object' || Array.isArray(pkg)) return { ok: false, errors: ['Package must be an object.'] };
    if (pkg.format !== 'intelinsight-case') errors.push('Not an IntelInsight case file.');
    if (pkg.version !== 1) errors.push('Unsupported version.');
    var c = pkg.case;
    if (!c || typeof c !== 'object') return { ok: false, errors: errors.concat(['Missing case.']) };
    if (!isStr(c.title, LIMITS.title)) errors.push('Case title is missing or too long.');
    if (!isStr(c.question, LIMITS.question)) errors.push('Case question is too long.');
    ['records', 'observations', 'purposes'].forEach(function (k) {
      if (!Array.isArray(c[k]) || c[k].length > LIMITS[k]) errors.push(k + ' must be a list within bounds.');
    });
    (Array.isArray(c.records) ? c.records : []).forEach(function (r, i) {
      if (!r || typeof r !== 'object') { errors.push('Record ' + (i + 1) + ' is not an object.'); return; }
      if (!isStr(r.id, 64) || !r.id) errors.push('Record ' + (i + 1) + ' has no id.');
      if (KINDS.indexOf(r.kind) < 0) errors.push('Record ' + (i + 1) + ' has an unknown kind.');
      if (!isStr(r.label, LIMITS.label)) errors.push('Record ' + (i + 1) + ' label is too long.');
      if (!isStr(r.source, LIMITS.source)) errors.push('Record ' + (i + 1) + ' source is too long.');
      if (!isStr(r.text, LIMITS.text)) errors.push('Record ' + (i + 1) + ' text is too long.');
      if (r.digest !== '' && !(typeof r.digest === 'string' && /^[0-9a-f]{64}$/.test(r.digest))) errors.push('Record ' + (i + 1) + ' digest is not SHA-256.');
      if (r.size !== undefined && !(Number.isInteger(r.size) && r.size >= 0)) errors.push('Record ' + (i + 1) + ' size is invalid.');
    });
    (Array.isArray(c.observations) ? c.observations : []).forEach(function (o, i) {
      if (!o || typeof o !== 'object' || !isStr(o.text, LIMITS.text)) errors.push('Observation ' + (i + 1) + ' is invalid.');
    });
    (Array.isArray(c.purposes) ? c.purposes : []).forEach(function (p, i) {
      if (!p || typeof p !== 'object' || !isStr(p.purpose, LIMITS.text)) errors.push('Purpose entry ' + (i + 1) + ' is invalid.');
    });
    if (pkg.custody !== undefined && (!Array.isArray(pkg.custody) || pkg.custody.length > LIMITS.custody)) errors.push('Custody log is invalid.');
    return { ok: errors.length === 0, errors: errors };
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
    sha256HexBytes: sha256HexBytes,
    appendCustody: appendCustody,
    verifyCustodyChain: verifyCustodyChain,
    validateCasePackage: validateCasePackage,
    requirePurposeLog: requirePurposeLog
  };
});
