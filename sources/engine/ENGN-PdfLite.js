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

  // The same text as lines, each with its type size and height, for callers that rebuild headings and paragraphs.
  // Follows Tf, Tm, Td, TD, TL, T*, ' and "; page transforms (cm) and rotation are ignored.
  function linesFromContent(str) {
    var tok = /\((?:\\[\s\S]|[^\\()]|\((?:\\[\s\S]|[^\\()])*\))*\)|<<|>>|<[^>]*>|\[|\]|%[^\r\n]*|\/[^\s\/\[\]()<>%]*|[^\s\/\[\]()<>%]+/g;
    var lines = [], args = [], array = null, m, text = String(str || ''), on = false;
    var size = 0, scale = 1, lead = 0, x = 0, y = 0;
    function num(n) { return +args[args.length - n] || 0; }
    function show(part) {
      if (!part) return;
      var tall = Math.abs(size * scale), last = lines[lines.length - 1];
      if (last && Math.abs(last.y - y) <= Math.max(tall, last.size) * 0.5) { last.text += ' ' + part; last.size = Math.max(last.size, tall); }
      else lines.push({ text: part, size: tall, y: y });
    }
    function literal(t) { return t && t.charAt(0) === '(' ? decodeLiteral(t.slice(1, -1)) : ''; }
    function next() { y -= lead * scale; }
    while ((m = tok.exec(text)) !== null) {
      var t = m[0], c = t.charAt(0);
      if (c === '%') continue;
      if (!on) { if (t === 'BT') { on = true; x = y = 0; scale = 1; args = []; array = null; } continue; }
      if (t === '[') { array = []; continue; }
      if (t === ']') { args.push(array || []); array = null; continue; }
      if (array) { array.push(t); continue; }
      if (c === '(' || c === '<' || c === '/' || /^[-+.\d]/.test(t)) { args.push(t); continue; }
      if (t === 'ET') on = false;
      else if (t === 'Tf') size = num(1);
      else if (t === 'TL') lead = num(1);
      else if (t === 'Tm') { scale = Math.sqrt(num(4) * num(4) + num(3) * num(3)) || 1; x = num(2); y = num(1); }
      else if (t === 'Td' || t === 'TD') { if (t === 'TD') lead = -num(1); x += num(2) * scale; y += num(1) * scale; }
      else if (t === 'T*') next();
      else if (t === 'Tj') show(literal(args[args.length - 1]));
      else if (t === "'" || t === '"') { next(); show(literal(args[args.length - 1])); }
      else if (t === 'TJ') {
        var all = args[args.length - 1], joined = '';
        if (Array.isArray(all)) all.forEach(function (p) {
          if (p.charAt(0) === '(') joined += literal(p);
          else if (+p < -180 && joined && !/ $/.test(joined)) joined += ' ';   // a wide gap stands for a space
        });
        show(joined);
      }
      args = [];
    }
    return lines.map(function (l) { return { text: l.text.replace(/\s+/g, ' ').trim(), size: l.size, y: l.y }; }).filter(function (l) { return l.text; });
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

  return { decodeLiteral: decodeLiteral, textFromContent: textFromContent, linesFromContent: linesFromContent, extractText: extractText, extractTextSync: extractTextSync };
});
