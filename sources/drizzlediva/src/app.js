/* DrizzleDiva screen. All service text goes in as text nodes, never as markup. */
(function () {
  'use strict';
  const L = window.DDLogic, A = window.DDApi, D = window.OmnevumDemo, APP = 'drizzlediva-weather', KEY = 'omn.apps.drizzlediva-weather.v1';
  const MIN = 60e3, FRESH = { fc: 15 * MIN, en: 60 * MIN, mo: 60 * MIN, al: 10 * MIN, air: 60 * MIN, pv: 60 * MIN }, LINKS = { ca: 'https://weather.gc.ca/index_e.html', us: 'https://www.weather.gov/alerts', de: 'https://www.dwd.de/EN/weather/warnings/warnings_node.html', no: 'https://www.yr.no/en/weather-warnings', hk: 'https://www.hko.gov.hk/en/', world: 'https://severeweather.wmo.int/' };
  const $ = id => document.getElementById(id), now = () => Date.now(), has = v => v !== null && v !== undefined;
  let demo = false, client = A.client({ fetch: (u, o) => fetch(u, o) }), blocked = false, memory = null, state = null, hot = {}, trouble = {}, busy = 0, undo = null, want = '';

  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const k in attrs || {}) { const v = attrs[k]; if (k === 'on') e.addEventListener('click', v); else if (v === true) e.setAttribute(k, ''); else if (v !== false && has(v)) e.setAttribute(k, v); }
    e.append(...kids.filter(has)); return e;
  }
  const link = (href, text) => h('a', { href, target: '_blank', rel: 'noopener noreferrer' }, text);
  const show = (e, on) => { e.hidden = !on; };
  const put = (e, ...kids) => e.replaceChildren(...kids.filter(has));
  function calm(e, ...kids) {                                              // the page redraws every minute: leave equal content alone, so focus stays and screen readers stay quiet
    const t = e.cloneNode(false); t.append(...kids.filter(has)); t.normalize(); const o = e.cloneNode(true); o.normalize();
    if (!t.isEqualNode(o)) put(e, ...t.childNodes);
  }
  function say(e, text, action, run) {
    calm(e, ...(text ? [h('span', null, text), action ? h('button', { type: 'button', class: 'btn' }, action) : null] : []));
    const b = e.querySelector('button'); if (b) b.onclick = run; show(e, !!text);
  }

  /* ---- saved state: every change re-reads what is stored, applies only itself, and treats a missing key as empty ---- */
  const key = () => (demo && D ? D.storageKey(APP, KEY) : KEY);
  const first = () => L.firstUnits(navigator.language);
  function load() {
    if (blocked) return JSON.parse(memory);
    try { return L.readState(localStorage.getItem(key()), first()); } catch (e) { blocked = true; memory = memory || JSON.stringify(L.readState(null, first())); return JSON.parse(memory); }
  }
  function store(s) {
    const text = JSON.stringify(s);
    if (!blocked) {
      try { localStorage.setItem(key(), text); return; } catch (e) { /* full: forecasts go first, places last */ }
      try { localStorage.setItem(key(), JSON.stringify(Object.assign({}, s, { cache: {} }))); return; } catch (e) { blocked = true; }
    }
    memory = text;
  }
  function change(fn) { const s = load(); if (fn(s) !== false) store(s); const mine = state && state.activeId; state = s; if (mine && s.places.some(p => p.id === mine)) state.activeId = mine; return s; }
  const place = () => state.places.find(p => p.id === state.activeId) || null;
  const isMap = x => !!x && typeof x === 'object' && !Array.isArray(x);
  function data(id) {                                                      // this visit's copy, seeded from storage; an unreadable copy is dropped
    if (!hot[id]) {
      const c = state.cache[id], d = hot[id] = { al: {}, hi: {} };
      if (isMap(c)) {
        if (isMap(c.fc) && isMap(c.fc.d) && Array.isArray(c.fc.d.hours) && Array.isArray(c.fc.d.days) && isMap(c.fc.d.current)) d.fc = c.fc;
        if (isMap(c.en) && isMap(c.en.d) && Array.isArray(c.en.d.days) && Array.isArray(c.en.d.runs)) d.en = c.en;
        if (isMap(c.mo) && isMap(c.mo.d) && isMap(c.mo.d.days)) d.mo = c.mo;
        if (isMap(c.air) && isMap(c.air.d)) d.air = c.air;
        if (isMap(c.pv) && isMap(c.pv.d)) d.pv = c.pv;
        if (isMap(c.hi)) for (const y in c.hi) if (isMap(c.hi[y]) && isMap(c.hi[y].v)) d.hi[y] = c.hi[y];
        if (isMap(c.al)) for (const s of ['ca', 'us', 'de', 'no']) if (isMap(c.al[s]) && Array.isArray(c.al[s].list)) d.al[s] = c.al[s];
      }
    }
    return hot[id];
  }
  const spot = p => p.lat + ',' + p.lon;                                   // "My location" keeps its id when it moves
  function keep(p) { change(s => { if (!s.places.some(q => q.id === p.id && spot(q) === spot(p))) return false; s.cache[p.id] = data(p.id); }); }

  function note(p, d) {                                                    // the first forecast seen for each day is logged for the CSV file
    const day = d.fc.d.days.find(x => x.date === today(p, d)); if (!day) return;
    change(s => { if (!s.places.some(q => q.id === p.id && spot(q) === spot(p))) return false; const rows = s.log[p.id] || [], next = L.logDay(rows, day); if (next === rows) return false; s.log[p.id] = next; });
  }
  async function getAir(p, hand) {
    const d = data(p.id); if (!due(p, 'air', stale(d.air, FRESH.air), hand)) return;
    let near = null;                                                       // in Canada (or a phone location in a Canadian time zone) the station measurement first, else the model
    if (L.services(p).includes('ca') && L.covered(p, 0)) { try { near = L.readAqhi(await client.get(A.urls.aqhi(p)), p, now()); } catch (e) { /* the model answers instead */ } }
    if (near) { d.air = { taken: now(), d: near }; keep(p); if (state.activeId === p.id) render(); return; }
    await part(p, 'air', [[A.urls.air(p)]], j => { d.air = { taken: now(), d: L.readAirModel(j) }; });
  }
  const getPrevious = (p, hand) => { const d = data(p.id); return due(p, 'pv', stale(d.pv, FRESH.pv), hand) ? part(p, 'pv', [[A.urls.previous(p)]], j => { d.pv = { taken: now(), d: L.readPrevious(j) }; }) : null; };

  /* ---- fetching: each answer is filed under the place it was asked for, so a late one cannot show elsewhere ---- */
  const stale = (x, max) => !x || now() - x.taken >= max || x.taken > now() + MIN;
  const today = (p, d) => L.zoned(now(), (d.fc && d.fc.d.tz) || p.tz || Intl.DateTimeFormat().resolvedOptions().timeZone).date;
  const ensOk = d => d.en && !L.old(d.en.taken, now()) && d.en.d.days.some(x => x.runs >= 20 && x.centres >= 2);
  const slot = (id, what) => id + '|' + what;
  async function part(p, what, urls, file) {                               // urls: [[url, tag]]
    const id = slot(p.id, what), mine = trouble[id] = { t: now(), wait: true };
    await Promise.all(urls.map(async ([url, tag]) => {
      try { file(await client.get(url), tag); } catch (e) { mine.kind = e.kind || 'bad'; }
      if (hot[p.id]) keep(p);
      if (state.activeId === p.id) render();
    }));
    mine.wait = false; if (!mine.kind) delete trouble[id];
    if (state.activeId === p.id) render();
  }
  function due(p, what, isStale, byHand) {                                 // after a failure, only a tap retries within five minutes
    const t = trouble[slot(p.id, what)];
    return isStale && !(t && (t.wait || (!byHand && t.kind && now() - t.t < 5 * MIN)));
  }
  const getModels = (p, hand) => { const d = data(p.id); return due(p, 'mo', stale(d.mo, FRESH.mo), hand) ? part(p, 'mo', [[A.urls.models(p)]], j => { d.mo = { taken: now(), d: L.readModels(j) }; }) : null; };
  function yearsNeeded(d, date) {
    return [1, 2, 3, 4, 5].map(n => +date.slice(0, 4) - n).filter(y => { const x = d.hi[y], c = L.pastDate(date, y); return !(x && x.from <= L.addDays(c, -3) && x.to >= L.addDays(c, 3)); });
  }
  async function refresh(byHand) {
    const p = place(); if (!p || demo) return;
    if (!byHand && document.visibilityState === 'hidden') return;
    const d = data(p.id); busy++; root.dataset.busy = String(busy); render();
    try {
      if (due(p, 'fc', stale(d.fc, byHand ? MIN : FRESH.fc), byHand)) await part(p, 'fc', [[A.urls.forecast(p)]], j => { d.fc = { taken: now(), d: L.readForecast(j) }; note(p, d); });
      const jobs = [];
      if (due(p, 'en', stale(d.en, FRESH.en), byHand)) jobs.push(part(p, 'en', [[A.urls.ensemble(p)]], j => { d.en = { taken: now(), d: L.readEnsemble(j) }; }));
      const here = Object.assign({}, p, { tz: (d.fc && d.fc.d.tz) || p.tz });
      jobs.push(getAir(here, byHand));
      const feeds = L.services(here).filter(s => due(p, 'al-' + s, stale(d.al[s], byHand ? MIN : FRESH.al), byHand));
      for (const s of feeds) jobs.push(part(p, 'al-' + s, [[A.urls.alerts(s, p), s]], j => { d.al[s] = { taken: now(), outside: !!j.outside, list: j.outside ? [] : L.readAlerts(s, j, p) }; }));
      await Promise.all(jobs);
      if (!ensOk(d)) await getModels(p, byHand);
      const date = today(p, d), need = yearsNeeded(d, date);
      if (due(p, 'hi', need.length > 0, byHand)) {
        for (const y in d.hi) if (+y < +date.slice(0, 4) - 5) delete d.hi[y];
        await part(p, 'hi', A.urls.history(p, date).filter(u => need.includes(u.year)).map(u => [u.url, u.year]), (j, y) => { const c = L.pastDate(date, y); d.hi[y] = { from: L.addDays(c, -3), to: L.addDays(c, 10), v: L.readHistory(j) }; });
      }
    } finally { busy--; root.dataset.busy = String(busy); render(); }
  }

  /* ---- drawing ---- */
  const root = document.documentElement, WHY = { offline: 'No connection.', slow: 'No answer in time.', busy: 'The service is busy. Try again in a minute.', server: 'The service had a problem.', bad: 'The answer could not be read.' };
  const CODES = { 0: 'Clear', 1: 'Mostly clear', 2: 'Partly cloudy', 3: 'Cloudy', 45: 'Fog', 48: 'Freezing fog', 51: 'Light drizzle', 53: 'Drizzle', 55: 'Heavy drizzle', 56: 'Freezing drizzle', 57: 'Freezing drizzle', 61: 'Light rain', 63: 'Rain', 65: 'Heavy rain', 66: 'Freezing rain', 67: 'Freezing rain', 71: 'Light snow', 73: 'Snow', 75: 'Heavy snow', 77: 'Snow grains', 80: 'Light showers', 81: 'Showers', 82: 'Heavy showers', 85: 'Snow showers', 86: 'Heavy snow showers', 95: 'Thunderstorm', 96: 'Thunderstorm with hail', 99: 'Thunderstorm with hail' };
  const deg = v => L.temp(v, state.units) + (has(v) ? '\u00b0' : '');
  const clockAt = (t, tz) => { const z = L.zoned(t, tz); return L.clock(z.h, z.m, state.units); };
  const dayName = (date, style) => new Intl.DateTimeFormat('en', { weekday: style || 'short', timeZone: 'UTC' }).format(new Date(date + 'T12:00Z'));
  const total = a => a.reduce((s, v) => s + (v || 0), 0);
  const fault = (p, what) => { const t = trouble[slot(p.id, what)]; return t && !t.wait && t.kind ? WHY[t.kind] : null; };
  const again = () => refresh(true);

  function render() {
    const focus = document.activeElement && document.activeElement.closest('[data-k]'), k = focus && focus.dataset.k;
    draw();
    if (k && !document.contains(focus)) { const e = document.querySelector('[data-k="' + CSS.escape(k) + '"]'); if (e) e.focus({ preventScroll: true }); }
    if (want) { const e = $(want); if (e && !e.hidden) { e.scrollIntoView(); want = ''; } }
  }
  function draw() {
    const p = place(), d = p && data(p.id), t = now();
    window.DDAround.set(p, state.units, demo);
    show($('first'), !p); for (const id of ['today', 'hours', 'week', 'glimmer', 'gusty', 'years', 'play']) show($(id), !!p);
    drawPlay(p);
    say($('store-msg'), blocked ? 'This browser is not saving data, so your places last only for this visit.' : '');
    const f = $('finder'), want = p || $('places').open ? $('dialog-slot') : $('first-slot'); if (f.parentNode !== want) want.append(f);
    $('units-' + state.units).checked = true; $('warm-' + state.warmth).checked = true;
    show($('keep'), !!p && !demo && safariTab());
    drawPlaces(); if (!p) return;
    show($('flights'), !!p.iata); if (p.iata) $('flights').href = 'https://shfqrkhn.github.io/apps/planepeeper-flight-map/?city=' + p.iata;
    const usable = d.fc && !L.old(d.fc.taken, t), fc = usable ? d.fc.d : null, tz = (d.fc && d.fc.d.tz) || p.tz || Intl.DateTimeFormat().resolvedOptions().timeZone, en = ensOk(d) ? d.en.d : null, mo = d.mo && !L.old(d.mo.taken, t) ? d.mo.d : null, date = today(p, d);
    calm($('place'), demo ? 'Example: ' + p.name : p.name);
    const stamp = z => dayName(L.zoned(t, z).date) + ' ' + clockAt(t, z), there = stamp(tz) !== stamp(Intl.DateTimeFormat().resolvedOptions().timeZone) ? stamp(tz) + ' there. ' : '';
    $('age').textContent = d.fc ? there + L.age(t - d.fc.taken) : '';
    const bad = fault(p, 'fc'), wait = busy || document.visibilityState === 'hidden';
    say($('fc-msg'), usable ? (bad ? 'Could not refresh. ' + bad : '') : bad ? 'Needs a connection. ' + bad : wait ? 'Loading the forecast\u2026' : 'Needs a connection.', usable && !bad || !bad && wait ? null : 'Retry', again);
    drawAlerts(p, d, t, tz);
    calm($('golden'), L.goldenText(t, demo ? 45 : p.lat, demo ? -new Date(t).getTimezoneOffset() / 4 : p.lon, tz, state.units));   // the invented place takes its sun from this clock
    calm($('plant'), ...(fc ? [L.plantHint(fc, t, state.units)] : []));
    globe.draw(p, tz, t);
    drawToday(fc, en, d, t, date); drawHours(fc, en, t); drawWeek(p, fc, en, mo, d.pv && !L.old(d.pv.taken, t) ? d.pv.d : null, date); drawYears(p, d, fc, date); drawPast(p, date);
  }
  function drawToday(fc, en, d, t, date) {
    show($('copy'), !!fc);
    if (!fc) { for (const id of ['now', 'wear', 'ahead', 'usual', 'notes', 'air']) put($(id)); return; }
    const c = fc.current;
    calm($('now'), h('b', null, deg(c.temp)), 'feels like ' + deg(c.feels) + (CODES[c.code] ? ', ' + CODES[c.code].toLowerCase() : ''));
    const w = L.wear(fc, en, t, state.warmth, state.units);
    calm($('wear'), ...w.map(x => (x.text ? h('p', { class: w.length > 1 ? 'two' : null }, x.label ? h('small', null, x.label) : null, x.text + '.') : h('p', { class: 'none' }, (x.label ? x.label + ': ' : '') + 'No clothing advice, because the forecast has a gap.'))),
      ...w.filter(x => x.thunder).map(x => h('p', { class: 'thunder' }, 'Thunder Tattle: ' + (x.label && !/^From /.test(x.label) ? x.label + ': ' : '') + x.thunder)));
    calm($('ahead'), ...[L.wetSoon(fc, t, state.units), L.soon(fc, en, t, state.warmth, state.units), L.frost(fc, t, state.units)].filter(Boolean).map(x => h('p', null, x)));
    const p = place(), air = d.air && !L.old(d.air.taken, t) ? d.air.d : null, cc = L.airCountry(p, fc.tz, d.al);
    $('air').textContent = (air && L.airText(air, cc)) || '';
    const same = fc.days[0] && fc.days[0].date === date;
    $('usual').textContent = (same && L.compare(fc.feelsHigh, usualOf(d, date).mean, state.units)) || '';
    if ($('usual').textContent) $('usual').textContent += '.';
    calm($('notes'), ...L.safety(fc, t, state.units).flatMap(s => s.notes.map(n => h('li', null, (s.label ? s.label + ': ' : '') + n.text))));
  }
  const usualOf = (d, date) => L.usual(Object.assign({}, ...Object.values(d.hi).map(x => x.v)), date);

  function drawAlerts(p, d, t, tz) {
    const box = $('alerts'), open = new Set([...box.querySelectorAll('details[open]')].map(e => e.dataset.id)), asked = L.services(Object.assign({}, p, { tz })), out = [];
    const nowhere = () => [h('p', null, 'Warnings here cover Canada, the US, Germany, Norway and Hong Kong only. ', link(LINKS.world, 'Warnings elsewhere'))];
    if (!asked.length) return calm(box, ...nowhere());
    const got = asked.filter(s => d.al[s]), zone = tz || 'UTC', failed = asked.filter(s => fault(p, 'al-' + s)), live = L.live(got.flatMap(s => d.al[s].list), t), at = s => clockAt(d.al[s].taken, zone);
    for (const a of live) {
      const end = has(a.end) ? a.end : a.expires;
      out.push(h('details', { 'data-id': a.id, class: a.colour, open: open.has(a.id) }, h('summary', { 'data-k': 'al' + a.id }, a.colour ? h('span', { class: 'lvl' }, a.colour[0].toUpperCase() + a.colour.slice(1)) : null, h('span', null, a.name), has(end) ? h('small', null, (has(a.start) && a.start > t ? 'from ' + L.until(a.start, t, zone, state.units) + ' ' : '') + 'until ' + L.until(end, t, zone, state.units)) : null),
        h('div', { class: 'body' }, h('p', null, a.area), h('p', { class: 'txt' }, a.text), h('p', { class: 'mut' }, (a.country === 'ca' ? 'Data Source: ' : 'Issued by ') + a.agency + '. ', link(LINKS[a.country], 'Official warnings')))));
    }
    if (live.length) {
      const src = [...new Set(live.map(a => a.country))];
      out.push(h('p', null, src.map(s => 'Checked ' + at(s)).filter((x, i, l) => l.indexOf(x) === i).join(', ') + (live.some(a => a.mayChange) ? '; may have changed since.' : '.')));
    }
    if (failed.length) out.push(h('div', { class: 'msg' }, h('span', null, 'Could not check warnings. ', link(LINKS[failed[0]], 'Official warnings')), h('button', { type: 'button', class: 'btn', 'data-k': 'al-retry', on: again }, 'Retry')));
    else if (got.length < asked.length || (!live.length && got.some(s => stale(d.al[s], FRESH.al) && L.old(d.al[s].taken, t)))) out.push(h('p', null, 'Checking official warnings\u2026'));
    else if (!live.length) {
      if (d.al.de && d.al.de.outside && asked.includes('de')) return calm(box, h('p', null, 'Could not check German warnings for this spot. ', link(LINKS.de, 'Official warnings')));
      if (!L.covered(Object.assign({}, p, { tz }), d.al.ca ? d.al.ca.list.length : 0, d.al.us && !d.al.us.outside ? 'ok' : 'out')) return calm(box, ...nowhere());
      out.push(h('p', null, 'No official warnings here. Checked ' + at(got[0]) + '.'));
    }
    calm(box, ...out);
  }

  const NS = 'http://www.w3.org/2000/svg';
  function s(tag, attrs, text) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text) e.textContent = text; return e; }
  function drawHours(fc, en, t) {
    show($('hours'), !!fc); if (!fc) return;
    const from = L.floorHour(t, fc.tz), w = { from, to: from + 24 * L.HOUR }, pts = fc.hours.filter(x => x.t >= w.from && x.t <= w.to && has(x.feels)), span = L.spans(fc.hours, w);
    const rain = total(span.map(x => x.rain)), snow = total(span.map(x => x.snow)), air = pts.map(x => x.temp).filter(has), what = L.kind(rain, snow, air.length ? Math.min(...air) : null), part = L.share(en, w.from, w.to), how = L.amount(rain, snow, state.units), known = span.some(x => has(x.rain)) && span.some(x => has(x.snow)), plain = how ? 'Main forecast: ' + how + '.' : known ? '' : 'The main forecast for rain or snow could not be checked.';
    $('share').textContent = has(part) ? L.shareText(what, part) + '.' + (plain ? ' ' + plain : '') : plain || 'No rain or snow in the main forecast.';
    if (pts.length < 2) { put($('chart')); $('hours-text').textContent = 'The hourly forecast has a gap.'; return; }
    const lo = pts.reduce((a, b) => (b.feels < a.feels ? b : a)), hi = pts.reduce((a, b) => (b.feels > a.feels ? b : a));
    const wet = span.filter(x => x.rain >= 0.1 || x.snow >= 0.1), runs = [];
    for (const x of wet) { const r = runs[runs.length - 1]; if (r && r[1] === x.t - L.HOUR) r[1] = x.t; else runs.push([x.t - L.HOUR, x.t]); }
    $('hours-text').textContent = 'Feels like ' + (deg(lo.feels) === deg(hi.feels) ? deg(lo.feels) + ' all day.' : deg(lo.feels) + ' at ' + clockAt(lo.t, fc.tz) + ' to ' + deg(hi.feels) + ' at ' + clockAt(hi.t, fc.tz) + '.') + (runs.length ? ' ' + what + ' ' + runs.map(r => clockAt(r[0], fc.tz) + ' to ' + clockAt(r[1], fc.tz)).join(', ') + '.' : '');
    const W = 340, H = 150, T = 24, B = 96, X = m => 8 + (m - w.from) / (24 * L.HOUR) * (W - 16), gap = Math.max(4, hi.feels - lo.feels), Y = v => B - (v - lo.feels - (hi.feels - lo.feels - gap) / 2) / gap * (B - T), g = s('svg', { viewBox: '0 0 ' + W + ' ' + H, focusable: 'false' });
    for (const x of pts) { const z = L.zoned(x.t, fc.tz); if (z.h % 6 === 0) { g.append(s('line', { class: 'grid', x1: X(x.t), x2: X(x.t), y1: T - 8, y2: 128 }), s('text', { x: Math.min(W - 16, Math.max(16, X(x.t))), y: 144, 'text-anchor': 'middle' }, L.clock(z.h, 0, state.units))); } }
    const peak = Math.max(1, ...wet.map(x => (x.rain || 0) + (x.snow || 0)));
    for (const x of wet) { const y = Math.max(3, ((x.rain || 0) + (x.snow || 0)) / peak * 22); g.append(s('rect', { class: 'wet', x: X(x.t - L.HOUR) + 1, width: (W - 16) / 24 - 2, y: 128 - y, height: y })); }
    g.append(s('path', { class: 'line', d: pts.map((x, i) => (i ? 'L' : 'M') + X(x.t).toFixed(1) + ' ' + Y(x.feels).toFixed(1)).join('') }));
    for (const [x, up] of deg(lo.feels) === deg(hi.feels) ? [[hi, 1]] : [[hi, 1], [lo, 0]]) g.append(s('circle', { class: 'dot', cx: X(x.t), cy: Y(x.feels), r: 5 }), s('text', { class: 'v', x: Math.min(W - 14, Math.max(14, X(x.t))), y: Y(x.feels) + (up ? -10 : 20), 'text-anchor': 'middle' }, deg(x.feels)));
    put($('chart'), g);
  }

  function drawWeek(p, fc, en, mo, pv, date) {
    show($('week'), !!fc); if (!fc) return;
    const box = $('days'), open = new Set([...box.querySelectorAll('details[open]')].map(e => e.dataset.id)), days = fc.days.filter(x => x.date > date && has(x.hi) && has(x.lo));
    const bad = !en && fault(p, 'en'), noModels = !en && !mo && fault(p, 'mo');
    say($('en-msg'), bad ? 'How sure each day is could not be loaded. ' + (noModels || bad) : '', 'Retry', again);
    const lo = Math.min(...days.map(x => x.lo)), hi = Math.max(...days.map(x => x.hi)), pos = v => (v - lo) / Math.max(1, hi - lo) * 100;
    put(box, ...days.map(x => {
      const i = L.dayInfo(x, en, mo), bar = h('span', { class: 'bar' }); bar.style.left = pos(x.lo) + '%'; bar.style.width = pos(x.hi) - pos(x.lo) + '%';
      const el = h('details', { 'data-id': x.date, open: open.has(x.date) }, h('summary', { 'data-k': 'd' + x.date }, h('span', { class: 'd' }, dayName(x.date)), h('span', { class: 't' }, h('span', { class: 'vh' }, 'low '), deg(x.lo)), h('span', { class: 'track', 'aria-hidden': 'true' }, bar), h('span', { class: 't hi' }, h('span', { class: 'vh' }, 'high '), deg(x.hi)), h('span', { class: 'w' }, i.word || ''),
        i.wet || i.note ? h('span', { class: 'wetline' }, [i.wet, i.note].filter(Boolean).join('; ')) : null), h('div', { class: 'more' }));
      const more = el.lastChild, fill = () => fillDay(more, p, x, i, mo, pv); if (el.open) fill();
      el.addEventListener('toggle', () => {
        if (!el.open) return; fill(); if (demo) return;
        for (const job of [!mo && getModels(p, false), !pv && getPrevious(p, false)]) if (job) { busy++; root.dataset.busy = String(busy); job.finally(() => { busy--; root.dataset.busy = String(busy); }); }
      });
      return el;
    }));
  }
  function fillDay(more, p, x, i, mo, pv) {
    const r = (a, v) => deg(v) + (a ? ', likely ' + deg(a[0]) + ' to ' + deg(a[1]) : ''), rows = mo && mo.days[x.date], bad = fault(p, 'mo');
    const since = pv && L.sinceYesterday(pv[x.date], state.units);
    put(more, h('p', null, 'High ' + r(i.hiRange, x.hi) + '. Low ' + r(i.loRange, x.lo) + '.'), since ? h('p', null, since) : null,
      rows ? h('table', null, h('caption', { class: 'vh' }, 'Each model for ' + dayName(x.date, 'long')), h('thead', null, h('tr', null, ...['Model', 'High', 'Low', 'Rain or snow'].map(c => h('th', { scope: 'col' }, c)))), h('tbody', null, ...rows.map(m => h('tr', null, h('td', null, m.model), h('td', null, deg(m.hi)), h('td', null, deg(m.lo)), h('td', null, !has(m.pr) ? '\u2013' : state.units === 'f' ? (m.pr / 25.4).toFixed(2) + ' in' : Math.round(m.pr * 10) / 10 + ' mm'))))) : null,
      h('p', { class: 'mut' }, rows ? L.modelCount(rows) + '. Rain or snow is counted as melted water.' : bad ? 'Each model could not be loaded. ' + bad : 'Loading each model\u2026'), !rows && bad ? h('button', { type: 'button', class: 'btn', 'data-k': 'mo-retry', on: () => getModels(p, true) }, 'Retry') : null);
  }

  function drawYears(p, d, fc, date) {
    const u = usualOf(d, date), any = u.years.some(y => has(y.mean)), bad = fault(p, 'hi'), t = trouble[slot(p.id, 'hi')];
    say($('hi-msg'), bad ? (any ? 'Some past years could not be loaded. ' : 'Past years could not be loaded. ') + bad : '', 'Retry', again);
    const mine = fc && fc.days[0] && fc.days[0].date === date && has(fc.feelsHigh) ? fc.feelsHigh : null;
    put($('year-list'), ...(any ? [has(mine) ? h('li', { class: 'this' }, h('span', null, 'Today'), h('b', null, deg(mine))) : null, ...u.years.map(y => h('li', null, h('span', null, String(y.year)), has(y.mean) ? h('b', null, deg(y.mean)) : h('span', null, 'No data')))] : []).filter(Boolean));
    $('years-note').textContent = any ? 'Average for the 7 days around this date, from the ECMWF model.' + (has(mine) ? ' Today uses the same model, so it can differ from the figures above.' : '') : bad ? '' : t || busy || document.visibilityState === 'hidden' ? 'Loading past years\u2026' : 'Needs a connection.';
  }

  let past = null;                                                        // the looked-up day, for one place
  function drawPast(p, date) {
    $('past').max = L.addDays(date, -6);                                    // the archive is some days behind
    if (past && past.id !== p.id) { past = null; $('past').value = ''; say($('past-out'), ''); return; }
    if (past && past.j) say($('past-out'), L.pastText(past.j, past.date, state.units) + ' Estimate from a weather archive, not a station reading.');
  }
  async function lookUp() {
    const p = place(), day = $('past').value; past = null; say($('past-out'), ''); if (!p || !day) return;
    if (demo) return say($('past-out'), 'Past dates are off in the demo.');
    if (day < $('past').min || day > $('past').max) return say($('past-out'), 'Choose a date from 1940 up to 6 days ago.');
    const mine = past = { id: p.id, date: day, j: null }; say($('past-out'), 'Looking it up\u2026');
    try { const j = await client.get(A.urls.past(p, day)); if (past === mine) { mine.j = j; render(); } }
    catch (e) { if (past === mine) say($('past-out'), 'That day could not be loaded. ' + (WHY[e.kind] || WHY.bad), 'Retry', lookUp); }
  }

  /* ---- past-weather playthings: asked only on a tap, shown for the place that asked, never saved ---- */
  let playFor = '', months = null, yarn = null;
  let picked = null; // null until a place button is tapped: then the current place and the next two
  const lastYear = () => new Date(now()).getFullYear() - 1;
  const cellRow = (tag, cells) => h('tr', null, ...cells.map((c, i) => h(i && tag !== 'th' ? 'td' : 'th', { scope: tag === 'th' ? 'col' : i ? null : 'row' }, c)));
  const table = (head, rows) => h('div', { class: 'tw' }, h('table', null, h('thead', null, cellRow('th', head)), h('tbody', null, ...rows.map(r => cellRow('td', r)))));
  const comparing = () => (picked ? picked.filter(x => state.places.some(q => q.id === x)) : [place(), ...state.places.filter(q => q !== place())].slice(0, 3).map(q => q.id));
  function drawPlay(p) {
    const id = p ? spot(p) + state.units : '';
    if (p && id !== playFor) { playFor = id; months = yarn = null; for (const x of ['mm-out', 'yy-out', 'ss-out', 'bb-out']) put($(x)); }
    calm($('mm-places'), ...state.places.map(q => h('button', { type: 'button', class: 'btn', id: 'mm-' + q.id, 'aria-pressed': String(comparing().includes(q.id)), on: () => {
      const set = comparing().filter(x => x !== q.id);
      if (set.length === comparing().length) { if (set.length >= 3) return; set.push(q.id); }
      picked = set; $('mm-' + q.id).setAttribute('aria-pressed', String(set.includes(q.id)));
    } }, q.name)));
    if (!$('yy-year').value) $('yy-year').value = lastYear();
    $('yy-year').max = lastYear();
  }
  // One button, one job: refuses in the demo, says it is working, and drops an answer for a place no longer shown.
  async function play(out, work) {
    if (demo) return say($(out), 'This is off in the demo.');
    const mine = playFor; say($(out), 'Looking it up\u2026');
    try { const show = await work(); if (mine === playFor) { $(out).hidden = false; put($(out), ...show); } }
    catch (e) { if (mine === playFor) say($(out), 'That could not be loaded. ' + (WHY[e.kind] || WHY.bad)); }
  }
  function drawMonths() {
    if (!months) return;
    const what = document.querySelector('input[name=mm-what]:checked').value, show = m => (what === 'heat' ? (has(m.hi) ? deg(m.hi) + ' / ' + deg(m.lo) : '\u2013') : has(m[what]) ? L.round(m[what]) + (what === 'light' ? ' h' : ' days') : '\u2013');
    put($('mm-out'), table(['Month', ...months.map(x => x.name)], Array.from({ length: 12 }, (_, i) => [new Intl.DateTimeFormat('en', { month: 'short', timeZone: 'UTC' }).format(Date.UTC(2001, i, 1)), ...months.map(x => show(x.m[i]))])));
  }
  function matchMonths() {
    const chosen = state.places.filter(q => comparing().includes(q.id)), to = lastYear();
    if (!chosen.length) { $('mm-out').hidden = false; return say($('mm-out'), 'Choose at least one place.'); }
    return play('mm-out', async () => {
      const got = await Promise.all(chosen.map(async q => ({ name: q.name, m: L.monthly(await client.get(A.urls.months(q, to - 4, to))) })));
      months = got; setTimeout(drawMonths); return [];
    });
  }
  function drawYarn(rows, year) {
    const svg = s('svg', { viewBox: '0 0 ' + rows.length + ' 40', preserveAspectRatio: 'none', role: 'img', 'aria-label': 'One stripe for each day, January on the left. The counts are listed below.' });
    rows.forEach((r, i) => { if (r.band !== null) svg.append(s('rect', { x: i, y: 0, width: 1.05, height: 40, fill: L.YARN[r.band][0] })); });
    const count = L.YARN.map((y, i) => [y, i, rows.filter(r => r.band === i).length]).filter(x => x[2]), gaps = rows.filter(r => r.band === null).length;
    return [h('p', null, year + ': ' + rows.length + ' rows' + (gaps ? ', ' + gaps + ' with no reading' : '') + '.'), svg,
      h('ul', { class: 'plain' }, ...count.map(([y, i, n]) => { const dot = h('span', { class: 'swatch', 'aria-hidden': 'true' }); dot.style.background = y[0]; return h('li', null, dot, y[1] + ', ' + L.yarnRange(i, state.units) + ': ' + n + (n === 1 ? ' row' : ' rows')); })),
      h('button', { type: 'button', class: 'btn', id: 'yy-save', on: () => download('yarn-yearbook-' + year + '.csv', 'text/csv', 'row,date,high_' + state.units + ',colour\n' + rows.map((r, i) => [i + 1, r.date, r.temp === null ? '' : L.temp(r.temp, state.units), r.band === null ? '' : L.YARN[r.band][1]].join(',')).join('\n') + '\n') }, 'Save the row list (CSV)')];
  }
  function yarnYear() {
    const p = place(), year = Number($('yy-year').value);
    if (!(Number.isInteger(year) && year >= 1940 && year <= lastYear())) { $('yy-out').hidden = false; return say($('yy-out'), 'Choose a full year from 1940 to ' + lastYear() + '.'); }
    return play('yy-out', async () => drawYarn(L.blanket(await client.get(A.urls.yearHighs(p, year))), year));
  }
  function sunSums() {
    const p = place(), num = id => ($(id).value === '' ? NaN : Number($(id).value)), kw = num('ss-kw'), tilt = num('ss-tilt'), ratio = num('ss-ratio'), price = num('ss-price'), cost = num('ss-cost'), year = lastYear();
    if (!(kw > 0 && kw <= 1000 && tilt >= 0 && tilt <= 90 && ratio >= 30 && ratio <= 100 && price >= 0 && cost >= 0)) { $('ss-out').hidden = false; return say($('ss-out'), 'Fill in every box, including your price and cost.'); }
    return play('ss-out', async () => {
      const sun = L.sunYear(await client.get(A.urls.sun(p, year, Math.round(tilt), document.querySelector('input[name=ss-face]:checked').value))), r = L.solar(sun, kw, ratio / 100, price, cost);
      return [h('p', null, h('strong', null, 'About ' + r.kwh + ' kWh a year'), ', worth about ' + r.money + ' at your price (' + year + ' sunlight: ' + sun + ' kWh per square metre of panel face).'),
        h('p', null, r.years === null ? 'No payback time: give a price and a cost above zero.' : 'Simple payback: about ' + r.years + ' years.')];
    });
  }
  function birthdayWeather() {
    const p = place(), born = $('bb-born').value, todayDate = L.zoned(now(), p.tz || Intl.DateTimeFormat().resolvedOptions().timeZone).date;
    const dates = born ? L.birthdays(born, todayDate) : [];
    if (!dates.length) { $('bb-out').hidden = false; return say($('bb-out'), 'Choose a date of birth at least 6 days ago.'); }
    const nice = d => new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }).format(new Date(d + 'T12:00Z'));
    return play('bb-out', async () => {
      const rows = await Promise.all(dates.map(async d => {
        try { const x = (await client.get(A.urls.past(p, d))).daily, one = k => (typeof x[k][0] === 'number' ? x[k][0] : null); return [nice(d), deg(one('temperature_2m_max')), deg(one('temperature_2m_min')), has(one('precipitation_sum')) ? L.amount(one('precipitation_sum'), 0, state.units) || 'dry' : '\u2013']; }
        catch (e) { if (e.kind === 'busy') throw e; return [nice(d), '\u2013', '\u2013', '\u2013']; }
      }));
      return [h('p', null, 'You have been here about ' + Math.round((Date.parse(todayDate) - Date.parse(born)) / 864e5).toLocaleString('en') + ' days.'), table(['Date', 'High', 'Low', 'Rain or melted snow'], rows)];
    });
  }
  $('mm-go').addEventListener('click', matchMonths); $('mm-what').addEventListener('change', drawMonths); $('yy-go').addEventListener('click', yarnYear); $('ss-go').addEventListener('click', sunSums); $('bb-go').addEventListener('click', birthdayWeather);

  /* ---- places ---- */
  let renaming = null;
  const byKey = k => document.querySelector('[data-k="' + CSS.escape(k) + '"]');
  function drawPlaces() {
    const n = state.places.length;
    calm($('saved'), ...state.places.map((p, i) => {
      const button = (k, cls, label, text, run, off) => h('button', { type: 'button', class: 'btn ' + cls, 'data-k': k + p.id, 'aria-label': label, 'aria-disabled': off ? 'true' : null, on: run }, text);
      return h('li', null, h('button', { type: 'button', class: 'btn go', 'data-k': 'go' + p.id, 'aria-current': p.id === state.activeId ? 'true' : null, on: () => pick(p.id) }, L.placeLabel(p, state.places)),
        ...(renaming === p.id ? [renameForm(p)] : [button('up', 'up', 'Move ' + p.name + ' up', '\u2191', () => move(p.id, -1), i === 0), button('down', 'down', 'Move ' + p.name + ' down', '\u2193', () => move(p.id, 1), i === n - 1),
          button('rn', 'rn', 'Rename ' + p.name, 'Rename', () => startRename(p.id)), button('del', 'del', 'Remove ' + p.name, 'Remove', () => remove(p.id))]));
    }));
    say($('undo'), undo ? 'Removed ' + undo.p.name + '.' : '', 'Undo', putBack);
  }
  function renameForm(p) {
    const box = h('input', { id: 'new-name', type: 'text', maxlength: '120', autocomplete: 'off', value: p.name, 'data-k': 'name' + p.id });
    const form = h('form', null, h('label', { for: 'new-name' }, 'New name for ' + p.name), box, h('button', { type: 'submit', class: 'btn main' }, 'Save'), h('button', { type: 'button', class: 'btn', on: () => endRename(p.id) }, 'Cancel'));
    form.addEventListener('submit', e => {
      e.preventDefault();
      const value = form.querySelector('input').value;
      change(s => { const next = L.rename(s.places, p.id, value); if (!next) return false; s.places = next; });
      endRename(p.id);
    });
    return form;
  }
  function startRename(id) { renaming = id; say($('move-msg'), ''); render(); const b = byKey('name' + id); if (b) { b.focus(); b.select(); } }
  function endRename(id) { renaming = null; render(); const b = byKey('rn' + id); if (b) b.focus(); }
  function move(id, by) {
    let at = -1;
    change(s => { const next = L.shift(s.places, id, by); if (!next) return false; s.places = next; at = next.findIndex(p => p.id === id); });
    if (at < 0) return;
    render(); say($('move-msg'), 'Moved ' + state.places[at].name + ' to ' + (at + 1) + ' of ' + state.places.length + '.');
  }
  function pick(id) { want = ''; undo = null; say($('copy-msg'), ''); change(s => { s.activeId = id; }); state.activeId = id; closePlaces(); render(); refresh(false); scrollTo(0, 0); }
  function add(p) {
    let full = false; const slot = p.id === 'here' || p.id === 'airport';
    change(s => { const i = s.places.findIndex(q => q.id === p.id); if (i >= 0) { if (slot) { delete s.cache[p.id]; if (L.moved(s.places[i], p)) delete s.log[p.id]; } s.places[i] = L.keptName(s.places[i], p); } else if (s.places.length >= L.MAX_PLACES) { full = true; return false; } else s.places.push(p); s.activeId = p.id; });
    if (full) return say($('find-msg'), 'You can keep 8 places. Remove one first.');
    if (slot) delete hot[p.id];
    put($('results')); $('q').value = ''; say($('find-msg'), ''); pick(p.id); $('place').focus({ preventScroll: true });
  }
  // Another app can name a place in the address. It is read once, then taken out so no place stays in it.
  function linked() {
    const p = L.fromLink(location.hash); if (!p || demo) return false;
    history.replaceState(history.state, '', location.pathname + location.search);
    add(p);
    if (state.activeId !== p.id) { $('places').showModal(); render(); say($('find-msg'), 'You can keep 8 places. Remove one first.'); }
    return true;
  }
  function remove(id) {
    const i = state.places.findIndex(p => p.id === id); if (i < 0) return;
    undo = { p: state.places[i], i, active: state.activeId === id, log: state.log[id] };
    say($('copy-msg'), '');
    change(s => { s.places = s.places.filter(p => p.id !== id); delete s.cache[id]; delete s.log[id]; if (s.activeId === id) s.activeId = s.places.length ? s.places[0].id : null; });
    if (undo.active) state.activeId = state.places.length ? state.places[0].id : null;
    render(); const b = $('undo').querySelector('button'); if (b) b.focus(); refresh(false);
  }
  function putBack() {
    const u = undo; undo = null; if (!u) return;
    change(s => { if (s.places.some(p => p.id === u.p.id) || s.places.length >= L.MAX_PLACES) return false; s.places.splice(Math.min(u.i, s.places.length), 0, u.p); if (u.active) s.activeId = u.p.id; if (u.log) s.log[u.p.id] = u.log; });
    if (u.active) state.activeId = u.p.id;
    render(); const b = document.querySelector('[data-k="' + CSS.escape('go' + u.p.id) + '"]'); if (b) b.focus(); refresh(false);
  }
  const closePlaces = () => { if ($('places').open) $('places').close(); };
  async function find() {
    const q = $('q').value.trim(); put($('results')); if (!q) return say($('find-msg'), 'Type a city or town.');
    if (demo) return say($('find-msg'), 'Search is off in the demo.');
    say($('find-msg'), 'Searching\u2026');
    try {
      const look = L.parseSearch(q);
      const j = await client.get(A.urls.search(L.searchQuery(q))), all = (Array.isArray(j.results) ? j.results : []).map(r => ({ id: 'g' + r.id, name: String(r.name || '').slice(0, 120), region: String(r.admin1 || '').slice(0, 120), country: String(r.country || '').slice(0, 120), cc: /^[A-Z]{2}$/.test(r.country_code) ? r.country_code : 'XX', lat: L.coord(r.latitude), lon: L.coord(r.longitude), tz: typeof r.timezone === 'string' ? r.timezone : null, admin2: String(r.admin2 || '').slice(0, 120), admin3: String(r.admin3 || '').slice(0, 120), admin4: String(r.admin4 || '').slice(0, 120), kind: /^[A-Z0-9]{2,8}$/.test(r.feature_code) ? r.feature_code : '' }));
      const ok = L.withSearchCode(L.readSearch(L.rankSearch(L.filterSearch(all, look.hint), q)), q);
      say($('find-msg'), ok.length ? 'Choose a place:' : L.searchMiss(q));
      put($('results'), ...ok.map(p => h('li', null, h('button', { type: 'button', class: 'btn go', on: () => add(p) }, L.placeLabel(p, ok)))));
    } catch (e) { say($('find-msg'), (e.kind === 'offline' || e.kind === 'slow' ? 'Needs a connection. ' : 'Search did not work. ') + (WHY[e.kind] || WHY.bad), 'Retry', find); }
  }
  function locate() {
    if (demo) return say($('find-msg'), 'Location is off in the demo.');
    const no = () => { say($('find-msg'), 'Your location is not available. Search for a place instead.'); $('q').focus(); };
    if (!navigator.geolocation) return no();
    say($('find-msg'), 'Finding your location\u2026');
    navigator.geolocation.getCurrentPosition(g => add({ id: 'here', name: 'My location', region: '', country: '', cc: null, lat: L.coord(g.coords.latitude), lon: L.coord(g.coords.longitude), tz: null }), no, { maximumAge: 10 * MIN, timeout: 10000 });
  }

  /* ---- backup ---- */
  function save() {
    const s = load(), b = { app: APP, schema: 1, places: s.places, activeId: s.activeId, units: s.units, warmth: s.warmth, log: s.log };
    download('drizzlediva-backup.json', 'application/json', JSON.stringify(b, null, 1)); say($('bk-msg'), 'Saved a copy of your places, settings and forecast log.');
  }
  function download(name, type, text) {
    const url = URL.createObjectURL(new Blob([text], { type })), a = h('a', { href: url, download: name });
    document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function saveLog() {
    const p = place(), rows = p && load().log[p.id];
    if (demo) return say($('bk-msg'), 'The forecast log is off in the demo.');
    if (!rows) return say($('bk-msg'), 'No forecast log yet. A row is added for each day you open the page.');
    download('drizzlediva-forecast-log.csv', 'text/csv', L.csv(rows)); say($('bk-msg'), 'Saved ' + rows.length + (rows.length === 1 ? ' day' : ' days') + ' of forecasts for ' + p.name + '.');
  }
  async function copyToday() {
    const p = place(), d = p && data(p.id); if (!d || !d.fc) return;
    const text = L.dayText(d.fc.d, ensOk(d) ? d.en.d : null, now(), state.warmth, state.units);
    if (!text) return say($('copy-msg'), 'There is not enough forecast to copy.');
    try { await navigator.clipboard.writeText(text); say($('copy-msg'), 'Copied, without the place name.'); }
    catch (e) { say($('copy-msg'), 'Copying is not allowed here. ' + text); }
  }
  async function restore(file) {
    if (!file) return;
    try {
      if (file.size > 5e5) throw new RangeError('too large');
      const b = window.OmnBackup.prepare(await file.text(), 5e5, L.validBackup, 0).value, before = load();
      const set = x => { hot = {}; trouble = {}; undo = null; state = null; change(s => { s.places = x.places; s.activeId = x.activeId; s.units = x.units; s.warmth = x.warmth; s.cache = {}; if (x.log) s.log = x.log; }); render(); refresh(false); };
      const places = b.places.map(L.place);
      set(Object.assign({}, b, { places, log: b.log && L.cleanLog(places, b.log) }));   // a copy without a log leaves the log as it is
      say($('bk-msg'), 'Restored ' + b.places.length + (b.places.length === 1 ? ' place' : ' places') + ' and your settings.', 'Undo', () => { set(before); say($('bk-msg'), 'Put back what you had before.'); });
    } catch (e) { say($('bk-msg'), 'That file is not a DrizzleDiva copy. Nothing was changed.'); }
  }

  function safariTab() {
    const ua = navigator.userAgent, apple = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    return apple && /Safari\//.test(ua) && !/CriOS|FxiOS|EdgiOS/.test(ua) && !navigator.standalone && !matchMedia('(display-mode: standalone)').matches;
  }

  /* ---- demo: invented data, its own storage, no requests ---- */
  function demoData(t) {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC', date = L.zoned(t, tz).date, from = L.floorHour(t, tz), wave = i => Math.sin((i - 9) / 24 * 2 * Math.PI);
    const hours = Array.from({ length: 48 }, (_, i) => { const m = from + i * L.HOUR, z = L.zoned(m, tz).h, v = 1 + 4 * wave(z); return { t: m, temp: v, feels: v - 5, dew: v - 4, rain: 0, snow: i > 5 && i < 10 ? 0.6 : 0, wind: 22, gust: 44, code: i > 5 && i < 10 ? 73 : 3, uv: z > 9 && z < 15 ? 1 : 0 }; });
    const hi = [3, 4, 1, -2, -4, -1, 2, 5], days = hi.map((v, i) => ({ date: L.addDays(date, i), hi: v, lo: v - 7, rain: 0, snow: i % 3 ? 0 : 1.5, code: 3 }));
    const runs = Array.from({ length: 90 }, (_, r) => ({ c: r % 3, p: Array.from({ length: 36 }, (_, i) => (r % 10 < 7 && i > 5 && i < 10 ? 60 : 0)) }));
    const past = {}; for (let n = 1; n <= 5; n++) { const y = +date.slice(0, 4) - n, c = L.pastDate(date, y), v = {}; for (let i = -3; i <= 10; i++) v[L.addDays(c, i)] = [2, -1, 4, 1, 3][n - 1]; past[y] = { from: L.addDays(c, -3), to: L.addDays(c, 10), v }; }
    const models = {}; days.forEach((x, i) => { models[x.date] = L.MODELS.map((m, k) => (k === 4 && i > 4 ? { model: m[1], hi: null, lo: null, pr: null } : { model: m[1], hi: x.hi + (k - 2) * i * 0.4, lo: x.lo + (k - 2) * i * 0.3, pr: k % 2 + (i % 3 ? 0 : 1) })); });
    return {
      fc: { taken: t, d: { tz, current: { t, temp: hours[0].temp, feels: hours[0].feels, code: 3 }, hours, days, feelsHigh: -2 } },
      en: { taken: t, d: { days: days.map((x, i) => ({ date: x.date, hi: [x.hi - i * 0.6, x.hi + i * 0.6], lo: [x.lo - i * 0.5, x.lo + i * 0.5], wet: i % 3 ? 0.1 : 0.7, runs: 90, centres: 3 })), t0: from, runs } },
      mo: { taken: t, d: { days: models } }, hi: past, air: { taken: t, d: { aqhi: 2, station: 'Example Bay' } },
      al: { ca: { taken: t, list: [{ id: 'demo', country: 'ca', name: 'Example snowfall warning', area: 'Example Bay', agency: 'an invented agency', text: 'This is an invented warning. Real ones show the official text here, unchanged.', end: t + 8 * L.HOUR, expires: t + 6 * L.HOUR, level: 3, colour: 'yellow' }] } }
    };
  }
  const tourSteps = [
    { title: 'What to wear', body: 'The large line is the answer. It covers now until 22:00, or tonight and tomorrow in the evening. Official warnings sit above it.', target: '#today' },
    { title: 'Next 24 hours', body: 'How it will feel hour by hour, and how many forecasts show rain or snow.', target: '#hours' },
    { title: 'How sure is it?', body: 'Each day says how far the forecasts agree. Open a day to see each weather model.', target: '#week' },
    { title: 'Is this usual?', body: 'The same week in the last five years, from one weather model.', target: '#years' },
    { title: 'Make it yours', body: 'Change units, say if you run cold or warm, and save a copy of your places.', target: '#settings' }
  ];
  function wipeDemo() { put($('days')); put($('alerts')); hot = {}; trouble = {}; undo = null; renaming = null; globe.clear(); state = null; }
  function enterDemo() {
    closePlaces(); demo = true; wipeDemo();
    change(s => { Object.assign(s, { places: [{ id: 'demo', name: 'Example Bay', region: '', country: '', cc: 'CA', lat: 0, lon: 0, tz: null }], activeId: 'demo' }); });
    hot.demo = demoData(now()); render(); scrollTo(0, 0);
  }
  function exitDemo() { demo = false; wipeDemo(); state = load(); render(); refresh(false); scrollTo(0, 0); }
  // The shared frame draws the banner and the tour (setDemoActive, openTourStep) and calls onAfterExit once the demo data is gone.
  let canDemo = !!D; try { if (D) D.exit(APP); } catch (e) { canDemo = false; }   // the demo needs storage; without it only the demo is lost
  if (canDemo) { const hooks = { banner: { title: 'Demo: invented weather' }, onEnter: enterDemo, tourSteps }; D.registerBeginHooks(APP, hooks); D.onAfterExit = exitDemo; for (const id of ['omnDemoEntry', 'try-demo']) $(id).addEventListener('click', () => D.beginSession(APP, hooks)); } else for (const id of ['omnDemoEntry', 'try-demo']) show($(id), false);

  const globe = window.DDGlobe({ logic: L, url: A.urls.wind, get: u => client.get(u), why: e => WHY[e.kind] || WHY.bad, say, units: () => state.units, demo: () => demo });

  /* ---- wiring ---- */
  $('place').addEventListener('click', () => { say($('find-msg'), ''); put($('results')); $('places').showModal(); render(); });
  $('places').addEventListener('close', () => { undo = null; renaming = null; say($('move-msg'), ''); render(); });
  $('help').addEventListener('click', () => $('help-box').showModal());
  for (const b of document.querySelectorAll('[data-close]')) b.addEventListener('click', () => b.closest('dialog').close());
  $('find').addEventListener('submit', e => { e.preventDefault(); find(); });
  $('locate').addEventListener('click', locate); $('refresh').addEventListener('click', again);
  $('export').addEventListener('click', save); $('log').addEventListener('click', saveLog); $('copy').addEventListener('click', copyToday); $('past').addEventListener('change', lookUp); $('restore-b').addEventListener('click', () => $('restore').click());
  $('restore').addEventListener('change', e => { restore(e.target.files[0]); e.target.value = ''; });
  for (const r of document.querySelectorAll('[name=units],[name=warmth]')) r.addEventListener('change', () => { change(s => { s[r.name] = r.name === 'warmth' ? Number(r.value) : r.value; }); render(); });
  const wake = () => { if (document.visibilityState !== 'visible') return; if (place() && !demo) refresh(false); else render(); };
  document.addEventListener('visibilitychange', wake); window.addEventListener('pageshow', e => { if (e.persisted) wake(); }); window.addEventListener('online', wake); setInterval(wake, MIN);
  window.addEventListener('storage', e => { if (e.key !== null && e.key !== key()) return; const mine = state.activeId, was = new Map(state.places.map(p => [p.id, spot(p)])); state = load(); if (state.places.some(p => p.id === mine)) state.activeId = mine; for (const id in hot) if (!state.places.some(p => p.id === id && spot(p) === was.get(id))) delete hot[id]; render(); if (state.activeId && !hot[state.activeId].fc) refresh(false); });

  window.addEventListener('hashchange', linked);
  state = load(); render();
  if (linked()) { if (state.activeId !== 'airport') refresh(false); }
  else { want = /^#(today|week|years)$/.test(location.hash) ? location.hash.slice(1) : ''; render(); refresh(false); }
})();
