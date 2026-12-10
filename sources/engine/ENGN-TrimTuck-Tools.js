(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumTrimTuck = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var OCR_BUDGET_CAP_BYTES = 25 * 1024 * 1024;
  var PDF_BATCH_CONTRACT = Object.freeze({
    batch: 'B',
    operations: ['merge', 'split', 'extract-text'],
    allowedLicences: ['MIT', 'Apache-2.0'],
    remoteRenderAllowed: false
  });

  function toUint8(input) {
    if (input instanceof Uint8Array) return input;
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

  return {
    OCR_BUDGET_CAP_BYTES: OCR_BUDGET_CAP_BYTES,
    PDF_BATCH_CONTRACT: PDF_BATCH_CONTRACT,
    sha256Hex: sha256Hex,
    buildExportManifest: buildExportManifest,
    stripJpegExif: stripJpegExif
  };
});
