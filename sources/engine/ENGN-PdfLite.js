(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumPdfLite = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  // Inert PDF text: reads the text-showing operators (Tj, TJ, ' and ") inside BT..ET blocks.
  // Nothing in the file runs and nothing loads; compressed streams are inflated with the platform's own deflate.
  // Shared by IntelInsight and TrimTuck (the build inlines this file where a page holds its PDFLITE build marker).

  // Literal string escapes, PDF 1.7 section 7.3.4.2: \n \r \t \b \f \( \) \\ and up to three octal digits.
  function decodeLiteral(s) {
    return String(s).replace(/\\([nrtbf()\\]|[0-7]{1,3})/g, function (_, e) {
      if (e === 'n') return '\n';
      if (e === 'r') return '\r';
      if (e === 't') return '\t';
      if (e === 'b') return '\b';
      if (e === 'f') return '\f';
      if (/^[0-7]{1,3}$/.test(e)) return String.fromCharCode(parseInt(e, 8) & 255);
      return e;
    });
  }

  // Text of every BT..ET block in one content stream, joined by single spaces.
  function textFromContent(str) {
    var chunks = [], btRe = /BT([\s\S]*?)ET/g, bm, text = String(str || '');
    while ((bm = btRe.exec(text)) !== null) {
      var tokRe = /\[([\s\S]*?)\]\s*TJ|\(([^)\\]*(?:\\.[^)\\]*)*)\)\s*(?:Tj|'|")/g, tm;
      while ((tm = tokRe.exec(bm[1])) !== null) {
        if (tm[1] !== undefined) {
          var part = '', sRe = /\(([^)\\]*(?:\\.[^)\\]*)*)\)/g, sm;
          while ((sm = sRe.exec(tm[1])) !== null) part += decodeLiteral(sm[1]);
          if (part) chunks.push(part);
        } else if (tm[2] !== undefined) chunks.push(decodeLiteral(tm[2]));
      }
    }
    return chunks.join(' ').replace(/\s+/g, ' ').trim();
  }

  function toBytes(input) {
    if (input instanceof Uint8Array) return input;
    if (input instanceof ArrayBuffer) return new Uint8Array(input);
    if (ArrayBuffer.isView(input)) return new Uint8Array(input.buffer, input.byteOffset, input.byteLength);
    var s = String(input || ''), out = new Uint8Array(s.length);
    for (var i = 0; i < s.length; i++) out[i] = s.charCodeAt(i) & 255;
    return out;
  }
  function latin1(u8) { var s = ''; for (var i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]); return s; }

  // One deflate stream to latin-1 text; '' when it is not deflate or the platform has no inflater.
  function inflate(u8) {
    if (typeof DecompressionStream !== 'undefined' && typeof Response !== 'undefined' && typeof Blob !== 'undefined') {
      return new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()
        .then(function (b) { return latin1(new Uint8Array(b)); }, function () { return ''; });
    }
    if (typeof require === 'function') {
      try { return Promise.resolve(require('zlib').inflateSync(u8).toString('latin1')); } catch (e) { return Promise.resolve(''); }
    }
    return Promise.resolve('');
  }

  // All text in a PDF (ArrayBuffer, typed array or latin-1 string): uncompressed text first, then each stream's, without repeats.
  function extractText(input) {
    var str = latin1(toBytes(input)), parts = [], direct = textFromContent(str);
    if (direct) parts.push(direct);
    var jobs = [], re = /stream\r?\n([\s\S]*?)\r?\nendstream/g, m;
    while ((m = re.exec(str)) !== null) jobs.push(inflate(toBytes(m[1])));
    return Promise.all(jobs).then(function (texts) {
      texts.forEach(function (inf) { var t = textFromContent(inf); if (t && parts.indexOf(t) < 0) parts.push(t); });
      return parts.join('\n').trim();
    });
  }

  // The same, synchronously, where Node's zlib is present (the cores' tests and tools); '' streams that do not inflate are skipped.
  function extractTextSync(input) {
    var str = latin1(toBytes(input)), parts = [], direct = textFromContent(str);
    if (direct) parts.push(direct);
    if (typeof require === 'function') {
      var zlib = require('zlib'), re = /stream\r?\n([\s\S]*?)\r?\nendstream/g, m;
      while ((m = re.exec(str)) !== null) {
        try {
          var t = textFromContent(zlib.inflateSync(Buffer.from(m[1], 'latin1')).toString('latin1'));
          if (t && parts.indexOf(t) < 0) parts.push(t);
        } catch (e) {}
      }
    }
    return parts.join('\n').trim();
  }

  return { decodeLiteral: decodeLiteral, textFromContent: textFromContent, extractText: extractText, extractTextSync: extractTextSync };
});
