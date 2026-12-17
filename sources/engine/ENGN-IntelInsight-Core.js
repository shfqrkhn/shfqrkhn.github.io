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
  // The page shows these messages as written; it holds no copy of this check (the build inlines this file).
  function validateCasePackage(pkg) {
    var errors = [];
    if (!pkg || typeof pkg !== 'object' || Array.isArray(pkg)) return { ok: false, errors: ['That file is not a case file.'] };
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
      if (!r || typeof r !== 'object' || !isStr(r.id, 64) || !r.id) { errors.push('Evidence ' + (i + 1) + ' has no id.'); return; }
      if (KINDS.indexOf(r.kind) < 0) errors.push('Evidence ' + (i + 1) + ' has an unknown kind.');
      if (!isStr(r.label, LIMITS.label) || !isStr(r.source, LIMITS.source) || !isStr(r.text, LIMITS.text)) errors.push('Evidence ' + (i + 1) + ' is too long.');
      if (r.digest !== '' && !(typeof r.digest === 'string' && /^[0-9a-f]{64}$/.test(r.digest))) errors.push('Evidence ' + (i + 1) + ' digest is not SHA-256.');
      if (r.size !== undefined && !(Number.isInteger(r.size) && r.size >= 0)) errors.push('Evidence ' + (i + 1) + ' size is invalid.');
    });
    (Array.isArray(c.observations) ? c.observations : []).forEach(function (o, i) {
      if (!o || typeof o !== 'object' || !isStr(o.text, LIMITS.text)) errors.push('Observation ' + (i + 1) + ' is invalid.');
    });
    (Array.isArray(c.purposes) ? c.purposes : []).forEach(function (p, i) {
      if (!p || typeof p !== 'object' || !isStr(p.purpose, LIMITS.text)) errors.push('Purpose entry ' + (i + 1) + ' is invalid.');
    });
    if (pkg.custody !== undefined && (!Array.isArray(pkg.custody) || pkg.custody.length > LIMITS.custody)) errors.push('Custody log is invalid.');
    // entities, links, events and places have no cap in the page, so a file the page saved always loads back; the page repairs non-lists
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
  function pdfLite() { return typeof require === 'function' ? require('./ENGN-PdfLite.js') : globalThis.OmnevumPdfLite; }  // one parser: sources/engine/ENGN-PdfLite.js
  function decodePdfLiteral(s) { return pdfLite().decodeLiteral(s); }
  function extractPdfTextFromStream(streamText) { return pdfLite().textFromContent(streamText); }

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

  // Indicators of compromise. Text is refanged first, so defanged input (hxxp, [.], (dot), [@]) is read as well.
  // Names ending in a common file extension (report.pdf, setup.exe), names in a URL path and the part after @ are not taken as domains.
  var FILE_EXT = /^(pdf|exe|dll|sys|txt|log|doc|docx|xls|xlsx|ppt|pptx|csv|json|xml|html|htm|js|css|png|jpg|jpeg|gif|bmp|svg|zip|rar|gz|tar|7z|md|py|sh|bat|ps1|vbs|msi|iso|bin|dat|tmp|ini|cfg|yml|yaml|lnk|jar|php|asp|aspx|jsp|cgi)$/i;
  var IOC_RE = {
    url: /\b(?:https?|ftp):\/\/[^\s<>"'`]+/gi,
    email: /\b[A-Z0-9._%+-]+@(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,24}\b/gi,
    ipv4: /\b(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\b(?!\.\d)/g,
    domain: /(?<![\/@\w.-])\b(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,24}\b(?![\w@-]|\.[A-Z0-9])/gi,
    sha256: /\b[a-f0-9]{64}\b/gi,
    sha1: /\b[a-f0-9]{40}\b/gi,
    md5: /\b[a-f0-9]{32}\b/gi,
    cve: /\bCVE-\d{4}-\d{4,7}\b/gi
  };
  var IOC_KINDS = ['url', 'domain', 'ipv4', 'email', 'md5', 'sha1', 'sha256', 'cve'];

  function refang(text) {
    return String(text || '')
      .replace(/\bhxxp(s?)(?=:|\[)/gi, 'http$1')
      .replace(/\[:\/\/\]/g, '://')
      .replace(/\[:\]/g, ':')
      .replace(/\[(?:\.|dot)\]|\((?:\.|dot)\)|\{(?:\.|dot)\}/gi, '.')
      .replace(/\[(?:@|at)\]|\((?:@|at)\)|\{(?:@|at)\}/gi, '@');
  }
  function trimUrl(u) { return u.replace(/[.,;:!?)\]}>'"]+$/, ''); }
  function isDomain(d) { var tld = d.slice(d.lastIndexOf('.') + 1); return !FILE_EXT.test(tld); }

  // Every indicator in the text, by kind, without repeats, in order of first appearance (at most 1000 per kind).
  function extractIndicators(text) {
    var t = refang(text), out = {};
    IOC_KINDS.forEach(function (k) { out[k] = []; });
    function add(k, v) { if (v && out[k].indexOf(v) < 0 && out[k].length < 1000) out[k].push(v); }
    var hosts = [];
    (t.match(IOC_RE.url) || []).forEach(function (u) {
      var clean = trimUrl(u), host = /^[a-z]+:\/\/(?:[^\/?#@]*@)?([^\/?#:]+)/i.exec(clean);
      add('url', clean);
      if (host) hosts.push(host[1]);
    });
    (t.match(IOC_RE.email) || []).forEach(function (e) { add('email', e.toLowerCase()); });
    (t.match(IOC_RE.ipv4) || []).forEach(function (ip) { add('ipv4', ip); });
    hosts.concat(t.match(IOC_RE.domain) || []).forEach(function (d) {
      if (/^[A-Z0-9-]+(\.[A-Z0-9-]+)*\.[A-Z]{2,24}$/i.test(d) && isDomain(d)) add('domain', d.toLowerCase());
    });
    (t.match(IOC_RE.sha256) || []).forEach(function (h) { add('sha256', h.toLowerCase()); });
    (t.match(IOC_RE.sha1) || []).forEach(function (h) { add('sha1', h.toLowerCase()); });
    (t.match(IOC_RE.md5) || []).forEach(function (h) { add('md5', h.toLowerCase()); });
    (t.match(IOC_RE.cve) || []).forEach(function (c) { add('cve', c.toUpperCase()); });
    return out;
  }

  // Defanged copy of the text: http -> hxxp, dots in hosts, domains and IPv4 -> [.], @ -> [@]. Hashes and CVE ids stay as they are.
  function defang(text) {
    var t = refang(text);
    t = t.replace(IOC_RE.url, function (u) {
      var clean = trimUrl(u), tail = u.slice(clean.length);
      var m = /^([a-z]+):\/\/([^\/?#]*)(.*)$/i.exec(clean);
      if (!m) return u;
      var scheme = m[1].replace(/^http/i, function (h) { return h[0] === 'H' ? 'HXXP' : 'hxxp'; });
      return scheme + '[://]' + m[2].replace(/\./g, '[.]').replace(/@/g, '[@]') + m[3] + tail;
    });
    t = t.replace(IOC_RE.email, function (e) { return e.replace('@', '[@]').replace(/\./g, '[.]'); });
    t = t.replace(IOC_RE.ipv4, function (ip) { return ip.replace(/\./g, '[.]'); });
    t = t.replace(IOC_RE.domain, function (d) { return isDomain(d) ? d.replace(/\./g, '[.]') : d; });
    return t;
  }

  // SHA-1, SHA-256, SHA-384 and SHA-512 of the same bytes, as lowercase hex (Web Crypto; node crypto under tests).
  var DIGESTS = [['SHA-256', 'sha256'], ['SHA-1', 'sha1'], ['SHA-384', 'sha384'], ['SHA-512', 'sha512']];
  function hexOf(buf) { var a = new Uint8Array(buf), out = ''; for (var i = 0; i < a.length; i++) out += a[i].toString(16).padStart(2, '0'); return out; }
  function allDigests(bytes) {
    var u8 = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes || 0);
    return Promise.all(DIGESTS.map(function (d) {
      if (typeof crypto !== 'undefined' && crypto.subtle && typeof crypto.subtle.digest === 'function') return crypto.subtle.digest(d[0], u8).then(hexOf);
      if (typeof require === 'function') return Promise.resolve(require('crypto').createHash(d[1]).update(u8).digest('hex'));
      return Promise.reject(new Error(d[0] + ' unavailable'));
    })).then(function (hex) { var o = {}; DIGESTS.forEach(function (d, i) { o[d[0]] = hex[i]; }); return o; });
  }

  // PDF document information (ISO 32000-1 section 14.3.3), read inert from plain bytes: no stream is run or inflated.
  // The last value of each key wins, as an incremental update appends a newer Info dictionary.
  var PDF_INFO_KEYS = ['Title', 'Author', 'Subject', 'Keywords', 'Creator', 'Producer', 'CreationDate', 'ModDate'];
  function pdfString(raw) {
    var b = raw;
    if (b.charCodeAt(0) === 0xFE && b.charCodeAt(1) === 0xFF) {
      var out = '';
      for (var i = 2; i + 1 < b.length; i += 2) out += String.fromCharCode((b.charCodeAt(i) << 8) | b.charCodeAt(i + 1));
      return out;
    }
    if (b.charCodeAt(0) === 0xEF && b.charCodeAt(1) === 0xBB && b.charCodeAt(2) === 0xBF) {
      try { return decodeURIComponent(escape(b.slice(3))); } catch (e) { return b.slice(3); }
    }
    return b;
  }
  function pdfLiteral(s) {
    return s.replace(/\\(\r\n|\r|\n)/g, '').replace(/\\([nrtbf()\\]|[0-7]{1,3})/g, function (_, e) {
      var m = { n: '\n', r: '\r', t: '\t', b: '\b', f: '\f' };
      if (m[e]) return m[e];
      if (/^[0-7]+$/.test(e)) return String.fromCharCode(parseInt(e, 8) & 255);
      return e;
    });
  }
  function readPdfValue(t, i) {
    while (i < t.length && /[\s]/.test(t[i])) i++;
    if (t[i] === '(') {
      var depth = 0, j = i, buf = '';
      for (; j < t.length; j++) {
        var c = t[j];
        if (c === '\\') { buf += c + (t[j + 1] || ''); j++; continue; }
        if (c === '(') { if (depth++) buf += c; continue; }
        if (c === ')') { if (--depth === 0) break; buf += c; continue; }
        buf += c;
        if (buf.length > 4000) return null;
      }
      return depth === 0 ? pdfString(pdfLiteral(buf)) : null;
    }
    if (t[i] === '<' && t[i + 1] !== '<') {
      var end = t.indexOf('>', i), hex = end < 0 ? '' : t.slice(i + 1, end).replace(/\s+/g, '');
      if (end < 0 || !/^[0-9A-Fa-f]*$/.test(hex) || hex.length > 8000) return null;
      if (hex.length % 2) hex += '0';
      var s = '';
      for (var k = 0; k < hex.length; k += 2) s += String.fromCharCode(parseInt(hex.substr(k, 2), 16));
      return pdfString(s);
    }
    return null;
  }
  // "D:20230102030405+01'00'" -> "2023-01-02 03:04:05 +01:00"; anything else comes back unchanged.
  function pdfDate(v) {
    var m = /^D:(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?([Zz]|[+-]\d{2}'?\d{2}'?)?/.exec(String(v || ''));
    if (!m) return v;
    var tz = m[7] ? (/^[Zz]$/.test(m[7]) ? ' UTC' : ' ' + m[7].replace(/'/g, '').replace(/^([+-]\d{2})(\d{2})$/, '$1:$2')) : '';
    return m[1] + '-' + (m[2] || '01') + '-' + (m[3] || '01') + (m[4] ? ' ' + m[4] + ':' + (m[5] || '00') + ':' + (m[6] || '00') : '') + tz;
  }
  function pdfInfo(input) {
    var u8 = input instanceof Uint8Array ? input : new Uint8Array(input || 0), t = '';
    for (var i = 0; i < u8.length; i += 8192) t += String.fromCharCode.apply(null, u8.subarray(i, i + 8192));
    var ver = /^%PDF-(\d\.\d)/.exec(t.slice(0, 1024)), info = {};
    PDF_INFO_KEYS.forEach(function (k) {
      var re = new RegExp('/' + k + '(?![A-Za-z0-9])', 'g'), m, val = null;
      while ((m = re.exec(t))) { var v = readPdfValue(t, m.index + m[0].length); if (v !== null) val = v; }
      if (val !== null && val.trim()) info[k] = (k === 'CreationDate' || k === 'ModDate') ? pdfDate(val.trim()) : val.trim().slice(0, 500);
    });
    var pages = (t.match(/\/Type\s*\/Page(?![A-Za-z])/g) || []).length;
    return { isPdf: !!ver, version: ver ? ver[1] : '', encrypted: /\/Encrypt\s/.test(t), objectStreams: /\/Type\s*\/ObjStm/.test(t), xmp: t.indexOf('<x:xmpmeta') >= 0, pages: pages, info: info };
  }

  // Places as GeoJSON (RFC 7946: [longitude, latitude]), KML 2.2 and CSV (formula cells guarded).
  function placesGeoJson(places) {
    return { type: 'FeatureCollection', features: (places || []).map(function (p) {
      return { type: 'Feature', geometry: { type: 'Point', coordinates: [Number(p.lon), Number(p.lat)] }, properties: { name: String(p.label || '') } };
    }) };
  }
  function xmlEsc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]; }).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ''); }
  function placesKml(places, title) {
    var out = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2">', '<Document>', '<name>' + xmlEsc(title || 'IntelInsight places') + '</name>'];
    (places || []).forEach(function (p) {
      out.push('<Placemark><name>' + xmlEsc(p.label || '') + '</name><Point><coordinates>' + Number(p.lon) + ',' + Number(p.lat) + '</coordinates></Point></Placemark>');
    });
    out.push('</Document>', '</kml>');
    return out.join('\n') + '\n';
  }
  function csvCell(v) {
    var s = String(v == null ? '' : v);
    if (/^[=+\-@\t\r]/.test(s) && !/^-?\d+(\.\d+)?$/.test(s)) s = "'" + s;
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }
  function placesCsv(places) {
    return ['name,latitude,longitude'].concat((places || []).map(function (p) { return [csvCell(p.label), csvCell(p.lat), csvCell(p.lon)].join(','); })).join('\r\n') + '\r\n';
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
    exportStixBundle: exportStixBundle,
    refang: refang,
    defang: defang,
    extractIndicators: extractIndicators,
    IOC_KINDS: IOC_KINDS,
    allDigests: allDigests,
    pdfInfo: pdfInfo,
    pdfDate: pdfDate,
    placesGeoJson: placesGeoJson,
    placesKml: placesKml,
    placesCsv: placesCsv
  };
});
