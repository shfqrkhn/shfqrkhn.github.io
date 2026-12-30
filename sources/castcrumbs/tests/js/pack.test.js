const test = require('node:test');
const assert = require('node:assert/strict');
const zlib = require('node:zlib');
const L = require('../../src/logic.js');
const { pack } = require('../../scripts/pack.js');

const corpus = {
  built: '2026-12-29', targetCast: 3,
  people: {
    30: { name: 'Cy \\ Back\nslash' }, 10: { name: 'Ann', image: 'Ann Q.jpg' }, 20: { name: 'Bob' }, 40: { name: 'Di', image: 'Di.png' },
  },
  titles: [
    { kind: 0, q: 500, name: 'Alpha', year: 1999, lang: 'en', imdb: 'tt0000123', links: 4, cast: [{ q: 20, role: 'Lead' }, { q: 10, role: '' }] },
    { kind: 1, q: 900, name: 'Beta Show', year: 2005, lang: 'en', imdb: 'tt12345678', links: 90, cast: [{ q: 10, role: 'Lead' }, { q: 30, role: 'Side' }, { q: 20, role: '' }],
      seasons: [{ n: 1, cast: [{ q: 10, role: 'Lead' }], eps: [
        { n: 1, name: 'Pilot', cast: [{ q: 40, role: 'Guest' }, { q: 30, role: 'Side' }] },
        { n: 2, name: 'Two', cast: [] }] }] },
    { kind: 0, q: 600, name: 'No Cast', year: 2000, lang: 'en', imdb: 'tt0000999', links: 99, cast: [{ q: 777, role: '' }] },
  ],
};

function open(part) {
  const bytes = L.b64decode(part.b64, part.n);
  const c = L.splitV5Container(bytes);
  return [zlib.brotliDecompressSync(c.brText), zlib.brotliDecompressSync(c.brInts), c.rawPaths];
}

test('core round-trips through the page reader', () => {
  const out = pack(corpus);
  const D = L.unpackV5Core(...open(out.core));
  assert.deepEqual([D.meta.movies, D.meta.shows, D.meta.people, D.meta.credits, D.meta.targetCast], [1, 1, 3, 5, 3]);
  assert.equal(D.titles.length, 2, 'a title whose cast has no usable person is left out');
  const alpha = D.titles.findIndex(t => t[2] === 'Alpha'), beta = D.titles.findIndex(t => t[2] === 'Beta Show');
  assert.deepEqual(D.titles[alpha].slice(0, 7), [0, 500, 'Alpha', 1999, 'en', 'tt0000123', 2]);
  assert.equal(D.titles[beta][5], 'tt12345678');
  assert.equal(D.titles[beta][6], 1, 'rank follows the number of Wikipedia links');
  assert.deepEqual([D.titles[alpha][10], D.titles[beta][10]], [2, 1]);
  const idx = L.buildIndexes(D);
  const cast = ti => idx.byTitle[ti].map(ci => [D.people[D.credits[ci][1]][1], D.roles[D.credits[ci][2]]]);
  assert.deepEqual(cast(alpha), [['Bob', 'Lead'], ['Ann', '']]);
  assert.deepEqual(cast(beta), [['Ann', 'Lead'], ['Cy \\ Back\nslash', 'Side'], ['Bob', '']]);
  const ann = D.people.find(p => p[1] === 'Ann');
  assert.deepEqual([ann[0], ann[2]], [10, 'Ann%20Q.jpg?width=200']);
  assert.equal(D.people.find(p => p[1] === 'Bob')[2], 0);
});

test('episodes round-trip, with a guest who is in no core cast', () => {
  const out = pack(corpus);
  const D = L.unpackV5Core(...open(out.core));
  const idx = L.buildIndexes(D);
  L.addEpisodes(D, idx, L.unpackV5Ep(...open(out.episodes), D.meta.nRoles));
  const beta = D.titles.findIndex(t => t[2] === 'Beta Show');
  assert.deepEqual(D.meta.epTitles, [beta]);
  const ep = L.scopeCast(D, idx, beta, { season: 1, episode: 1 });
  assert.equal(ep.episodeName, 'Pilot');
  assert.deepEqual(ep.rows.map(r => [D.people[r.pi][1], r.role, r.tier]),
    [['Ann', 'Lead', 'regular'], ['Di', 'Guest', 'guest'], ['Cy \\ Back\nslash', 'Side', 'guest']]);
  assert.equal(D.people.find(p => p[1] === 'Di')[2], 'Di.png?width=200');
});

test('packing is deterministic', () => {
  assert.deepEqual(pack(corpus), pack(JSON.parse(JSON.stringify(corpus))));
});
