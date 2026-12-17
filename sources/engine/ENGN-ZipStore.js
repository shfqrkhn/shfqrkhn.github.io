// Omnevum ZipStore: build a ZIP archive with every file stored (no compression), for bundling results that are already compressed
// (PNG, JPEG, WebP, PDF). Format: PKWARE APPNOTE 6.3.x, local headers + central directory + end record; UTF-8 names (flag bit 11);
// no ZIP64, so the whole archive must stay under 4 GiB and 65,535 entries. Same CRC-32 (0xEDB88320) as zlib.
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.OmnevumZipStore = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  var TABLE = (function () {
    var t = new Uint32Array(256);
    for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
    return t;
  })();
  function crc32(bytes) {
    var c = 0xffffffff;
    for (var i = 0; i < bytes.length; i++) c = TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }
  function toBytes(v) {
    if (v instanceof Uint8Array) return v;
    if (v instanceof ArrayBuffer) return new Uint8Array(v);
    if (ArrayBuffer.isView(v)) return new Uint8Array(v.buffer, v.byteOffset, v.byteLength);
    if (typeof v === 'string') return new TextEncoder().encode(v);
    throw new Error('ZIP entries need bytes or text');
  }
  function dosTime(d) {
    var y = Math.max(1980, Math.min(2107, d.getFullYear()));
    return { time: (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1), date: ((y - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate() };
  }
  // Safe, unique entry names: no folders, no leading dots, no control characters; "a.png" twice becomes "a.png" and "a (2).png".
  function uniqueNames(names) {
    var used = Object.create(null);
    return names.map(function (raw) {
      var n = String(raw || 'file').replace(/[\\/]+/g, '_').replace(/[\u0000-\u001f\u007f]/g, '').replace(/^\.+/, '').trim() || 'file';
      // Cut long names in the stem, so the extension survives.
      var dot = n.lastIndexOf('.'), ext = dot > 0 && n.length - dot <= 16 ? n.slice(dot) : '', stem = (ext ? n.slice(0, dot) : n).slice(0, 180 - ext.length), out = stem + ext, i = 2;
      while (used[out.toLowerCase()]) out = stem + ' (' + (i++) + ')' + ext;
      used[out.toLowerCase()] = true;
      return out;
    });
  }
  // files: [{ name, data (Uint8Array | ArrayBuffer | view | string) }]; date: optional Date for every entry. Returns Uint8Array.
  function zipStore(files, date) {
    if (!Array.isArray(files) || !files.length) throw new Error('Nothing to put in the ZIP');
    if (files.length > 65535) throw new Error('Too many files for one ZIP');
    var when = dosTime(date instanceof Date && !isNaN(date) ? date : new Date()), names = uniqueNames(files.map(function (f) { return f.name; }));
    var enc = new TextEncoder(), parts = [], central = [], offset = 0, centralSize = 0;
    files.forEach(function (f, i) {
      var data = toBytes(f.data), name = enc.encode(names[i]), crc = crc32(data);
      var head = new Uint8Array(30 + name.length), h = new DataView(head.buffer);
      h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
      h.setUint16(10, when.time, true); h.setUint16(12, when.date, true); h.setUint32(14, crc, true);
      h.setUint32(18, data.length, true); h.setUint32(22, data.length, true); h.setUint16(26, name.length, true); h.setUint16(28, 0, true);
      head.set(name, 30);
      var cen = new Uint8Array(46 + name.length), c = new DataView(cen.buffer);
      c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true); c.setUint16(10, 0, true);
      c.setUint16(12, when.time, true); c.setUint16(14, when.date, true); c.setUint32(16, crc, true);
      c.setUint32(20, data.length, true); c.setUint32(24, data.length, true); c.setUint16(28, name.length, true);
      c.setUint32(42, offset, true); cen.set(name, 46);
      parts.push(head, data); central.push(cen);
      offset += head.length + data.length; centralSize += cen.length;
      if (offset + centralSize + 22 > 0xffffffff) throw new Error('The ZIP would be larger than 4 GiB');
    });
    var end = new Uint8Array(22), e = new DataView(end.buffer);
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true);
    e.setUint32(12, centralSize, true); e.setUint32(16, offset, true);
    var all = parts.concat(central, [end]), total = 0, pos = 0;
    all.forEach(function (p) { total += p.length; });
    var out = new Uint8Array(total);
    all.forEach(function (p) { out.set(p, pos); pos += p.length; });
    return out;
  }
  return Object.freeze({ crc32: crc32, uniqueNames: uniqueNames, zipStore: zipStore });
});
