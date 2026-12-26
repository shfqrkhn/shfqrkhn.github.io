/* DrizzleDiva's GustyGlobe: current winds as moving streaks on a globe. Nothing is asked until the button is tapped, and nothing is saved. */
(function (root) {
  'use strict';
  root.DDGlobe = function (app) {
    const L = app.logic, $ = id => document.getElementById(id), canvas = $('globe'), g = canvas.getContext('2d');
    const still = matchMedia('(prefers-reduced-motion: reduce)');
    let wind = null, spot = '', place = null, taken = 0, lat0 = 0, lon0 = 0, playing = false, frame = 0, last = 0, dots = [], asked = 0;
    const spotOf = p => p.lat + ',' + p.lon;
    // Demo winds are invented: west winds in the middle latitudes, east winds near the equator.
    const invented = () => { const points = L.GRID.map(([lat, lon]) => ({ s: 12 + Math.abs(lat) / 2 + 6 * Math.abs(Math.sin(lon / 30)), d: Math.abs(lat) < 30 ? 90 + lat : 270 - lat / 3 })); return { points, here: { s: 18, d: 270 } }; };
    const fresh = () => ({ lat: Math.random() * 120 - 60, lon: Math.random() * 360 - 180, age: Math.floor(Math.random() * 60), tail: [] });
    function step(d) {
      const v = L.windAt(wind, d.lat, d.lon);
      if (!v || ++d.age > 80) return Object.assign(d, fresh(), { age: 0 });
      d.tail.push([d.lat, d.lon]); if (d.tail.length > 7) d.tail.shift();
      d.lat += v[1] * 0.04; d.lon += v[0] * 0.04 / Math.cos(d.lat * Math.PI / 180);
    }
    const colour = name => getComputedStyle(canvas).getPropertyValue(name).trim();
    function line(points, R) {                                               // [[lat, lon]]: the pen lifts on the far side
      let down = false;
      g.beginPath();
      for (const [lat, lon] of points) {
        const at = L.ortho(lat, lon, lat0, lon0);
        if (!at) { down = false; continue; }
        const x = R + at[0] * (R - 4), y = R - at[1] * (R - 4);
        if (down) g.lineTo(x, y); else g.moveTo(x, y);
        down = true;
      }
      g.stroke();
    }
    const between = (a, b) => Array.from({ length: 9 }, (_, i) => [a[0] + (b[0] - a[0]) * i / 8, a[1] + (b[1] - a[1]) * i / 8]);
    function paint() {
      if (!wind) return;
      const R = canvas.width / 2;
      g.clearRect(0, 0, 2 * R, 2 * R);
      g.lineCap = 'round';
      g.strokeStyle = colour('--line'); g.lineWidth = 1.5;
      g.beginPath(); g.arc(R, R, R - 4, 0, 2 * Math.PI); g.stroke();
      for (let lat = -60; lat <= 60; lat += 30) line(Array.from({ length: 73 }, (_, i) => [lat, i * 5 - 180]), R);
      for (let lon = -180; lon < 180; lon += 30) line(Array.from({ length: 37 }, (_, i) => [i * 5 - 90, lon]), R);
      g.strokeStyle = colour('--mut'); g.lineWidth = 2;
      for (const ring of root.DDLand) {
        const points = [];
        for (let i = 0; i + 3 < ring.length; i += 2) {
          if ((Math.abs(ring[i]) >= 180 && Math.abs(ring[i + 2]) >= 180) || (ring[i + 1] <= -89 && ring[i + 3] <= -89)) { line(points.splice(0), R); continue; }
          points.push(...between([ring[i + 1], ring[i]], [ring[i + 3], ring[i + 2]]));
        }
        line(points, R);
      }
      g.strokeStyle = colour('--acc'); g.lineWidth = 3;
      if (playing || !still.matches) for (const d of dots) line(d.tail, R);
      else for (let i = 0; i < L.GRID.length; i++) {                        // stand-still view: one arrow per grid point
        const p = wind.points[i], [lat, lon] = L.GRID[i];
        if (!p || !L.ortho(lat, lon, lat0, lon0)) continue;
        const a = p.d * Math.PI / 180, size = 3 + Math.min(p.s, 80) / 10, c = Math.cos(lat * Math.PI / 180) || 1;
        const tip = [lat - size * Math.cos(a), lon - size * Math.sin(a) / c], wing = turn => [tip[0] + size * 0.45 * Math.cos(a + turn), tip[1] + size * 0.45 * Math.sin(a + turn) / c];
        line([[lat, lon], tip], R); line([wing(0.6), tip, wing(-0.6)], R);
      }
      if (place && L.ortho(place.lat, place.lon, lat0, lon0)) {
        const at = L.ortho(place.lat, place.lon, lat0, lon0);
        g.fillStyle = colour('--fg'); g.beginPath(); g.arc(R + at[0] * (R - 4), R - at[1] * (R - 4), 8, 0, 2 * Math.PI); g.fill();
      }
    }
    function tick(now) {
      frame = 0;
      if (!playing || !wind) return;
      const box = canvas.getBoundingClientRect();
      if (now - last >= 40 && box.bottom > 0 && box.top < innerHeight) { last = now; dots.forEach(step); paint(); }
      frame = requestAnimationFrame(tick);
    }
    function play(on) {
      playing = on; $('wind-play').textContent = on ? 'Pause' : 'Play';
      if (frame) cancelAnimationFrame(frame);
      frame = on ? requestAnimationFrame(tick) : 0;
    }
    const home = () => { lat0 = Math.max(-60, Math.min(60, place.lat)); lon0 = place.lon; };
    function turn(dlat, dlon) { lat0 = Math.max(-90, Math.min(90, lat0 + dlat)); lon0 = ((lon0 + dlon + 540) % 360) - 180; paint(); }
    function clear() { asked++; wind = null; play(false); $('globe-box').hidden = true; $('spin').hidden = false; $('wind-text').textContent = ''; app.say($('wind-msg'), ''); }
    function show(w) {
      wind = w; home();
      dots = Array.from({ length: 420 }, fresh);
      for (let i = 0; i < 8; i++) dots.forEach(step);                        // streaks have a length from the first frame
      $('globe-box').hidden = false; $('spin').hidden = true;
      play(!still.matches); paint(); text();
    }
    const text = () => { if (wind) $('wind-text').textContent = L.windText(wind, app.units()) + (app.demo() ? ' Invented for the demo.' : ''); };
    async function spin() {
      const p = place, mine = ++asked;
      if (!p) return;
      if (app.demo()) { taken = Date.now(); return show(invented()); }
      app.say($('wind-msg'), 'Fetching the winds\u2026');
      try {
        const w = L.readWind(await app.get(app.url(p)));
        if (mine !== asked) return;
        app.say($('wind-msg'), ''); taken = Date.now(); show(w);
      } catch (e) { if (mine === asked) app.say($('wind-msg'), 'The winds could not be loaded. ' + app.why(e)); }
    }
    $('spin').addEventListener('click', spin);
    $('wind-play').addEventListener('click', () => { play(!playing); paint(); });
    for (const [id, dlat, dlon] of [['turn-west', 0, -30], ['turn-east', 0, 30], ['tilt-up', 20, 0], ['tilt-down', -20, 0]]) $(id).addEventListener('click', () => turn(dlat, dlon));
    $('turn-home').addEventListener('click', () => { home(); paint(); });
    return {
      clear,
      draw(p, tz, now) {                                                     // called on every redraw of the page
        if (spot !== spotOf(p) || (wind && L.old(taken, now))) { spot = spotOf(p); clear(); }
        place = p; text(); if (wind && !playing) paint();
      }
    };
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
