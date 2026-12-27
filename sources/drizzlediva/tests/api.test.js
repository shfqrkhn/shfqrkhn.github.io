'use strict';
// Unit tests for the DrizzleDiva request client, with a stand-in for fetch. Run: node --test sources/drizzlediva/tests/api.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const A = require('../src/api.js');
const eq = assert.deepEqual;
const answer = (status, body, headers) => ({ status, ok: status < 400, headers: { get: k => (headers || {})[k.toLowerCase()] || null }, json: async () => { if (body === 'bad') throw new SyntaxError('x'); return body; } });
function rig(plan) {
  const r = { calls: [], clock: 1000 };
  r.client = A.client({ now: () => r.clock, wait: async () => {}, timeout: 30, fetch: async (u, o) => { r.calls.push(u); r.opts = o; const s = plan[Math.min(r.calls.length, plan.length) - 1]; return typeof s === 'function' ? s(u, o) : s; } });
  return r;
}
const fail = (r, u) => r.client.get(u || 'https://a.example/x').then(() => null, e => e.kind);
const down = () => { throw new TypeError('network'); };

test('a good answer comes back once, without cookies or cache-busting', async () => {
  const r = rig([answer(200, { a: 1 })]); eq(await r.client.get('https://a.example/x'), { a: 1 }); eq(r.calls.length, 1);
  eq([r.opts.credentials, r.opts.referrerPolicy, r.opts.cache, r.opts.headers], ['omit', 'no-referrer', undefined, undefined]);
});
test('a network slip or server error is retried once', async () => {
  let r = rig([down, answer(200, 1)]); eq(await r.client.get('https://a.example/x'), 1); eq(r.calls.length, 2);
  r = rig([down]); eq(await fail(r), 'offline'); eq(r.calls.length, 2);
  r = rig([answer(500, {})]); eq(await fail(r), 'server'); eq(r.calls.length, 2);
});
test('a refusal or unreadable answer is not retried', async () => {
  let r = rig([answer(404, {})]); eq(await fail(r), 'server'); eq(r.calls.length, 1);
  r = rig([answer(200, 'bad')]); eq(await fail(r), 'bad'); eq(r.calls.length, 1);
});
test('a slow answer times out', async () => {
  const r = rig([(u, o) => new Promise((_, no) => o.signal.addEventListener('abort', () => no(new DOMException('x', 'AbortError'))))]);
  eq(await fail(r), 'slow'); eq(r.calls.length, 2);
});
test('429 pauses that service for at least a minute, and only that one', async () => {
  const r = rig([answer(429, {}), answer(200, 1)]);
  eq(await fail(r), 'busy'); eq(r.calls.length, 1);
  r.clock += 59e3; eq(await fail(r), 'busy'); eq(r.calls.length, 1);
  eq(await r.client.get('https://b.example/x'), 1);
  r.clock += 2e3; eq(await r.client.get('https://a.example/x'), 1);
  const l = rig([answer(429, {}, { 'retry-after': '300' }), answer(200, 1)]); await fail(l); l.clock += 200e3; eq(await fail(l), 'busy'); l.clock += 101e3; eq(await l.client.get('https://a.example/x'), 1);
});
test('the same request made five times at once is sent once', async () => {
  const r = rig([answer(200, 7)]); eq(await Promise.all([1, 2, 3, 4, 5].map(() => r.client.get('https://a.example/x'))), [7, 7, 7, 7, 7]); eq(r.calls.length, 1);
});
test('the US service saying out of bounds is an answer, not a failure', async () => {
  const r = rig([answer(400, { detail: 'Parameter "point" is invalid: out of bounds' })]);
  eq(await r.client.get('https://api.weather.gov/x'), { outside: true });
  eq(await fail(rig([answer(400, { detail: 'other' })])), 'server');
});

const P = { lat: 45.41, lon: -75.7, cc: 'CA' };
test('addresses carry only rounded coordinates and go only to the named hosts', () => {
  const all = [A.urls.forecast(P), A.urls.ensemble(P), A.urls.models(P), ...A.urls.history(P, '2026-12-23').map(h => h.url), A.urls.alerts('ca', P), A.urls.alerts('us', P), A.urls.search('Sainte-Ad\u00e8le & co'), A.urls.alerts('de', P), A.urls.alerts('no', P), A.urls.alerts('hk', P), A.urls.aqhi(P), A.urls.air(P), A.urls.previous(P), A.urls.past(P, '2003-05-12')];
  assert.ok(!/skipGeometry/.test(A.urls.alerts('ca', P)), 'warning areas are needed to tell whether one covers the place');
  eq([...new Set(all.map(u => new URL(u).host))].sort(), [...A.HOSTS].sort()); eq(A.HOSTS.length, 11);
  for (const u of all) { assert.ok(u.startsWith('https://')); for (const n of u.match(/-?\d+\.\d{3,}/g) || []) assert.fail(u + ' ' + n); }
  assert.match(A.urls.forecast(P), /models=best_match,ecmwf_ifs/); assert.match(A.urls.forecast(P), /latitude=45\.41&longitude=-75\.7&/);
  eq(new URL(A.urls.search('Sainte-Ad\u00e8le & co')).searchParams.get('name'), 'Sainte-Ad\u00e8le & co');
  eq(new URL(A.urls.search('Hope')).searchParams.get('count'), '20');
});
test('history asks for five blocks of fourteen days', () => {
  const h = A.urls.history(P, '2026-12-23');
  eq(h.map(x => x.year), [2025, 2024, 2023, 2022, 2021]);
  eq([...new URL(h[0].url).searchParams].filter(([k]) => /date/.test(k)), [['start_date', '2025-12-20'], ['end_date', '2026-01-02']]);
  assert.match(A.urls.history(P, '2028-02-29')[0].url, /start_date=2027-02-25&end_date=2027-03-10/);
});
