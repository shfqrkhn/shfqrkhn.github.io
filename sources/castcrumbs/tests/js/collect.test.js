const test = require('node:test');
const assert = require('node:assert/strict');
const C = require('../../scripts/collect.js');

const wd = q => '<http://www.wikidata.org/entity/' + q + '>';
const wdt = p => '<http://www.wikidata.org/prop/direct/' + p + '>';
const cm = f => '<http://commons.wikimedia.org/wiki/Special:FilePath/' + f + '>';
const tsv = (head, ...lines) => C.rows([head.map(h => '?' + h).join('\t'), ...lines.map(l => l.join('\t'))].join('\n') + '\n');

test('rows reads IRIs, tagged and typed literals, bare values, escapes and blanks', () => {
  assert.deepEqual(tsv(['a', 'b', 'c', 'd', 'e'],
    [wd('Q1'), '"Say \\"hi\\"\\t\\\\now"@en', '"3"^^<http://www.w3.org/2001/XMLSchema#int>', '1999-01-01T00:00:00Z', '']),
  [{ a: wd('Q1').slice(1, -1), b: 'Say "hi"\t\\now', c: '3', d: '1999-01-01T00:00:00Z', e: '' }]);
});

const sets = () => ({
  titles: tsv(['t', 'c', 'imdb', 'en', 'mul', 'links', 'd', 's'],
    [wd('Q500'), wd('Q11424'), '"nm0000001"', '"Alpha"@en', '', '7', '2001-05-01T00:00:00Z', ''],
    [wd('Q500'), wd('Q11424'), '"tt0000123"', '"Alpha"@en', '', '7', '1999-03-31T00:00:00Z', ''],
    [wd('Q900'), wd('Q5398426'), '"tt12345678"', '', '"Beta Show"@mul', '2', '', '2005-01-01T00:00:00Z'],
    [wd('Q1'), wd('Q11424'), '"tt0000999"', '', '', '1', '', '']),
  cast: tsv(['t', 'a', 'role', 'char'],
    [wd('Q500'), wd('Q10'), '', ''], [wd('Q500'), wd('Q10'), '"Nurse"', ''], [wd('Q500'), wd('Q20'), '', '"Neo"@en'],
    [wd('Q900'), wd('Q10'), '', ''], [wd('Q1'), wd('Q10'), '', '']),
  people: tsv(['a', 'en', 'mul', 'img', 'links'],
    [wd('Q10'), '"Ann"@en', '', cm('Ann%20B.jpg'), '3'],
    [wd('Q20'), '', '"Bo"@mul', '', '40'],
    [wd('Q30'), '', '', '', '1']),
  episodes: tsv(['e', 'show', 'season', 'epno', 'sno', 'sn', 'en'],
    [wd('Q961'), wd('Q900'), wd('Q950'), '"2"', '', '"2"', '"Second"@en'],
    [wd('Q960'), wd('Q900'), wd('Q950'), '', '"1"', '"2"', '"First"@en'],
    [wd('Q962'), wd('Q900'), wd('Q950'), '', '', '"2"', '"Unnumbered"@en']),
  episodeCast: tsv(['t', 'a', 'role', 'char'], [wd('Q961'), wd('Q20'), '', ''], [wd('Q960'), wd('Q20'), '', ''], [wd('Q962'), wd('Q20'), '', '']),
  seasonCast: tsv(['t', 'a', 'role', 'char'], [wd('Q950'), wd('Q10'), '', '']),
});

test('a title carries kind, earliest year, IMDb title id and link count', () => {
  const [a, b] = C.assemble(sets()).titles;
  assert.deepEqual([a.kind, a.q, a.name, a.year, a.imdb, a.links], [0, 500, 'Alpha', 1999, 'tt0000123', 7]);
  assert.deepEqual([b.kind, b.q, b.name, b.year], [1, 900, 'Beta Show', 2005]);
});

test('a title with no English or default name is dropped', () => {
  assert.deepEqual(C.assemble(sets()).titles.map(t => t.q), [500, 900]);
});

test('cast is one entry an actor, best-known first, keeping a role name', () => {
  assert.deepEqual(C.assemble(sets()).titles[0].cast, [{ q: 20, role: 'Neo' }, { q: 10, role: 'Nurse' }]);
});

test('people carry a name and an image file name', () => {
  assert.deepEqual(C.assemble(sets()).people, { 10: { name: 'Ann', image: 'Ann B.jpg' }, 20: { name: 'Bo' } });
});

test('episodes are grouped into numbered seasons of their show', () => {
  assert.deepEqual(C.assemble(sets()).titles[1].seasons, [{ n: 2, cast: [{ q: 10, role: '' }], eps: [
    { n: 1, name: 'First', cast: [{ q: 20, role: '' }] }, { n: 2, name: 'Second', cast: [{ q: 20, role: '' }] }] }]);
});

test('a named character outranks a better-known cameo or self appearance', () => {
  const s = sets();
  s.cast = tsv(['t', 'a', 'role', 'char'],
    [wd('Q500'), wd('Q10'), '', '"Hero"@en'], [wd('Q500'), wd('Q20'), '"self"', ''], [wd('Q500'), wd('Q30'), '', '']);
  s.people = tsv(['a', 'en', 'mul', 'img', 'links'],
    [wd('Q10'), '"Ann"@en', '', '', '3'], [wd('Q20'), '"Bo"@en', '', '', '40'], [wd('Q30'), '"Cy"@en', '', '', '90']);
  assert.deepEqual(C.assemble(s).titles[0].cast.map(c => c.q), [10, 30, 20]);
});

test('broadened FILMS and SERIES QIDs include requested TV and film classes', () => {
  for (const q of ['Q20650540', 'Q24869']) assert.ok(C.FILMS.includes(q), `missing film QID ${q}`);
  for (const q of ['Q15416', 'Q526877', 'Q117467246']) assert.ok(C.SERIES.includes(q), `missing series QID ${q}`);
});

test('titles without IMDb id (or with invalid nm id) are kept when they have a name and cast', () => {
  const s = sets();
  s.titles.push(
    { t: 'http://www.wikidata.org/entity/Q700', c: 'http://www.wikidata.org/entity/Q526877', imdb: '', en: 'No IMDb Web Series', mul: '', links: '5', d: '', s: '2026-04-01T00:00:00Z' },
    { t: 'http://www.wikidata.org/entity/Q701', c: 'http://www.wikidata.org/entity/Q20650540', imdb: 'nm9999999', en: 'Anime Film', mul: '', links: '4', d: '2025-07-01T00:00:00Z', s: '' },
  );
  s.cast.push(
    { t: 'http://www.wikidata.org/entity/Q700', a: 'http://www.wikidata.org/entity/Q10', role: '', char: 'Lead' },
    { t: 'http://www.wikidata.org/entity/Q701', a: 'http://www.wikidata.org/entity/Q20', role: '', char: '' },
  );
  const res = C.assemble(s).titles;
  const web = res.find(t => t.q === 700);
  const anime = res.find(t => t.q === 701);
  assert.deepEqual([web.kind, web.imdb, web.year], [1, '', 2026]);
  assert.deepEqual([anime.kind, anime.imdb, anime.year], [0, '', 2025]);
});

test('pickTitleImages ranks P3383 raster > P3383 svg > P18 raster > P18 svg > P154 logo and ignores non-images', () => {
  const imgs = tsv(['t', 'p', 'img'],
    [wd('Q1'), wdt('P154'), cm('One%20Logo.png')],
    [wd('Q1'), wdt('P18'), cm('One%20Wordmark.svg')],
    [wd('Q1'), wdt('P18'), cm('One%20Photo.jpg')],
    [wd('Q1'), wdt('P3383'), cm('One%20Poster.svg')],
    [wd('Q1'), wdt('P3383'), cm('One%20Poster.jpg')],
    [wd('Q2'), wdt('P3383'), cm('Two%20Poster.svg')],
    [wd('Q2'), wdt('P18'), cm('Two%20Still.jpg')],
    [wd('Q3'), wdt('P18'), cm('Three%20Logo.svg')],
    [wd('Q3'), wdt('P154'), cm('Three%20Brand.png')],
    [wd('Q4'), wdt('P154'), cm('Four%20Logo.png')],
    [wd('Q4'), wdt('P154'), cm('Four%20Alt.png')],
    [wd('Q5'), wdt('P18'), cm('Not%20Image.pdf')],
    [wd('Q5'), wdt('P3383'), cm('Trailer.webm')],
  );
  const m = C.pickTitleImages(imgs);
  assert.equal(m.get(1), 'One Poster.jpg');
  assert.equal(m.get(2), 'logo:Two Poster.svg');
  assert.equal(m.get(3), 'logo:Three Logo.svg');
  assert.equal(m.get(4), 'logo:Four Alt.png', 'ties break lexicographically');
  assert.equal(m.has(5), false);
});

test('tvmazeImagePath extracts tm: relative path and rejects foreign URLs', () => {
  assert.equal(C.tvmazeImagePath('https://static.tvmaze.com/uploads/images/medium_portrait/633/1584736.jpg'), 'tm:medium_portrait/633/1584736.jpg');
  assert.equal(C.tvmazeImagePath('https://example.com/uploads/images/a.jpg'), '');
  assert.equal(C.tvmazeImagePath(''), '');
});

test('createRateLimiter enforces sliding window with injectable clock and sleep', async () => {
  let nowMs = 0;
  const waits = [];
  const lim = C.createRateLimiter(3, 1000, {
    now: () => nowMs,
    sleep: async ms => { waits.push(ms); nowMs += ms; },
  });
  await lim.wait();
  await lim.wait();
  await lim.wait();
  assert.deepEqual(waits, []);
  await lim.wait();
  assert.deepEqual(waits, [1010]);
});

test('selectTvmazeCastTargets prioritizes Neuromancer, short-cast recent shows, and missing prominent shows within limit', () => {
  const titles = [
    { kind: 1, q: 124692835, name: 'Neuromancer', year: 2027, imdb: 'tt31512174', links: 9, cast: [{ q: 1, role: 'Case' }, { q: 2, role: 'Molly' }] },
    { kind: 1, q: 122155720, name: 'Pluribus', year: 2025, imdb: 'tt22202452', links: 36, cast: [{ q: 1, role: '' }, { q: 2, role: '' }] },
    { kind: 0, q: 999, name: 'Some Movie', year: 2025, imdb: 'tt5555555', links: 50, cast: [{ q: 1, role: '' }] },
    { kind: 1, q: 222, name: 'Big Full Show', year: 2025, imdb: 'tt6666666', links: 20, cast: [{ q: 1, role: '' }, { q: 2, role: '' }, { q: 3, role: '' }, { q: 4, role: '' }, { q: 5, role: '' }] },
  ];
  const shows = [
    { id: 100, name: 'Some Movie', type: 'Scripted', language: 'English', premiered: '2025-05-01', weight: 100, externals: { imdb: 'tt5555555' } },
    { id: 200, name: 'Big Full Show', type: 'Scripted', language: 'English', premiered: '2025-05-01', weight: 95, externals: { imdb: 'tt6666666' } },
    { id: 300, name: 'MobLand', type: 'Scripted', language: 'English', premiered: '2025-03-30', weight: 99, externals: { imdb: 'tt31510819' } },
    { id: 86175, name: 'Pluribus', type: 'Scripted', language: 'English', premiered: '2025-11-07', weight: 100, externals: { imdb: 'tt22202452' } },
    { id: 75029, name: 'Neuromancer', type: 'Scripted', language: 'English', premiered: '2027-01-22', weight: 100, externals: { imdb: 'tt31512174' } },
    { id: 400, name: 'Low Weight Unmatched', type: 'Reality', language: 'English', premiered: '2026-01-01', weight: 90, externals: { imdb: 'tt7777777' } },
  ];
  const picked = C.selectTvmazeCastTargets(shows, titles, 3);
  assert.deepEqual(picked.map(s => s.id), [75029, 86175, 300]);
});

test('mergeTvmaze enriches Neuromancer, preserves Wikidata roles/photos, adds newer shows, and deduplicates cleanly', () => {
  const corpus = {
    people: {
      18162913: { name: 'Callum Turner', image: 'Callum Turner-68473.jpg' },
      109228995: { name: 'Briana Middleton' },
      232868: { name: 'Clémence Poésy', image: 'Clemence Poesy.jpg' },
    },
    titles: [
      {
        kind: 1, q: 124692835, name: 'Neuromancer', lang: 'en', year: 2027, imdb: 'tt31512174', links: 9,
        cast: [{ q: 18162913, role: '' }, { q: 109228995, role: 'Molly Millions' }],
      },
      {
        kind: 1, q: 500, name: 'Keep Wikimedia', lang: 'en', year: 2025, imdb: 'tt1111111', links: 10,
        image: 'Keep Poster.jpg', cast: [{ q: 18162913, role: 'Hero' }],
      },
      {
        kind: 0, q: 600, name: 'Feature Film', lang: 'en', year: 2025, imdb: 'tt2222222', links: 20,
        cast: [{ q: 18162913, role: 'Lead' }],
      },
    ],
  };
  const shows = [
    { id: 75029, name: 'Neuromancer', type: 'Scripted', language: 'English', premiered: '2027-01-22', weight: 100, externals: { imdb: 'tt31512174' }, image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/633/1584736.jpg' } },
    { id: 88, name: 'Keep Wikimedia', type: 'Scripted', language: 'English', premiered: '2025-01-01', weight: 90, externals: { imdb: 'tt1111111' }, image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/1/999.jpg' } },
    { id: 89, name: 'Feature Film', type: 'Scripted', language: 'English', premiered: '2025-01-01', weight: 90, externals: { imdb: 'tt2222222' }, image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/1/888.jpg' } },
    { id: 70001, name: 'MobLand', type: 'Scripted', language: 'English', premiered: '2025-03-30', weight: 99, externals: { imdb: 'tt31510819' }, image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/55/777.jpg' } },
    { id: 70002, name: 'Brand New Show', type: 'Scripted', language: 'English', premiered: '2026-06-01', weight: 88, externals: { imdb: null }, image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/66/555.jpg' } },
  ];
  const castById = new Map([
    [75029, [
      { person: { id: 37357, name: 'Callum Turner', image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/525/1313639.jpg' } }, character: { name: 'Case' } },
      { person: { id: 317070, name: 'Briana Middleton', image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/329/823278.jpg' } }, character: { name: 'Molly' } },
      { person: { id: 52458, name: 'Clemence Poesy', image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/9/23664.jpg' } }, character: { name: 'Marie-France Tessier' } },
      { person: { id: 53026, name: 'Mark Strong', image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/539/1348381.jpg' } }, character: { name: 'Armitage' } },
      { person: { id: 1001, name: 'Same Name', image: null }, character: { name: 'Twin A' } },
    ]],
    [89, [
      { person: { id: 2001, name: 'Should Skip', image: null }, character: { name: 'Nope' } },
    ]],
    [70001, [
      { person: { id: 1002, name: 'Same Name', image: null }, character: { name: 'Twin B' } },
    ]],
    [70002, [
      { person: { id: 3001, name: 'Newcomer', image: { medium: 'https://static.tvmaze.com/uploads/images/medium_portrait/7/123.jpg' } }, character: { name: 'Pilot' } },
    ]],
  ]);
  const wdShowsByImdb = new Map([['tt31510819', { q: 131324617, imdb: 'tt31510819', name: 'MobLand', links: 18, year: 2025 }]]);
  const wdPeopleByName = new Map([['mark strong', { q: 312712, name: 'Mark Strong', links: 69, image: 'Mark Strong.jpg' }]]);
  const fame = new Map([[18162913, 34], [109228995, 6], [232868, 50]]);

  const res = C.mergeTvmaze(corpus, { shows, castById, wdShowsByImdb, wdPeopleByName, fame });
  const neuro = res.titles.find(t => t.q === 124692835);
  assert.equal(neuro.image, 'tm:medium_portrait/633/1584736.jpg');
  assert.equal(neuro.cast.length, 5);
  assert.equal(neuro.cast.find(c => c.q === 18162913).role, 'Case', 'empty Wikidata role filled from TVmaze');
  assert.equal(neuro.cast.find(c => c.q === 109228995).role, 'Molly Millions', 'existing Wikidata role preserved');
  assert.ok(neuro.cast.some(c => c.q === 232868), 'diacritic-folded actor matched');
  assert.ok(neuro.cast.some(c => c.q === 312712), 'Wikidata actor lookup resolved');
  assert.equal(res.people[18162913].image, 'Callum Turner-68473.jpg', 'Wikimedia portrait kept');
  assert.equal(res.people[109228995].image, 'tm:medium_portrait/329/823278.jpg', 'missing portrait filled with tm:');
  assert.equal(res.people[312712].image, 'Mark Strong.jpg', 'Wikidata portrait kept for looked-up actor');

  const kept = res.titles.find(t => t.q === 500);
  assert.equal(kept.image, 'Keep Poster.jpg', 'Wikimedia title poster never overwritten');
  const movie = res.titles.find(t => t.q === 600);
  assert.equal(movie.image, undefined, 'movie never modified by TVmaze');
  assert.equal(movie.cast.length, 1);

  const mobland = res.titles.find(t => t.q === 131324617);
  assert.equal(mobland.name, 'MobLand');
  assert.equal(mobland.image, 'tm:medium_portrait/55/777.jpg');
  assert.notEqual(neuro.cast.find(c => c.role === 'Twin A').q, mobland.cast.find(c => c.role === 'Twin B').q,
    'distinct TVmaze-only actors with identical names must not merge');

  const brandNew = res.titles.find(t => t.name === 'Brand New Show');
  assert.equal(brandNew.q, 900070002);
  assert.equal(res.people[900003001].image, 'tm:medium_portrait/7/123.jpg');
  assert.equal(new Set(res.titles.map(t => t.q)).size, res.titles.length, 'no duplicate title QIDs');
});
