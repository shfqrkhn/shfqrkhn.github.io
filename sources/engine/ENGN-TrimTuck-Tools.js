(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumTrimTuck = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var OCR_BUDGET_CAP_BYTES = 25 * 1024 * 1024;
  var OCR_MEASUREMENT = Object.freeze({
    package: 'tesseract.js@7.0.0 + tesseract.js-core@6.1.2',
    license: 'Apache-2.0',
    runtimeBytes: 3118890,
    fastModelBytes: 1900000,
    totalMinBytes: 5018890,
    capBytes: OCR_BUDGET_CAP_BYTES,
    deferred: true,
    reason: 'WASM worker + traineddata fetch conflicts with connect-src none and pushes precache past 15 MB'
  });
  var PDF_BATCH_CONTRACT = Object.freeze({
    batch: 'B',
    operations: ['merge', 'split', 'extract-text', 'reorder', 'rotate'],
    allowedLicences: ['MIT', 'Apache-2.0'],
    remoteRenderAllowed: false
  });

  function toUint8(input) {
    if (input instanceof Uint8Array) return input;
    if (input instanceof ArrayBuffer) return new Uint8Array(input);  // the page hashes blob.arrayBuffer() results
    if (ArrayBuffer.isView(input)) return new Uint8Array(input.buffer, input.byteOffset, input.byteLength);
    if (typeof input === 'string') {
      return typeof TextEncoder !== 'undefined'
        ? new TextEncoder().encode(input)
        : new Uint8Array(Buffer.from(input, 'utf8'));
    }
    throw new Error('Expected Uint8Array or string');
  }

  function hexFromBytes(bytes) {
    var out = '';
    for (var i = 0; i < bytes.length; i++) {
      out += bytes[i].toString(16).padStart(2, '0');
    }
    return out;
  }

  function sha256Hex(input) {
    var bytes = toUint8(input);
    if (typeof crypto !== 'undefined' && crypto.subtle && typeof crypto.subtle.digest === 'function') {
      return crypto.subtle.digest('SHA-256', bytes).then(function (buf) {
        return hexFromBytes(new Uint8Array(buf));
      });
    }
    if (typeof require === 'function') {
      var nodeCrypto = require('crypto');
      return Promise.resolve(nodeCrypto.createHash('sha256').update(bytes).digest('hex'));
    }
    return Promise.reject(new Error('SHA-256 unavailable'));
  }

  function buildExportManifest(input, filename) {
    var bytes = toUint8(input);
    var safeName = String(filename || 'export.bin').replace(/[^A-Za-z0-9._-]/g, '_').slice(0, 128);
    return sha256Hex(bytes).then(function (digest) {
      return {
        schema: 'omnevum-trimtuck-export.v1',
        filename: safeName,
        bytes: bytes.length,
        sha256: digest,
        createdAt: new Date().toISOString()
      };
    });
  }

  // Strip JPEG APP1 (EXIF/XMP) and COM segments without re-encoding image data
  function stripJpegExif(input) {
    var bytes = toUint8(input);
    if (bytes.length < 4 || bytes[0] !== 0xff || bytes[1] !== 0xd8) {
      return bytes;
    }
    var chunks = [bytes.slice(0, 2)];
    var i = 2;
    while (i + 3 < bytes.length && bytes[i] === 0xff) {
      var marker = bytes[i + 1];
      if (marker === 0xda || marker === 0xd9) {
        chunks.push(bytes.slice(i));
        break;
      }
      var segLen = (bytes[i + 2] << 8) | bytes[i + 3];
      if (segLen < 2 || i + 2 + segLen > bytes.length) {
        chunks.push(bytes.slice(i));
        break;
      }
      var isExifOrComment = marker === 0xe1 || marker === 0xfe;
      if (!isExifOrComment) {
        chunks.push(bytes.slice(i, i + 2 + segLen));
      }
      i += 2 + segLen;
    }
    var total = 0;
    for (var c = 0; c < chunks.length; c++) total += chunks[c].length;
    var out = new Uint8Array(total);
    var offset = 0;
    for (var k = 0; k < chunks.length; k++) {
      out.set(chunks[k], offset);
      offset += chunks[k].length;
    }
    return out;
  }

  // The camera's rotation tag (2..8), or 1 when there is none or it cannot be read.
  function jpegOrientation(input) {
    var b = toUint8(input), i = 2;
    while (b.length > 3 && b[0] === 0xff && b[1] === 0xd8 && i + 3 < b.length && b[i] === 0xff && b[i + 1] !== 0xda) {
      var end = i + 2 + ((b[i + 2] << 8) | b[i + 3]);
      if (end <= i + 3 || end > b.length) break;
      if (b[i + 1] === 0xe1 && b[i + 4] === 0x45 && b[i + 5] === 0x78 && b[i + 6] === 0x69 && b[i + 7] === 0x66) {
        var t = i + 10, little = b[t] === 0x49;
        var u16 = function (p) { return little ? b[p] | (b[p + 1] << 8) : (b[p] << 8) | b[p + 1]; };
        var u32 = function (p) { return little ? u16(p) + u16(p + 2) * 65536 : u16(p) * 65536 + u16(p + 2); };
        var dir = t + u32(t + 4);
        for (var n = dir + 2; n + 12 <= end && n < dir + 2 + u16(dir) * 12; n += 12) {
          if (u16(n) === 0x0112) { var v = u16(n + 8); return v >= 2 && v <= 8 ? v : 1; }
        }
      }
      i = end;
    }
    return 1;
  }

  // Put back a tag that holds only the rotation, so a stripped photo still stands the right way up.
  function keepRotation(stripped, orientation) {
    if (!(orientation >= 2 && orientation <= 8)) return stripped;
    var tag = [0xff, 0xe1, 0, 34, 0x45, 0x78, 0x69, 0x66, 0, 0, 0x4d, 0x4d, 0, 42, 0, 0, 0, 8,
      0, 1, 1, 18, 0, 3, 0, 0, 0, 1, 0, orientation, 0, 0, 0, 0, 0, 0];
    var out = new Uint8Array(stripped.length + tag.length);
    out.set(stripped.subarray(0, 2), 0);
    out.set(tag, 2);
    out.set(stripped.subarray(2), 2 + tag.length);
    return out;
  }

  // Bounding box of pixels that differ from the top-left pixel by more than `tolerance` per channel.
  // Transparent pixels count as background when the corner is transparent. Returns the full frame when nothing differs.
  function autoTrimBox(rgba, width, height, tolerance) {
    var w = width | 0, h = height | 0;
    if (w <= 0 || h <= 0 || !rgba || rgba.length < w * h * 4) throw new Error('Bad image buffer');
    var tol = Math.max(0, Math.min(255, Number(tolerance) || 0));
    var bgA = rgba[3], r0 = rgba[0], g0 = rgba[1], b0 = rgba[2];
    var minX = w, minY = h, maxX = -1, maxY = -1;
    for (var y = 0; y < h; y++) {
      for (var x = 0; x < w; x++) {
        var i = (y * w + x) * 4, a = rgba[i + 3], differs;
        if (a === 0 && bgA === 0) differs = false;
        else if (a === 0 || bgA === 0) differs = true;
        else differs = Math.abs(rgba[i] - r0) > tol || Math.abs(rgba[i + 1] - g0) > tol || Math.abs(rgba[i + 2] - b0) > tol;
        if (differs) {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }
    if (maxX < 0) return { x: 0, y: 0, w: w, h: h };
    return { x: minX, y: minY, w: maxX - minX + 1, h: maxY - minY + 1 };
  }

  // Clamp a crop rectangle to the image and keep at least one pixel. A missing or zero w/h means "the rest of the image".
  function clampCrop(c, width, height) {
    var x = Math.max(0, Math.min(width - 1, Math.floor(Number(c.x) || 0)));
    var y = Math.max(0, Math.min(height - 1, Math.floor(Number(c.y) || 0)));
    var w = Math.max(1, Math.min(width - x, Math.floor(Number(c.w) || width)));
    var h = Math.max(1, Math.min(height - y, Math.floor(Number(c.h) || height)));
    return { x: x, y: y, w: w, h: h };
  }

  // True when a JPEG still carries an APP1 (EXIF/XMP) or COM segment before the scan data.
  function jpegHasMetadata(input) {
    var bytes = toUint8(input);
    if (bytes.length < 4 || bytes[0] !== 0xff || bytes[1] !== 0xd8) return false;
    var i = 2;
    while (i + 3 < bytes.length && bytes[i] === 0xff) {
      var marker = bytes[i + 1];
      if (marker === 0xda || marker === 0xd9) return false;
      if (marker === 0xe1 || marker === 0xfe) return true;
      var segLen = (bytes[i + 2] << 8) | bytes[i + 3];
      if (segLen < 2) return false;
      i += 2 + segLen;
    }
    return false;
  }

  // Parse 1-based page range spec like "1-3, 5" into sorted unique 0-based indices.
  function parsePageRanges(spec, totalPages) {
    var total = Math.floor(Number(totalPages) || 0);
    if (total < 1) throw new Error('PDF has no pages');
    var raw = String(spec || '').trim();
    if (!raw) throw new Error('Enter a page range such as 1-2 or 1, 3');
    var seen = Object.create(null);
    var parts = raw.split(',');
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i].trim();
      if (!p) continue;
      var m = /^(\d+)(?:\s*-\s*(\d+))?$/.exec(p);
      if (!m) throw new Error('Bad page range: ' + p);
      var a = parseInt(m[1], 10);
      var b = m[2] ? parseInt(m[2], 10) : a;
      if (a < 1 || b < 1 || a > total || b > total || a > b) {
        throw new Error('Page range out of bounds (1-' + total + '): ' + p);
      }
      for (var n = a; n <= b; n++) seen[n - 1] = true;
    }
    var out = Object.keys(seen).map(function (k) { return parseInt(k, 10); }).sort(function (x, y) { return x - y; });
    if (!out.length) throw new Error('No pages selected');
    return out;
  }

  // Ordered page list for reorder, delete and duplicate: "3, 1-2" -> [2, 0, 1]; "4-2" counts down; repeats are kept.
  function parsePageOrder(spec, totalPages) {
    var total = Math.floor(Number(totalPages) || 0);
    if (total < 1) throw new Error('PDF has no pages');
    var raw = String(spec || '').trim();
    if (!raw) throw new Error('Enter the pages in the order you want, such as 3, 1-2');
    var out = [], parts = raw.split(',');
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i].trim();
      if (!p) continue;
      var m = /^(\d+)(?:\s*-\s*(\d+))?$/.exec(p);
      if (!m) throw new Error('Bad page entry: ' + p);
      var a = parseInt(m[1], 10), b = m[2] ? parseInt(m[2], 10) : a;
      if (a < 1 || b < 1 || a > total || b > total) throw new Error('Page out of bounds (1-' + total + '): ' + p);
      var step = a <= b ? 1 : -1;
      for (var n = a; ; n += step) { out.push(n - 1); if (n === b) break; }
      if (out.length > 5000) throw new Error('Too many pages (5,000 at most)');
    }
    if (!out.length) throw new Error('No pages selected');
    return out;
  }

  function pdfLite() { return typeof require === 'function' ? require('./ENGN-PdfLite.js') : globalThis.OmnevumPdfLite; }  // one parser: sources/engine/ENGN-PdfLite.js
  function decodePdfLiteral(s) { return pdfLite().decodeLiteral(s); }
  // Text of the BT..ET blocks in one content stream (Tj / TJ / ' / ").
  function extractPdfTextFromContent(streamText) { return pdfLite().textFromContent(streamText); }

  // Extract text from raw PDF bytes (uncompressed and FlateDecode streams in Node); the scanner is ENGN-PdfLite's.
  function extractPdfTextOperators(input) {
    return pdfLite().extractTextSync(toUint8(input));
  }

  // Parse simple flowchart DSL: "A[Start] -> B{Check} -> C[Done]" or "A -> B : yes"
  function parseDiagramDsl(source) {
    var lines = String(source || '').split(/\r?\n/);
    var nodeMap = Object.create(null);
    var nodes = [];
    var edges = [];
    function ensureNode(token) {
      var t = token.trim();
      var m = /^([A-Za-z0-9_-]+)(?:\s*(?:\[([^\]]+)\]|{([^}]+)}|\(([^)]+)\)))?$/.exec(t);
      if (!m) return null;
      var id = m[1];
      var shape = m[3] ? 'diamond' : m[4] ? 'round' : 'box';
      var label = (m[2] || m[3] || m[4] || '').trim();
      if (!nodeMap[id]) {
        nodeMap[id] = { id: id, label: label || id, shape: shape };
        nodes.push(nodeMap[id]);
      } else if (label) {
        nodeMap[id].label = label;
        nodeMap[id].shape = shape;
      }
      return id;
    }
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i].trim();
      if (!line || line.indexOf('#') === 0) continue;
      var labelSplit = line.split(/\s*:\s*/);
      var chain = labelSplit[0];
      var edgeLabel = labelSplit.length > 1 ? labelSplit.slice(1).join(': ').trim() : '';
      var parts = chain.split(/\s*->\s*/);
      var prev = null;
      for (var j = 0; j < parts.length; j++) {
        var id = ensureNode(parts[j]);
        if (id && prev) {
          edges.push({ from: prev, to: id, label: j === parts.length - 1 ? edgeLabel : '' });
        }
        if (id) prev = id;
      }
    }
    var cols = Math.max(1, Math.min(3, nodes.length));
    for (var k = 0; k < nodes.length; k++) {
      var col = k % cols;
      var row = Math.floor(k / cols);
      nodes[k].x = 40 + col * 220;
      nodes[k].y = 40 + row * 120;
      nodes[k].w = 150;
      nodes[k].h = 56;
    }
    return { nodes: nodes, edges: edges };
  }

  function checkOcrFileBudget(byteLength) {
    var bytes = Math.max(0, Math.floor(Number(byteLength) || 0));
    var ok = bytes > 0 && bytes <= OCR_BUDGET_CAP_BYTES;
    return {
      ok: ok,
      bytes: bytes,
      capBytes: OCR_BUDGET_CAP_BYTES,
      message: bytes === 0
        ? 'Empty file.'
        : ok
          ? 'Within 25 MiB OCR file cap (WASM OCR deferred under connect-src none / 15 MB precache budget).'
          : 'Exceeds 25 MiB OCR file cap.'
    };
  }

  // Shard Shepherd: Shamir secret sharing over GF(256) (AES polynomial 0x11B, generator 3). Every byte of the
  // secret is the constant term of its own random polynomial of degree K-1; share x holds the values at x.
  // The first 4 bytes of the secret's SHA-256 are split along with it, so a wrong rebuild is noticed; they are
  // never written into a share, so fewer than K shares show nothing except the length.
  var SHARE_MAX_BYTES = 1024, SHARE_MAX_N = 16;
  var GF_EXP = [], GF_LOG = [];
  (function () {
    for (var i = 0, v = 1; i < 255; i++) {
      GF_EXP[i] = GF_EXP[i + 255] = v; GF_LOG[v] = i;
      v ^= (v << 1) ^ (v & 0x80 ? 0x11b : 0);  // v times 3
      v &= 0xff;
    }
  })();
  function gfMul(a, b) { return a && b ? GF_EXP[GF_LOG[a] + GF_LOG[b]] : 0; }
  function gfDiv(a, b) { return a ? GF_EXP[GF_LOG[a] + 255 - GF_LOG[b]] : 0; }
  function randomBytes(n) {
    var out = new Uint8Array(n), source = typeof crypto !== 'undefined' && crypto.getRandomValues ? crypto : require('crypto').webcrypto;
    for (var at = 0; at < n; at += 65536) source.getRandomValues(out.subarray(at, at + 65536));
    return out;
  }
  function toHex(bytes) { return Array.prototype.map.call(bytes, function (b) { return (b < 16 ? '0' : '') + b.toString(16); }).join(''); }
  function fromHex(hex) {
    var out = new Uint8Array(hex.length / 2);
    for (var i = 0; i < out.length; i++) out[i] = parseInt(hex.substr(i * 2, 2), 16);
    return out;
  }
  function shareCheck(text) { return sha256Hex(new TextEncoder().encode(text)).then(function (d) { return d.slice(0, 4); }); }

  function splitSecret(secret, k, n) {
    var bytes = new TextEncoder().encode(String(secret || ''));
    if (!bytes.length) return Promise.reject(new Error('Type a secret first.'));
    if (bytes.length > SHARE_MAX_BYTES) return Promise.reject(new Error('The secret is longer than ' + SHARE_MAX_BYTES + ' bytes. Lock a file instead and split its passphrase.'));
    if (!Number.isInteger(n) || !Number.isInteger(k) || n < 2 || n > SHARE_MAX_N || k < 2 || k > n) {
      return Promise.reject(new Error('Use 2 to ' + SHARE_MAX_N + ' shares, and need at least 2 of them but no more than all of them.'));
    }
    return sha256Hex(bytes).then(function (digest) {
      var whole = new Uint8Array(bytes.length + 4);
      whole.set(bytes); whole.set(fromHex(digest.slice(0, 8)), bytes.length);
      var coefficients = randomBytes(whole.length * (k - 1)), set = toHex(randomBytes(4)), shares = [];
      for (var x = 1; x <= n; x++) {
        var data = new Uint8Array(whole.length);
        for (var i = 0; i < whole.length; i++) {
          var y = 0;
          for (var d = k - 2; d >= 0; d--) y = gfMul(y, x) ^ coefficients[i * (k - 1) + d];
          data[i] = gfMul(y, x) ^ whole[i];
        }
        shares.push('TT1-' + k + '-' + x + '-' + set + '-' + toHex(data));
      }
      return Promise.all(shares.map(function (text) { return shareCheck(text).then(function (c) { return text + '-' + c; }); }));
    });
  }

  function combineShares(list) {
    var texts = Array.from(list || []).map(function (t) { return String(t).replace(/\s+/g, ''); }).filter(Boolean);
    if (!texts.length) return Promise.reject(new Error('Paste the shares first, one per line.'));
    return Promise.all(texts.map(function (text, at) {
      var m = /^TT1-(\d{1,2})-(\d{1,2})-([0-9a-f]{8})-((?:[0-9a-f]{2}){5,})-([0-9a-f]{4})$/i.exec(text);
      var where = 'Line ' + (at + 1);
      if (!m || +m[1] < 2 || +m[2] < 1 || +m[2] > 255) throw new Error(where + ' is not a share made here.');
      var body = 'TT1-' + m[1] + '-' + m[2] + '-' + m[3].toLowerCase() + '-' + m[4].toLowerCase();
      return shareCheck(body).then(function (c) {
        if (c !== m[5].toLowerCase()) throw new Error(where + ' was typed wrong or cut short.');
        return { k: +m[1], x: +m[2], set: m[3].toLowerCase(), data: fromHex(m[4]) };
      });
    })).then(function (shares) {
      var first = shares[0], seen = {};
      shares.forEach(function (s) {
        if (s.set !== first.set || s.k !== first.k || s.data.length !== first.data.length) throw new Error('These shares come from different splits.');
        if (seen[s.x]) throw new Error('The same share is there twice.');
        seen[s.x] = true;
      });
      if (shares.length < first.k) throw new Error('This secret needs ' + first.k + ' shares; you gave ' + shares.length + '.');
      var whole = new Uint8Array(first.data.length);
      shares.forEach(function (s) {
        var weight = 1;  // Lagrange basis at 0; in GF(256) subtraction is XOR
        shares.forEach(function (o) { if (o !== s) weight = gfMul(weight, gfDiv(o.x, o.x ^ s.x)); });
        for (var i = 0; i < whole.length; i++) whole[i] ^= gfMul(s.data[i], weight);
      });
      var secret = whole.subarray(0, whole.length - 4);
      return sha256Hex(secret).then(function (digest) {
        if (digest.slice(0, 8) !== toHex(whole.subarray(secret.length))) throw new Error('The shares do not fit together. One of them is wrong.');
        return new TextDecoder().decode(secret);
      });
    });
  }

  return {
    splitSecret: splitSecret,
    combineShares: combineShares,
    OCR_BUDGET_CAP_BYTES: OCR_BUDGET_CAP_BYTES,
    OCR_MEASUREMENT: OCR_MEASUREMENT,
    PDF_BATCH_CONTRACT: PDF_BATCH_CONTRACT,
    sha256Hex: sha256Hex,
    buildExportManifest: buildExportManifest,
    stripJpegExif: stripJpegExif,
    autoTrimBox: autoTrimBox,
    clampCrop: clampCrop,
    jpegHasMetadata: jpegHasMetadata,
    jpegOrientation: jpegOrientation,
    keepRotation: keepRotation,
    parsePageRanges: parsePageRanges,
    parsePageOrder: parsePageOrder,
    extractPdfTextFromContent: extractPdfTextFromContent,
    extractPdfTextOperators: extractPdfTextOperators,
    parseDiagramDsl: parseDiagramDsl,
    checkOcrFileBudget: checkOcrFileBudget
  };
});
