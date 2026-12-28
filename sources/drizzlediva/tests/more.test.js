'use strict';
// Frost, rain starting soon, next three hours, copy text, forecast log, past dates, air quality, yesterday's forecast, German and Norwegian warnings.
const test = require('node:test');
const assert = require('node:assert/strict');
const L = require('../src/logic.js');
const A = require('../src/api.js');
const eq = assert.deepEqual, H = 3600e3, TZ = 'America/Toronto', DAY = '2026-05-10';
const at = (d, h) => L.at(d, h, TZ);
function fc(over, days) {
  const hours = [];
  for (let i = 0; i < 48; i++) {
    const t = at(DAY, 0) + i * H, p = L.zoned(t, TZ);
    hours.push(Object.assign({ t, temp: 12, feels: 12, dew: 5, rain: 0, snow: 0, wind: 5, gust: 10, code: 1, uv: 0 }, over ? over(p.date, p.h) : null));
  }
  return { tz: TZ, hours, days: days || [], current: {} };
}
const day = (date, hi, lo, rain, snow) => ({ date, hi, lo, rain: rain || 0, snow: snow || 0, code: 1 });

test('frost is named for the coming night only when days are mild', () => {
  const cold = (lo, date, hours) => fc((d, h) => (d === (date || '2026-05-11') && (hours || [5]).includes(h) ? { temp: lo } : null), [day(DAY, 14, 6), day('2026-05-11', 13, lo)]);
  eq(L.frost(cold(1.2), at(DAY, 15), 'c'), 'Frost possible early Monday: low 1°. Cover tender plants.');
  eq(L.frost(cold(1.2), at(DAY, 15), 'f'), 'Frost possible early Monday: low 34°. Cover tender plants.');
  eq(L.frost(fc((d, h) => (d === DAY && h === 6 ? { temp: 1 } : null), [day(DAY, 14, 1)]), at(DAY, 5), 'c'), 'Frost possible early today: low 1°. Cover tender plants.');
  eq(L.frost(cold(-1, null, [23]), at(DAY, 15), 'c'), null);        // a cold front late in the day is not an early frost
  eq(L.frost(fc(null, [day('2026-05-11', 2, -6)]), at(DAY, 15), 'c'), null);
  eq(L.frost(cold(5), at(DAY, 15), 'c'), null);
  eq(L.frost(fc(), at(DAY, 15), 'c'), null);
});

test('rain or snow starting within three hours is named, and not while it already falls', () => {
  const wet = from => fc((d, h) => (d === DAY && h >= from && h < from + 2 ? { rain: 1 } : null));
  eq(L.wetSoon(wet(15), at(DAY, 13) + 600e3, 'c'), 'Rain starts around 14:00.');
  eq(L.wetSoon(wet(15), at(DAY, 14) + 600e3, 'c'), null);
  eq(L.wetSoon(wet(20), at(DAY, 13), 'c'), null);
  eq(L.wetSoon(fc((d, h) => (d === DAY && h === 15 ? { snow: 1 } : null)), at(DAY, 13), 'c'), 'Snow starts around 14:00.');
  eq(L.wetSoon(fc(), at(DAY, 13), 'c'), null);
});

test('the next three hours get their own advice only when it differs from the day', () => {
  const warmLater = fc((d, h) => (h >= 17 ? { feels: -2, temp: -2 } : { feels: 20, temp: 20 }));
  eq(L.soon(warmLater, null, at(DAY, 9), 0, 'c'), 'Next 3 hours: T-shirt, light trousers.');
  eq(L.soon(fc(), null, at(DAY, 9), 0, 'c'), null);
  eq(L.soon(fc(() => ({ feels: null })), null, at(DAY, 9), 0, 'c'), null);
});

test('the day can be copied without the place', () => {
  const f = fc(null, [day(DAY, 14.4, 6, 2, 0)]);
  const text = L.dayText(f, null, at(DAY, 9), 0, 'c');
  eq(text, 'Sunday 10 May: high 14 °C, low 6 °C, 2 mm of rain. Long sleeves or light sweater.');
  eq(L.dayText(fc(), null, at(DAY, 9), 0, 'c'), null);
});

test('one forecast row is logged per day and written as CSV', () => {
  let rows = L.logDay([], day(DAY, 14.44, 6, 2, 0));
  rows = L.logDay(rows, day(DAY, 30, 30));
  rows = L.logDay(rows, day('2026-05-11', 13, null));
  eq(rows, [[DAY, 14.4, 6, 2, 0], ['2026-05-11', 13, null, 0, 0]]);
  eq(L.csv(rows), 'date,high_c,low_c,rain_mm,snow_cm\r\n2026-05-10,14.4,6,2,0\r\n2026-05-11,13,,0,0\r\n');
  let many = [];
  for (let i = 0; i < 400; i++) many = L.logDay(many, day(L.addDays('2025-01-01', i), 1, 0));
  eq([many.length, many[0][0]], [366, L.addDays('2025-01-01', 34)]);
  const s = L.readState(JSON.stringify({ schema: 1, places: [{ id: 'a', name: 'A', cc: 'CA', lat: 1, lon: 1, tz: null }], log: { a: [[DAY, 1, 0, 0, 0], ['x'], 5], gone: [[DAY, 1, 0, 0, 0]] } }), 'c');
  eq(s.log, { a: [[DAY, 1, 0, 0, 0]] });
});

test('a past date is read from the archive answer', () => {
  const j = { daily: { time: [1], temperature_2m_max: [18.2], temperature_2m_min: [7], precipitation_sum: [2.04] } };
  eq(L.pastText(j, '2003-05-12', 'c'), '12 May 2003: high 18°, low 7°, 2 mm of rain or snow as water.');
  eq(L.pastText({ daily: { time: [1], temperature_2m_max: [null], temperature_2m_min: [null], precipitation_sum: [null] } }, '2003-05-12', 'c'), 'No data for 12 May 2003.');
  assert.match(A.urls.past({ lat: 1, lon: 2 }, '2003-05-12'), /^https:\/\/archive-api\.open-meteo\.com\/.*start_date=2003-05-12&end_date=2003-05-12/);
});

test('the Environment Canada reading comes from the nearest station within 50 km and is current', () => {
  const now = Date.parse('2026-12-23T22:00:00Z'), st = (name, lon, lat, aqhi, when) => ({ geometry: { coordinates: [lon, lat] }, properties: { aqhi, location_name_en: name, observation_datetime: when || '2026-12-23T21:00:00Z' } });
  const j = { features: [st('Far', -80.5, 43.65, 9), st('Near', -79.4, 43.66, 2.44), st('Old', -79.38, 43.65, 8, '2026-12-23T10:00:00Z')] };
  eq(L.readAqhi(j, { lat: 43.65, lon: -79.38 }, now), { aqhi: 2, station: 'Near', t: Date.parse('2026-12-23T21:00:00Z') });
  eq(L.readAqhi({ features: [j.features[0]] }, { lat: 43.65, lon: -79.38 }, now), null);
  eq(L.airText({ aqhi: 2, station: 'Near' }, 'CA'), 'Air quality: low health risk (AQHI 2, Near).');
  eq(L.airText({ aqhi: 7, station: 'N' }, 'CA'), 'Air quality: high health risk (AQHI 7, N).');
  eq(L.airText({ aqhi: 11, station: 'N' }, 'CA'), 'Air quality: very high health risk (AQHI 10+, N).');
});

test('elsewhere the model index is shown with its own scale words', () => {
  const a = L.readAirModel({ current: { us_aqi: 62, european_aqi: 34 } });
  eq(a, { us: 62, eu: 34 });
  eq(L.airText(a, 'US'), 'Air quality: moderate (US index 62, model estimate).');
  eq(L.airText(a, 'FR'), 'Air quality: fair (European index 34, model estimate).');
  eq(L.airText({ us: null, eu: null }, 'FR'), null);
  assert.throws(() => L.readAirModel({}));
  assert.ok(A.HOSTS.some(h => h === 'air-quality-api.open-meteo.com'));
});

test("yesterday's forecast is compared day by day, only where every hour is there", () => {
  const time = [], now = [], was = [];
  for (let i = 0; i < 72; i++) { time.push((at(DAY, 0) + i * H) / 1000); now.push(i < 24 ? 10 : 12); was.push(i < 24 ? 14 : i < 48 ? 13 : null); }
  const p = L.readPrevious({ utc_offset_seconds: -4 * 3600, hourly: { time, temperature_2m: now, temperature_2m_previous_day1: was } });
  eq(Object.keys(p), [DAY, '2026-05-11']);
  eq(L.sinceYesterday(p[DAY], 'c'), "Yesterday's forecast for this day: high 14°, low 14°. Now: high 10°, low 10°.");
  eq(L.sinceYesterday(p['2026-05-11'], 'c'), "Much the same as yesterday's forecast.");
  eq(L.sinceYesterday(undefined, 'c'), null);
  assert.ok(A.HOSTS.some(h => h === 'previous-runs-api.open-meteo.com'));
});

test('German and Norwegian places are asked of their own services', () => {
  eq([L.services({ cc: 'DE' }), L.services({ cc: 'NO' }), L.services({ cc: 'SJ' }), L.services({ cc: null, tz: 'Europe/Berlin' }), L.services({ cc: null, tz: 'Europe/Oslo' }), L.services({ cc: null, tz: TZ }), L.services({ cc: 'FR' })],
    [['de'], ['no'], ['no'], ['de'], ['no'], ['ca', 'us'], []]);
  assert.ok(L.covered({ cc: null, tz: 'Europe/Berlin' }, 0, 'out'));
  eq(A.urls.alerts('de', { lat: 52.52, lon: 13.41 }), 'https://api.brightsky.dev/alerts?lat=52.52&lon=13.41');
  eq(A.urls.alerts('no', { lat: 69.65, lon: 18.96 }), 'https://api.met.no/weatherapi/metalerts/2.0/current.json?lat=69.65&lon=18.96&lang=en');
});

test('German warnings are read with their English text', () => {
  const j = { location: { name: 'Berl. - Mitte' }, alerts: [
    { alert_id: 7, status: 'actual', event_en: 'heavy persistent rain', onset: '2026-12-25T00:00:00+00:00', headline_en: 'Headline', description_en: 'Text', instruction_en: null, expires: '2026-12-26T07:00:00+00:00', severity: 'severe' },
    { alert_id: 8, status: 'test', event_en: 'x' }] };
  eq(L.readAlerts('de', j), [{ id: '7', country: 'de', colour: '', name: 'Heavy persistent rain', area: 'Berl. - Mitte', agency: 'Deutscher Wetterdienst', text: 'Headline\n\nText', start: Date.parse('2026-12-25T00:00:00Z'), end: Date.parse('2026-12-26T07:00:00Z'), expires: null, level: 3 }]);
});

test('Norwegian warnings keep their official colour', () => {
  const p = { id: 'n1', status: 'Actual', type: 'Alert', eventAwarenessName: 'Gale', area: 'Coast', description: 'Windy.', instruction: 'Stay in.', riskMatrixColor: 'Orange', severity: 'Severe' };
  const j = { features: [{ properties: p, when: { interval: ['2026-12-24T00:00:00+00:00', '2026-12-25T00:00:00+00:00'] } }, { properties: Object.assign({}, p, { id: 'n2', type: 'Cancel' }) }] };
  eq(L.readAlerts('no', j), [{ id: 'n1', country: 'no', colour: 'orange', name: 'Gale', area: 'Coast', agency: 'MET Norway', text: 'Windy.\n\nStay in.', start: Date.parse('2026-12-24T00:00:00Z'), end: Date.parse('2026-12-25T00:00:00Z'), expires: null, level: 3 }]);
});

test('Hong Kong warnings come from its observatory', () => {
  eq([L.services({ cc: 'HK' }), L.services({ cc: null, tz: 'Asia/Hong_Kong' })], [['hk'], ['hk']]);
  assert.ok(L.covered({ cc: null, tz: 'Asia/Hong_Kong' }, 0, 'out'));
  eq(A.urls.alerts('hk', { lat: 22.3, lon: 114.17 }), 'https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=warnsum&lang=en');
  const j = { WRAIN: { name: 'Rainstorm Warning Signal', code: 'WRAINB', type: 'Black', actionCode: 'ISSUE', issueTime: '2026-12-27T10:00:00+08:00' },
    WCOLD: { name: 'Cold Weather Warning', code: 'WCOLD', actionCode: 'REISSUE', issueTime: '2026-12-27T09:00:00+08:00', expireTime: '2026-12-28T00:00:00+08:00' },
    WFIRE: { name: 'Fire Danger Warning', code: 'WFIRER', type: 'Red', actionCode: 'CANCEL' } };
  const got = L.readAlerts('hk', j);
  eq(got.map(a => [a.id, a.name, a.level, a.end]), [['hk-WRAINB', 'Rainstorm Warning Signal: Black', 4, null], ['hk-WCOLD', 'Cold Weather Warning', 2, Date.parse('2026-12-27T16:00:00Z')]]);
  eq([got[0].area, got[0].agency, got[0].country, got[0].start], ['Hong Kong', 'Hong Kong Observatory', 'hk', Date.parse('2026-12-27T02:00:00Z')]);
  eq(L.readAlerts('hk', {}), []);
});

test('outside Germany the German service is read as no coverage, not a fault', async () => {
  const c = A.client({ fetch: async () => ({ ok: false, status: 404, headers: { get: () => null }, json: async () => ({ title: '404 Not Found' }) }) });
  eq(await c.get(A.urls.alerts('de', { lat: 1, lon: 1 })), { outside: true });
});

test('the US air index is for places the US or Canada answers for', () => {
  const lost = { us: { outside: true, list: [] }, ca: { outside: false, list: [] } };
  eq(L.airCountry({ cc: 'FR' }, 'Europe/Paris', {}), 'FR');
  eq(L.airCountry({ cc: null }, 'Europe/London', lost), null);
  eq(L.airCountry({ cc: null }, 'America/Toronto', lost), 'US');
  eq(L.airCountry({ cc: null }, 'America/Chicago', { us: { outside: false, list: [] } }), 'US');
});

test('a small drift of the phone keeps the forecast log, a move does not', () => {
  assert.ok(!L.moved({ lat: 45.42, lon: -75.69 }, { lat: 45.43, lon: -75.71 }));
  assert.ok(L.moved({ lat: 45.42, lon: -75.69 }, { lat: 45.5, lon: -73.57 }));
});

test('a linked airport is read from the address, and anything odd is refused', () => {
  const p = L.fromLink('#at=43.6777,-79.6248&name=Toronto%20Pearson&cc=CA&iata=YYZ');
  assert.deepEqual(p, { id: 'airport', name: 'Toronto Pearson', region: '', country: '', cc: 'CA', lat: 43.68, lon: -79.62, tz: null, iata: 'yyz' });
  assert.equal(L.fromLink('#at=1,2&name=X').cc, null);
  assert.equal('iata' in L.fromLink('#at=1,2&name=X&iata=toolong'), false);
  for (const bad of ['', '#today', '#at=1,2', '#name=X', '#at=91,0&name=X', '#at=0,181&name=X', '#at=a,b&name=X', '#at=1,2,3&name=X', '#at=1,2&name=%20'])
    assert.equal(L.fromLink(bad), null, bad);
  assert.equal(L.fromLink('#at=1,2&name=' + 'a'.repeat(300)).name.length, 80);
  const saved = L.readState(JSON.stringify({ schema: 1, places: [p], activeId: 'airport' }), 'c').places[0];
  assert.equal(saved.iata, 'yyz');
  assert.equal('iata' in L.readState(JSON.stringify({ schema: 1, places: [Object.assign({}, p, { iata: '"><x' })] }), 'c').places[0], false);
});

test('a restored log keeps only good rows of the places it came with', () => {
  eq(L.cleanLog([{ id: 'a' }, { id: 'b' }], { a: [[DAY, 1, 0, 0, 0], ['x'], 5], gone: [[DAY, 1, 0, 0, 0]] }), { a: [[DAY, 1, 0, 0, 0]] });
  for (const bad of [undefined, null, 'x', []]) eq(L.cleanLog([{ id: 'a' }], bad), {});
});

test('playthings ask the archive only, with rounded coordinates', () => {
  const p = { lat: 45.41117, lon: -75.69812 };
  for (const u of [A.urls.months(p, 2021, 2025), A.urls.yearHighs(p, 2025), A.urls.sun(p, 2025, 35, -90)]) {
    assert.equal(new URL(u).host, 'archive-api.open-meteo.com'); assert.match(u, /latitude=45\.41&longitude=-75\.7&/);
  }
  assert.match(A.urls.months(p, 2021, 2025), /daylight_duration.*start_date=2021-01-01&end_date=2025-12-31/);
  assert.match(A.urls.sun(p, 2025, 35, -90), /hourly=global_tilted_irradiance&tilt=35&azimuth=-90/);
});

test('Month Matchmaker averages heat, wet days and daylight by month', () => {
  const time = [], hi = [], lo = [], pr = [], dl = [];
  for (const y of [2024, 2025]) for (let d = 1; d <= 4; d++) {
    time.push(Date.parse(y + '-01-0' + d + 'T00:00Z') / 1000); hi.push(y === 2024 ? 2 : 4); lo.push(-6); pr.push(d === 1 ? 5 : d === 2 ? 0.9 : 0); dl.push(9 * 3600);
  }
  const m = L.monthly({ utc_offset_seconds: 0, daily: { time, temperature_2m_max: hi, temperature_2m_min: lo, precipitation_sum: pr, daylight_duration: dl } });
  assert.equal(m.length, 12); eq(m[0], { hi: 3, lo: -6, wet: 1, light: 9 }); eq(m[1], { hi: null, lo: null, wet: null, light: null });
  assert.throws(() => L.monthly({}));
});

test('Yarn Yearbook sorts each day high into a named yarn colour', () => {
  const s = d => Date.parse(d + 'T00:00Z') / 1000;
  const rows = L.blanket({ utc_offset_seconds: 0, daily: { time: [s('2025-01-01'), s('2025-01-02'), s('2025-07-01')], temperature_2m_max: [-12, null, 31] } });
  eq(rows.map(r => [r.date, r.band === null ? null : L.YARN[r.band][1]]), [['2025-01-01', 'Navy'], ['2025-01-02', null], ['2025-07-01', 'Maroon']]);
  eq(L.yarnRange(0, 'c'), 'below -10°'); eq(L.yarnRange(1, 'c'), '-10° to below 0°'); eq(L.yarnRange(7, 'f'), '86° or more');
});

test('Sunbeam Sums turns a year of tilted sunlight into energy, money and payback', () => {
  eq(L.sunYear({ hourly: { global_tilted_irradiance: Array(8760).fill(150) } }), 1314);
  assert.throws(() => L.sunYear({ hourly: { global_tilted_irradiance: Array(100).fill(150) } }));
  eq(L.solar(1000, 5, 0.8, 0.2, 8000), { kwh: 4000, money: 800, years: 10 });
  eq(L.solar(1000, 5, 0.8, 0, 8000).years, null);
});

test('Birthday Barometer picks the day of birth and recent birthdays the archive can hold', () => {
  eq(L.birthdays('2020-02-29', '2026-05-10'), ['2020-02-29', '2021-02-28', '2022-02-28', '2023-02-28', '2024-02-29', '2025-02-28', '2026-02-28']);
  const long = L.birthdays('1980-05-09', '2026-05-10');
  eq([long.length, long[0], long[1], long[long.length - 1]], [11, '1980-05-09', '2016-05-09', '2025-05-09']);
  eq(L.birthdays('1930-01-01', '2026-05-10')[0], '2017-01-01');
  eq(L.birthdays('2030-01-01', '2026-05-10'), []);
});
