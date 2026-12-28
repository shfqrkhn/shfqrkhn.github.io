'use strict';
// Unit tests for the DrizzleDiva calculations. Run: node --test sources/drizzlediva/tests/logic.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const L = require('../src/logic.js');

const eq = assert.deepEqual;
const fx = n => JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures', n + '.json'), 'utf8'));
const H = 3600e3;
const TZ = 'America/Toronto';
const at = (d, h, tz) => L.at(d, h, tz || TZ);

// A forecast whose every hour holds the same mild, dry values unless `over` changes them.
function fc(day, over, tz) {
  const hours = [];
  for (let i = 0; i < 48; i++) {
    const t = at(day, 0, tz) + i * H, p = L.zoned(t, tz || TZ);
    hours.push(Object.assign({ t, temp: 12, feels: 12, dew: 5, rain: 0, snow: 0, wind: 5, gust: 10, code: 1, uv: 0 }, over ? over(p.date, p.h, i) : null));
  }
  return { tz: tz || TZ, hours, days: [], now: null };
}
const JAN = '2026-01-15', JUL = '2026-07-15';

test('numbers round half away from zero and never show minus zero', () => {
  eq([-2.7, -6.9, 2.5, -2.5, -0.4, 0.4].map(L.round), [-3, -7, 3, -3, 0, 0]);
  assert.ok(Object.is(L.round(-0.4), 0));
});
test('temperatures and speeds convert only for display', () => {
  eq([L.temp(-2.7, 'c'), L.temp(-2.7, 'f'), L.temp(-17.8, 'f'), L.temp(null, 'c')], ['-3', '27', '0', '–']);
  eq([L.speed(40, 'c'), L.speed(40, 'f')], ['40 km/h', '25 mph']);
});

test('the place clock is used, including after a clock change', () => {
  eq(L.zoned(Date.UTC(2026, 11, 22, 16), 'Asia/Tokyo'), { date: '2026-12-23', h: 1, m: 0 });
  eq(new Date(at('2026-10-31', 22)).toISOString(), '2026-11-01T02:00:00.000Z');
  eq(new Date(at('2026-11-01', 22)).toISOString(), '2026-11-02T03:00:00.000Z');
  eq(new Date(at('2026-03-08', 6)).toISOString(), '2026-03-08T10:00:00.000Z');
  eq(L.addDays('2026-12-31', 1), '2027-01-01');
  eq(L.zoned(at(JAN, 7, 'Asia/Kolkata'), 'Asia/Kolkata'), { date: JAN, h: 7, m: 0 });
});
test('clock text follows the units', () => {
  eq([L.clock(6, 0, 'c'), L.clock(6, 0, 'f'), L.clock(0, 5, 'f'), L.clock(13, 30, 'f'), L.clock(13, 30, 'c')],
    ['06:00', '6 AM', '12:05 AM', '1:30 PM', '13:30']);
});

test('forecast reader keeps best match for the page and ECMWF only for the comparison', () => {
  const raw = fx('forecast'), f = L.readForecast(raw);
  eq(f.tz, raw.timezone);
  eq(f.current.temp, raw.current.temperature_2m);
  eq(f.hours[0].feels, raw.hourly.apparent_temperature_best_match[0]);
  eq(f.hours[3].rain, raw.hourly.rain_best_match[3] + raw.hourly.showers_best_match[3]);
  eq(f.days.length, 8);
  eq(f.days[0].date, '2026-12-23');
  eq(f.days[1].hi, raw.daily.temperature_2m_max_best_match[1]);
  eq(f.feelsHigh, raw.daily.apparent_temperature_max_ecmwf_ifs[0]);
  assert.notEqual(raw.daily.apparent_temperature_max_ecmwf_ifs[0], raw.daily.apparent_temperature_max_best_match[0]);
});
test('forecast reader refuses a changed or broken answer', () => {
  for (const bad of [null, {}, { hourly: {} }, { error: true, reason: 'x' }]) assert.throws(() => L.readForecast(bad));
  const raw = fx('forecast'); delete raw.hourly.temperature_2m_best_match; assert.throws(() => L.readForecast(raw));
  const odd = fx('forecast'); odd.timezone = 'Not/AZone'; assert.throws(() => L.readForecast(odd));
});
test('forecast reader keeps gaps as gaps', () => {
  const raw = fx('forecast'); raw.hourly.rain_best_match[2] = null; raw.hourly.showers_best_match[2] = null; raw.hourly.uv_index_best_match = undefined;
  const f = L.readForecast(raw); eq([f.hours[2].rain, f.hours[2].uv], [null, null]);
});

test('usual is the mean of seven-day windows over past years', () => {
  const h = {};
  for (let y = 2021; y <= 2025; y++) for (let i = -3; i <= 3; i++) h[L.addDays(y + '-12-22', i)] = -8 + (y - 2023);
  h['2025-12-26'] = 99;
  const u = L.usual(h, '2026-12-22');
  eq(u.mean, -8); eq(u.years.map(y => y.year), [2025, 2024, 2023, 2022, 2021]); eq(u.years[0].mean, -6);
});
test('fewer than three usable years hides the comparison; a thin year does not count', () => {
  const h = {}; for (const y of [2024, 2025]) for (let i = -3; i <= 3; i++) h[L.addDays(y + '-06-10', i)] = 20;
  for (let i = 0; i < 3; i++) h[L.addDays('2023-06-10', i)] = 20;
  eq(L.usual(h, '2026-06-10').mean, null);
  h['2023-06-09'] = 20; eq(L.usual(h, '2026-06-10').mean, 20);
});
test('29 February uses 28 February in common years', () => {
  const h = {}; for (const y of [2027, 2026, 2025]) for (let i = -3; i <= 3; i++) h[L.addDays(y + '-02-28', i)] = y - 2020;
  eq(L.usual(h, '2028-02-29').years.map(y => y.mean).slice(0, 3), [7, 6, 5]);
});
test('comparison compares raw values, then rounds', () => {
  eq(L.compare(-12, -8, 'c'), "Today's high feels 4 colder than usual");
  eq(L.compare(-6.1, -8, 'c'), "Today's high feels about normal");
  eq(L.compare(-6, -8, 'c'), "Today's high feels 2 warmer than usual");
  eq(L.compare(-12, -8, 'f'), "Today's high feels 7 colder than usual");
  eq([L.compare(null, -8, 'c'), L.compare(3, null, 'c')], [null, null]);
});

test('percentiles interpolate linearly', () => {
  eq(L.pct([4, 1, 3, 2, 5], 0.5), 3); eq(L.pct([0, 10], 0.1), 1); eq(L.pct([], 0.5), null);
});
test('the word follows the wider range, after stretching to the main value', () => {
  eq(L.sure([3.6, 10.9], [0, 1]), 'unsure'); eq(L.sure([-1.7, -0.3], [0, 1]), 'sure');
  eq(L.stretch([1, 3], 5), [1, 5]); eq(L.stretch([1, 3], -2), [-2, 3]); eq(L.stretch([1, 3], 2), [1, 3]);
  eq(L.sure([1, 5], [0, 1]), 'fairly sure');
  eq([L.sure([0, 3], [0, 0]), L.sure([0, 3.01], [0, 0]), L.sure([0, 6], [0, 0]), L.sure([0, 6.01], [0, 0]), L.sure([0, 0], [0, 7])],
    ['sure', 'fairly sure', 'fairly sure', 'unsure', 'unsure']);
});
test('ensemble reader matches fields by their start and counts runs and centres', () => {
  const e = L.readEnsemble(fx('ensemble'));
  eq(e.days.length, 8); eq([e.days[1].runs, e.days[1].centres], [103, 3]); eq(e.runs.length, 103);
  assert.ok(e.days[1].hi[0] <= e.days[1].hi[1] && e.days[1].wet >= 0 && e.days[1].wet <= 1);
  assert.ok(JSON.stringify(e).length < 25000, 'stored compactly: ' + JSON.stringify(e).length);
  assert.throws(() => L.readEnsemble({ daily: { time: [] } }));
});
const ens = (wet, dry, vals, centres) => {
  const runs = []; for (let i = 0; i < wet + dry; i++) runs.push({ c: i % (centres || 3), p: i < wet ? vals : vals.map(() => 0) });
  return { t0: at(JAN, 8), runs, days: [] };
};
test('the next-24-hour share adds up hourly amounts after now', () => {
  const v = Array(36).fill(0); v[1] = 60; v[24] = 40;                  // hundredths of a millimetre
  eq(L.share(ens(74, 29, v), at(JAN, 8), at(JAN, 8) + 24 * H), 74 / 103);
  const early = Array(36).fill(0); early[0] = 500;                      // fell in the hour before 08:00
  eq(L.share(ens(74, 29, early), at(JAN, 8), at(JAN, 8) + 24 * H), 0);
});
test('no share without enough runs, centres or hours', () => {
  const v = Array(36).fill(10);
  eq(L.share(ens(10, 9, v), at(JAN, 8), at(JAN, 12)), null);
  assert.notEqual(L.share(ens(10, 10, v), at(JAN, 8), at(JAN, 12)), null);
  eq(L.share(ens(20, 20, v, 1), at(JAN, 8), at(JAN, 12)), null);
  eq(L.share(ens(20, 20, v), at(JAN, 8), at(JAN, 8) + 36 * H), null);
  eq(L.share(ens(20, 20, v), at(JAN, 7), at(JAN, 12)), null);
  eq(L.share(null, 0, 1), null);
});
test('shares read as percentages of forecasts, rounded to ten', () => {
  eq(L.shareText('Rain', 74 / 103), 'Rain: 70% of forecasts');
  eq([0.049, 0.05, 0.94, 0.95].map(s => L.shareText('Snow', s)), ['Snow unlikely', 'Snow: 10% of forecasts', 'Snow: 90% of forecasts', 'Snow: nearly all forecasts']);
});
test('rain or snow is named from the main forecast', () => {
  eq([L.kind(2, 0, 5), L.kind(0, 1, -5), L.kind(1, 1, 0), L.kind(0, 0, 2), L.kind(0, 0, 2.1), L.kind(0, 0, null)],
    ['Rain', 'Snow', 'Rain or snow', 'Rain or snow', 'Rain', 'Rain']);
});
test('a day row joins main value, range and word; models stand in without a word', () => {
  const day = { date: JAN, hi: 5, lo: -2, rain: 1, snow: 0 };
  const e = { days: [{ date: JAN, hi: [1, 3], lo: [-3, -1], wet: 0.72, runs: 103, centres: 3 }] };
  const a = L.dayInfo(day, e, null);
  eq([a.hiRange, a.loRange, a.word, a.wet], [[1, 5], [-3, -1], 'fairly sure', 'Rain or snow: 70% of forecasts'.replace(' or snow', '')]);
  const m = { days: { [JAN]: [{ model: 'gem', hi: 4, lo: -4, pr: 2 }, { model: 'gfs', hi: 7, lo: -1, pr: 0 }, { model: 'mf', hi: null, lo: null, pr: null }] } };
  const b = L.dayInfo(day, null, m);
  eq([b.hiRange, b.loRange, b.word, b.note, b.wet], [[4, 7], [-4, -1], null, 'range across models', '1 of 2 models show rain']);
  const c = L.dayInfo(day, null, null); eq([c.hiRange, c.word, c.wet], [null, null, null]);
  const few = { days: [Object.assign({}, e.days[0], { runs: 19 })] }; eq(L.dayInfo(day, few, null).word, null);
  const one = { days: [Object.assign({}, e.days[0], { centres: 1 })] }; eq(L.dayInfo(day, one, null).word, null);
});
test('models without data are named, not counted', () => {
  const raw = fx('models'); for (const k of Object.keys(raw.daily)) if (/meteofrance/.test(k)) raw.daily[k][6] = null;
  const m = L.readModels(raw), rows = m.days['2026-12-29'];
  eq(rows.length, 5); eq(L.modelCount(rows), '4 of 5 models have data');
  assert.throws(() => L.readModels({}));
});

test('windows: daytime, before dawn and evening', () => {
  const w = (h, m) => { const x = L.windows(at(JAN, h) + (m || 0) * 60e3, TZ, 'c'); const f = a => a.map(v => [v.label, L.zoned(v.from, TZ).h, L.zoned(v.to, TZ).h, L.zoned(v.to, TZ).date]); return [f(x.wear), f(x.safe)]; };
  const T = '2026-01-16';
  eq(w(0, 30), [[['From 06:00', 6, 22, JAN]], [['', 0, 22, JAN]]]);
  eq(w(5, 59), [[['From 06:00', 6, 22, JAN]], [['', 5, 22, JAN]]]);
  eq(w(6), [[['', 6, 22, JAN]], [['', 6, 22, JAN]]]);
  eq(w(17, 59), [[['', 17, 22, JAN]], [['', 17, 22, JAN]]]);
  eq(w(18), [[['Tonight', 18, 0, T], ['Tomorrow', 7, 22, T]], [['Tonight', 18, 7, T], ['Tomorrow', 7, 22, T]]]);
  eq(w(23, 30), [[['Tonight', 23, 0, T], ['Tomorrow', 7, 22, T]], [['Tonight', 23, 7, T], ['Tomorrow', 7, 22, T]]]);
});
const wear = (f, h, opt) => L.wear(f, (opt || {}).ens || null, at((opt || {}).day || JAN, h), (opt || {}).warmth || 0, 'c');
test('clothing table, both sides of every step', () => {
  const T = [[24, 'T-shirt, shorts'], [23, 'T-shirt, light trousers'], [17, 'T-shirt, light trousers'], [16, 'Long sleeves or light sweater'], [10, 'Long sleeves or light sweater'],
    [9, 'Sweater and jacket'], [3, 'Sweater and jacket'], [2, 'Warm coat, hat, gloves'], [-5, 'Warm coat, hat, gloves'], [-6, 'Heavy coat, hat, gloves'], [-15, 'Heavy coat, hat, gloves'], [-16, 'Heavy coat, base layer, hat, scarf, mitts'],
    [2.5, 'Sweater and jacket'], [2.4, 'Warm coat, hat, gloves']];
  for (const [v, text] of T) eq(wear(fc(JAN, () => ({ feels: v })), 9)[0].text, text, String(v));
});
test('snow adds boots, and the lowest value rules', () => {
  eq(wear(fc(JAN, (d, h) => ({ temp: -8, feels: h === 21 ? -12 : -7, snow: h === 12 ? 0.1 : 0 })), 9)[0].text, 'Heavy coat, hat, gloves, boots');
  eq(wear(fc(JAN, (d, h) => ({ feels: 3, snow: h === 12 ? 0.09 : 0 })), 9)[0].text, 'Sweater and jacket');
});
test('warmer later appears from two rows up', () => {
  eq(wear(fc(JAN, (d, h) => ({ feels: h === 15 ? 35 : 3 })), 9)[0].text, 'Sweater and jacket. Warmer later: T-shirt, shorts');
  eq(wear(fc(JAN, (d, h) => ({ feels: h === 15 ? 17 : 3 })), 9)[0].text, 'Sweater and jacket. Warmer later: T-shirt, light trousers');
  eq(wear(fc(JAN, (d, h) => ({ feels: h === 15 ? 16 : 3 })), 9)[0].text, 'Sweater and jacket');
});
test('an evening that starts warm says at first, a warm afternoon says later', () => {
  eq(wear(fc(JAN, (d, h) => ({ feels: h === 19 ? 18 : 4 })), 19)[0].text, 'Sweater and jacket. Warmer at first: T-shirt, light trousers');
  eq(wear(fc(JAN, (d, h) => ({ feels: h === 22 ? 3 : h === 15 ? 18 : 6 })), 9)[0].text, 'Sweater and jacket. Warmer later: T-shirt, light trousers');
});
test('I run cold or warm shifts by three degrees', () => {
  const f = fc(JAN, () => ({ feels: 4 }));
  eq([-1, 0, 1].map(w => wear(f, 9, { warmth: w })[0].text), ['Warm coat, hat, gloves', 'Sweater and jacket', 'Sweater and jacket']);
  eq(wear(fc(JAN, () => ({ feels: 7 })), 9, { warmth: 1 })[0].text, 'Long sleeves or light sweater');
});
test('rain, showers and gusts describe the hour before their stamp', () => {
  const rainAt = (x, mm) => fc(JAN, (d, h) => ({ rain: d === JAN && h === x ? mm : 0 }));
  const wet = 'Long sleeves or light sweater, waterproof or umbrella';
  eq(wear(rainAt(9, 5), 9)[0].text, 'Long sleeves or light sweater');
  eq([wear(rainAt(10, 0.2), 9)[0].text, wear(rainAt(10, 0.19), 9)[0].text, wear(rainAt(22, 1), 9)[0].text, wear(rainAt(23, 1), 9)[0].text], [wet, 'Long sleeves or light sweater', wet, 'Long sleeves or light sweater']);
  eq([40, 39.9].map(g => wear(fc(JAN, (d, h) => ({ gust: h === 12 ? g : 5 })), 9)[0].text), ['Long sleeves or light sweater, windproof layer', 'Long sleeves or light sweater']);
});
test('a 30% share of wet runs adds the umbrella only above freezing', () => {
  const v = Array(36).fill(10), e = (w, d) => ens(w, d, v);
  eq(wear(fc(JAN), 9, { ens: e(30, 70) })[0].text, 'Long sleeves or light sweater, waterproof or umbrella');
  eq(wear(fc(JAN), 9, { ens: e(29, 71) })[0].text, 'Long sleeves or light sweater');
  eq(wear(fc(JAN, () => ({ temp: 0 })), 9, { ens: e(30, 70) })[0].text, 'Long sleeves or light sweater');
});
test('evening gives tonight and tomorrow; before six the advice says when it starts', () => {
  const f = fc(JAN, (d, h) => ({ feels: d === JAN ? 4 : h < 7 ? -20 : 12 }));
  eq(wear(f, 19).map(x => [x.label, x.text]), [['Tonight', 'Heavy coat, base layer, hat, scarf, mitts. Warmer at first: Sweater and jacket'], ['Tomorrow', 'Long sleeves or light sweater']]);
  eq(wear(f, 0)[0].label, 'From 06:00'); eq(wear(f, 6)[0].label, '');
});
test('no temperatures means no advice, not a guess', () => {
  eq(wear(fc(JAN, () => ({ feels: null })), 9)[0].text, null);
});

test('wind chill uses the two official formulas', () => {
  eq([L.windChill(-10, 20), L.windChill(-35, 3)].map(L.round), [-18, -39]);
  eq([L.windChill(-10, 0), L.windChill(0.1, 20), L.windChill(null, 5)], [-10, null, null]);
  assert.ok(Math.abs(L.windChill(-10, 5) - (13.12 + 0.6215 * -10 - 11.37 * 5 ** 0.16 + 0.3965 * -10 * 5 ** 0.16)) < 1e-9);
});
test('humidex matches the official formula', () => { eq(L.round(L.humidex(30, 15)), 34); });
const safe = (f, h, day) => L.safety(f, at(day || JAN, h), 'c').map(s => [s.label, s.notes.map(n => n.text)]);
test('cold notes follow the official exposure bands', () => {
  const cold = v => safe(fc(JAN, () => ({ temp: v, wind: 0 })), 9)[0][1].join(' ');
  eq(cold(-9), '');
  assert.match(cold(-10), /^Wind chill -10\. .*long periods/);
  assert.match(cold(-27), /long periods/); assert.match(cold(-28), /10 to 30 minutes/); assert.match(cold(-39), /10 to 30/);
  assert.match(cold(-40), /5 to 10/); assert.match(cold(-47), /5 to 10/); assert.match(cold(-48), /2 to 5/); assert.match(cold(-54), /2 to 5/);
  assert.match(cold(-55), /less than 2 minutes/);
  const windy = w => safe(fc(JAN, () => ({ temp: -20, wind: w })), 9)[0][1].join(' ');
  assert.match(windy(51), /faster/); assert.doesNotMatch(windy(50), /faster/);
});
test('heat notes follow the humidex bands', () => {
  const heat = (t, d) => safe(fc(JUL, () => ({ temp: t, dew: d })), 9, JUL)[0][1].join(' ');
  assert.match(heat(30, 15), /^Humidex 34\. .*water.*shade/i); assert.doesNotMatch(heat(30, 15), /avoid exertion/i);
  const need = target => { let d = -20; while (L.humidex(33, d) < target) d += 0.01; return d; };
  assert.match(heat(33, need(39.51)), /Humidex 40\. .*avoid exertion/i); assert.doesNotMatch(heat(33, need(39.51) - 0.05), /avoid exertion/i);
  assert.match(heat(33, need(45.51)), /Humidex 46\. Dangerous: heat stroke possible/); assert.doesNotMatch(heat(33, need(45.51) - 0.05), /Dangerous/);
  assert.match(heat(41, -20), /^Air temperature 41\. .*avoid exertion/i);
  eq(heat(29.4, -20), ''); eq(heat(19.9, 19.9), '');
});
test('sun note starts at UV 3 and says which day', () => {
  const uv = v => safe(fc(JUL, (d, h) => ({ uv: h === 13 ? v : 0 })), 9, JUL)[0][1].join(' ');
  eq(uv(2.4), ''); assert.match(uv(2.5), /^UV 3: wear a hat, covering clothes and sunscreen/);
  const eve = safe(fc(JUL, (d, h) => ({ uv: h === 12 ? 8 : 0 })), 19, JUL);
  eq(eve[0], ['Tonight', []]); assert.equal(eve[1][0], 'Tomorrow'); assert.match(eve[1][1][0], /^UV 8/);
});
test('the coldest night hours count tonight, and missing data is said', () => {
  const f = fc(JAN, (d, h) => ({ temp: d !== JAN && h === 5 ? -30 : -5, wind: 0 }));
  assert.match(safe(f, 19)[0][1][0], /Wind chill -30/); eq(safe(f, 19)[1][1], []);
  assert.match(safe(fc(JAN, () => ({ temp: null, dew: null, uv: null, wind: null })), 9)[0][1][0], /could not be checked/i);
  assert.match(safe(fc(JAN, (d, h) => ({ temp: h === 9 ? null : -30, wind: 0 })), 9)[0][1][0], /Wind chill -30/);
});
test('warmth setting never reaches the safety notes', () => { eq(L.safety.length, 3); });

const NOW = Date.parse('2026-12-22T21:00:00Z');
const ca = p => ({ features: [{ id: 'a', properties: Object.assign({ alert_type: 'warning', alert_name_en: 'snowfall warning', alert_text_en: 'Line one.\nLine two.', feature_name_en: 'Ottawa', status_en: 'issued', publication_datetime: '2026-12-22T18:00:00Z', expiration_datetime: '2026-12-22T20:30:00Z', event_end_datetime: '2026-12-22T22:00:00Z' }, p) }] });
const us = (p, v) => ({ features: [{ id: 'u', properties: Object.assign({ event: 'Winter Storm Warning', headline: 'H', description: 'D\nE', instruction: 'I', areaDesc: 'Erie', senderName: 'NWS Buffalo NY', status: 'Actual', messageType: 'Alert', urgency: 'Expected', severity: 'Severe', ends: '2026-12-22T22:00:00Z', expires: '2026-12-22T20:30:00Z', parameters: v ? { VTEC: v } : {} }, p) }] });
const live = (c, j, t) => L.live(L.readAlerts(c, j), t || NOW).length;
test('a warning lasts until its event ends, not its message', () => {
  for (const [c, j] of [['ca', ca()], ['us', us()]]) {
    eq(live(c, j), 1); eq(live(c, j, NOW + 59 * 60e3), 1); eq(live(c, j, NOW + 61 * 60e3), 0);
    assert.ok(L.live(L.readAlerts(c, j), NOW)[0].mayChange); assert.ok(!L.live(L.readAlerts(c, j), NOW - H)[0].mayChange);
  }
  eq(live('us', us({ ends: null })), 0); eq(live('us', us({ ends: null, expires: '2026-12-22T21:30:00Z' })), 1); eq(live('ca', ca({ event_end_datetime: null, expiration_datetime: null })), 1);
});
test('Canadian status: only ended is hidden', () => {
  eq(['ended', 'issued', 'updated', 'continued', 'changed_from', 'new-code', undefined].map(s => live('ca', ca({ status_en: s }))), [0, 1, 1, 1, 1, 1, 1]);
});
test('US notices that are tests, cancelled, past or replaced are hidden', () => {
  eq(live('us', us({ status: 'Test' })), 0); eq(live('us', us({ status: 'Exercise' })), 0); eq(live('us', us({ status: 'Newcode' })), 1);
  eq(live('us', us({ messageType: 'Cancel' })), 0); eq(live('us', us({ urgency: 'Past' })), 0);
  for (const a of ['UPG', 'CAN', 'EXP']) eq(live('us', us({}, ['/O.' + a + '.KBUF.WS.W.0001.000000T0000Z-261223T0000Z/'])), 0, a);
  for (const a of ['NEW', 'CON', 'EXT', 'ZZZ']) eq(live('us', us({}, ['/O.' + a + '.KBUF.WS.W.0001.000000T0000Z-261223T0000Z/'])), 1, a);
  eq(live('us', us({}, ['/O.UPG.KBUF.WS.A.0001.000000T0000Z-261223T0000Z/', '/O.NEW.KBUF.WS.W.0001.000000T0000Z-261223T0000Z/'])), 1);
});
test('warning text and agency are kept as sent', () => {
  const c = L.readAlerts('ca', ca())[0], u = L.readAlerts('us', us())[0];
  eq([c.name, c.text, c.area, c.agency], ['Snowfall warning', 'Line one.\nLine two.', 'Ottawa', 'Environment and Climate Change Canada']);
  eq([u.name, u.text, u.area, u.agency], ['Winter Storm Warning', 'H\n\nD\nE\n\nI', 'Erie', 'NWS Buffalo NY']);
  assert.throws(() => L.readAlerts('ca', {}));
});
test('Canadian warnings for a neighbouring area give way to the ones covering the place', () => {
  const square = (w, e) => [[[w, 45], [e, 45], [e, 46], [w, 46], [w, 45]]];
  const f = (area, geometry, id) => Object.assign(ca({ feature_name_en: area }).features[0], { id: id || area, geometry });
  const here = { lat: 45.5, lon: -75.5 }, mine = { type: 'Polygon', coordinates: square(-76, -75) }, over = { type: 'Polygon', coordinates: square(-75, -74) };
  const areas = (features, p) => L.readAlerts('ca', { features }, p || here).map(a => a.area);
  eq(areas([f('Gatineau', over), f('Ottawa', mine)]), ['Ottawa']);
  eq(areas([f('Gatineau', over)]), ['Nearby: Gatineau']);
  eq(areas([f('Both', { type: 'MultiPolygon', coordinates: [over.coordinates, mine.coordinates] }), f('Gatineau', over)]), ['Both']);
  eq(areas([f('Ring', { type: 'Polygon', coordinates: [square(-76, -74)[0], square(-75.6, -75.4)[0]] })]), ['Nearby: Ring']);
  eq(areas([f('Unknown', null), f('Gatineau', over)]), ['Unknown']);
  eq(areas([f('Gatineau', over)], { lat: 45.5, lon: -74.5 }), ['Gatineau']);
});
test('more serious warnings come first', () => {
  const j = { features: [...ca({ alert_type: 'statement' }).features, ...ca({ alert_type: 'warning' }).features] };
  eq(L.live(L.readAlerts('ca', j), NOW).map(a => a.level), [3, 0]);
});
test('Canadian warnings carry the official colour, and the colour ranks first', () => {
  eq(['yellow', 'Orange', 'RED', 'purple', null, undefined].map(c => L.readAlerts('ca', ca({ risk_colour_en: c }))[0].colour), ['yellow', 'orange', 'red', '', '', '']);
  eq(L.readAlerts('us', us())[0].colour, '');
  const j = { features: [['warning', null], ['warning', 'yellow'], ['advisory', 'red'], ['watch', 'orange']].map(([alert_type, risk_colour_en]) => ca({ alert_type, risk_colour_en }).features[0]) };
  eq(L.live(L.readAlerts('ca', j), NOW).map(a => a.colour), ['red', 'orange', 'yellow', '']);
});
test('which warning services cover a place', () => {
  eq(['CA', 'US', 'PR', 'GU', 'VI', 'AS', 'MP', 'JP', null].map(c => L.services({ cc: c })), [['ca'], ['us'], ['us'], ['us'], ['us'], ['us'], ['us'], [], ['ca', 'us']]);
  const loc = (tz, c, u) => L.covered({ cc: null, tz }, c, u);
  eq([loc('America/Toronto', 0, 'out'), loc('America/New_York', 1, 'ok'), loc('Asia/Tokyo', 0, 'out'), loc('Europe/Paris', 1, 'out')], [true, true, false, true]);
});

test('age text and the three-hour limit', () => {
  eq([10e3, 40 * 60e3, 2 * H + 59 * 60e3].map(L.age), ['Updated just now', 'Updated 40 min ago', 'Updated 2 h ago']);
  eq([L.old(0, 3 * H - 1), L.old(0, 3 * H), L.old(null, 5)], [false, true, true]);
});
test('coordinates are rounded to two decimals', () => { eq([L.coord(45.41117), L.coord(-75.69812), L.coord(-0.001)], [45.41, -75.7, 0]); });
test('a search can name the town, then a region or country', () => {
  eq(L.parseSearch('Hope'), { name: 'Hope', hint: '' });
  eq(L.parseSearch('Hope BC'), { name: 'Hope', hint: 'BC' });
  eq(L.parseSearch('Hope, British Columbia'), { name: 'Hope', hint: 'British Columbia' });
  eq(L.parseSearch('Hope Canada'), { name: 'Hope', hint: 'Canada' });
  eq(L.parseSearch('New York'), { name: 'New York', hint: '' });
  eq(L.parseSearch('Sainte-Adèle'), { name: 'Sainte-Adèle', hint: '' });
  eq(L.searchQuery('Hope BC'), 'Hope, BC');
  eq(L.searchQuery('Hope Canada'), 'Hope, Canada');
  eq(L.searchQuery('New York'), 'New York');
  const hopes = [
    { id: 'g1', name: 'Hope', region: 'Arkansas', country: 'United States', cc: 'US', lat: 33.67, lon: -93.59, tz: null },
    { id: 'g2', name: 'Hope', region: 'British Columbia', country: 'Canada', cc: 'CA', lat: 49.38, lon: -121.44, tz: null },
    { id: 'g3', name: 'Hope', region: 'California', country: 'United States', cc: 'US', lat: 34.0, lon: -118.0, tz: null }
  ];
  eq(L.filterSearch(hopes, 'BC').map(p => p.region), ['British Columbia']);
  eq(L.filterSearch(hopes, 'CA').map(p => p.region), ['California']);
  eq(L.filterSearch(hopes, 'Canada').map(p => p.region), ['British Columbia']);
  eq(L.filterSearch(hopes, '').map(p => p.region), ['Arkansas', 'British Columbia', 'California']);
  eq(L.readSearch(hopes.concat(Array.from({ length: 20 }, (_, i) => ({ id: 'x' + i, name: 'Hope', region: 'R' + i, country: 'Canada', cc: 'CA', lat: 49, lon: -121, tz: null })))).length, 20);
});
test('two search hits with the same name, region and country are labelled apart', () => {
  const peaks = [
    { id: 'g1', name: 'Hope Peak', region: 'British Columbia', country: 'Canada', cc: 'CA', lat: 51.07, lon: -117.64, tz: null, admin2: 'Columbia-Shuswap Regional District', kind: 'PK' },
    { id: 'g2', name: 'Hope Peak', region: 'British Columbia', country: 'Canada', cc: 'CA', lat: 54.15, lon: -127.89, tz: null, admin2: 'Regional District of Kitimat-Stikine', kind: 'PK' }
  ];
  eq(peaks.map(p => L.placeLabel(p, peaks)), [
    'Hope Peak, British Columbia, Canada, Columbia-Shuswap Regional District',
    'Hope Peak, British Columbia, Canada, Regional District of Kitimat-Stikine'
  ]);
  const johns = [
    { id: 'g3', name: 'Saint John', region: 'Indiana', country: 'United States', cc: 'US', lat: 41.45, lon: -87.47, tz: null, admin2: 'Lake' },
    { id: 'g4', name: 'Saint John', region: 'Indiana', country: 'United States', cc: 'US', lat: 38.08, lon: -87.45, tz: null, admin2: 'Warrick' }
  ];
  eq(johns.map(p => L.placeLabel(p, johns)), ['Saint John, Indiana, United States, Lake', 'Saint John, Indiana, United States, Warrick']);
  eq(L.placeLabel({ id: 'g5', name: 'Toronto', region: 'Ontario', country: 'Canada', cc: 'CA', lat: 43.65, lon: -79.38, tz: null }, [{ id: 'g5', name: 'Toronto', region: 'Ontario', country: 'Canada' }]), 'Toronto, Ontario, Canada');
});
test('a postal miss asks for the town, and a three-letter airport code is not a postal code', () => {
  eq([L.looksPostal('M5V'), L.looksPostal('M5V 2T6'), L.looksPostal('M5V2T6'), L.looksPostal('10001'), L.looksPostal('90210-1234'), L.looksPostal('YYZ'), L.looksPostal('Hope')], [true, true, true, true, true, false, false]);
  eq(L.searchMiss('M5V 2T6'), 'No place found for that postal code. Try the city or town name.');
  eq(L.searchMiss('Toronto'), 'No place found. Check the spelling, or try a larger town nearby.');
});
test('a three-letter search puts the airport first and keeps its code', () => {
  const hits = [
    { id: 'g1', name: 'Vancouver', region: 'British Columbia', country: 'Canada', cc: 'CA', lat: 49.25, lon: -123.12, tz: null, kind: 'PPL' },
    { id: 'g2', name: 'Vancouver International Airport', region: 'British Columbia', country: 'Canada', cc: 'CA', lat: 49.19, lon: -123.18, tz: null, kind: 'AIRP' },
    { id: 'g3', name: 'JFK Dam', region: 'Montana', country: 'United States', cc: 'US', lat: 48.24, lon: -108.26, tz: null, kind: 'DAM' }
  ];
  eq(L.rankSearch(hits, 'YVR').map(p => p.name), ['Vancouver International Airport', 'Vancouver', 'JFK Dam']);
  eq(L.rankSearch(hits, 'Vancouver').map(p => p.name), ['Vancouver', 'Vancouver International Airport', 'JFK Dam']);
  const coded = L.withSearchCode(L.rankSearch(hits, 'YVR'), 'YVR');
  eq(coded.map(p => p.iata || ''), ['yvr', '', '']);
  eq(L.withSearchCode([{ id: 'g4', name: 'John F. Kennedy International Airport', region: 'New York', country: 'United States', cc: 'US', lat: 40.64, lon: -73.78, tz: null, kind: 'AIRP' }, hits[2]], 'JFK').map(p => p.iata || ''), ['jfk', '']);
  const twoAirports = L.withSearchCode(L.rankSearch(hits.concat([
    { id: 'g6', name: 'Victoria River Downs Airport', region: 'Northern Territory', country: 'Australia', cc: 'AU', lat: -16.4, lon: 131.0, tz: null, kind: 'AIRP' }
  ]), 'YVR'), 'YVR');
  eq(twoAirports.map(p => p.name), ['Vancouver International Airport', 'Victoria River Downs Airport', 'Vancouver', 'JFK Dam']);
  eq(twoAirports.map(p => p.iata || ''), ['yvr', '', '', '']);
  eq(L.readState(JSON.stringify({ schema: 1, places: [Object.assign({}, coded[0], { tz: 'America/Vancouver' })], activeId: 'g2', units: 'c', warmth: 0 }), 'c').places[0].iata, 'yvr');
});

const P = (id, x) => Object.assign({ id, name: 'Oslo', region: '', country: 'Norway', cc: 'NO', lat: 59.91, lon: 10.75, tz: 'Europe/Oslo' }, x);
test('stored state is validated, and damage falls back safely', () => {
  const good = { schema: 1, places: [P('1')], activeId: '1', units: 'f', warmth: -1, cache: {}, log: {} };
  eq(L.readState(JSON.stringify(good), 'c'), good);
  for (const bad of [null, '', '{', '[]', '{"schema":2}', JSON.stringify({ schema: 1, places: 'x' })]) eq(L.readState(bad, 'c'), { schema: 1, places: [], activeId: null, units: 'c', warmth: 0, cache: {}, log: {} });
  const mixed = Object.assign({}, good, { places: [P('1'), P('2', { lat: 200 }), P('1'), { id: 'x' }], units: 'k', warmth: 9, activeId: 'gone' });
  eq(L.readState(JSON.stringify(mixed), 'c'), { schema: 1, places: [P('1')], activeId: '1', units: 'c', warmth: 0, cache: {}, log: {} });
  eq(L.readState(JSON.stringify(Object.assign({}, good, { places: Array.from({ length: 12 }, (_, i) => P('p' + i)) })), 'c').places.length, 8);
});
test('a backup is accepted only when whole', () => {
  const b = { app: 'drizzlediva-weather', schema: 1, places: [P('1')], activeId: '1', units: 'c', warmth: 0 };
  assert.ok(L.validBackup(b));
  for (const x of [{ app: 'other' }, { schema: 2 }, { places: [P('1', { lat: 'x' })] }, { places: [P('1'), P('1')] }, { units: 'k' }, { warmth: 3 }, { activeId: 'z' }]) assert.ok(!L.validBackup(Object.assign({}, b, x)), JSON.stringify(x));
});
test('first units follow the browser language', () => { eq(['en-US', 'en-CA', 'fr', undefined].map(L.firstUnits), ['f', 'c', 'c', 'c']); });

test('every mix of place, time, data, units and warmth gives an answer (144 cases)', () => {
  let n = 0;
  for (const tz of ['America/Toronto', 'America/Denver', 'Asia/Tokyo']) for (const h of [9, 19]) for (const data of ['fresh', 'aging', 'old', 'partial']) for (const u of ['c', 'f']) for (const w of [-1, 0, 1]) {
    n++;
    const f = fc(JAN, (d, hr) => data === 'partial' && hr % 3 ? { feels: null, temp: null } : null, tz), now = L.at(JAN, h, tz);
    const taken = now - { fresh: 0, aging: 2.9, old: 3, partial: 0 }[data] * H;
    eq(L.old(taken, now), data === 'old');
    const a = L.wear(f, null, now, w, u), s = L.safety(f, now, u);
    eq(a.length, h === 19 ? 2 : 1); eq(s.length, a.length);
    for (const x of a) assert.match(x.text, /^[A-Z]/);
    assert.doesNotMatch(JSON.stringify([a, s]), /NaN|undefined|null/);
  }
  eq(n, 144);
});

/* found in review */
test('Fahrenheit users get the wind chill in Fahrenheit, on the same official bands', () => {
  const f = fc(JAN, () => ({ temp: -30, wind: 0 })), n = L.safety(f, at(JAN, 9), 'f')[0].notes[0].text;
  assert.match(n, /^Wind chill -22 \u00b0F\. .*10 to 30 minutes/);
});
test('warmer at first only when the start itself is the warm part', () => {
  eq(wear(fc(JAN, (d, h) => ({ feels: h === 9 ? 11 : h === 15 ? 26 : 0 })), 9)[0].text, 'Warm coat, hat, gloves. Warmer later: T-shirt, shorts');
});
test('each kind of missing data is said, not taken as none', () => {
  const says = o => L.safety(fc(JAN, () => o), at(JAN, 9), 'c')[0].notes.map(n => n.text).join(' ');
  assert.match(says({ temp: -30, wind: null }), /^Wind chill could not be checked\.$/);
  assert.match(says({ uv: null }), /^UV could not be checked\.$/);
  assert.match(says({ temp: 33, dew: null }), /Air temperature 33.*Humidex could not be checked\./);
  assert.match(says({ rain: null }), /^Rain or snow could not be checked\.$/); assert.match(says({ snow: null }), /^Rain or snow could not be checked\.$/);
  assert.match(says({ gust: null }), /^Wind gusts could not be checked\.$/);
  assert.match(says({ rain: null, snow: null, gust: null, uv: null }), /^Rain or snow, wind gusts and UV could not be checked\.$/);
  eq(says({ temp: 10, wind: null }), '');
});

test('a warning end a week ahead says the date, so it cannot read as today', () => {
  const tz = 'America/Vancouver', now = Date.parse('2026-12-23T22:04:00Z'), say = s => L.until(Date.parse(s), now, tz, 'c');
  assert.equal(say('2026-12-23T23:00:00Z'), '16:00');
  assert.equal(say('2026-12-24T12:15:00Z'), 'Thu 05:15');
  assert.equal(say('2026-12-28T21:00:00Z'), 'Mon 14:00');
  assert.equal(say('2026-12-30T21:00:00Z'), 'Wed 30 Dec 14:00');
});

const hm = (t, tz) => { const z = L.zoned(t, tz); return z.h * 60 + z.m; };
test('golden hour is worked out from the sun height for the place', () => {
  const now = at(JAN, 10), g = L.goldenHour(now, 45.42, -75.7, TZ);
  eq(g.part, 'evening');
  assert.ok(hm(g.from, TZ) > 15 * 60 + 30 && hm(g.from, TZ) < 16 * 60 + 15, 'from ' + hm(g.from, TZ));   // Ottawa sunset that day is near 16:45
  assert.ok(hm(g.to, TZ) > 16 * 60 + 50 && hm(g.to, TZ) < 17 * 60 + 25, 'to ' + hm(g.to, TZ));
  eq(L.goldenHour(at(JAN, 5), 45.42, -75.7, TZ).part, 'morning');
  eq(L.goldenHour(at(JUL, 12, 'UTC'), 89, 0, 'UTC'), null);                                                  // midnight sun
  assert.match(L.goldenText(now, 45.42, -75.7, TZ, 'c'), /^Golden hour: about \d\d:\d\d to \d\d:\d\d this evening\./);
  assert.match(L.goldenText(g.from + 60e3, 45.42, -75.7, TZ, 'c'), /^Golden hour now, until about /);
});
test('the planting hint reads the next seven days and never promises no frost', () => {
  const f = fc(JAN), day = (i, lo) => ({ date: L.addDays(JAN, i), hi: 12, lo });
  f.days = [day(0, -20), day(1, 8), day(2, 1), day(3, 9), day(4, -3)];
  eq(L.plantHint(f, at(JAN, 10), 'c'), 'Frost possible on 2 of the next 4 days, first on Saturday (low 1°). Hold tender plants back or cover them.');
  f.days = [day(1, 8), day(2, 7)];
  eq(L.plantHint(f, at(JAN, 10), 'c'), 'No low of 2° or less in the next 2 forecast days. Frost can still form in low, open spots.');
  f.days = [day(1, null)];
  eq(L.plantHint(f, at(JAN, 10), 'c'), 'Frost could not be checked.');
});
test('thunderstorms in the clothing window are named with their first hour', () => {
  const f = fc(JUL, (d, h) => ({ code: h === 15 || h === 16 ? 95 : 1 }));
  eq(L.wear(f, null, at(JUL, 8), 0, 'c')[0].thunder, 'Thunderstorms forecast around 15:00.');
  eq(L.wear(fc(JUL), null, at(JUL, 8), 0, 'c')[0].thunder, undefined);
  eq(L.wear(f, null, at(JUL, 17), 0, 'c')[0].thunder, undefined);
  f.days = [{ date: JUL, hi: 25, lo: 15, rain: 0, snow: 0 }];
  assert.match(L.dayText(f, null, at(JUL, 8), 0, 'c'), /Thunderstorms forecast around 15:00\./);
});
test('the US warning service also takes Micronesia, the Marshall Islands and Palau', () => {
  for (const cc of ['FM', 'MH', 'PW']) eq(L.services({ cc }), ['us']);
  eq(L.services({ cc: 'KI' }), []);
});
test('a nickname is kept, survives a reload and a repeat of the same place, and the order can change', () => {
  const p = (id, name, lat) => ({ id, name, region: '', country: '', cc: 'CA', lat: lat || 45, lon: -75, tz: null });
  const list = [p('a', 'Ottawa'), p('b', 'Lima'), p('here', 'My location')];
  const named = L.rename(list, 'here', '  The\u0000  cabin ');
  eq([named[2].name, named[2].mine, list[2].name], ['The cabin', true, 'My location']);
  eq(L.rename(list, 'here', '   '), null);
  eq(L.rename(list, 'here', 'x'.repeat(200))[2].name.length, 120);
  eq(L.readState(JSON.stringify({ schema: 1, places: named, activeId: 'a' }), 'c').places[2], named[2]);
  eq(L.place(p('a', 'Ottawa')).mine, undefined);
  eq(L.keptName(named[2], p('here', 'My location')).name, 'The cabin');
  eq(L.keptName(named[2], p('here', 'My location', 10)).name, 'My location');                               // moved away: the old nickname no longer fits
  eq(L.shift(list, 'b', -1).map(x => x.id), ['b', 'a', 'here']);
  eq(L.shift(list, 'b', 1).map(x => x.id), ['a', 'here', 'b']);
  eq([L.shift(list, 'a', -1), L.shift(list, 'here', 1)], [null, null]);
});
test('the wind grid is read point by point, gaps and wrong shapes are refused', () => {
  const n = L.GRID.length + 1, one = (s, d) => ({ current: { wind_speed_10m: s, wind_direction_10m: d } });
  eq(n, 127);
  const j = Array.from({ length: n }, () => one(10, 270));
  j[0] = one(null, 90); j[n - 1] = one(30, 0);
  const w = L.readWind(j);
  eq([w.points[0], w.here], [null, { s: 30, d: 0 }]);
  const [u, v] = L.windAt(w, 10, 30);
  assert.ok(u > 9.9 && Math.abs(v) < 1e-6, 'a wind from the west blows east');
  eq(L.windAt(w, 75, 0), null);
  assert.throws(() => L.readWind(j.slice(1)));
  assert.throws(() => L.readWind({}));
  assert.match(L.windText(w, 'c'), /^At your place: 30 km\/h from the north\. Strongest on the grid: 10 km\/h near /);
});
test('the globe projection hides the far side', () => {
  eq(L.ortho(0, 0, 0, 0), [0, 0]);
  assert.ok(Math.abs(L.ortho(0, 90, 0, 0)[0] - 1) < 1e-9);
  eq(L.ortho(0, 180, 0, 0), null);
});

test('a run or model counts as wet from 0.2 mm', () => {
  const day = s => { const v = Array(36).fill(0); v[1] = s; return L.share(ens(20, 0, v), at(JAN, 8), at(JAN, 8) + 24 * H); };
  eq([day(20), day(19)], [1, 0]);                                      // hundredths of a millimetre
  const m = { days: { [JAN]: [{ model: 'a', hi: 4, lo: -4, pr: 0.2 }, { model: 'b', hi: 7, lo: -1, pr: 0.19 }] } };
  eq(L.dayInfo({ date: JAN, hi: 5, lo: 5, rain: 1, snow: 0 }, null, m).wet, '1 of 2 models show rain');
});

test('an ensemble day counts a run as wet from 0.2 mm', () => {
  const at02 = v => { const j = fx('ensemble'); for (const k of Object.keys(j.daily)) if (k.startsWith('precipitation_sum')) j.daily[k] = j.daily[k].map(() => v); return L.readEnsemble(j).days[1].wet; };
  eq([at02(0.2), at02(0.19)], [1, 0]);
});
