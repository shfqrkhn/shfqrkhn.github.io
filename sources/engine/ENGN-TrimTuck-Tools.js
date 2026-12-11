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

  return {
    OCR_BUDGET_CAP_BYTES: OCR_BUDGET_CAP_BYTES,
    PDF_BATCH_CONTRACT: PDF_BATCH_CONTRACT,
    sha256Hex: sha256Hex,
    buildExportManifest: buildExportManifest,
    stripJpegExif: stripJpegExif,
    autoTrimBox: autoTrimBox,
    clampCrop: clampCrop,
    jpegHasMetadata: jpegHasMetadata
  };
});
