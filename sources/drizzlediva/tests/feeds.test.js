'use strict';
// Unit tests for the around-me addresses and answer readers. Run: node --test sources/drizzlediva/tests/feeds.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const F = require('../src/feeds.js');
const eq = assert.deepStrictEqual;
const home = { lat: 43.65, lon: -79.38, cc: 'CA' };

test('every address is https, goes to a listed host and carries no more than the rounded place', () => {
  const p = { lat: 43.6532, lon: -79.3832, cc: 'CA' };
  const all = [F.urls.reverse(p), F.urls.essentials(p), F.urls.wiki(p), F.urls.airport(p), F.urls.country('CA'), F.urls.holidays('CA'), F.urls.rate('CAD'), F.urls.quakes(), F.urls.events(), F.urls.kp(), F.urls.launches(), F.urls.news('2026-12-28'), F.urls.station()];
  for (const u of all) { const x = new URL(u); eq(x.protocol, 'https:'); assert.ok(F.HOSTS.includes(x.host), x.host); assert.ok(!decodeURIComponent(u).includes('43.6532'), u); }
});
test('codes that are not two letters or three letters build no address', () => {
  eq([F.urls.country('CA"}'), F.urls.holidays('../x'), F.urls.rate('CAD&x=1')], [null, null, null]);
});
test('distance is in kilometres', () => {
  assert.ok(Math.abs(F.km({ lat: 43.65, lon: -79.38 }, { lat: 45.42, lon: -75.69 }) - 352) < 6);
});
test('the reverse answer becomes a ladder from the closest name to the country', () => {
  const j = { address: { quarter: 'Downtown', city: 'Toronto', state: 'Ontario', 'ISO3166-2-lvl4': 'CA-ON', country: 'Canada', country_code: 'ca' } };
  eq(F.readReverse(j), { ladder: [['Neighbourhood', 'Downtown'], ['Town', 'Toronto'], ['Province or state', 'Ontario'], ['Country', 'Canada']], cc: 'CA' });
  eq(F.readReverse({}), { ladder: [], cc: null });
});
test('essentials are grouped, nearest first, three each, and unnamed places keep a plain name', () => {
  const el = (amenity, lat, name) => ({ type: 'node', id: lat * 1000, lat, lon: -79.38, tags: name ? { amenity, name } : { amenity } });
  const got = F.readEssentials({ elements: [el('pharmacy', 43.67, 'Far'), el('pharmacy', 43.651, 'Near'), el('pharmacy', 43.66), el('pharmacy', 43.69, 'Fourth'), el('toilets', 43.652), { type: 'way', id: 1, center: { lat: 43.66, lon: -79.38 }, tags: { amenity: 'hospital', name: 'General' } }, el('bank', 43.65, 'No')] }, home);
  eq(got.map(g => [g.label, g.list.map(x => x.name)]), [['Hospitals', ['General']], ['Pharmacies', ['Near', 'Pharmacy', 'Far']], ['Toilets', ['Toilet']]]);
  assert.ok(got[1].list[0].km < 0.2);
  assert.ok(got[1].list[0].url.startsWith('https://www.openstreetmap.org/node/'));
});
test('nearby encyclopedia places are read with their distance', () => {
  eq(F.readWiki({ query: { geosearch: [{ pageid: 7, title: 'A & B', dist: 420.5 }] } }), [{ name: 'A & B', km: 0.4205, url: 'https://en.wikipedia.org/?curid=7' }]);
});
test('emergency numbers are offered only for checked countries', () => {
  eq(F.emergency('ca').numbers[0][0], '911'); eq(F.emergency('GB').numbers.map(n => n[0]), ['999', '112']); eq(F.emergency('zz'), null); eq(F.emergency(null), null); eq(F.emergency('constructor'), null);
});
test('country facts, holidays and the exchange rate are read', () => {
  eq(F.readCountry({ results: { bindings: [{ cap: { value: 'Ottawa' }, code: { value: 'CAD' }, pop: { value: '36991981' } }] } }), { capital: 'Ottawa', currency: 'CAD', people: 36991981 });
  eq(F.readHolidays([{ date: '2026-12-25', name: 'Past' }, { date: '2027-01-01', name: 'New Year', global: true }, { date: '2027-02-15', name: 'Riel', global: false, counties: ['CA-MB'] }, { date: '2027-02-15', name: 'Family', global: false, counties: ['CA-ON'] }], '2026-12-29', 'CA-ON'), [{ date: '2027-01-01', name: 'New Year' }, { date: '2027-02-15', name: 'Family' }]);
  eq(F.readRate({ base: 'USD', date: '2026-12-29', rates: { CAD: 1.4384 } }, 'CAD'), { rate: 1.4384, date: '2026-12-29' });
  eq(F.readRate({}, 'CAD'), null);
});
test('earthquakes are strongest first and carry the distance from the place', () => {
  const q = (mag, lon, lat) => ({ properties: { mag, place: 'M' + mag, time: 5, url: 'https://earthquake.usgs.gov/x' }, geometry: { coordinates: [lon, lat, 10] } });
  const got = F.readQuakes({ features: [q(4.6, 140, 35), q(6.1, -70, -30), q(null, 0, 0)] }, home);
  eq(got.map(x => x.mag), [6.1, 4.6]); assert.ok(got[0].km > 7000);
});
test('natural events use their newest position', () => {
  const got = F.readEvents({ events: [{ title: 'Cyclone', link: 'https://eonet.gsfc.nasa.gov/e', categories: [{ title: 'Severe Storms' }], geometry: [{ coordinates: [-147, -10], date: '2026-12-22' }, { coordinates: [-150, -12], date: '2026-12-23' }] }, { title: 'Shapeless', geometry: [] }] }, home);
  eq(got.length, 1); eq([got[0].lat, got[0].lon, got[0].kind], [-12, -150, 'Severe Storms']);
});
test('space weather, launches, station and news are read', () => {
  eq(F.readKp([{ time_tag: 'a', Kp: 1 }, { time_tag: 'b', Kp: 5.33 }]), { kp: 5.33, time: 'b' });
  eq(F.readKp([]), null);
  eq(F.readLaunches({ results: [{ name: 'Falcon 9 | X', net: '2026-12-30T01:28:11Z', status: { abbrev: 'Go' } }] }), [{ name: 'Falcon 9 | X', when: Date.parse('2026-12-30T01:28:11Z'), status: 'Go' }]);
  eq(F.readStation({ latitude: 10, longitude: 20 }, home).km > 5000, true);
  eq(F.readNews({ news: [{ story: '<!--x--><b>Big</b> thing &amp; more' }] }), ['Big thing & more']);
});
test('the nearest airport gives its code; a link is only ever https', () => {
  eq(F.readAirport({ results: { bindings: [{ iata: { value: 'YTZ' }, l: { value: 'Billy Bishop' }, d: { value: '2.4' } }] } }), { iata: 'YTZ', name: 'Billy Bishop', km: 2.4 });
  eq(F.readAirport({ results: { bindings: [] } }), null);
  eq([F.safeUrl('javascript:alert(1)'), F.safeUrl('https://a.example/x')], [null, 'https://a.example/x']);
});
test('a map position stays inside the map', () => {
  eq(F.project(90, -180, 360, 180), [0, 0]); eq(F.project(0, 0, 360, 180), [180, 90]);
});
test('news text keeps no markup, even when tags are broken or nested', () => {
  const got = F.readNews({ news: [{ story: 'A <b>bold</b> <!-- note --> <<script>script x <!<!-- -->-- y <script' }, { story: '2 &lt; 3' }] });
  assert.ok(!got[0].includes('<'), got[0]);
  assert.equal(got[1], '2 < 3');
});
