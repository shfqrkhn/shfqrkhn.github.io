const test = require('node:test');
const assert = require('node:assert/strict');
const C = require('../../scripts/collect.js');

const wd = q => '<http://www.wikidata.org/entity/' + q + '>';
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
    [wd('Q10'), '"Ann"@en', '', '<http://commons.wikimedia.org/wiki/Special:FilePath/Ann%20B.jpg>', '3'],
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
