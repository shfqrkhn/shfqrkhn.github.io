import test from 'node:test';
import assert from 'node:assert/strict';
import { handleRequest } from '../src/index.mjs';

const origin = 'https://shfqrkhn.github.io';
const env = {
  CASTCRUMBS_ALLOWED_ORIGIN: origin,
  TMDB_API_READ_ACCESS_TOKEN: 'unit-test-token',
  CASTCRUMBS_RATE_LIMITER: { limit: async () => ({ success: true }) },
};
const request = (path, options = {}) => new Request(`https://worker.example${path}`, {
  ...options,
  headers: { origin, ...(options.headers || {}) },
});
const response = (body, status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: { 'content-type': 'application/json' },
});

test('rejects other origins before hitting TMDB', async () => {
  let calls = 0;
  const res = await handleRequest(new Request('https://worker.example/v1/title/tv/tt4687880', { headers: { origin: 'https://evil.example' } }), env, async () => { calls++; });
  assert.equal(res.status, 403);
  assert.equal(calls, 0);
});

test('refuses methods, unknown routes, and caller query strings', async () => {
  let calls = 0;
  const fetchMock = async () => { calls++; return response({}); };
  const wrongMethod = await handleRequest(request('/v1/title/tv/tt4687880', { method: 'POST' }), env, fetchMock);
  const wrongRoute = await handleRequest(request('/v1/tv/1399/anything'), env, fetchMock);
  const query = await handleRequest(request('/v1/title/tv/tt4687880?append_to_response=videos'), env, fetchMock);
  assert.deepEqual([wrongMethod.status, wrongRoute.status, query.status], [405, 404, 404]);
  assert.equal(calls, 0);
});

test('finds a show by IMDb id and returns only reduced title, cast, seasons, and posters', async () => {
  const calls = [];
  const fetchMock = async url => {
    calls.push(String(url));
    if (String(url).includes('/find/')) return response({ tv_results: [{ id: 123, name: 'Goliath', poster_path: '/series.jpg' }] });
    if (String(url).includes('/aggregate_credits')) return response({ cast: [
      { id: 22, name: 'Actor Name', profile_path: '/actor.jpg', roles: [{ character: 'Lead' }] },
    ] });
    if (String(url).endsWith('/images?include_image_language=en,null')) return response({ posters: [{ file_path: '/alt.jpg', vote_count: 4 }] });
    return response({ id: 123, name: 'Goliath', poster_path: '/series.jpg', seasons: [
      { season_number: 0, name: 'Specials', episode_count: 1 },
      { season_number: 1, name: 'Season 1', episode_count: 8 },
    ] });
  };
  const res = await handleRequest(request('/v1/title/tv/tt4687880'), env, fetchMock);
  const body = await res.json();
  assert.equal(res.status, 200);
  assert.equal(body.id, 123);
  assert.equal(body.seasons.length, 2);
  assert.equal(body.cast[0].character, 'Lead');
  assert.equal(body.posters[0].file_path, '/alt.jpg');
  assert.equal(body.cast[0].profile_path, '/actor.jpg');
  assert.equal(Object.hasOwn(body, 'overview'), false);
  assert.equal(calls.length, 4);
  assert.ok(calls[0].includes('/find/tt4687880?external_source=imdb_id'));
  assert.ok(calls.every(url => !url.includes('unit-test-token')));
  assert.equal(res.headers.get('cache-control'), 'no-store');
  assert.equal(res.headers.get('access-control-allow-origin'), origin);
});

test('artwork lookup returns only a poster path after one IMDb find call', async () => {
  const calls = [];
  const fetchMock = async url => {
    calls.push(String(url));
    return response({ tv_results: [{ id: 123, name: 'Goliath', poster_path: '/goliath.jpg', overview: 'discard this' }] });
  };
  const res = await handleRequest(request('/v1/art/tv/tt4687880'), env, fetchMock);
  assert.deepEqual(await res.json(), { media_type: 'tv', id: 123, poster_path: '/goliath.jpg' });
  assert.equal(calls.length, 1);
});

test('returns named season episodes and season cast from bounded routes', async () => {
  const fetchMock = async url => String(url).endsWith('/credits?language=en-US')
    ? response({ cast: [{ id: 4, name: 'Season Actor', character: 'Him', profile_path: '/face.png' }] })
    : response({ episodes: [{ episode_number: 1, name: 'Pilot', air_date: '2016-10-14' }] });
  const res = await handleRequest(request('/v1/tv/123/season/1'), env, fetchMock);
  assert.deepEqual(await res.json(), {
    episodes: [{ episode_number: 1, name: 'Pilot', air_date: '2016-10-14' }],
    cast: [{ id: 4, name: 'Season Actor', character: 'Him', profile_path: '/face.png', order: 0 }],
  });
});

test('returns episode guest stars as cast', async () => {
  const fetchMock = async () => response({ cast: [], guest_stars: [
    { id: 6, name: 'Guest Actor', character: 'Witness', profile_path: '/guest.jpg', order: 2 },
  ] });
  const res = await handleRequest(request('/v1/tv/123/season/1/episode/2'), env, fetchMock);
  assert.deepEqual(await res.json(), {
    cast: [{ id: 6, name: 'Guest Actor', character: 'Witness', profile_path: '/guest.jpg', order: 2 }],
  });
});

test('drops unsafe TMDB image paths from reduced responses', async () => {
  const fetchMock = async url => {
    const value = String(url);
    if (value.includes('/find/')) return response({ movie_results: [{ id: 123, title: 'Film' }] });
    if (value.endsWith('/credits?language=en-US')) return response({ cast: [
      { id: 1, name: 'Safe', profile_path: '/safe.jpg' },
      { id: 2, name: 'Bad', profile_path: '/../outside.jpg' },
    ] });
    if (value.endsWith('/images?include_image_language=en,null')) return response({ posters: [
      { file_path: '/safe-poster.jpg' }, { file_path: '/../../outside.jpg' },
    ] });
    return response({ id: 123, title: 'Film', poster_path: '/safe-poster.jpg' });
  };
  const res = await handleRequest(request('/v1/title/movie/tt1234567'), env, fetchMock);
  const body = await res.json();
  assert.equal(res.status, 200);
  assert.deepEqual(body.cast.map(row => row.profile_path), ['/safe.jpg', null]);
  assert.deepEqual(body.posters.map(row => row.file_path), ['/safe-poster.jpg']);
});

test('fails closed when the token or rate limit binding is missing', async () => {
  const noToken = await handleRequest(request('/v1/title/tv/tt4687880'), { ...env, TMDB_API_READ_ACCESS_TOKEN: '' }, async () => response({}));
  const noRateLimit = await handleRequest(request('/v1/title/tv/tt4687880'), { ...env, CASTCRUMBS_RATE_LIMITER: null }, async () => response({}));
  assert.deepEqual([noToken.status, noRateLimit.status], [503, 503]);
});
