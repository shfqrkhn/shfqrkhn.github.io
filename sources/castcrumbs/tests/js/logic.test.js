const test = require('node:test');
const assert = require('node:assert/strict');
const zlib = require('node:zlib');
const L = require('../../src/logic.js');
const { parseImgPath, posterTint, initials, TVMAZE_IMG_BASE, TVMAZE_CREDIT_URL } = require('../../src/app.js');

// people: [tmdb, name, profile, credits]; titles: [kind,tmdb,name,year,lang,imdb,rank,rating,poster,kept,status]
const D = {
  meta: {built: '2026-12-18'},
  roles: ['', 'Lead', 'Side', 'Guest A', 'Guest B'],
  people: [[1,'Ann','/a',10],[2,'Bob','/b',5],[3,'Cy',0,0],[4,'Di','/d',2]],
  titles: [
    [0,10,'Alpha',1999,'en','ttA',2,8,'/p',3,1],
    [1,20,'Beta Show',2005,'en','ttB',1,9,'/q',3,1],
    [0,30,'Gamma',2010,'fr','ttC',0,7,'/r',2,2],
  ],
  credits: [[0,0,1,0],[0,1,2,1],[1,0,1,0],[1,2,2,1],[2,0,1,0],[2,3,2,1]],
  seasons: [[1,1,[[0,1]],[[1,'Pilot',[[1,3],[2,4]]],[2,'Two',[[1,3]]]]]],
};
const idx = L.buildIndexes(D);

test('norm and match', () => {
  assert.equal(L.norm('  Café – Noir! '), 'café noir');
  assert.ok(L.match('The Wire 2002', 'wire 2002'));
  assert.ok(!L.match('The Wire', 'sopranos'));
  assert.ok(L.match('anything', ''));
});

test('indexes sort cast by billing order', () => {
  assert.deepEqual(idx.byTitle[0].map(ci => D.credits[ci][1]), [0,1]);
  assert.equal(idx.byPerson[0].length, 3);
  assert.equal(idx.seasonsByTitle.get(1)[0].n, 1);
});

test('scopeCast: whole show, season, episode', () => {
  const whole = L.scopeCast(D, idx, 1, null);
  assert.equal(whole.level, 'show');
  assert.deepEqual(whole.rows.map(r => r.pi), [0,2]);
  const s1 = L.scopeCast(D, idx, 1, {season:1});
  assert.equal(s1.level, 'season');
  assert.deepEqual(s1.rows.map(r => [r.pi, r.tier, r.n]), [[0,'regular',0],[1,'guest',2],[2,'guest',1]]);
  const e1 = L.scopeCast(D, idx, 1, {season:1, episode:1});
  assert.equal(e1.level, 'episode');
  assert.equal(e1.episodeName, 'Pilot');
  assert.deepEqual(e1.rows.map(r => r.pi), [0,1,2]);
  const e2 = L.scopeCast(D, idx, 1, {season:1, episode:2});
  assert.deepEqual(e2.rows.map(r => r.pi), [0,1]);
  assert.equal(L.scopeCast(D, idx, 1, {season:9}).level, 'show');
});

test('alsoSeenIn excludes self, ranks, unranked last', () => {
  assert.deepEqual(L.alsoSeenIn(D, idx, 0, 0), [1, 2]);
  assert.deepEqual(L.alsoSeenIn(D, idx, 0, 1, 1), [0]);
  assert.deepEqual(L.alsoSeenIn(D, idx, 1, 0), []);
});

test('searchTitles and recents', () => {
  assert.deepEqual(L.searchTitles(D, ''), [1,0,2]);
  assert.deepEqual(L.searchTitles(D, 'gam'), [2]);
  assert.deepEqual(L.pushRecent([1,2,3], 2, 3), [2,1,3]);
  assert.deepEqual(L.pushRecent([1,2,3], 9, 3), [9,1,2]);
});

test('bfsDegrees respects cap and hubs-only', () => {
  const r = L.bfsDegrees(D, idx, 0, 6, 10, true);
  assert.deepEqual(r.nodes.map(n => n.id).sort(), []); // Bob/Cy/Di have one title each: not hubs
  const all = L.bfsDegrees(D, idx, 0, 6, 10, false);
  assert.equal(all.nodes.length, 3);
  assert.ok(all.nodes.every(n => n.dist === 1));
  assert.equal(L.bfsDegrees(D, idx, 0, 6, 2, false).nodes.length, 2);
  assert.equal(L.defaultGraphFocus(idx), 0);
});

test('guideSeed carries scope and tiers', () => {
  const whole = L.guideSeed(D, idx, 1, null);
  assert.deepEqual(whole.scope, {level:'show'});
  assert.equal(whole.cast[0].tier, undefined);
  const s = L.guideSeed(D, idx, 1, {season:1});
  assert.deepEqual(s.scope, {level:'season', season:1});
  assert.deepEqual(s.cast.map(c => [c.name, c.tier, c.episodes_in_scope]), [['Ann','regular',undefined],['Bob','guest',2],['Cy','guest',1]]);
  assert.equal(s.cast[2].profile_path, null);
  const e = L.guideSeed(D, idx, 1, {season:1, episode:2});
  assert.deepEqual(e.scope, {level:'episode', season:1, episode:2, episode_name:'Two'});
  assert.match(L.formatGuideRequest(e), /Beta Show \(2005\), season 1, episode 2 \(Two\)/);
  assert.match(L.formatGuideRequest(whole), /CastCrumbs Atlas cast note/);
});

test('b64decode checks the decoded length', () => {
  assert.deepEqual(Array.from(L.b64decode('AAEC//7/', 6)), [0,1,2,255,254,255]);
  assert.deepEqual(Array.from(L.b64decode('', 0)), []);
  assert.throws(() => L.b64decode('AAEC', 4));
});

test('addEpisodes appends people and roles without moving core indexes', () => {
  const core = {meta:{people:2}, roles:['','Lead'], people:[[1,'A',0,0],[2,'B',0,0]], titles:[[1,5,'S',2000,'en','x',1,8,0,2,1]], credits:[[0,0,1,0],[0,1,1,1]]};
  const ix = L.buildIndexes(core);
  assert.equal(ix.byPerson.length, 2);
  assert.equal(ix.seasonsByTitle.size, 0);
  L.addEpisodes(core, ix, {roles:['Cop'], people:[[9,'G',0,0]], seasons:[[0,1,[[0,1]],[[1,'Pilot',[[2,2]]]]]]});
  assert.equal(ix.byPerson.length, 3); assert.equal(ix.byPerson[2].length, 0);
  assert.equal(core.people.length, 3); assert.equal(core.roles[2], 'Cop');
  assert.equal(ix.seasonsByTitle.get(0)[0].eps[0][1], 'Pilot');
  const sc = L.scopeCast(core, ix, 0, {season:1, episode:1});
  assert.ok(sc.rows.some(r => r.pi === 2 && r.role === 'Cop'));
});

test('parseRoute: valid routes, strict digits, range, fallback', () => {
  assert.deepEqual(L.parseRoute('#/title/2', 3, 4), {v:'watch', title:2, person:null, oA:null, oB:null});
  assert.equal(L.parseRoute('#/title/3', 3, 4).title, null);
  assert.equal(L.parseRoute('#/title/0x1', 3, 4).title, null);
  assert.equal(L.parseRoute('#/title/1e0', 3, 4).title, null);
  assert.deepEqual(L.parseRoute('#/person/3', 3, 4), {v:'people', title:null, person:3, oA:null, oB:null});
  assert.equal(L.parseRoute('#/person/4', 3, 4).v, 'watch');
  assert.equal(L.parseRoute('#/graph/1', 3, 4).person, 1);
  assert.equal(L.parseRoute('#/overlap/_/2', 3, 4).oB, 2);
  assert.equal(L.parseRoute('#/overlap/1/2', 3, 4).oA, 1);
  assert.equal(L.parseRoute('#/data', 3, 4).v, 'data');
  for (const bad of ['', '#', '#/bogus', '#/title', '#/title/-1', null, undefined]) assert.equal(L.parseRoute(bad, 3, 4).v, 'watch');
});

test('routeOf round-trips parseRoute', () => {
  for (const h of ['#/watch', '#/title/2', '#/people', '#/person/3', '#/graph', '#/graph/1', '#/overlap', '#/overlap/1', '#/overlap/1/2', '#/overlap/_/2', '#/data']) {
    assert.equal(L.routeOf(L.parseRoute(h, 3, 4)), h);
  }
});

test('guideSeed names Wikidata items', () => {
  const seed = L.guideSeed(D, idx, 0, null);
  assert.equal(seed.production.wikidata_id, 'Q10');
  assert.equal(seed.cast[0].wikidata_id, 'Q1');
  assert.doesNotMatch(JSON.stringify(seed), /tmdb|billing/);
});

test('recent titles are kept by Wikidata id, so they survive a data refresh', () => {
  assert.equal(L.titleKey(D.titles[0]), 'movie:10');
  assert.deepEqual(L.recentIndexes(D, ['movie:10', 'movie:999999', 0, null]), [0]);
  assert.deepEqual(L.recentIndexes(D, 'junk'), []);
});

test('parseImgPath supports plain Wikimedia, logo:, tm:, and rejects invalid inputs', () => {
  const meta = { img: 'https://commons.wikimedia.org/wiki/Special:FilePath/', prof: '', post: '' };
  assert.deepEqual(parseImgPath(0, meta, 'poster'), { url: null, isLogo: false, isTvmaze: false, creditUrl: null });
  assert.deepEqual(parseImgPath('', meta, 'profile'), { url: null, isLogo: false, isTvmaze: false, creditUrl: null });
  assert.deepEqual(parseImgPath(null, meta, 'profile'), { url: null, isLogo: false, isTvmaze: false, creditUrl: null });

  assert.deepEqual(parseImgPath('Foo%20Bar.jpg?width=200', meta, 'profile'), {
    url: 'https://commons.wikimedia.org/wiki/Special:FilePath/Foo%20Bar.jpg?width=200',
    isLogo: false,
    isTvmaze: false,
    creditUrl: 'https://commons.wikimedia.org/wiki/File:Foo%20Bar.jpg',
  });
  assert.deepEqual(parseImgPath('Series:Title.jpg?width=200', meta, 'poster'), {
    url: 'https://commons.wikimedia.org/wiki/Special:FilePath/Series:Title.jpg?width=200',
    isLogo: false,
    isTvmaze: false,
    creditUrl: 'https://commons.wikimedia.org/wiki/File:Series:Title.jpg',
  });
  assert.deepEqual(parseImgPath('logo:Show%20Logo.svg?width=300', meta, 'poster'), {
    url: 'https://commons.wikimedia.org/wiki/Special:FilePath/Show%20Logo.svg?width=300',
    isLogo: true,
    isTvmaze: false,
    creditUrl: 'https://commons.wikimedia.org/wiki/File:Show%20Logo.svg',
  });
  assert.deepEqual(parseImgPath('tm:medium_portrait/633/1584736.jpg', meta, 'poster'), {
    url: TVMAZE_IMG_BASE + 'medium_portrait/633/1584736.jpg',
    isLogo: false,
    isTvmaze: true,
    creditUrl: TVMAZE_CREDIT_URL,
  });
  assert.deepEqual(parseImgPath('tm:/medium_portrait/1/2.jpg', meta, 'poster'), {
    url: TVMAZE_IMG_BASE + 'medium_portrait/1/2.jpg',
    isLogo: false,
    isTvmaze: true,
    creditUrl: TVMAZE_CREDIT_URL,
  });
  assert.equal(parseImgPath('tm:', meta, 'poster').url, null);
  assert.equal(parseImgPath('tm:../secret.jpg', meta, 'poster').url, null);
  assert.equal(parseImgPath('tm:a\\b.jpg', meta, 'poster').url, null);
  assert.equal(parseImgPath('tm:https://evil.test/x.jpg', meta, 'poster').url, null);
  assert.equal(parseImgPath('logo:', meta, 'poster').url, null);
  assert.equal(parseImgPath('logo:https://evil.test/x.svg', meta, 'poster').url, null);
  assert.equal(parseImgPath('https://evil.test/x.jpg', meta, 'poster').url, null);
  assert.equal(parseImgPath('//evil.test/x.jpg', meta, 'poster').url, null);
  assert.equal(parseImgPath('Foo.jpg?width=200', {}, 'poster').url, null);
  assert.equal(parseImgPath('tm:medium_portrait/1/2.jpg', {}, 'poster').url, TVMAZE_IMG_BASE + 'medium_portrait/1/2.jpg');

  const metaSub = { img: 'https://commons.wikimedia.org/wiki/Special:FilePath/', prof: 'p/', post: 't/' };
  assert.equal(parseImgPath('a.jpg', metaSub, 'profile').url, 'https://commons.wikimedia.org/wiki/Special:FilePath/p/a.jpg');
  assert.equal(parseImgPath('logo:b.svg', metaSub, 'poster').url, 'https://commons.wikimedia.org/wiki/Special:FilePath/t/b.svg');
});

test('posterTint and initials are deterministic and bounded', () => {
  const t1 = posterTint(1077, 'Star Trek: The Original Series');
  const t2 = posterTint(1077, 'Star Trek: The Original Series');
  assert.equal(t1, t2);
  assert.ok(Number.isInteger(t1) && t1 >= 0 && t1 < 12);
  assert.equal(initials('Star Trek: The Original Series'), 'ST');
  assert.equal(initials(''), '');
});

test('export payload carries mixed-source credits and change notice without mutating data', () => {
  const data = { meta: { built: '2027-01-01' }, titles: [['Neuromancer']] };
  const exported = L.addExportMetadata(data);

  assert.deepEqual(exported.titles, data.titles);
  assert.deepEqual(data, { meta: { built: '2027-01-01' }, titles: [['Neuromancer']] });
  assert.deepEqual(exported.exportMetadata, {
    schema: 1,
    built: '2027-01-01',
    sources: [
      { name: 'Wikidata structured data', url: 'https://www.wikidata.org/wiki/Wikidata:Licensing', license: 'CC0' },
      { name: 'TVmaze public API', url: 'https://www.tvmaze.com/api', license: 'CC BY-SA 4.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/' },
      { name: 'Wikimedia Commons media', url: 'https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia', license: 'varies by file; see each Commons file page' },
    ],
    changes: 'Selected recent TVmaze show and cast records were filtered, matched, merged with Wikidata data, and repacked into this snapshot.',
  });
});

test('unpackV5Core round-trips plain Wikimedia, logo:, tm:, and 0 across people and titles', () => {
  const uvarint = (out, v) => { while (v >= 128) { out.push((v % 128) | 128); v = Math.floor(v / 128); } out.push(v); };
  const varints = arr => { const out = []; for (const v of arr) uvarint(out, v); return Buffer.from(out); };
  const zigzags = arr => varints(arr.map(v => v < 0 ? -v * 2 - 1 : v * 2));
  const u24 = arr => Buffer.from([0, 8, 16].flatMap(s => arr.map(v => (v >>> s) & 255)));
  const streams = list => Buffer.concat(list.flatMap(b => { const len = []; uvarint(len, b.length); return [Buffer.from(len), b]; }));

  const P = 3, T = 4;
  const meta = {
    v: 5, built: '2027-01-01', img: 'https://commons.wikimedia.org/wiki/Special:FilePath/',
    prof: '', post: '', targetCast: 5, movies: 2, shows: 2, people: P, credits: 4, episodes: 0, nRoles: 2, epTitles: [],
  };
  const exPathIdx = [0, 2, 3, 4, 5]; // people: 0=plain, 1=0, 2=tm:; titles(offset P=3): 3=logo:, 4=tm:, 5=plain, 6=0
  const exPaths = [
    'Alice.jpg?width=200',
    'tm:medium_portrait/1/alice.jpg',
    'logo:Show_Logo.svg?width=300',
    'tm:medium_portrait/633/1584736.jpg',
    'Movie_Poster.jpg?width=300',
  ];
  const textBytes = Buffer.from([
    JSON.stringify(meta),
    '\nLead',
    'Alice\nBob\nCara',
    'Show Logo\nShow TM\nMovie Wiki\nMovie None',
    'en\nen\nen\nen',
    '',
    exPaths.join('\n'),
  ].join('\0'), 'utf8');
  const intsBytes = streams([
    varints([10, 10, 10]),
    varints([2, 1, 1]),
    varints([1, 1, 0, 0]),
    varints([100, 200, 300, 400]),
    varints([2020, 2021, 2022, 2023]),
    varints([1, 2, 3, 4]),
    varints([0, 0, 0, 0]),
    varints([1, 1, 1, 1]),
    varints([2, 2, 2, 2]),
    varints([1, 2, 3, 4]),
    varints([]),
    varints(exPathIdx),
    varints([1, 1, 1, 1]),
    u24([0, 1, 2, 0]),
    varints([1, 0, 0, 0]),
    zigzags([0, 0, 0, 0]),
  ]);
  const rawPaths = Buffer.alloc(Math.ceil(((P + T) * 161) / 8));
  const unpacked = L.unpackV5Core(textBytes, intsBytes, rawPaths);
  assert.deepEqual(unpacked.people.map(p => p[2]), ['Alice.jpg?width=200', 0, 'tm:medium_portrait/1/alice.jpg']);
  assert.deepEqual(unpacked.titles.map(t => t[8]), [
    'logo:Show_Logo.svg?width=300',
    'tm:medium_portrait/633/1584736.jpg',
    'Movie_Poster.jpg?width=300',
    0,
  ]);
  assert.equal(zlib.brotliDecompressSync(zlib.brotliCompressSync(textBytes)).equals(textBytes), true);
});
