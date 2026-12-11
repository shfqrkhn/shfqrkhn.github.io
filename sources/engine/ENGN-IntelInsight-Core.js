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
  var LIMITS = { title: 200, question: 2000, label: 300, source: 2000, text: 20000, records: 2000, observations: 2000, purposes: 2000, custody: 4000, entities: 1000, links: 2000, events: 2000, places: 1000 };
  var KINDS = ['note', 'file', 'reference'];
  var ENTITY_TYPES = ['Person', 'Organization', 'Domain', 'Account', 'Document', 'Location', 'Event'];
  var UNCERTAINTIES = ['exact', 'approximate', 'range', 'unknown'];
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
    ['entities', 'links', 'events', 'places'].forEach(function (k) {
      if (c[k] !== undefined && (!Array.isArray(c[k]) || c[k].length > LIMITS[k])) errors.push(k + ' must be a list within bounds.');
    });
    return { ok: errors.length === 0, errors: errors };
  }

  // Graph layout (evidence-backed entities and links)
  function layoutGraph(entities, links) {
    var ents = Array.isArray(entities) ? entities : [];
    var lnks = Array.isArray(links) ? links : [];
    var n = ents.length;
    var cx = 320, cy = 150, rx = Math.min(230, 80 + n * 24), ry = Math.min(110, 50 + n * 12);
    var nodes = ents.map(function (e, i) {
      var ang = n <= 1 ? 0 : (2 * Math.PI * i) / n - Math.PI / 2;
      return {
        id: String(e.id || ('e' + (i + 1))),
        label: String(e.label || e.id || 'Entity').slice(0, 120),
        type: ENTITY_TYPES.indexOf(e.type) >= 0 ? e.type : 'Document',
        evidenceIds: Array.isArray(e.evidenceIds) ? e.evidenceIds.slice() : [],
        x: Math.round(n <= 1 ? cx : cx + rx * Math.cos(ang)),
        y: Math.round(n <= 1 ? cy : cy + ry * Math.sin(ang))
      };
    });
    var byId = Object.create(null);
    nodes.forEach(function (nd) { byId[nd.id] = nd; });
    var edges = lnks.filter(function (l) { return l && byId[l.from] && byId[l.to]; }).map(function (l, i) {
      return {
        id: String(l.id || ('l' + (i + 1))),
        from: l.from,
        to: l.to,
        relation: String(l.relation || 'related_to').slice(0, 80),
        evidenceIds: Array.isArray(l.evidenceIds) ? l.evidenceIds.slice() : []
      };
    });
    return { nodes: nodes, edges: edges };
  }

  // Timeline: preserve original date strings & uncertainty while computing a sortable key
  function parseTimelineDate(rawDate) {
    var s = String(rawDate || '').trim();
    var m = /(\d{4})(?:-(\d{1,2})(?:-(\d{1,2})(?:[T\s](\d{1,2}):(\d{2}))?)?)?/.exec(s);
    if (!m) return { raw: s, sortKey: '9999-99-99T99:99', parsed: false };
    var y = m[1];
    var mo = (m[2] || '01').padStart(2, '0');
    var d = (m[3] || '01').padStart(2, '0');
    var hh = (m[4] || '00').padStart(2, '0');
    var mm = (m[5] || '00').padStart(2, '0');
    return { raw: s, sortKey: y + '-' + mo + '-' + d + 'T' + hh + ':' + mm, parsed: true };
  }

  function sortTimelineEvents(events) {
    return (Array.isArray(events) ? events : []).map(function (ev, i) {
      var p = parseTimelineDate(ev.rawDate || ev.date);
      return {
        id: String(ev.id || ('t' + (i + 1))),
        rawDate: p.raw,
        sortKey: p.sortKey,
        uncertainty: UNCERTAINTIES.indexOf(ev.uncertainty) >= 0 ? ev.uncertainty : 'unknown',
        label: String(ev.label || '').slice(0, 300),
        evidenceIds: Array.isArray(ev.evidenceIds) ? ev.evidenceIds.slice() : []
      };
    }).sort(function (a, b) { return a.sortKey < b.sortKey ? -1 : a.sortKey > b.sortKey ? 1 : 0; });
  }

  // Offline map coordinates & equirectangular projection
  function validateCoords(lat, lon) {
    var la = Number(lat), lo = Number(lon);
    if (!isFinite(la) || !isFinite(lo) || la < -90 || la > 90 || lo < -180 || lo > 180) {
      throw new Error('Coordinates must be lat in [-90, 90] and lon in [-180, 180]');
    }
    return { lat: la, lon: lo };
  }

  function projectEquirectangular(lat, lon, width, height) {
    var c = validateCoords(lat, lon);
    var w = Number(width) || 640, h = Number(height) || 320;
    return {
      x: Math.round(((c.lon + 180) / 360) * w * 10) / 10,
      y: Math.round(((90 - c.lat) / 180) * h * 10) / 10
    };
  }

  // Inert PDF text extraction (no script execution, no external loads)
  function decodePdfLiteral(s) {
    return s.replace(/\\([nrtbf()\\]|[0-7]{1,3})/g, function (_, esc) {
      if (esc === 'n') return '\n';
      if (esc === 'r') return '\r';
      if (esc === 't') return '\t';
      if (/^[0-7]{1,3}$/.test(esc)) return String.fromCharCode(parseInt(esc, 8));
      return esc;
    });
  }

  function extractPdfTextFromStream(streamText) {
    var chunks = [], btRe = /BT([\s\S]*?)ET/g, bm;
    while ((bm = btRe.exec(String(streamText || ''))) !== null) {
      var tokRe = /\[([\s\S]*?)\]\s*TJ|\(([^)\\]*(?:\\.[^)\\]*)*)\)\s*(?:Tj|'|")/g, tm;
      while ((tm = tokRe.exec(bm[1])) !== null) {
        if (tm[1] !== undefined) {
          var part = '', sRe = /\(([^)\\]*(?:\\.[^)\\]*)*)\)/g, sm;
          while ((sm = sRe.exec(tm[1])) !== null) part += decodePdfLiteral(sm[1]);
          if (part) chunks.push(part);
        } else if (tm[2] !== undefined) {
          chunks.push(decodePdfLiteral(tm[2]));
        }
      }
    }
    return chunks.join(' ').replace(/\s+/g, ' ').trim();
  }

  function extractPdfTextInert(input) {
    var u8 = input instanceof Uint8Array ? input : new Uint8Array(Buffer.from(String(input || ''), 'latin1'));
    var latin = '';
    for (var i = 0; i < u8.length; i++) latin += String.fromCharCode(u8[i]);
    var parts = [], direct = extractPdfTextFromStream(latin);
    if (direct) parts.push(direct);
    if (typeof require === 'function') {
      var zlib = require('zlib');
      var re = /stream\r?\n([\s\S]*?)\r?\nendstream/g, m;
      while ((m = re.exec(latin)) !== null) {
        try {
          var inf = zlib.inflateSync(Buffer.from(m[1], 'latin1')).toString('latin1');
          var t = extractPdfTextFromStream(inf);
          if (t && parts.indexOf(t) < 0) parts.push(t);
        } catch (e) {}
      }
    }
    return parts.join('\n').trim();
  }

  // Redaction preview (non-destructive: returns new string, never mutates originals)
  function applyRedactions(text, terms) {
    var out = String(text || '');
    var list = (Array.isArray(terms) ? terms : String(terms || '').split(',')).map(function (t) { return String(t || '').trim(); }).filter(Boolean);
    list.sort(function (a, b) { return b.length - a.length; });
    list.forEach(function (term) {
      var esc = term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      out = out.replace(new RegExp(esc, 'gi'), '[REDACTED]');
    });
    return out;
  }

  function escHtml(s) {
    return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function buildMarkdownReport(caseObj, custody, redactTerms) {
    var c = caseObj || {};
    var red = function (s) { return applyRedactions(s, redactTerms); };
    var lines = ['# ' + (red(c.title) || 'Untitled Case'), '', '**Research question:** ' + (red(c.question) || '(none)'), ''];
    lines.push('## Evidence (' + (c.records ? c.records.length : 0) + ')');
    (c.records || []).forEach(function (r) {
      lines.push('- **' + red(r.label) + '** (' + r.kind + ')' + (r.digest ? ' — SHA-256 `' + r.digest + '`' : '') + (r.source ? ' — ' + red(r.source) : ''));
      if (r.text) lines.push('  > ' + red(r.text).replace(/\r?\n/g, ' '));
    });
    lines.push('', '## Entities (' + (c.entities ? c.entities.length : 0) + ') & Links (' + (c.links ? c.links.length : 0) + ')');
    (c.entities || []).forEach(function (e) { lines.push('- [' + e.type + '] ' + red(e.label)); });
    (c.links || []).forEach(function (l) { lines.push('- ' + l.from + ' --(' + red(l.relation) + ')--> ' + l.to); });
    lines.push('', '## Timeline (' + (c.events ? c.events.length : 0) + ')');
    sortTimelineEvents(c.events || []).forEach(function (ev) {
      lines.push('- ' + red(ev.rawDate) + ' [' + ev.uncertainty + ']: ' + red(ev.label));
    });
    lines.push('', '## Places (' + (c.places ? c.places.length : 0) + ')');
    (c.places || []).forEach(function (p) { lines.push('- ' + red(p.label) + ' (' + p.lat + ', ' + p.lon + ')'); });
    lines.push('', '## Observations (' + (c.observations ? c.observations.length : 0) + ')');
    (c.observations || []).forEach(function (o) { lines.push('- ' + red(o.text)); });
    lines.push('', '## Custody log', '- Entries: ' + (Array.isArray(custody) ? custody.length : 0));
    return lines.join('\n') + '\n';
  }

  function buildInertHtmlReport(caseObj, custody, redactTerms) {
    var md = buildMarkdownReport(caseObj, custody, redactTerms);
    var title = escHtml(applyRedactions((caseObj && caseObj.title) || 'IntelInsight Report', redactTerms));
    return '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n' +
      '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">\n' +
      '<title>' + title + '</title>\n' +
      '<style>body{font:16px/1.6 system-ui,sans-serif;max-width:780px;margin:2rem auto;padding:0 1rem;color:#1f1c19;background:#faf8f4}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>\n' +
      '</head>\n<body>\n<h1>' + title + '</h1>\n<pre>' + escHtml(md) + '</pre>\n</body>\n</html>\n';
  }

  // STIX 2.1 subset export: indicator, observed-data, relationship
  function stixUuid(seed) {
    var h = 2166136261;
    var s = String(seed || '0');
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
    var hex = (h.toString(16).padStart(8, '0') + s.length.toString(16).padStart(4, '0')).repeat(4).slice(0, 32);
    return hex.slice(0, 8) + '-' + hex.slice(8, 12) + '-4' + hex.slice(13, 16) + '-a' + hex.slice(17, 20) + '-' + hex.slice(20, 32);
  }

  function exportStixBundle(caseObj, nowIso) {
    var c = caseObj || {};
    var ts = nowIso || new Date().toISOString();
    var objs = [];
    var idMap = Object.create(null);
    (c.records || []).forEach(function (r, idx) {
      var oid = 'observed-data--' + stixUuid('rec:' + (r.id || idx));
      idMap[r.id || ('r' + idx)] = oid;
      objs.push({
        type: 'observed-data', spec_version: '2.1', id: oid, created: ts, modified: ts,
        first_observed: ts, last_observed: ts, number_observed: 1,
        objects: { '0': { type: 'artifact', mime_type: r.mediaType || 'text/plain', hashes: r.digest ? { 'SHA-256': r.digest } : {} } }
      });
    });
    (c.entities || []).forEach(function (e, idx) {
      var iid = 'indicator--' + stixUuid('ent:' + (e.id || idx));
      idMap[e.id] = iid;
      objs.push({
        type: 'indicator', spec_version: '2.1', id: iid, created: ts, modified: ts,
        name: String(e.label || e.id), indicator_types: [String(e.type || 'unknown').toLowerCase()],
        pattern_type: 'stix', pattern: "[x-intelinsight:label = '" + String(e.label || '').replace(/\\/g, '\\\\').replace(/'/g, "\\'") + "']",
        valid_from: ts
      });
    });
    (c.links || []).forEach(function (l, idx) {
      if (!idMap[l.from] || !idMap[l.to]) return;
      objs.push({
        type: 'relationship', spec_version: '2.1', id: 'relationship--' + stixUuid('lnk:' + (l.id || idx)),
        created: ts, modified: ts, relationship_type: String(l.relation || 'related-to').toLowerCase().replace(/[^a-z0-9-]+/g, '-'),
        source_ref: idMap[l.from], target_ref: idMap[l.to]
      });
    });
    return { type: 'bundle', id: 'bundle--' + stixUuid('case:' + (c.title || 'untitled')), objects: objs };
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
    ENTITY_TYPES: ENTITY_TYPES,
    UNCERTAINTIES: UNCERTAINTIES,
    sha256Hex: sha256Hex,
    sha256HexBytes: sha256HexBytes,
    appendCustody: appendCustody,
    verifyCustodyChain: verifyCustodyChain,
    validateCasePackage: validateCasePackage,
    requirePurposeLog: requirePurposeLog,
    layoutGraph: layoutGraph,
    parseTimelineDate: parseTimelineDate,
    sortTimelineEvents: sortTimelineEvents,
    validateCoords: validateCoords,
    projectEquirectangular: projectEquirectangular,
    extractPdfTextFromStream: extractPdfTextFromStream,
    extractPdfTextInert: extractPdfTextInert,
    applyRedactions: applyRedactions,
    buildMarkdownReport: buildMarkdownReport,
    buildInertHtmlReport: buildInertHtmlReport,
    exportStixBundle: exportStixBundle
  };
});
