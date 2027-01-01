'use strict';
/* Turns a corpus object into the page's two data parts, in the container format src/logic.js reads.
   corpus: {built, targetCast,
     people:{qid:{name,image?}}, // image: plain Wikimedia filename or 'tm:<relpath>'
     titles:[{kind,q,name,year,lang,imdb?,links,image?, // image: plain filename, 'logo:<filename>', or 'tm:<relpath>'
       cast:[{q,role}], seasons?:[{n,cast:[{q,role}],eps:[{n,name,cast:[{q,role}]}]}]}]}
   No dependencies; the same corpus always packs to the same bytes. */
const zlib = require('node:zlib');

const uvarint = (out, v) => {
  while (v >= 128) { out.push((v % 128) | 128); v = Math.floor(v / 128); }
  out.push(v);
};
const varints = arr => { const out = []; for (const v of arr) uvarint(out, v); return Buffer.from(out); };
const zigzags = arr => varints(arr.map(v => v < 0 ? -v * 2 - 1 : v * 2));
const u24 = arr => Buffer.from([0, 8, 16].flatMap(s => arr.map(v => (v >>> s) & 255)));
const streams = list => Buffer.concat(list.flatMap(b => { const len = []; uvarint(len, b.length); return [Buffer.from(len), b]; }));
const esc = s => String(s).replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/\r/g, '\\r').replace(/\0/g, '\\0');
const lines = arr => arr.map(esc).join('\n');
const deltas = arr => arr.map((v, i) => i ? v - arr[i - 1] : v);

/* Keep raw 'tm:' and 'logo:' prefixes unencoded; encode only Wikimedia filenames. */
const imagePath = (file, width = 200, allowLogo = false) => {
  if (!file) return '';
  if (file.startsWith('tm:')) return file;
  if (file.startsWith('logo:')) return 'logo:' + encodeURIComponent(file.slice(5)) + '?width=' + width;
  if (allowLogo && /\.svg$/i.test(file)) return 'logo:' + encodeURIComponent(file) + '?width=' + width;
  return encodeURIComponent(file) + '?width=' + width;
};

function brotli(buf) {
  return zlib.brotliCompressSync(buf, { params: {
    [zlib.constants.BROTLI_PARAM_QUALITY]: 11,
    [zlib.constants.BROTLI_PARAM_LGWIN]: 24,
    [zlib.constants.BROTLI_PARAM_SIZE_HINT]: buf.length,
  } });
}
/* lenText, lenInts, both compressed; the image path table that follows is left empty (all paths are exceptions). */
function container(sections, ints) {
  const text = brotli(Buffer.from(sections.join('\0'), 'utf8')), nums = brotli(streams(ints));
  const head = Buffer.alloc(8);
  head.writeUInt32LE(text.length, 0);
  head.writeUInt32LE(nums.length, 4);
  const all = Buffer.concat([head, text, nums]);
  return { b64: all.toString('base64'), n: all.length };
}

/* Role tokens: 0 none, 1 the next new role, else a role seen before (index + 1). */
function roleTable(first) {
  const seen = new Map(), added = [];
  return {
    added,
    token(role) {
      if (!role) return 0;
      if (seen.has(role)) return seen.get(role) + 1;
      seen.set(role, first + added.length);
      added.push(role);
      return 1;
    },
    seen,
  };
}

function pack(corpus) {
  const known = q => Object.prototype.hasOwnProperty.call(corpus.people, q);
  const clean = cast => { const once = new Set(); return (cast || []).filter(c => known(c.q) && !once.has(c.q) && once.add(c.q)); };
  const titles = corpus.titles.map(t => ({ ...t, cast: clean(t.cast) })).filter(t => t.cast.length).sort((a, b) => a.q - b.q);
  const rank = new Map([...titles].sort((a, b) => b.links - a.links || a.q - b.q).map((t, i) => [t.q, i + 1]));

  const coreIds = [...new Set(titles.flatMap(t => t.cast.map(c => c.q)))].sort((a, b) => a - b);
  const coreAt = new Map(coreIds.map((q, i) => [q, i]));
  const credits = new Map();
  for (const t of titles) for (const c of t.cast) credits.set(c.q, (credits.get(c.q) || 0) + 1);

  const roles = roleTable(1); // index 0 is "no role"
  const cPi = [], cRi = [];
  for (const t of titles) for (const c of t.cast) { cPi.push(coreAt.get(c.q)); cRi.push(roles.token(c.role)); }
  const nRoles = 1 + roles.added.length;

  /* Season and episode casts. People who are only guests are appended after the core people. */
  const seasons = titles.flatMap((t, ti) => (t.seasons || [])
    .map(s => ({ ti, n: s.n, cast: clean(s.cast), eps: [...s.eps].sort((a, b) => a.n - b.n).map(e => ({ ...e, cast: clean(e.cast) })) }))
    .filter(s => s.eps.length)
    .sort((a, b) => a.n - b.n));
  const extraIds = [...new Set(seasons.flatMap(s => [...s.cast, ...s.eps.flatMap(e => e.cast)].map(c => c.q)))]
    .filter(q => !coreAt.has(q)).sort((a, b) => a - b);
  const at = new Map(coreAt);
  extraIds.forEach((q, i) => at.set(q, coreIds.length + i));

  const epRoles = roleTable(nRoles);
  for (const [role, i] of roles.seen) epRoles.seen.set(role, i);
  const regCnt = [], regPi = [], regRi = [], epCnt = [], epNumD = [], epNames = [], gCnt = [], gPi = [], gRi = [];
  for (const s of seasons) {
    regCnt.push(s.cast.length);
    for (const c of s.cast) { regPi.push(at.get(c.q)); regRi.push(epRoles.token(c.role)); }
    epCnt.push(s.eps.length);
    epNumD.push(...deltas(s.eps.map(e => e.n)));
    for (const e of s.eps) {
      epNames.push(e.name || '');
      gCnt.push(e.cast.length);
      for (const c of e.cast) { gPi.push(at.get(c.q)); gRi.push(epRoles.token(c.role)); }
    }
  }

  const images = ids => {
    const where = [], what = [];
    ids.forEach((q, i) => {
      const img = corpus.people[q].image;
      if (img) {
        const p = imagePath(img, 200, false);
        if (p) { where.push(i); what.push(p); }
      }
    });
    return { where, what };
  };
  const coreImg = images(coreIds), extraImg = images(extraIds);
  titles.forEach((t, i) => {
    if (t.image) {
      const p = imagePath(t.image, 300, true);
      if (p) { coreImg.where.push(coreIds.length + i); coreImg.what.push(p); }
    }
  });
  const imdbEx = [], imdbText = [];
  const imdbNum = titles.map((t, i) => {
    const m = /^tt(\d+)$/.exec(t.imdb || ''), n = m ? Number(m[1]) : 0;
    if (t.imdb && (!n || 'tt' + String(n).padStart(7, '0') !== t.imdb)) { imdbEx.push(i); imdbText.push(t.imdb); return 0; }
    return n;
  });

  const meta = {
    v: 5, built: corpus.built, img: 'https://commons.wikimedia.org/wiki/Special:FilePath/', prof: '', post: '',
    targetCast: corpus.targetCast,
    movies: titles.filter(t => t.kind === 0).length, shows: titles.filter(t => t.kind === 1).length,
    people: coreIds.length, credits: cPi.length, episodes: epNames.length, nRoles,
    epTitles: [...new Set(seasons.map(s => s.ti))],
  };
  const core = container(
    [JSON.stringify(meta), lines(['', ...roles.added]), lines(coreIds.map(q => corpus.people[q].name)),
      lines(titles.map(t => t.name)), lines(titles.map(t => t.lang || '')), lines(imdbText), lines(coreImg.what)],
    [varints(deltas(coreIds)), varints(coreIds.map(q => credits.get(q))), varints(titles.map(t => t.kind)),
      varints(titles.map(t => t.q)), varints(titles.map(t => t.year || 0)), varints(titles.map(t => rank.get(t.q))),
      varints(titles.map(() => 0)), varints(titles.map(t => t.cast.length)),
      varints(titles.map(t => t.cast.length < corpus.targetCast ? 2 : 1)), varints(imdbNum), varints(imdbEx),
      varints(coreImg.where), varints(titles.map(t => t.cast.length)), u24(cPi), varints(cRi), zigzags(cPi.map(() => 0))]);
  const episodes = container(
    [lines(epRoles.added), lines(extraIds.map(q => corpus.people[q].name)), lines(epNames), lines(extraImg.what)],
    [varints(deltas(extraIds)), varints(extraIds.map(() => 0)), varints(extraImg.where),
      varints(deltas(seasons.map(s => s.ti))), varints(seasons.map(s => s.n)), varints(regCnt), u24(regPi),
      varints(regRi), varints(epCnt), zigzags(epNumD), varints(gCnt), u24(gPi), varints(gRi),
      varints([epRoles.added.length])]);
  return { core, episodes };
}

module.exports = { pack, imagePath };
