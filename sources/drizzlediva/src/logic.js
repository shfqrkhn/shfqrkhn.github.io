/* DrizzleDiva calculations: pure functions, no page and no network. Celsius, km/h, millimetres and centimetres inside; converted only for display. */
(function (root) {
  'use strict';
  const HOUR = 3600e3, OLD_MS = 3 * HOUR, MAX_PLACES = 8, SEARCH_MAX = 20;
  const HINT = { canada: 'canada', usa: 'united states', us: 'united states', uk: 'united kingdom', 'united states': 'united states', 'united kingdom': 'united kingdom',
    ab: 'alberta', bc: 'british columbia', mb: 'manitoba', nb: 'new brunswick', nl: 'newfoundland and labrador', ns: 'nova scotia', nt: 'northwest territories', nu: 'nunavut', on: 'ontario', pe: 'prince edward island', qc: 'quebec', sk: 'saskatchewan', yt: 'yukon',
    al: 'alabama', ak: 'alaska', az: 'arizona', ar: 'arkansas', ca: 'california', co: 'colorado', ct: 'connecticut', de: 'delaware', dc: 'district of columbia', fl: 'florida', ga: 'georgia', hi: 'hawaii', ia: 'iowa', id: 'idaho', il: 'illinois', in: 'indiana', ks: 'kansas', ky: 'kentucky', la: 'louisiana', ma: 'massachusetts', md: 'maryland', me: 'maine', mi: 'michigan', mn: 'minnesota', mo: 'missouri', ms: 'mississippi', mt: 'montana', nc: 'north carolina', nd: 'north dakota', ne: 'nebraska', nh: 'new hampshire', nj: 'new jersey', nm: 'new mexico', nv: 'nevada', ny: 'new york', oh: 'ohio', ok: 'oklahoma', or: 'oregon', pa: 'pennsylvania', ri: 'rhode island', sc: 'south carolina', sd: 'south dakota', tn: 'tennessee', tx: 'texas', ut: 'utah', va: 'virginia', vt: 'vermont', wa: 'washington', wi: 'wisconsin', wv: 'west virginia', wy: 'wyoming' };
  for (const v of Object.values(HINT)) HINT[v] = v;
  const num = v => (typeof v === 'number' && isFinite(v) ? v : null);
  const has = v => v !== null && v !== undefined;
  const vals = a => a.filter(has);
  const min = a => (a.length ? Math.min(...a) : null);
  const max = a => (a.length ? Math.max(...a) : null);
  const mean = a => (a.length ? a.reduce((s, v) => s + v, 0) / a.length : null);
  const round = v => (v < 0 ? -Math.round(-v) : Math.round(v)) || 0;       // halves away from zero, never -0
  const WET_MM = 0.2;                                                     // a run, a day or a model counts as wet from here
  const coord = v => Math.round(v * 100) / 100 || 0;                       // about 1 km
  const temp = (c, units) => (has(c) ? String(round(units === 'f' ? c * 1.8 + 32 : c)) : '\u2013');
  const speed = (k, units) => (has(k) ? (units === 'f' ? round(k / 1.609344) + ' mph' : round(k) + ' km/h') : '\u2013');

  /* ---- the place's clock ---- */
  const formats = {};
  function zoned(ms, tz) {
    const f = formats[tz] || (formats[tz] = new Intl.DateTimeFormat('en-CA', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }));
    const p = {}; for (const x of f.formatToParts(ms)) p[x.type] = x.value;
    return { date: p.year + '-' + p.month + '-' + p.day, h: +p.hour % 24, m: +p.minute };
  }
  const utc = (date, h, m) => Date.parse(date + 'T00:00:00Z') + (h * 60 + (m || 0)) * 60e3;
  function at(date, h, tz) {                                              // the moment a place's clock shows this date and hour
    const want = utc(date, h); let t = want;
    for (let i = 0; i < 3; i++) { const p = zoned(t, tz); t += want - utc(p.date, p.h, p.m); }
    return t;
  }
  const addDays = (date, n) => new Date(utc(date, 24 * n)).toISOString().slice(0, 10);
  const floorHour = (ms, tz) => ms - zoned(ms, tz).m * 60e3 - (ms % 60e3);
  function clock(h, m, units) {
    const mm = String(m).padStart(2, '0');
    return units === 'f' ? (h % 12 || 12) + (m ? ':' + mm : '') + (h < 12 ? ' AM' : ' PM') : String(h).padStart(2, '0') + ':' + mm;
  }

  /* ---- readers: one per service answer; each refuses a shape it does not know ---- */
  // Today: the time. Within six days: the weekday too. Later a weekday alone could read as today, so the date is added.
  function until(end, now, tz, units) {
    const e = zoned(end, tz), t = zoned(now, tz), days = Math.round((utc(e.date, 0) - utc(t.date, 0)) / (24 * HOUR)), noon = new Date(utc(e.date, 12));
    const part = o => new Intl.DateTimeFormat('en-GB', Object.assign({ timeZone: 'UTC' }, o)).format(noon);
    return (days ? part({ weekday: 'short' }) + (days >= 6 ? ' ' + part({ day: 'numeric', month: 'short' }) : '') + ' ' : '') + clock(e.h, e.m, units);
  }
  const list = (o, k) => { if (!o || !Array.isArray(o[k])) throw new TypeError('missing ' + k); return o[k]; };
  const cell = (o, k, i) => (o && Array.isArray(o[k]) ? num(o[k][i]) : null);
  const sum2 = (a, b) => (has(a) || has(b) ? (a || 0) + (b || 0) : null);
  const dayOf = (sec, offset) => new Date((sec + offset) * 1000).toISOString().slice(0, 10);

  function readForecast(j) {
    if (!j || j.error || !j.current || typeof j.timezone !== 'string') throw new TypeError('not a forecast');
    zoned(0, j.timezone);                                                  // throws on an unknown zone
    const h = j.hourly, d = j.daily, B = '_best_match', off = num(j.utc_offset_seconds) || 0;
    const time = list(h, 'time'), days = list(d, 'time'); list(h, 'temperature_2m' + B); list(h, 'apparent_temperature' + B); list(d, 'temperature_2m_max' + B);
    const c = j.current;
    return {
      tz: j.timezone,
      current: { t: num(c.time) * 1000, temp: num(c.temperature_2m), feels: num(c.apparent_temperature), code: num(c.weather_code), day: c.is_day !== 0 },
      hours: time.map((t, i) => ({
        t: t * 1000, temp: cell(h, 'temperature_2m' + B, i), feels: cell(h, 'apparent_temperature' + B, i), dew: cell(h, 'dew_point_2m' + B, i),
        rain: sum2(cell(h, 'rain' + B, i), cell(h, 'showers' + B, i)), snow: cell(h, 'snowfall' + B, i),
        wind: cell(h, 'wind_speed_10m' + B, i), gust: cell(h, 'wind_gusts_10m' + B, i), code: cell(h, 'weather_code' + B, i), uv: cell(h, 'uv_index' + B, i)
      })),
      days: days.map((t, i) => ({
        date: dayOf(t, off), hi: cell(d, 'temperature_2m_max' + B, i), lo: cell(d, 'temperature_2m_min' + B, i),
        rain: sum2(cell(d, 'rain_sum' + B, i), cell(d, 'showers_sum' + B, i)), snow: cell(d, 'snowfall_sum' + B, i), code: cell(d, 'weather_code' + B, i)
      })),
      feelsHigh: cell(d, 'apparent_temperature_max_ecmwf_ifs', 0)
    };
  }

  // Runs are named <field>[_memberNN]_<centre>; the centre names in answers differ from the ones asked for, so only the start is matched.
  function members(section, field) {
    const out = [];
    for (const k of Object.keys(section)) {
      const m = k.startsWith(field) && /^(?:_member\d+)?_([a-z].*)$/.exec(k.slice(field.length));
      if (m && Array.isArray(section[k]) && !/^member\d/.test(m[1])) out.push({ centre: m[1], id: k.slice(field.length), v: section[k] });
    }
    return out;
  }
  function readEnsemble(j) {
    if (!j || !j.daily || !j.hourly) throw new TypeError('not an ensemble');
    const off = num(j.utc_offset_seconds) || 0, d = j.daily, time = list(d, 'time'), ht = list(j.hourly, 'time');
    const hi = members(d, 'temperature_2m_max'), lo = members(d, 'temperature_2m_min'), pr = members(d, 'precipitation_sum'), hp = members(j.hourly, 'precipitation');
    if (!hi.length || !hp.length) throw new TypeError('no runs');
    const lows = new Map(lo.map(r => [r.id, r])), centres = [...new Set(hp.map(r => r.centre))];
    return {
      days: time.map((t, i) => {
        const both = hi.filter(r => has(num(r.v[i])) && lows.has(r.id) && has(num(lows.get(r.id).v[i])));
        const H = both.map(r => r.v[i]), Lo = both.map(r => lows.get(r.id).v[i]), wet = vals(pr.map(r => num(r.v[i])));
        return { date: dayOf(t, off), hi: [pct(H, 0.1), pct(H, 0.9)], lo: [pct(Lo, 0.1), pct(Lo, 0.9)], wet: wet.length ? wet.filter(v => v >= WET_MM).length / wet.length : null, runs: both.length, centres: new Set(both.map(r => r.centre)).size };
      }),
      t0: ht[0] * 1000,
      runs: hp.map(r => ({ c: centres.indexOf(r.centre), p: r.v.map(v => (has(num(v)) ? Math.round(v * 100) : null)) }))   // hundredths of a millimetre
    };
  }
  const MODELS = [['gem_seamless', 'Canada (GEM)'], ['gfs_seamless', 'United States (GFS)'], ['ecmwf_ifs025', 'Europe (ECMWF)'], ['icon_seamless', 'Germany (ICON)'], ['meteofrance_seamless', 'France (M\u00e9t\u00e9o-France)']];
  function readModels(j) {
    if (!j || !j.daily) throw new TypeError('not models');
    const d = j.daily, off = num(j.utc_offset_seconds) || 0, days = {};
    list(d, 'time').forEach((t, i) => {
      days[dayOf(t, off)] = MODELS.map(([id, name]) => ({ model: name, hi: cell(d, 'temperature_2m_max_' + id, i), lo: cell(d, 'temperature_2m_min_' + id, i), pr: cell(d, 'precipitation_sum_' + id, i) }));
    });
    return { days };
  }
  function readHistory(j) {
    const d = j && j.daily, off = (j && num(j.utc_offset_seconds)) || 0, out = {};
    const v = list(d, 'apparent_temperature_max');
    list(d, 'time').forEach((t, i) => { if (has(num(v[i]))) out[dayOf(t, off)] = v[i]; });
    return out;
  }

  /* ---- today against past years (one model on both sides) ---- */
  const pastDate = (date, year) => { const md = date.slice(5); return year + '-' + (md === '02-29' && !(year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0)) ? '02-28' : md); };
  function usual(history, date) {
    const y0 = +date.slice(0, 4), years = [];
    for (let y = y0 - 1; y >= y0 - 5; y--) {
      const c = pastDate(date, y), v = [];
      for (let i = -3; i <= 3; i++) { const x = history[addDays(c, i)]; if (has(num(x))) v.push(x); }
      years.push({ year: y, mean: v.length >= 4 ? mean(v) : null });
    }
    const ok = vals(years.map(y => y.mean));
    return { years, mean: ok.length >= 3 ? mean(ok) : null };
  }
  function compare(high, normal, units) {
    if (!has(high) || !has(normal)) return null;
    const gap = Math.round((high - normal) * 1e6) / 1e6;
    if (Math.abs(gap) < 2) return "Today's high feels about normal";
    return "Today's high feels " + round(Math.abs(gap) * (units === 'f' ? 1.8 : 1)) + (gap < 0 ? ' colder' : ' warmer') + ' than usual';
  }

  /* ---- how far the forecasts agree ---- */
  function pct(a, q) {
    if (!a.length) return null;
    const s = [...a].sort((x, y) => x - y), i = (s.length - 1) * q, k = Math.floor(i);
    return k + 1 < s.length ? s[k] + (s[k + 1] - s[k]) * (i - k) : s[k];
  }
  const stretch = (r, v) => (has(v) ? [Math.min(r[0], v), Math.max(r[1], v)] : r);
  function sure(hi, lo) {
    const w = Math.round(Math.max(hi[1] - hi[0], lo[1] - lo[0]) * 1e6) / 1e6;
    return w <= 3 ? 'sure' : w <= 6 ? 'fairly sure' : 'unsure';
  }
  const enough = (runs, centres) => runs >= 20 && centres >= 2;
  function share(ens, from, to) {                                         // part of the runs with WET_MM or more in (from, to]
    if (!ens) return null;
    const i0 = (from - ens.t0) / HOUR + 1, i1 = (to - ens.t0) / HOUR;
    if (i0 < 1 || i1 < i0) return null;
    const got = [];
    for (const r of ens.runs) {
      const p = r.p.slice(Math.ceil(i0), Math.floor(i1) + 1);
      if (Math.floor(i1) < r.p.length && p.length && p.every(has)) got.push([r.c, p.reduce((a, b) => a + b, 0)]);
    }
    return enough(got.length, new Set(got.map(g => g[0])).size) ? got.filter(g => g[1] >= WET_MM * 100).length / got.length : null;
  }
  const shareText = (kind, s) => (s < 0.05 ? kind + ' unlikely' : s >= 0.95 ? kind + ': nearly all forecasts' : kind + ': ' + round(s * 10 + 1e-9) * 10 + '% of forecasts');
  const kind = (rain, snow, low) => (snow > 0 ? (rain > 0 ? 'Rain or snow' : 'Snow') : !(rain > 0) && has(low) && low <= 2 ? 'Rain or snow' : 'Rain');
  const withData = rows => rows.filter(r => has(r.hi) && has(r.lo));
  const modelCount = rows => withData(rows).length + ' of ' + rows.length + ' models have data';
  function dayInfo(day, ens, models) {
    const e = ens && ens.days.find(x => x.date === day.date), what = kind(day.rain, day.snow, day.lo);
    if (e && enough(e.runs, e.centres)) {
      const hiRange = stretch(e.hi, day.hi), loRange = stretch(e.lo, day.lo);
      return { hiRange, loRange, word: sure(hiRange, loRange), note: null, wet: has(e.wet) ? shareText(what, e.wet) : null };
    }
    const rows = withData((models && models.days[day.date]) || []);
    if (!rows.length) return { hiRange: null, loRange: null, word: null, note: null, wet: null };
    const wet = rows.filter(r => has(r.pr));
    return {
      hiRange: stretch([min(rows.map(r => r.hi)), max(rows.map(r => r.hi))], day.hi), loRange: stretch([min(rows.map(r => r.lo)), max(rows.map(r => r.lo))], day.lo),
      word: null, note: 'range across models', wet: wet.length ? wet.filter(r => r.pr >= WET_MM).length + ' of ' + wet.length + ' models show ' + what.toLowerCase() : null
    };
  }

  /* ---- what to wear ---- */
  function windows(now, tz, units) {
    const p = zoned(now, tz), next = addDays(p.date, 1), start = floorHour(now, tz);
    if (p.h >= 18) {
      const tomorrow = { label: 'Tomorrow', from: at(next, 7, tz), to: at(next, 22, tz) };
      return { wear: [{ label: 'Tonight', from: start, to: at(next, 0, tz) }, tomorrow], safe: [{ label: 'Tonight', from: start, to: at(next, 7, tz) }, tomorrow] };
    }
    const six = at(p.date, 6, tz), end = at(p.date, 22, tz);
    return { wear: [{ label: now < six ? 'From ' + clock(6, 0, units) : '', from: Math.max(start, six), to: end }], safe: [{ label: '', from: start, to: end }] };
  }
  const moments = (hours, w) => hours.filter(h => h.t >= w.from && h.t <= w.to);
  const spans = (hours, w) => hours.filter(h => h.t > w.from && h.t <= w.to);     // totals and gusts cover the hour before their stamp
  const ROWS = [[24, 'T-shirt, shorts'], [17, 'T-shirt, light trousers'], [10, 'Long sleeves or light sweater'], [3, 'Sweater and jacket'], [-5, 'Warm coat, hat, gloves'], [-15, 'Heavy coat, hat, gloves'], [-Infinity, 'Heavy coat, base layer, hat, scarf, mitts']];
  const row = v => ROWS.findIndex(r => round(v) >= r[0]);
  function advice(f, ens, w, warmth) {
      const m = moments(f.hours, w), s = spans(f.hours, w), feels = vals(m.map(h => h.feels));
      if (!feels.length) return { label: w.label, text: null, items: null };
      const shift = 3 * warmth, low = row(min(feels) + shift), high = row(max(feels) + shift), air = min(vals(m.map(h => h.temp))), wet = share(ens, w.from, w.to);
      const items = [ROWS[low][1]];
      if (s.some(h => h.snow >= 0.1)) items.push('boots');
      if (s.some(h => h.rain >= 0.2) || (has(wet) && wet >= 0.3 && has(air) && air > 0)) items.push('waterproof or umbrella');
      if (s.some(h => h.gust >= 40)) items.push('windproof layer');
      return { label: w.label, items: items.join(', '), text: items.join(', ') + (low - high >= 2 ? (row(feels[0] + shift) === high ? '. Warmer at first: ' : '. Warmer later: ') + ROWS[high][1] : '') };
  }
  function thunder(f, w, units) {                                         // weather codes 95, 96 and 99 are thunderstorms
    const h = moments(f.hours, w).find(x => x.code >= 95);
    if (!h) return '';
    const z = zoned(h.t, f.tz);
    return 'Thunderstorms forecast around ' + clock(z.h, z.m, units) + '.';
  }
  const wear = (f, ens, now, warmth, units) => windows(now, f.tz, units).wear.map(w => { const a = advice(f, ens, w, warmth); const t = thunder(f, w, units); return Object.assign({ label: a.label, text: a.text }, t && { thunder: t }); });
  // The next three hours, only when they call for something else than the day's line.
  function soon(f, ens, now, warmth, units) {
    const from = floorHour(now, f.tz), next = advice(f, ens, { label: '', from, to: from + 3 * HOUR }, warmth), main = advice(f, ens, windows(now, f.tz, units).wear[0], warmth);
    return next.items && main.items && next.items !== main.items ? 'Next 3 hours: ' + next.items + '.' : null;
  }
  const wetHour = h => h.rain >= 0.2 || h.snow >= 0.1;                   // a total is stamped at the end of its hour
  function wetSoon(f, now, units) {
    const ahead = f.hours.filter(h => h.t > now);
    if (!ahead.length || wetHour(ahead[0])) return null;
    const h = ahead.find(x => wetHour(x) && x.t - HOUR <= now + 3 * HOUR);
    if (!h) return null;
    const z = zoned(h.t - HOUR, f.tz);
    return (h.snow >= 0.1 ? 'Snow' : 'Rain') + ' starts around ' + clock(z.h, z.m, units) + '.';
  }
  // Mild days with a cold night are when frost is news; in winter it is not said.
  function frost(f, now, units) {
    const p = zoned(now, f.tz), date = p.h < 9 ? p.date : addDays(p.date, 1), d = f.days.find(x => x.date === date);
    const early = f.hours.filter(h => { const z = zoned(h.t, f.tz); return z.date === date && z.h < 9 && has(h.temp); }).map(h => h.temp);
    const lo = early.length ? Math.min(...early) : null;
    if (!d || !has(lo) || !has(d.hi) || lo > 2 || d.hi < 8) return null;
    return 'Frost possible early ' + (date === p.date ? 'today' : dateText(date, { weekday: 'long' })) + ': low ' + temp(lo, units) + '\u00b0. Cover tender plants.';
  }
  const dateText = (date, style) => new Intl.DateTimeFormat('en-GB', Object.assign({ timeZone: 'UTC' }, style)).format(new Date(utc(date, 12))).replace(',', '');
  const trace = s => s.replace(/^0(\.0+)? \S+$/, 'a trace');
  const water = (mm, units) => trace(units === 'f' ? (mm / 25.4).toFixed(2) + ' in' : (mm < 10 ? Math.round(mm * 10) / 10 : round(mm)) + ' mm');
  const amount = (mm, cm, units) => [mm > 0 ? water(mm, units) + ' of rain' : null, cm > 0 ? trace(units === 'f' ? (cm / 2.54).toFixed(1) + ' in' : Math.round(cm * 10) / 10 + ' cm') + ' of snow' : null].filter(Boolean).join(' and ');
  // Today's weather as one line to paste elsewhere. It never names the place.
  function dayText(f, ens, now, warmth, units) {
    const date = zoned(now, f.tz).date, d = f.days.find(x => x.date === date);
    if (!d || !has(d.hi) || !has(d.lo)) return null;
    const deg = v => temp(v, units) + (units === 'f' ? ' \u00b0F' : ' \u00b0C'), sky = amount(d.rain, d.snow, units);
    const clothes = wear(f, ens, now, warmth, units).filter(w => w.text || w.thunder).map(w => (w.label && !/^From /.test(w.label) ? w.label + ': ' : '') + [w.text && w.text + '.', w.thunder].filter(Boolean).join(' '));
    return [dateText(date, { weekday: 'long', day: 'numeric', month: 'long' }) + ': high ' + deg(d.hi) + ', low ' + deg(d.lo) + (sky ? ', ' + sky : '') + '.', ...clothes].join(' ');
  }

  /* ---- the forecast log: the first forecast seen for each day, kept on this device ---- */
  const LOG_DAYS = 366, tenth = v => (has(v) ? Math.round(v * 10) / 10 : null);
  const logDay = (rows, d) => (rows.some(r => r[0] === d.date) ? rows : [...rows, [d.date, tenth(d.hi), tenth(d.lo), tenth(d.rain) || 0, tenth(d.snow) || 0]].slice(-LOG_DAYS));
  const csv = rows => ['date,high_c,low_c,rain_mm,snow_cm', ...rows.map(r => r.map(v => (has(v) ? v : '')).join(','))].join('\r\n') + '\r\n';
  const validRow = r => Array.isArray(r) && r.length === 5 && /^\d{4}-\d\d-\d\d$/.test(r[0]) && r.slice(1).every(v => v === null || has(num(v)));

  /* ---- a past date, air quality, and what yesterday's forecast said ---- */
  function pastText(j, date, units) {
    const d = j && j.daily, hi = cell(d, 'temperature_2m_max', 0), lo = cell(d, 'temperature_2m_min', 0), pr = cell(d, 'precipitation_sum', 0), name = dateText(date, { day: 'numeric', month: 'long', year: 'numeric' });
    if (!has(hi) || !has(lo)) return 'No data for ' + name + '.';
    return name + ': high ' + temp(hi, units) + '\u00b0, low ' + temp(lo, units) + '\u00b0, ' + (!has(pr) ? 'rain or snow unknown' : pr > 0 ? water(pr, units) + ' of rain or snow as water' : 'no rain or snow') + '.';
  }
  const km = (a, b, c, d) => Math.hypot((c - a) * 111.2, (d - b) * 111.2 * Math.cos((a + c) * Math.PI / 360));
  function readAqhi(j, p, now) {
    const got = list(j, 'features').map(x => {
      const q = x.properties || {}, at = x.geometry && x.geometry.coordinates, t = when(q.observation_datetime);
      return at && has(num(q.aqhi)) && has(t) && now - t < OLD_MS ? { d: km(p.lat, p.lon, at[1], at[0]), aqhi: Math.max(1, round(q.aqhi)), station: str(q.location_name_en), t } : null;
    }).filter(x => x && x.d <= 50).sort((a, b) => a.d - b.d)[0];
    return got ? { aqhi: got.aqhi, station: got.station, t: got.t } : null;
  }
  function readAirModel(j) {
    if (!j || !j.current) throw new TypeError('not air quality');
    return { us: num(j.current.us_aqi), eu: num(j.current.european_aqi) };
  }
  const band = (v, steps) => steps.find(s => v <= s[0])[1];
  const US_AIR = [[50, 'good'], [100, 'moderate'], [150, 'unhealthy for sensitive people'], [200, 'unhealthy'], [300, 'very unhealthy'], [Infinity, 'hazardous']];
  const EU_AIR = [[20, 'good'], [40, 'fair'], [60, 'moderate'], [80, 'poor'], [100, 'very poor'], [Infinity, 'extremely poor']];
  function airText(a, cc) {
    if (has(a.aqhi)) return 'Air quality: ' + band(a.aqhi, [[3, 'low'], [6, 'moderate'], [10, 'high'], [Infinity, 'very high']]) + ' health risk (AQHI ' + (a.aqhi > 10 ? '10+' : a.aqhi) + ', ' + a.station + ').';
    const us = cc === 'US' || cc === 'CA', v = us ? a.us : a.eu;
    return has(v) ? 'Air quality: ' + band(v, us ? US_AIR : EU_AIR) + ' (' + (us ? 'US' : 'European') + ' index ' + round(v) + ', model estimate).' : null;
  }
  // One answer holds today's run and the run of a day earlier, so both sides are the same model.
  function readPrevious(j) {
    const h = j && j.hourly, off = (j && num(j.utc_offset_seconds)) || 0, days = {}, out = {};
    list(h, 'time').forEach((t, i) => {
      const a = cell(h, 'temperature_2m', i), b = cell(h, 'temperature_2m_previous_day1', i);
      if (has(a) && has(b)) (days[dayOf(t, off)] = days[dayOf(t, off)] || []).push([a, b]);
    });
    for (const k in days) if (days[k].length >= 23) out[k] = { hi: max(days[k].map(v => v[0])), lo: min(days[k].map(v => v[0])), wasHi: max(days[k].map(v => v[1])), wasLo: min(days[k].map(v => v[1])) };
    return out;
  }
  function sinceYesterday(x, units) {
    if (!x) return null;
    if (Math.abs(x.hi - x.wasHi) < 2 && Math.abs(x.lo - x.wasLo) < 2) return "Much the same as yesterday's forecast.";
    const two = (hi, lo) => 'high ' + temp(hi, units) + '\u00b0, low ' + temp(lo, units) + '\u00b0';
    return "Yesterday's forecast for this day: " + two(x.wasHi, x.wasLo) + '. Now: ' + two(x.hi, x.lo) + '.';
  }

  /* ---- safety notes: Environment Canada's wind chill, humidex and UV scales ---- */
  function windChill(t, v) {
    if (!has(t) || !has(v) || t > 0) return null;
    if (v < 5) return t + ((-1.59 + 0.1345 * t) / 5) * v;
    const p = Math.pow(v, 0.16); return 13.12 + 0.6215 * t - 11.37 * p + 0.3965 * t * p;
  }
  const humidex = (t, d) => (has(t) && has(d) ? t + 0.5555 * (6.11 * Math.exp(5417.753 * (1 / 273.16 - 1 / (273.15 + d))) - 10) : null);
  const COLD = [[-55, 'Exposed skin can freeze in less than 2 minutes'], [-48, 'Exposed skin can freeze in 2 to 5 minutes'], [-40, 'Exposed skin can freeze in 5 to 10 minutes'], [-28, 'Exposed skin can freeze in 10 to 30 minutes']];
  function cold(hours, units) {
    let worst = null, at = null;
    for (const h of hours) { const c = windChill(h.temp, h.wind); if (has(c) && (!has(worst) || c < worst)) { worst = c; at = h; } }
    if (!has(worst) || round(worst) > -10) return null;
    const v = round(worst), band = COLD.find(b => v <= b[0]);
    return { kind: 'cold', text: 'Wind chill ' + (units === 'f' ? temp(worst, 'f') + ' \u00b0F' : v) + '. ' + (band ? band[1] + '.' + (at.wind > 50 ? ' In wind this strong it can be faster.' : '') : 'Frostbite is possible if you are out for long periods without enough cover.') };
  }
  function heat(hours, units) {
    let worst = null, name = null;
    for (const h of hours) {
      const x = humidex(h.temp, h.dew), use = has(x) && h.temp >= 20 && x >= h.temp + 1, v = use ? x : h.temp;
      if (has(v) && (!has(worst) || v > worst)) { worst = v; name = use ? 'Humidex' : 'Air temperature'; }
    }
    if (!has(worst) || round(worst) < 30) return null;
    const v = round(worst), shown = name === 'Humidex' || units !== 'f' ? v : temp(worst, 'f') + ' \u00b0F';
    return { kind: 'heat', text: name + ' ' + shown + '. ' + (v >= 46 ? 'Dangerous: heat stroke possible. Avoid exertion, drink water and stay in the shade or somewhere cool.' : v >= 40 ? 'Great discomfort: avoid exertion, drink water and stay in the shade.' : 'Some discomfort: drink water, use shade and keep exercise light.') };
  }
  function sun(hours) {
    const v = max(vals(hours.map(h => h.uv)));
    return has(v) && round(v) >= 3 ? { kind: 'sun', text: 'UV ' + round(v) + ': wear a hat, covering clothes and sunscreen.' } : null;
  }
  function gaps(m, s) {                                                    // a quantity with no value at all is named, never read as none
    const none = (hours, k) => hours.length > 0 && !hours.some(h => has(h[k])), freezing = m.filter(h => has(h.temp) && h.temp <= 0), hot = m.filter(h => has(h.temp) && h.temp >= 20);
    const l = [none(s, 'rain') || none(s, 'snow') ? 'rain or snow' : null, none(s, 'gust') ? 'wind gusts' : null, none(freezing, 'wind') ? 'wind chill' : null, none(hot, 'dew') ? 'humidex' : null, none(m, 'uv') ? 'UV' : null].filter(Boolean);
    const said = l.length > 1 ? l.slice(0, -1).join(', ') + ' and ' + l[l.length - 1] : l[0];
    return said ? { kind: 'gap', text: said.charAt(0).toUpperCase() + said.slice(1) + ' could not be checked.' } : null;
  }
  function safety(f, now, units) {
    return windows(now, f.tz, units).safe.map(w => {
      const m = moments(f.hours, w);
      const notes = vals(m.map(h => h.temp)).length ? [cold(m, units), heat(m, units), sun(m), gaps(m, spans(f.hours, w))].filter(Boolean) : [{ kind: 'gap', text: 'Cold, heat and sun could not be checked.' }];
      return { label: w.label, notes };
    });
  }

  /* ---- official warnings, text unchanged ---- */
  const US = ['US', 'PR', 'GU', 'VI', 'AS', 'MP', 'FM', 'MH', 'PW'];     // the US service also warns for Micronesia, the Marshall Islands and Palau
  const services = p => (p.cc === 'CA' ? ['ca'] : US.includes(p.cc) ? ['us'] : p.cc === 'DE' ? ['de'] : p.cc === 'HK' ? ['hk'] : p.cc === 'NO' || p.cc === 'SJ' ? ['no'] : p.cc ? []
    : p.tz === 'Asia/Hong_Kong' ? ['hk'] : p.tz === 'Europe/Berlin' ? ['de'] : p.tz === 'Europe/Oslo' || p.tz === 'Arctic/Longyearbyen' ? ['no'] : ['ca', 'us']);
  const CA_ZONES = ['Toronto', 'Vancouver', 'Edmonton', 'Winnipeg', 'Halifax', 'St_Johns', 'Regina', 'Montreal', 'Moncton', 'Whitehorse', 'Yellowknife', 'Iqaluit', 'Rankin_Inlet', 'Resolute', 'Cambridge_Bay', 'Inuvik', 'Dawson', 'Dawson_Creek', 'Fort_Nelson', 'Creston', 'Swift_Current', 'Glace_Bay', 'Goose_Bay', 'Atikokan', 'Thunder_Bay', 'Nipigon', 'Rainy_River', 'Pangnirtung', 'Blanc-Sablon', 'Coral_Harbour'].map(z => 'America/' + z);
  // us is 'ok' or 'out' (the service answers "out of bounds" outside the United States); caCount is how many Canadian warnings came back.
  const covered = (p, caCount, us) => services(p).length > 0 && (Boolean(p.cc) || /^(de|no|hk)$/.test(services(p)[0]) || us === 'ok' || caCount > 0 || CA_ZONES.includes(p.tz));
  // Which air quality scale a spot gets: its country, or the US one when the US or Canada answers for a phone location.
  function airCountry(p, tz, al) {
    const q = Object.assign({}, p, { tz });
    return p.cc || (services(q).includes('ca') && covered(q, al.ca ? al.ca.list.length : 0, al.us && !al.us.outside ? 'ok' : 'out') ? 'US' : null);
  }
  const moved = (a, b) => Math.abs(a.lat - b.lat) > 0.2 || Math.abs(a.lon - b.lon) > 0.3;   // about 20 km; less is the phone drifting
  const when = s => { const t = typeof s === 'string' ? Date.parse(s) : NaN; return isFinite(t) ? t : null; };
  const str = s => (typeof s === 'string' ? s : '');
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
  const CA_LEVEL = { warning: 3, watch: 2, advisory: 1 }, CA_COLOURS = ['yellow', 'orange', 'red'], US_LEVEL = { Extreme: 4, Severe: 3, Moderate: 2, Minor: 1 };
  const inRing = (x, y, r) => r.reduce((c, [a, b], i) => { const [d, e] = r[(i + 1) % r.length]; return (b > y) !== (e > y) && x < (d - a) * (y - b) / (e - b) + a ? !c : c; }, false);
  // Does a warning's area cover the place? An area that cannot be read counts as covering it.
  function covers(g, p) {
    const polygons = g && g.type === 'Polygon' ? [g.coordinates] : g && g.type === 'MultiPolygon' ? g.coordinates : null;
    return !polygons || polygons.some(([outer, ...holes]) => inRing(p.lon, p.lat, outer) && !holes.some(h => inRing(p.lon, p.lat, h)));
  }
  // Germany (DWD through Bright Sky) and Norway (MET Norway), English text where the service writes it.
  const join = parts => parts.map(str).filter(Boolean).join('\n\n');
  const severity = s => US_LEVEL[cap(str(s).toLowerCase())] || 0;
  function readDE(j) {
    const area = str(j.location && j.location.name);
    return list(j, 'alerts').filter(a => a.status === 'actual').map(a => ({ id: String(a.alert_id), country: 'de', colour: '', name: cap(str(a.event_en)) || 'Weather alert', area, agency: 'Deutscher Wetterdienst', text: join([a.headline_en, a.description_en, a.instruction_en]), start: when(a.onset), end: when(a.expires), expires: null, level: severity(a.severity) }));
  }
  function readNO(j) {
    return list(j, 'features').map(x => {
      const p = x.properties || {};
      if (p.status !== 'Actual' || p.type === 'Cancel') return null;
      const colour = CA_COLOURS.find(c => c === str(p.riskMatrixColor).toLowerCase()) || '';
      return { id: str(p.id), country: 'no', colour, name: cap(str(p.eventAwarenessName)) || 'Weather alert', area: str(p.area), agency: 'MET Norway', text: join([p.description, p.consequences, p.instruction]), start: when(x.when && x.when.interval && x.when.interval[0]), end: when(x.when && x.when.interval && x.when.interval[1]), expires: null, level: severity(p.severity) };
    }).filter(Boolean);
  }
  // Hong Kong: the warnings summary, whole territory, headline only.
  function readHK(j) {
    return Object.values(j || {}).filter(w => w && str(w.name) && w.actionCode !== 'CANCEL').map(w => {
      const type = str(w.type), code = str(w.code);
      return { id: 'hk-' + code, country: 'hk', colour: '', name: str(w.name) + (type ? ': ' + type : ''), area: 'Hong Kong', agency: 'Hong Kong Observatory', text: '', start: when(w.issueTime), end: when(w.expireTime), expires: null, level: type === 'Black' || /^TC(8|9|10)/.test(code) ? 4 : type === 'Red' ? 3 : 2 };
    });
  }
  function readAlerts(country, j, place) {
    if (country === 'hk') return readHK(j);
    if (country === 'de') return readDE(j);
    if (country === 'no') return readNO(j);
    let features = list(j, 'features');
    if (country === 'ca' && place) {                                        // Canada is asked by box, which reaches into neighbouring areas
      const here = features.filter(x => covers(x.geometry, place));
      features = here.length ? here : features.map(x => Object.assign({}, x, { nearby: true }));
    }
    return features.map(x => {
      const p = x.properties || {};
      if (country === 'ca') {
        if (str(p.status_en).toLowerCase() === 'ended') return null;
        const colour = CA_COLOURS.find(c => c === str(p.risk_colour_en).toLowerCase()) || '';
        return { id: str(x.id), country, colour, name: cap(str(p.alert_name_en)) || 'Weather alert', area: (x.nearby ? 'Nearby: ' : '') + str(p.feature_name_en), agency: 'Environment and Climate Change Canada', text: str(p.alert_text_en), end: when(p.event_end_datetime), expires: when(p.expiration_datetime), level: CA_LEVEL[str(p.alert_type)] || 0 };
      }
      const codes = ((p.parameters && p.parameters.VTEC) || []).map(v => (/^\/[A-Z]\.([A-Z]{3})\./.exec(v) || [])[1]);
      if (['Test', 'Exercise', 'System', 'Draft'].includes(p.status) || p.messageType === 'Cancel' || p.urgency === 'Past' || (codes.length && codes.every(c => ['UPG', 'CAN', 'EXP'].includes(c)))) return null;
      return { id: str(p.id || x.id), country, colour: '', name: str(p.event) || 'Weather alert', area: str(p.areaDesc), agency: str(p.senderName) || 'National Weather Service', text: [p.headline, p.description, p.instruction].map(str).filter(Boolean).join('\n\n'), end: when(p.ends), expires: when(p.expires), level: US_LEVEL[p.severity] || 0 };
    }).filter(Boolean);
  }
  const rank = a => CA_COLOURS.indexOf(a.colour);                             // saved and US warnings have no colour and rank last
  const live = (alerts, now) => alerts.filter(a => { const end = has(a.end) ? a.end : a.expires; return !has(end) || now < end; })
    .map(a => Object.assign({}, a, { mayChange: has(a.expires) && now >= a.expires })).sort((a, b) => rank(b) - rank(a) || b.level - a.level);

  /* ---- age, saved state, backup ---- */
  const old = (taken, now) => !has(taken) || now - taken >= OLD_MS;
  const age = ms => (ms < 60e3 ? 'Updated just now' : ms < HOUR ? 'Updated ' + Math.floor(ms / 60e3) + ' min ago' : ms < 48 * HOUR ? 'Updated ' + Math.floor(ms / HOUR) + ' h ago' : 'Updated ' + Math.floor(ms / (24 * HOUR)) + ' days ago');
  const firstUnits = lang => (lang === 'en-US' ? 'f' : 'c');
  function validPlace(p) {
    if (!p || typeof p !== 'object' || typeof p.id !== 'string' || !p.id || typeof p.name !== 'string' || !p.name || !has(num(p.lat)) || !has(num(p.lon)) || Math.abs(p.lat) > 90 || Math.abs(p.lon) > 180) return false;
    if ([p.id, p.name, p.region, p.country, p.admin2, p.admin3, p.admin4, p.kind].some(s => has(s) && (typeof s !== 'string' || s.length > 120)) || !(p.cc === null || (typeof p.cc === 'string' && /^[A-Z]{2}$/.test(p.cc)))) return false;
    if (p.tz !== null) { try { zoned(0, p.tz); } catch (e) { return false; } }
    return true;
  }
  const place = p => Object.assign({ id: p.id, name: p.name, region: p.region || '', country: p.country || '', cc: p.cc, lat: coord(p.lat), lon: coord(p.lon), tz: p.tz }, ...['admin2', 'admin3', 'admin4', 'kind'].map(k => p[k] ? { [k]: String(p[k]).slice(0, 120) } : null), /^[a-z]{3}$/.test(p.iata) ? { iata: p.iata } : null, p.mine === true ? { mine: true } : null);

  /* ---- own names and order for saved places ---- */
  function rename(list, id, name) {                                       // a new list, or null when there is nothing to call it
    const n = String(name).replace(/[\p{Cc}\p{Cf}]/gu, '').replace(/\s+/g, ' ').trim().slice(0, 120);
    return n ? list.map(p => (p.id === id ? Object.assign({}, p, { name: n, mine: true }) : p)) : null;
  }
  function shift(list, id, by) {
    const i = list.findIndex(p => p.id === id), j = i + by;
    if (i < 0 || j < 0 || j >= list.length) return null;
    const out = list.slice(); out[i] = list[j]; out[j] = list[i]; return out;
  }
  // The same place saved again keeps its own name, unless the spot (your location, a linked airport) has moved.
  const keptName = (old, p) => (old.mine && !moved(old, p) ? Object.assign({}, p, { name: old.name, mine: true }) : p);

  /* ---- golden hour: sun height from the US Naval Observatory's approximate solar coordinates ---- */
  const RAD = Math.PI / 180;
  function sunHeight(ms, lat, lon) {
    const d = ms / 864e5 - 10957.5, g = (357.529 + 0.98560028 * d) * RAD;
    const l = (280.459 + 0.98564736 * d + 1.915 * Math.sin(g) + 0.020 * Math.sin(2 * g)) * RAD, e = (23.439 - 0.00000036 * d) * RAD;
    const ra = Math.atan2(Math.cos(e) * Math.sin(l), Math.cos(l)), dec = Math.asin(Math.sin(e) * Math.sin(l));
    const ha = (280.46061837 + 360.98564736629 * d + lon) * RAD - ra;
    return Math.asin(Math.sin(lat * RAD) * Math.sin(dec) + Math.cos(lat * RAD) * Math.cos(dec) * Math.cos(ha)) / RAD;
  }
  // The next spell, or the one going on, with the sun between 4 degrees below and 6 degrees above the horizon.
  function goldenHour(now, lat, lon) {
    const low = t => { const h = sunHeight(t, lat, lon); return h >= -4 && h <= 6; };
    const M = 60e3, start = now - (now % M);
    let from = null;
    if (low(start)) { from = start; while (from > start - 24 * HOUR && low(from - M)) from -= M; }
    else for (let t = start + M; t <= start + 36 * HOUR; t += M) if (low(t)) { from = t; break; }
    if (from === null) return null;
    let to = from; while (to < from + 24 * HOUR && low(to + M)) to += M;
    return { from, to, part: sunHeight(to, lat, lon) > sunHeight(from, lat, lon) ? 'morning' : 'evening' };
  }
  function goldenText(now, lat, lon, tz, units) {
    const g = goldenHour(now, lat, lon);
    if (!g) return 'No golden hour in the next day and a half: the sun stays too high or too low.';
    if (g.to - g.from >= 6 * HOUR) return 'The sun stays low for hours at this time of year: soft light much of the day, cloud allowing.';
    const time = t => { const z = zoned(t, tz); return clock(z.h, z.m, units); };
    if (g.from <= now) return 'Golden hour now, until about ' + time(g.to) + '. Cloud can hide it.';
    const today = zoned(g.from, tz).date === zoned(now, tz).date;
    return 'Golden hour: about ' + time(g.from) + ' to ' + time(g.to) + (today ? ' this ' : ' tomorrow ') + g.part + '. Cloud can hide it.';
  }
  function plantHint(f, now, units) {
    const date = zoned(now, f.tz).date, next = f.days.filter(d => d.date > date && d.date <= addDays(date, 7) && has(d.lo));
    if (!next.length) return 'Frost could not be checked.';
    const cold = next.filter(d => d.lo <= 2), deg = v => temp(v, units) + '\u00b0';
    if (!cold.length) return 'No low of ' + deg(2) + ' or less in the next ' + next.length + ' forecast days. Frost can still form in low, open spots.';
    return 'Frost possible on ' + cold.length + ' of the next ' + next.length + ' days, first on ' + dateText(cold[0].date, { weekday: 'long' }) + ' (low ' + deg(cold[0].lo) + '). Hold tender plants back or cover them.';
  }

  /* ---- the wind globe: a coarse grid of current winds, every 20 degrees from 60 south to 60 north ---- */
  const LATS = [-60, -40, -20, 0, 20, 40, 60], GRID = LATS.flatMap(lat => Array.from({ length: 18 }, (_, i) => [lat, i * 20 - 180]));
  function readWind(j) {                                                  // one entry per grid point, then one for the saved place
    if (!Array.isArray(j) || j.length !== GRID.length + 1) throw new TypeError('not a wind grid');
    const all = j.map(x => { const c = (x && x.current) || {}, s = num(c.wind_speed_10m), d = num(c.wind_direction_10m); return s === null || d === null ? null : { s, d }; });
    if (!all.some(Boolean)) throw new TypeError('no winds');
    return { here: all.pop(), points: all };
  }
  // Eastward and northward speed at any spot, weighted from the four grid points around it. Direction is where the wind comes from.
  function windAt(w, lat, lon) {
    if (lat < -60 || lat > 60) return null;
    const y = (lat + 60) / 20, x = ((((lon + 180) % 360) + 360) % 360) / 20, y0 = Math.min(Math.floor(y), LATS.length - 2), x0 = Math.floor(x) % 18;
    let u = 0, v = 0, total = 0;
    for (const [dy, dx] of [[0, 0], [0, 1], [1, 0], [1, 1]]) {
      const p = w.points[(y0 + dy) * 18 + ((x0 + dx) % 18)], k = (dy ? y - y0 : 1 - (y - y0)) * (dx ? x - Math.floor(x) : 1 - (x - Math.floor(x)));
      if (p) { u -= k * p.s * Math.sin(p.d * RAD); v -= k * p.s * Math.cos(p.d * RAD); total += k; }
    }
    return total > 0 ? [u / total, v / total] : null;
  }
  const FROM = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'];
  function windText(w, units) {
    let top = -1;
    w.points.forEach((p, i) => { if (p && (top < 0 || p.s > w.points[top].s)) top = i; });
    const [lat, lon] = GRID[top], where = Math.abs(lat) + '\u00b0 ' + (lat < 0 ? 'S' : 'N') + ', ' + Math.abs(lon) + '\u00b0 ' + (lon < 0 ? 'W' : 'E');
    const here = w.here ? 'At your place: ' + speed(w.here.s, units) + ' from the ' + FROM[Math.round(w.here.d / 45) % 8] + '. ' : '';
    return here + 'Strongest on the grid: ' + speed(w.points[top].s, units) + ' near ' + where + '.';
  }
  // A globe seen from above (lat0, lon0): x right and y up in -1..1, or null on the far side.
  function ortho(lat, lon, lat0, lon0) {
    const a = lat * RAD, c = lat0 * RAD, dl = (lon - lon0) * RAD;
    if (Math.sin(c) * Math.sin(a) + Math.cos(c) * Math.cos(a) * Math.cos(dl) < -1e-9) return null;
    return [Math.cos(a) * Math.sin(dl) || 0, (Math.cos(c) * Math.sin(a) - Math.sin(c) * Math.cos(a) * Math.cos(dl)) || 0];
  }
  const fold = s => String(s || '').trim().replace(/\s+/g, ' ');
  const hintOf = s => HINT[fold(s).toLowerCase()] || '';
  function parseSearch(q) {
    const raw = fold(q).slice(0, 80), comma = raw.indexOf(',');
    if (comma > 0) return { name: fold(raw.slice(0, comma)), hint: fold(raw.slice(comma + 1)) };
    const parts = raw.split(' ');
    if (parts.length >= 3 && hintOf(parts.slice(-2).join(' '))) return { name: parts.slice(0, -2).join(' '), hint: parts.slice(-2).join(' ') };
    if (parts.length >= 2 && hintOf(parts[parts.length - 1])) return { name: parts.slice(0, -1).join(' '), hint: parts[parts.length - 1] };
    return { name: raw, hint: '' };
  }
  const searchQuery = q => { const look = parseSearch(q); return look.hint ? look.name + ', ' + look.hint : look.name; };
  function filterSearch(places, hint) {
    const bits = fold(hint).split(',').map(fold).filter(Boolean); if (!bits.length) return places;
    return places.filter(p => bits.every(bit => {
      const want = hintOf(bit) || bit.toLowerCase();
      return [p.region, p.country].some(v => { const s = fold(v).toLowerCase(); return s === want || s === bit.toLowerCase(); });
    }));
  }
  function readSearch(list) {
    const out = [];
    for (const p of list) if (out.length < SEARCH_MAX && validPlace(p) && !out.some(q => q.id === p.id)) out.push(place(p));
    return out;
  }
  const KIND = { PK: 'peak', AIRP: 'airport', AIRH: 'heliport', DAM: 'dam', PRK: 'park', PPL: 'town', PPLA: 'town', PPLA2: 'town', PPLA3: 'town', PPLC: 'town' };
  const baseLabel = p => [p.name, p.region, p.country].filter(Boolean).join(', ');
  function placeLabel(p, list) {
    const base = baseLabel(p), same = (list || []).filter(q => baseLabel(q) === base);
    if (same.length < 2) return base;
    for (const k of ['admin2', 'admin3', 'admin4']) {
      if (new Set(same.map(q => q[k] || '')).size > 1 && p[k]) return base + ', ' + p[k];
    }
    if (new Set(same.map(q => q.kind || '')).size > 1 && p.kind) return base + ', ' + (KIND[p.kind] || String(p.kind).toLowerCase());
    return base + ', ' + coord(p.lat) + ', ' + coord(p.lon);
  }
  const looksPostal = q => {
    const s = fold(q).toUpperCase();
    return /^\d{5}(?:-\d{4})?$/.test(s) || /^[ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z](?: ?\d[ABCEGHJ-NPRSTV-Z]\d)?$/.test(s);
  };
  const searchMiss = q => looksPostal(q) ? 'No place found for that postal code. Try the city or town name.' : 'No place found. Check the spelling, or try a larger town nearby.';
  const codeQuery = q => /^[A-Za-z]{3}$/.test(fold(q));
  const rankSearch = (places, query) => codeQuery(query) ? places.slice().sort((a, b) => (b.kind === 'AIRP') - (a.kind === 'AIRP')) : places;
  const withSearchCode = (places, query) => {
    const code = fold(query).toLowerCase();
    if (!codeQuery(query)) return places;
    let first = true;
    return places.map(p => {
      if (p.kind !== 'AIRP' || !first) return p;
      first = false;
      return Object.assign({}, p, { iata: code });
    });
  };
  // A place another app put in the address: #at=lat,lon&name=...&cc=CA&iata=yyz. Anyone can write an address, so every part is checked.
  function fromLink(hash) {
    const q = new URLSearchParams(String(hash).slice(1));
    const at = /^(-?\d{1,2}(?:\.\d{1,8})?),(-?\d{1,3}(?:\.\d{1,8})?)$/.exec(q.get('at') || '');
    const name = (q.get('name') || '').replace(/[\p{Cc}\p{Cf}]/gu, '').trim().slice(0, 80), cc = q.get('cc') || '', iata = (q.get('iata') || '').toLowerCase();
    if (!at) return null;
    const p = { id: 'airport', name, region: '', country: '', cc: /^[A-Z]{2}$/.test(cc) ? cc : null, lat: Number(at[1]), lon: Number(at[2]), tz: null, iata };
    return validPlace(p) ? place(p) : null;
  }
  const unique = a => new Set(a.map(p => p.id)).size === a.length;
  const UNITS = ['c', 'f'], WARMTH = [-1, 0, 1];
  function cleanLog(places, log) {
    const out = {};
    for (const p of places) { const rows = log && Array.isArray(log[p.id]) ? log[p.id].filter(validRow) : []; if (rows.length) out[p.id] = rows.slice(-LOG_DAYS); }
    return out;
  }
  function readState(text, units) {
    const s = { schema: 1, places: [], activeId: null, units, warmth: 0, cache: {}, log: {} };
    let j = null; try { j = JSON.parse(text); } catch (e) { return s; }
    if (!j || j.schema !== 1 || !Array.isArray(j.places)) return s;
    for (const p of j.places) if (s.places.length < MAX_PLACES && validPlace(p) && !s.places.some(q => q.id === p.id)) s.places.push(place(p));
    s.activeId = s.places.some(p => p.id === j.activeId) ? j.activeId : s.places.length ? s.places[0].id : null;
    if (UNITS.includes(j.units)) s.units = j.units;
    if (WARMTH.includes(j.warmth)) s.warmth = j.warmth;
    if (j.cache && typeof j.cache === 'object' && !Array.isArray(j.cache)) s.cache = j.cache;
    s.log = cleanLog(s.places, j.log);
    return s;
  }
  const validBackup = b => Boolean(b && b.app === 'drizzlediva-weather' && b.schema === 1 && Array.isArray(b.places) && b.places.length <= MAX_PLACES && b.places.every(validPlace) && unique(b.places) &&
    UNITS.includes(b.units) && WARMTH.includes(b.warmth) && (b.places.length ? b.places.some(p => p.id === b.activeId) : b.activeId === null));

  /* ---- past-weather playthings ---- */
  function monthly(j) {                                                   // twelve months of averages from daily archive rows
    const d = j && j.daily, time = list(d, 'time'), off = num(j.utc_offset_seconds) || 0;
    const m = Array.from({ length: 12 }, () => ({ hi: [], lo: [], light: [], wet: 0, seen: 0, years: new Set() }));
    time.forEach((t, i) => {
      const date = dayOf(t, off), x = m[+date.slice(5, 7) - 1], hi = cell(d, 'temperature_2m_max', i), lo = cell(d, 'temperature_2m_min', i), pr = cell(d, 'precipitation_sum', i), dl = cell(d, 'daylight_duration', i);
      if (has(hi)) x.hi.push(hi); if (has(lo)) x.lo.push(lo); if (has(dl)) x.light.push(dl / 3600);
      if (has(pr)) { x.seen++; x.years.add(date.slice(0, 4)); if (pr >= 1) x.wet++; }
    });
    return m.map(x => ({ hi: mean(x.hi), lo: mean(x.lo), wet: x.seen ? x.wet / x.years.size : null, light: mean(x.light) }));
  }
  const YARN_TOPS = [-10, 0, 10, 15, 20, 25, 30];                          // degrees Celsius; a day exactly on a line takes the warmer colour
  const YARN = [['#1b2a5e', 'Navy'], ['#2f6fd6', 'Blue'], ['#17a2a0', 'Teal'], ['#3f9b45', 'Green'], ['#f2d024', 'Yellow'], ['#f08a1d', 'Orange'], ['#d0342c', 'Red'], ['#7a1230', 'Maroon']];
  function yarnRange(i, units) {
    const d = v => temp(v, units) + '\u00b0';
    return i === 0 ? 'below ' + d(YARN_TOPS[0]) : i === YARN_TOPS.length ? d(YARN_TOPS[i - 1]) + ' or more' : d(YARN_TOPS[i - 1]) + ' to below ' + d(YARN_TOPS[i]);
  }
  function blanket(j) {
    const d = j && j.daily, off = (j && num(j.utc_offset_seconds)) || 0;
    return list(d, 'time').map((t, i) => { const v = cell(d, 'temperature_2m_max', i), at = has(v) ? YARN_TOPS.findIndex(top => v < top) : null; return { date: dayOf(t, off), temp: v, band: at === -1 ? YARN_TOPS.length : at }; });
  }
  function sunYear(j) {                                                    // kWh of sunlight on one square metre of the tilted face
    const v = vals(list(j && j.hourly, 'global_tilted_irradiance').map(num));
    if (v.length < 8000) throw new TypeError('not a whole year');
    return round(v.reduce((s, x) => s + x, 0) / 1000);
  }
  function solar(sun, kw, ratio, price, cost) {
    const kwh = round(sun * kw * ratio), money = round(kwh * price);
    return { kwh, money, years: money > 0 && cost > 0 ? Math.round(cost / money * 10) / 10 : null };
  }
  // The day of birth (from 1940, where the archive starts) and up to ten recent birthdays, all at least 6 days old.
  function birthdays(born, today) {
    const last = addDays(today, -6), out = [];
    if (born > last) return out;
    for (let y = +last.slice(0, 4); y > +born.slice(0, 4) && out.length < 10; y--) { const d = pastDate(born, y); if (d <= last && d >= '1940-01-01') out.unshift(d); }
    if (born >= '1940-01-01') out.unshift(born);
    return out;
  }

  const api = { monthly, YARN, yarnRange, blanket, sunYear, solar, birthdays, HOUR, OLD_MS, MAX_PLACES, SEARCH_MAX, MODELS, round, coord, temp, speed, zoned, at, addDays, floorHour, clock, until, readForecast, readEnsemble, readModels, readHistory, pastDate, usual, compare, pct, stretch, sure, share, shareText, kind, modelCount, dayInfo, windows, spans, wear, windChill, humidex, safety, services, covered, readAlerts, live, old, age, firstUnits, place, parseSearch, searchQuery, filterSearch, readSearch, placeLabel, looksPostal, searchMiss, rankSearch, withSearchCode, fromLink, readState, cleanLog, validBackup,
    soon, wetSoon, frost, airCountry, moved, rename, shift, keptName, sunHeight, goldenHour, goldenText, plantHint, GRID, readWind, windAt, windText, ortho, amount, water, dayText, logDay, csv, pastText, readAqhi, readAirModel, airText, readPrevious, sinceYesterday };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.DDLogic = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
