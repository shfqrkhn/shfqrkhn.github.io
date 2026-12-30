/* Around-me feeds: addresses and answer readers for the Nearby, Country, World and Skies views. No page access here. */
(function (root) {
  'use strict';
  const HOSTS = ['nominatim.openstreetmap.org', 'overpass-api.de', 'en.wikipedia.org', 'query.wikidata.org', 'date.nager.at', 'api.frankfurter.dev', 'earthquake.usgs.gov', 'eonet.gsfc.nasa.gov',
    'services.swpc.noaa.gov', 'll.thespacedevs.com', 'api.wikimedia.org', 'api.wheretheiss.at'];
  const c = v => String(Math.round(v * 100) / 100);                          // about 1 km
  const enc = encodeURIComponent, two = s => (/^[A-Z]{2}$/.test(String(s)) ? String(s) : null);
  const sparql = q => 'https://query.wikidata.org/sparql?format=json&query=' + enc(q);
  const AMENITIES = [['hospital', 'Hospitals', 'Hospital'], ['police', 'Police', 'Police'], ['fire_station', 'Fire stations', 'Fire station'], ['pharmacy', 'Pharmacies', 'Pharmacy'],
    ['library', 'Libraries', 'Library'], ['drinking_water', 'Drinking water', 'Drinking water'], ['toilets', 'Toilets', 'Toilet']];

  const urls = {
    reverse: p => 'https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=14&accept-language=en&lat=' + c(p.lat) + '&lon=' + c(p.lon),
    essentials: p => 'https://overpass-api.de/api/interpreter?data=' + enc('[out:json][timeout:20];nwr(around:3000,' + c(p.lat) + ',' + c(p.lon) + ')[amenity~"^(' + AMENITIES.map(a => a[0]).join('|') + ')$"];out center 300;'),
    wiki: p => 'https://en.wikipedia.org/w/api.php?action=query&list=geosearch&gsradius=5000&gslimit=12&format=json&origin=*&gscoord=' + c(p.lat) + '%7C' + c(p.lon),
    airport: p => sparql('SELECT ?iata ?l ?d WHERE{SERVICE wikibase:around{?a wdt:P625 ?w.bd:serviceParam wikibase:center "Point(' + c(p.lon) + ' ' + c(p.lat) + ')"^^geo:wktLiteral;wikibase:radius "150";wikibase:distance ?d.}' +
      '?a wdt:P238 ?iata;wdt:P31/wdt:P279* wd:Q1248784;rdfs:label ?l;wikibase:sitelinks ?s.FILTER(lang(?l)="en")FILTER NOT EXISTS{?a wdt:P576|wdt:P3999 ?gone}}ORDER BY (?d/(?s*?s+1)) LIMIT 1'),
    country: cc => two(cc) && sparql('SELECT ?cap ?code ?pop WHERE{?c wdt:P297 "' + cc + '".OPTIONAL{?c wdt:P36 ?k.?k rdfs:label ?cap.FILTER(lang(?cap)="en")}OPTIONAL{?c wdt:P38 ?u.?u wdt:P498 ?code}OPTIONAL{?c wdt:P1082 ?pop}}LIMIT 1'),
    holidays: cc => two(cc) && 'https://date.nager.at/api/v3/NextPublicHolidays/' + cc,
    rate: code => (/^[A-Z]{3}$/.test(code) ? 'https://api.frankfurter.dev/v1/latest?base=USD&symbols=' + code : null),
    quakes: () => 'https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson',
    events: () => 'https://eonet.gsfc.nasa.gov/api/v3/events?status=open&days=14&limit=100',
    kp: () => 'https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json',
    launches: () => 'https://ll.thespacedevs.com/2.3.0/launches/upcoming/?limit=5&mode=list',
    news: date => 'https://api.wikimedia.org/feed/v1/wikipedia/en/featured/' + String(date).replace(/-/g, '/'),
    station: () => 'https://api.wheretheiss.at/v1/satellites/25544'
  };

  const list = v => (Array.isArray(v) ? v : []);
  const num = v => (typeof v === 'number' && Number.isFinite(v) ? v : null);
  const safeUrl = u => (/^https:\/\/[^\s"'<>]+$/.test(String(u)) ? String(u) : null);
  const text = v => (typeof v === 'string' ? v.replace(/[\p{Cc}\p{Cf}]/gu, ' ').trim().slice(0, 300) : '');
  function km(a, b) {
    const r = Math.PI / 180, x = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
    return 12742 * Math.asin(Math.min(1, Math.sqrt(x)));
  }
  const project = (lat, lon, w, h) => [(lon + 180) / 360 * w, (90 - lat) / 180 * h];

  function readReverse(j) {
    const a = (j && j.address) || {}, first = (...keys) => text(keys.map(k => a[k]).find(Boolean));
    const ladder = [['Neighbourhood', first('neighbourhood', 'quarter', 'suburb', 'hamlet')], ['Town', first('city', 'town', 'village', 'municipality')],
      ['County or region', first('county')], ['Province or state', first('state', 'province', 'region')], ['Country', first('country')]].filter(x => x[1]);
    return { ladder, cc: two(String(a.country_code || '').toUpperCase()) };
  }
  function readEssentials(j, p) {
    const found = list(j && j.elements).map(e => {
      const at = e.center || e, tags = e.tags || {};
      if (num(at.lat) === null || num(at.lon) === null || !/^(node|way|relation)$/.test(e.type) || !Number.isInteger(e.id)) return null;
      return { amenity: tags.amenity, name: text(tags.name), km: km(p, at), url: 'https://www.openstreetmap.org/' + e.type + '/' + e.id };
    }).filter(Boolean).sort((a, b) => a.km - b.km);
    return AMENITIES.map(([key, label, one]) => ({ label, list: found.filter(x => x.amenity === key).slice(0, 3).map(x => ({ name: x.name || one, km: x.km, url: x.url })) })).filter(g => g.list.length);
  }
  const readWiki = j => list(j && j.query && j.query.geosearch).filter(x => Number.isInteger(x.pageid) && num(x.dist) !== null).map(x => ({ name: text(x.title), km: x.dist / 1000, url: 'https://en.wikipedia.org/?curid=' + x.pageid }));

  // Only countries whose numbers were checked against an official or government-funded page (2026-12).
  const ALL = 'Police, ambulance, fire', EU = ['European Commission: 112', 'https://digital-strategy.ec.europa.eu/en/policies/112'];
  const EMERGENCY = {
    AU: [[['000', ALL], ['112', 'Also from a mobile phone']], [['Healthdirect Australia (government funded)', 'https://www.healthdirect.gov.au/calling-triple-zero']]],
    CA: [[['911', ALL]], [['Parks Canada (mountain safety)', 'https://parks.canada.ca/pn-np/mtn/securiteenmontagne-mountainsafety/contact']]],
    FR: [[['112', ALL]], [EU]],
    DE: [[['110', 'Police'], ['112', 'Ambulance, fire']], [['Berlin police', 'https://www.berlin.de/en/tourism/travel-information/1749512-2862820-police.en.html'], ['Federal health portal', 'https://gesund.bund.de/en/emergency-numbers']]],
    IT: [[['112', ALL]], [EU]],
    JP: [[['110', 'Police'], ['119', 'Ambulance, fire']], [['National Police Agency', 'https://www.npa.go.jp/english/bureau/traffic/document/r8_followtherules_en01.pdf'], ['Fire and Disaster Management Agency', 'https://www.fdma.go.jp/publication/portal/items/portal001_pamphiet_english.pdf']]],
    MX: [[['911', ALL]], [['Government of Mexico', 'https://www.gob.mx/911/articulos/numero-unico-de-emergencias-9-1-1']]],
    NZ: [[['111', ALL]], [['New Zealand Police', 'https://www.police.govt.nz/call-111']]],
    PT: [[['112', ALL]], [EU]],
    ES: [[['112', ALL]], [EU]],
    GB: [[['999', ALL + ', coastguard'], ['112', 'Works the same way']], [['GOV.UK', 'https://www.gov.uk/guidance/999-and-112-the-uks-national-emergency-numbers']]],
    US: [[['911', ALL]], [['Federal Communications Commission', 'https://www.fcc.gov/general/9-1-1-and-e9-1-1-services']]]
  };
  function emergency(cc) {
    const k = String(cc || '').toUpperCase();
    return Object.prototype.hasOwnProperty.call(EMERGENCY, k) ? { numbers: EMERGENCY[k][0], sources: EMERGENCY[k][1] } : null;
  }

  function readCountry(j) {
    const b = list(j && j.results && j.results.bindings)[0] || {}, v = k => (b[k] ? b[k].value : '');
    return { capital: text(v('cap')), currency: /^[A-Z]{3}$/.test(v('code')) ? v('code') : '', people: Number(v('pop')) || null };
  }
  const readHolidays = (j, today, region) => list(j).filter(h => h && /^\d{4}-\d\d-\d\d$/.test(h.date) && h.date >= today && (h.global !== false || list(h.counties).includes(region))).slice(0, 5).map(h => ({ date: h.date, name: text(h.name) }));
  function readRate(j, code) { const r = num(j && j.rates && j.rates[code]); return r === null ? null : { rate: r, date: text(j.date) }; }
  const readQuakes = (j, p) => list(j && j.features).map(f => {
    const q = f.properties || {}, at = (f.geometry && f.geometry.coordinates) || [];
    return num(q.mag) === null || num(at[0]) === null || num(at[1]) === null ? null : { mag: q.mag, where: text(q.place), time: num(q.time), url: safeUrl(q.url), lat: at[1], lon: at[0], km: km(p, { lat: at[1], lon: at[0] }) };
  }).filter(Boolean).sort((a, b) => b.mag - a.mag);
  const readEvents = (j, p) => list(j && j.events).map(e => {
    const g = list(e.geometry).filter(x => Array.isArray(x.coordinates) && num(x.coordinates[0]) !== null && num(x.coordinates[1]) !== null).pop();
    if (!g) return null;
    const at = { lon: g.coordinates[0], lat: g.coordinates[1] };
    return { name: text(e.title), kind: text(e.categories && e.categories[0] && e.categories[0].title), url: safeUrl(e.link), lat: at.lat, lon: at.lon, km: km(p, at) };
  }).filter(Boolean).sort((a, b) => a.km - b.km);
  function readKp(j) { const last = list(j).filter(x => x && num(x.Kp) !== null).pop(); return last ? { kp: last.Kp, time: last.time_tag } : null; }
  const readLaunches = j => list(j && j.results).map(x => ({ name: text(x.name), when: Date.parse(x.net), status: text(x.status && x.status.abbrev) })).filter(x => x.name && x.when);
  const readStation = (j, p) => (j && num(j.latitude) !== null && num(j.longitude) !== null ? { lat: j.latitude, lon: j.longitude, km: km(p, { lat: j.latitude, lon: j.longitude }) } : null);
  // Repeat until nothing changes, so removing one tag cannot join two halves into another; then drop any '<' left over.
  const plain = s => {
    let text = String(s), before;
    do { before = text; text = text.replace(/<!--[\s\S]*?-->|<[^>]*>/g, ''); } while (text !== before);
    return text.replace(/</g, '').replace(/&(amp|lt|gt|quot|#039|nbsp);/g, (m, k) => ({ amp: '&', lt: '<', gt: '>', quot: '"', '#039': "'", nbsp: ' ' })[k]);
  };
  const readNews = j => list(j && j.news).map(x => text(plain(x.story || ''))).filter(Boolean).slice(0, 6);
  function readAirport(j) {
    const b = list(j && j.results && j.results.bindings)[0];
    return b && b.iata && /^[A-Z]{3}$/.test(b.iata.value) ? { iata: b.iata.value, name: text(b.l && b.l.value), km: Number(b.d && b.d.value) || 0 } : null;
  }

  const api = { HOSTS, urls, km, project, safeUrl, readReverse, readEssentials, readWiki, emergency, readCountry, readHolidays, readRate, readQuakes, readEvents, readKp, readLaunches, readStation, readNews, readAirport };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.DDFeeds = api;
})(this);
