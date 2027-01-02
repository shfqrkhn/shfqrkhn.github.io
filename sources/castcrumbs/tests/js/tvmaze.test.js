const test = require('node:test');
const assert = require('node:assert/strict');
const { lookupByImdb, lookupByShowId, searchShows } = require('../../src/tvmaze.js');

const json = (value, status = 200) => new Response(JSON.stringify(value), {
  status,
  headers: { 'content-type': 'application/json' },
});

test('exact IMDb lookup returns sorted seasons and numbered or unnumbered episodes', async () => {
  const calls = [];
  const fetchMock = async (url, options) => {
    calls.push({ url: String(url), options });
    if (calls.length === 1) return json({ id: 3039, name: 'Goliath', premiered: '2016-10-14', externals: { imdb: 'tt4687880' } });
    return json([
      { id: 2, season: 1, number: 2, name: 'Pride and Prejudice', airdate: '2016-10-21' },
      { id: 4, season: 0, number: null, name: 'Special', airdate: '' },
      { id: 1, season: 1, number: 1, name: 'Of Mice and Men', airdate: '2016-10-14' },
      { id: 0, season: 1, number: 3, name: 'Invalid id' },
      { id: 5, season: -1, number: 1, name: 'Invalid season' },
      { id: 6, season: null, number: 1, name: 'Missing season' },
      { id: 7, season: 1, number: '', name: 'Invalid episode number' },
    ]);
  };

  const result = await lookupByImdb('tt4687880', fetchMock);

  assert.equal(calls.length, 2);
  assert.equal(new URL(calls[0].url).searchParams.get('imdb'), 'tt4687880');
  assert.deepEqual(calls[0].options, {
    method: 'GET', credentials: 'omit', cache: 'no-store', redirect: 'follow', referrerPolicy: 'no-referrer',
  });
  assert.equal(calls[1].url, 'https://api.tvmaze.com/shows/3039/episodes');
  assert.deepEqual(result.show, {
    id: 3039, name: 'Goliath', premiered: '2016-10-14', url: 'https://www.tvmaze.com/shows/3039', imdb: 'tt4687880',
  });
  assert.deepEqual(result.episodes, [
    { id: 4, season: 0, number: null, name: 'Special', airdate: '' },
    { id: 1, season: 1, number: 1, name: 'Of Mice and Men', airdate: '2016-10-14' },
    { id: 2, season: 1, number: 2, name: 'Pride and Prejudice', airdate: '2016-10-21' },
  ]);
});

test('title search returns selectable, safe show candidates', async () => {
  let requested;
  const result = await searchShows('Queer as Folk', async url => {
    requested = String(url);
    return json([
      { score: 12, show: { id: 1, name: 'Queer as Folk', premiered: '1999-07-05' } },
      { score: 7, show: { id: 2, name: 'Queer as Folk', premiered: '2000-12-03' } },
      { score: 2, show: { id: 0, name: 'Invalid' } },
    ]);
  });

  assert.equal(new URL(requested).searchParams.get('q'), 'Queer as Folk');
  assert.deepEqual(result, [
    { id: 1, name: 'Queer as Folk', premiered: '1999-07-05', url: 'https://www.tvmaze.com/shows/1' },
    { id: 2, name: 'Queer as Folk', premiered: '2000-12-03', url: 'https://www.tvmaze.com/shows/2' },
  ]);
});

test('manual candidate lookup retrieves that show’s episode list', async () => {
  const calls = [];
  const result = await lookupByShowId(3039, 'Goliath', '2016-10-14', async url => {
    calls.push(String(url));
    return json([{ id: 1, season: 1, number: 1, name: 'Of Mice and Men' }]);
  });
  assert.deepEqual(calls, ['https://api.tvmaze.com/shows/3039/episodes']);
  assert.equal(result.episodes[0].name, 'Of Mice and Men');
});

test('invalid IMDb ids, unmatched ids, 404 and 429 responses are reported without a wrong match', async () => {
  await assert.rejects(() => lookupByImdb('nm12345', async () => { throw new Error('should not fetch'); }), /valid IMDb title id/);
  await assert.rejects(() => lookupByImdb('tt4687880', async () => json({
    id: 1, name: 'Different title', externals: { imdb: 'tt1111111' },
  })), /IMDb id did not match/);
  await assert.rejects(() => lookupByImdb('tt4687880', async () => json({}, 404)), /No TVmaze match/);
  await assert.rejects(() => lookupByImdb('tt4687880', async () => json({}, 429)), /TVmaze is rate limited/);
});
