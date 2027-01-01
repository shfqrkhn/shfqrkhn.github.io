const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');

const logicPath = [
  process.env.CASTCRUMBS_LOGIC,
  path.resolve(__dirname, '../../src/logic.js'),
  path.resolve(process.cwd(), 'sources/castcrumbs/src/logic.js'),
  path.resolve(process.cwd(), 'shfqrkhn.github.io-main/sources/castcrumbs/src/logic.js'),
].filter(Boolean).find(p => fs.existsSync(p));
assert.ok(logicPath, 'Could not locate logic.js; set CASTCRUMBS_LOGIC');
const L = require(logicPath);
const { pack, imagePath } = require('../../scripts/pack.js');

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

test('title posters pack into allPaths[P + i] preserving plain, logo:, and tm: formats', () => {
  const rich = {
    built: '2027-01-01', targetCast: 3,
    people: {
      10: { name: 'Ann', image: 'Ann Q.jpg' },
      20: { name: 'Bri', image: 'tm:medium_portrait/329/823278.jpg' },
      30: { name: 'Guest', image: 'tm:medium_portrait/1/2.jpg' },
    },
    titles: [
      { kind: 0, q: 100, name: 'Plain Poster', year: 2020, lang: 'en', imdb: 'tt0000100', links: 10, image: 'My Poster.jpg', cast: [{ q: 10, role: 'A' }] },
      { kind: 0, q: 200, name: 'Explicit Logo SVG', year: 2021, lang: 'en', imdb: 'tt0000200', links: 9, image: 'logo:Show Logo.svg', cast: [{ q: 10, role: 'A' }] },
      { kind: 0, q: 300, name: 'Explicit Logo PNG', year: 2022, lang: 'en', imdb: 'tt0000300', links: 8, image: 'logo:Show Logo.png', cast: [{ q: 10, role: 'A' }] },
      { kind: 0, q: 400, name: 'Bare SVG Auto Logo', year: 2023, lang: 'en', imdb: '', links: 7, image: 'Wordmark File.SVG', cast: [{ q: 20, role: 'B' }] },
      { kind: 1, q: 500, name: 'Neuromancer', year: 2027, lang: 'en', imdb: 'tt31512174', links: 9, image: 'tm:medium_portrait/633/1584736.jpg', cast: [{ q: 10, role: 'Case' }, { q: 20, role: 'Molly Millions' }],
        seasons: [{ n: 1, cast: [{ q: 10, role: 'Case' }], eps: [{ n: 1, name: 'Chiba', cast: [{ q: 30, role: 'Wage' }] }] }] },
      { kind: 0, q: 600, name: 'No Poster', year: 2024, lang: 'en', imdb: '', links: 1, cast: [{ q: 10, role: 'A' }] },
    ],
  };
  const out = pack(rich);
  const D = L.unpackV5Core(...open(out.core));
  const byName = Object.fromEntries(D.titles.map(t => [t[2], t]));
  assert.equal(byName['Plain Poster'][8], 'My%20Poster.jpg?width=300');
  assert.equal(byName['Explicit Logo SVG'][8], 'logo:Show%20Logo.svg?width=300');
  assert.equal(byName['Explicit Logo PNG'][8], 'logo:Show%20Logo.png?width=300');
  assert.equal(byName['Bare SVG Auto Logo'][8], 'logo:Wordmark%20File.SVG?width=300');
  assert.equal(byName['Bare SVG Auto Logo'][5], 0, 'missing imdb packs as 0');
  assert.equal(byName['Neuromancer'][8], 'tm:medium_portrait/633/1584736.jpg');
  assert.equal(byName['No Poster'][8], 0);
  assert.equal(D.people.find(p => p[1] === 'Ann')[2], 'Ann%20Q.jpg?width=200');
  assert.equal(D.people.find(p => p[1] === 'Bri')[2], 'tm:medium_portrait/329/823278.jpg');

  const idx = L.buildIndexes(D);
  L.addEpisodes(D, idx, L.unpackV5Ep(...open(out.episodes), D.meta.nRoles));
  assert.equal(D.people.find(p => p[1] === 'Guest')[2], 'tm:medium_portrait/1/2.jpg');

  assert.equal(imagePath('tm:medium_portrait/1/2.jpg', 300, true), 'tm:medium_portrait/1/2.jpg');
  assert.equal(imagePath('logo:A B.svg', 300, true), 'logo:A%20B.svg?width=300');
  assert.equal(imagePath('A B.svg', 300, true), 'logo:A%20B.svg?width=300');
  assert.equal(imagePath('A B.svg', 200, false), 'A%20B.svg?width=200');
});
