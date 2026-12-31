/* The Nearby, Country, World and Skies views. A view asks its services only when it is open. Service text goes in as text nodes. */
(function () {
  'use strict';
  const F = window.DDFeeds, A = window.DDApi, $ = id => document.getElementById(id), HOUR = 3600e3;
  const VIEWS = ['weather', 'nearby', 'country', 'world', 'skies'], PEEPER = 'https://shfqrkhn.github.io/apps/planepeeper-flight-map/';
  const mk = (referrer, limit) => A.client({ timeout: limit, fetch: (u, o) => fetch(u, Object.assign({}, o, { referrerPolicy: referrer })) });
  const quiet = mk('no-referrer', 25000), named = mk('origin', 15000);      // OpenStreetMap's search asks callers to say which site they are
  const WHY = { offline: 'No connection.', slow: 'No answer in time.', busy: 'The service is busy. Try again in a minute.', server: 'The service had a problem.', bad: 'The answer could not be read.' };
  let view = 'weather', place = null, miles = false, demo = false;
  const kept = {};                                                          // this visit only: address -> answer

  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const k in attrs || {}) if (attrs[k] !== null && attrs[k] !== undefined && attrs[k] !== false) e.setAttribute(k, attrs[k]);
    e.append(...kids.filter(k => k !== null && k !== undefined && k !== false)); return e;
  }
  const link = (href, text) => (F.safeUrl(href) ? h('a', { href, target: '_blank', rel: 'noopener noreferrer' }, text) : text);
  const far = v => { const x = miles ? v * 0.621371 : v; return (x < 10 ? x.toFixed(1) : Math.round(x).toLocaleString('en')) + (miles ? ' mi' : ' km'); };
  const day = t => new Intl.DateTimeFormat('en', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(t);
  const rows = items => h('ul', { class: 'feed' }, ...items.map(i => h('li', null, ...i)));
  const none = text => h('p', { class: 'mut' }, text);

  async function get(client, url, ttl) {
    const c = kept[url];
    if (c && Date.now() - c.at < ttl) return c.body;
    const body = await client.get(url);
    kept[url] = { at: Date.now(), body };
    return body;
  }
  // One card: says it is loading, then shows the answer or why not. A late answer for a place no longer shown is dropped.
  async function card(id, job) {
    const box = $(id), mine = box.dataset.turn = String(Number(box.dataset.turn || 0) + 1);
    box.replaceChildren(none('Loading…'));
    let out;
    try { out = [].concat(await job()).filter(Boolean); } catch (e) {
      const b = h('button', { type: 'button', class: 'btn' }, 'Retry'); b.addEventListener('click', () => card(id, job));
      out = [h('p', { class: 'msg' }, h('span', null, WHY[e.kind] || WHY.bad), b)];
    }
    if (box.dataset.turn === mine) box.replaceChildren(...out);
  }

  const load = {
    nearby() {
      const p = place;
      card('nb-where', async () => {
        const r = F.readReverse(await get(named, F.urls.reverse(p), 24 * HOUR));
        return r.ladder.length ? rows(r.ladder.map(x => [h('small', null, x[0] + ' '), x[1]])) : none('No address name found for this spot.');
      });
      card('nb-need', async () => {
        const groups = F.readEssentials(await get(quiet, F.urls.essentials(p), 24 * HOUR), p);
        return groups.length ? groups.map(g => h('div', null, h('h3', null, g.label), rows(g.list.map(x => [link(x.url, x.name), ' ' + far(x.km)])))) : none('OpenStreetMap lists none of these within 3 km.');
      });
      card('nb-wiki', async () => {
        const got = F.readWiki(await get(quiet, F.urls.wiki(p), 24 * HOUR));
        return got.length ? rows(got.map(x => [link(x.url, x.name), ' ' + far(x.km)])) : none('No encyclopedia places within 5 km.');
      });
    },
    async country() {
      const p = place; let cc = p.cc, region = null;
      $('co-sos').replaceChildren(none('Finding the country…'));
      if (!cc) { try { cc = F.readReverse(await get(named, F.urls.reverse(p), 24 * HOUR)).cc; } catch (e) { cc = null; } }
      if (p !== place) return;
      const sos = F.emergency(cc), name = cc ? new Intl.DisplayNames(['en'], { type: 'region' }).of(cc) : '';
      $('co-h').textContent = name || 'Country';
      $('co-sos').replaceChildren(...(sos ? [rows(sos.numbers.map(n => [h('a', { href: 'tel:' + n[0], class: 'sos' }, n[0]), ' ' + n[1]])), h('p', { class: 'mut' }, 'Checked 2026-12 against: ', ...sos.sources.flatMap((s, i) => [i ? ', ' : '', link(s[1], s[0])]))] : [none('No checked emergency numbers for this country. 112 works from many mobile phones; confirm locally.')]));
      $('co-links').replaceChildren(rows([[link('https://travel.gc.ca/travelling/advisories', 'Travel advice (Government of Canada)')], [link('https://news.google.com/search?q=' + encodeURIComponent(p.name + (name ? ' ' + name : '')), 'News search for ' + p.name)]]));
      if (!cc) { for (const id of ['co-facts', 'co-days']) card(id, async () => none('The country of this place is not known.')); return; }
      card('co-facts', async () => {
        const c = F.readCountry(await get(quiet, F.urls.country(cc), 24 * HOUR));
        const out = [[h('small', null, 'Capital '), c.capital || 'not listed'], c.people ? [h('small', null, 'People '), c.people.toLocaleString('en')] : null, c.currency ? [h('small', null, 'Money '), c.currency] : null].filter(Boolean);
        if (c.currency && c.currency !== 'USD') {
          try { const r = F.readRate(await get(quiet, F.urls.rate(c.currency), 6 * HOUR), c.currency); if (r) out.push([h('small', null, '1 US dollar '), r.rate.toLocaleString('en', { maximumFractionDigits: 4 }) + ' ' + c.currency + ' (European Central Bank, ' + r.date + ')']); } catch (e) { /* not every currency has a rate */ }
        }
        return rows(out);
      });
      card('co-days', async () => {
        try { const r = F.readReverse(await get(named, F.urls.reverse(p), 24 * HOUR)); const x = kept[F.urls.reverse(p)].body.address || {}; region = r.cc === cc ? x['ISO3166-2-lvl4'] || null : null; } catch (e) { /* national holidays still show */ }
        const got = F.readHolidays(await get(quiet, F.urls.holidays(cc), 24 * HOUR), new Date().toLocaleDateString('en-CA'), region);
        return got.length ? rows(got.map(x => [x.date + ' ', x.name])) : none('No holiday list for this country.');
      });
    },
    world() {
      const p = place || { lat: 0, lon: 0 }, dist = x => (place ? ', ' + far(x.km) + ' away' : ''), dots = { quake: [], event: [] };
      const map = () => drawMap(dots);
      map();
      card('wo-quakes', async () => {
        const got = F.readQuakes(await get(quiet, F.urls.quakes(), HOUR / 4), p); dots.quake = got; map();
        return got.length ? rows(got.slice(0, 6).map(x => [h('b', null, 'M' + x.mag.toFixed(1) + ' '), link(x.url, x.where), dist(x)])) : none('None of magnitude 4.5 or more in the past day.');
      });
      card('wo-events', async () => {
        const got = F.readEvents(await get(quiet, F.urls.events(), HOUR), p); dots.event = got; map();
        return got.length ? rows(got.slice(0, 8).map(x => [h('small', null, x.kind + ' '), link(x.url, x.name), dist(x)])) : none('No open events reported.');
      });
      card('wo-sky', async () => {
        const k = F.readKp(await get(quiet, F.urls.kp(), HOUR));
        return k ? h('p', null, 'Planetary K index ' + k.kp.toFixed(1) + ' of 9. ' + (k.kp >= 5 ? 'Geomagnetic storm: northern or southern lights may reach further than usual.' : 'No geomagnetic storm.')) : none('No space weather reading.');
      });
      card('wo-launch', async () => {
        const got = F.readLaunches(await get(quiet, F.urls.launches(), HOUR));
        return got.length ? rows(got.map(x => [day(x.when) + ' ', x.name, ' (' + x.status + ')'])) : none('No upcoming launches listed.');
      });
      card('wo-news', async () => {
        const got = F.readNews(await get(quiet, F.urls.news(new Date().toISOString().slice(0, 10)), HOUR));
        return got.length ? rows(got.map(x => [x])) : none('Today’s news list is not out yet.');
      });
    },
    skies() {
      const p = place;
      card('sk-air', async () => {
        const a = F.readAirport(await get(quiet, F.urls.airport(p), 24 * HOUR));
        if (!a) return none('No airport with a code within 150 km.');
        const open = h('button', { type: 'button', class: 'btn main' }, 'Show live flights');
        open.addEventListener('click', () => { open.remove(); $('sk-map').replaceChildren(h('iframe', { src: PEEPER + '?city=' + a.iata, title: 'PlanePeeper live flight map near ' + a.name, class: 'peeper', loading: 'lazy' })); });
        return [h('p', null, 'Main airport for this area: ' + a.name + ' (' + a.iata + '), ' + far(a.km) + '.'), h('p', { class: 'row' }, open, link(PEEPER + '?city=' + a.iata, 'Open PlanePeeper full screen'))];
      });
      card('sk-iss', async () => {
        const s = F.readStation(await get(quiet, F.urls.station(), 30e3), p);
        return s ? h('p', null, 'The International Space Station is over ' + Math.abs(s.lat).toFixed(0) + '° ' + (s.lat >= 0 ? 'N' : 'S') + ', ' + Math.abs(s.lon).toFixed(0) + '° ' + (s.lon >= 0 ? 'E' : 'W') + ', ' + far(s.km) + ' from here along the ground.') : none('No station position.');
      });
    }
  };

  const NS = 'http://www.w3.org/2000/svg';
  const svg = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  function drawMap(dots) {
    const W = 360, H = 180, g = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'World map with a dot for each earthquake and natural event listed below, and a ring for your place.' });
    const at = (lat, lon) => F.project(lat, lon, W, H).map(v => Math.round(v * 10) / 10);
    for (const ring of window.DDLand) {
      let d = '';
      for (let i = 0; i < ring.length; i += 2) d += (i ? 'L' : 'M') + at(ring[i + 1], ring[i]).join(' ');
      g.append(svg('path', { class: 'land', d: d + 'Z' }));
    }
    for (const q of dots.event) { const [cx, cy] = at(q.lat, q.lon); g.append(svg('circle', { class: 'dot event', cx, cy, r: 2 })); }
    for (const q of dots.quake) { const [cx, cy] = at(q.lat, q.lon); g.append(svg('circle', { class: 'dot quake', cx, cy, r: Math.max(1.5, q.mag - 3) })); }
    if (place) { const [cx, cy] = at(place.lat, place.lon); g.append(svg('circle', { class: 'me', cx, cy, r: 4 })); }
    $('wo-map').replaceChildren(g);
  }

  let shown = '';
  function open(force) {
    for (const v of VIEWS) { $('view-' + v).hidden = v !== view; const tab = $('tab-' + v); if (v === view) tab.setAttribute('aria-current', 'page'); else tab.removeAttribute('aria-current'); }
    if (view === 'weather') return;
    const need = view !== 'world' && (!place || demo), body = $('view-' + view);
    const note = body.querySelector('.need'); if (note) { note.hidden = !need; note.textContent = demo ? 'This view is off in the demo.' : 'Pick a place on the Weather view first.'; }
    for (const c of body.querySelectorAll('.card')) c.hidden = need;
    if (demo || need) return;
    const key = view + (place ? place.lat + ',' + place.lon : '');
    if (key === shown && !force) return;
    shown = key; load[view]();
  }
  function hashView() { const v = location.hash.slice(1); view = VIEWS.includes(v) ? v : 'weather'; open(false); }
  for (const v of VIEWS) $('tab-' + v).addEventListener('click', () => { view = v; history.replaceState(history.state, '', v === 'weather' ? location.pathname + location.search : '#' + v); open(false); });
  window.addEventListener('hashchange', hashView);
  window.DDAround = {                                                       // the weather screen says which place is shown, each time it draws
    set(p, units, isDemo) {
      const moved = !p !== !place || (p && place && (p.lat !== place.lat || p.lon !== place.lon)) || isDemo !== demo || (units === 'f') !== miles;
      place = p; miles = units === 'f'; demo = isDemo;
      if (moved) { shown = ''; open(false); }
    }
  };
  hashView();
})();
