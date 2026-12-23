/* DrizzleDiva requests: addresses, timeout, one retry, a pause after "too many requests", and one request per address at a time. */
(function (root) {
  'use strict';
  const L = typeof module !== 'undefined' && module.exports ? require('./logic.js') : root.DDLogic;
  const HOSTS = ['api.open-meteo.com', 'ensemble-api.open-meteo.com', 'archive-api.open-meteo.com', 'geocoding-api.open-meteo.com', 'api.weather.gc.ca', 'api.weather.gov'];
  const spot = p => 'latitude=' + L.coord(p.lat) + '&longitude=' + L.coord(p.lon) + '&timezone=auto&timeformat=unixtime';
  const box = p => [p.lon - 0.05, p.lat - 0.05, p.lon + 0.05, p.lat + 0.05].map(L.coord).join(',');
  const urls = {
    forecast: p => 'https://api.open-meteo.com/v1/forecast?' + spot(p) + '&models=best_match,ecmwf_ifs&current=temperature_2m,apparent_temperature,weather_code,is_day' +
      '&hourly=temperature_2m,apparent_temperature,dew_point_2m,rain,showers,snowfall,wind_speed_10m,wind_gusts_10m,weather_code,uv_index' +
      '&daily=temperature_2m_max,temperature_2m_min,apparent_temperature_max,rain_sum,showers_sum,snowfall_sum,weather_code&forecast_days=8&forecast_hours=48',
    ensemble: p => 'https://ensemble-api.open-meteo.com/v1/ensemble?' + spot(p) + '&models=gem_global,ecmwf_ifs025,gfs_seamless&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&hourly=precipitation&forecast_days=8&forecast_hours=36',
    models: p => 'https://api.open-meteo.com/v1/forecast?' + spot(p) + '&models=' + L.MODELS.map(m => m[0]).join(',') + '&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&forecast_days=8',
    history: (p, date) => [1, 2, 3, 4, 5].map(n => {
      const year = +date.slice(0, 4) - n, c = L.pastDate(date, year);
      return { year, url: 'https://archive-api.open-meteo.com/v1/archive?' + spot(p) + '&models=ecmwf_ifs&daily=apparent_temperature_max&start_date=' + L.addDays(c, -3) + '&end_date=' + L.addDays(c, 10) };
    }),
    alerts: (service, p) => (service === 'ca' ? 'https://api.weather.gc.ca/collections/weather-alerts/items?f=json&limit=50&skipGeometry=true&bbox=' + box(p) : 'https://api.weather.gov/alerts/active?point=' + L.coord(p.lat) + ',' + L.coord(p.lon)),
    search: text => 'https://geocoding-api.open-meteo.com/v1/search?name=' + encodeURIComponent(text) + '&count=8&language=en&format=json'
  };
  const problem = kind => Object.assign(new Error(kind), { kind });

  function client(o) {
    const now = o.now || Date.now, wait = o.wait || (ms => new Promise(r => setTimeout(r, ms))), limit = o.timeout || 8000, paused = {}, open = {};
    async function once(url) {
      const stop = new AbortController(), timer = setTimeout(() => stop.abort(), limit);
      try {
        const r = await o.fetch(url, { signal: stop.signal, credentials: 'omit', referrerPolicy: 'no-referrer' });
        if (r.status === 429) { const s = Number(r.headers.get('retry-after')); paused[new URL(url).host] = now() + Math.max(60, s > 0 ? Math.min(s, 3600) : 0) * 1000; throw problem('busy'); }
        if (r.status >= 500) throw problem('server-now');
        let body; try { body = await r.json(); } catch (e) { throw problem(stop.signal.aborted ? 'slow' : r.ok ? 'bad' : 'server'); }
        if (r.status === 400 && /out of bounds/.test(String(body && body.detail))) return { outside: true };
        if (!r.ok) throw problem('server');
        return body;
      } catch (e) {
        throw e.kind ? e : problem(stop.signal.aborted ? 'slow' : 'offline');
      } finally { clearTimeout(timer); }
    }
    async function run(url) {
      if (paused[new URL(url).host] > now()) throw problem('busy');
      try { return await once(url); } catch (e) {
        if (!['server-now', 'slow', 'offline'].includes(e.kind)) throw e;
        await wait(600);
        try { return await once(url); } catch (again) { throw again.kind === 'server-now' ? problem('server') : again; }
      }
    }
    return { get: url => open[url] || (open[url] = run(url).finally(() => { delete open[url]; })) };
  }
  const api = { HOSTS, urls, client };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.DDApi = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
