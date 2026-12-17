// Property checks for the shared engines in sources/engine/: many seeded random cases per property, no dependencies.
// Run: node converge/tests/engine_properties.js [cases]   (test_engine_properties.py runs it). Prints one JSON line per property.
// A failure names the property and the first counterexample; the seed makes every run repeatable.
'use strict';
const path = require('path');
const ENG = path.join(__dirname, '..', '..', 'sources', 'engine');
const FSRS = require(path.join(ENG, 'ENGN-FSRS-5.js'));
const Sly = require(path.join(ENG, 'ENGN-SlySolve-Core.js'));
const TT = require(path.join(ENG, 'ENGN-TrimTuck-Tools.js'));

const CASES = Number(process.argv[2]) || 300;
const rng = Sly.mulberry32(20261216);
const int = (a, b) => a + Math.floor(rng() * (b - a + 1));
const pick = (xs) => xs[int(0, xs.length - 1)];
const DAY = FSRS.DAY;
let failed = 0;

function prop(name, gen, check) {
  for (let i = 0; i < CASES; i++) {
    const input = gen();
    let why;
    try { why = check(input); } catch (e) { why = 'threw ' + e.message; }
    if (why) {
      failed++;
      console.log(JSON.stringify({ property: name, ok: false, case: i, input, why }));
      return;
    }
  }
  console.log(JSON.stringify({ property: name, ok: true, cases: CASES }));
}

const fin = (x) => typeof x === 'number' && Number.isFinite(x);

// FSRS-5: a random review history (ratings 1..4 at increasing times, gaps from minutes to a year).
const history = () => {
  const out = [];
  let t = Date.UTC(2025, 0, 1) + int(0, 1e9);
  for (let k = int(1, 12); k > 0; k--) { t += pick([int(1, 3600) * 1000, int(1, 30) * DAY, int(30, 365) * DAY]); out.push([int(1, 4), t]); }
  return out;
};
prop('fsrs: every scheduled card is finite and well formed', history, (h) => {
  let c = null, reps = 0, lapses = 0;
  for (const [r, t] of h) {
    c = FSRS.scheduleCard(c, r, t);
    reps++; if (r === 1) lapses++;
    if (!(fin(c.s) && c.s >= 0.01)) return 'stability ' + c.s;
    if (!(fin(c.d) && c.d >= 1 && c.d <= 10)) return 'difficulty ' + c.d;
    if (!(fin(c.intervalDays) && c.intervalDays >= 1)) return 'interval ' + c.intervalDays;
    if (c.due !== c.last + c.intervalDays * DAY || c.last !== t) return 'due/last';
    if (c.reps !== reps || c.lapses !== lapses) return 'reps/lapses';
    if (c.state !== (r === 1 ? 'relearning' : 'review')) return 'state';
  }
});
prop('fsrs: a better rating never gives a shorter stability', history, (h) => {
  let c = null;
  for (const [r, t] of h.slice(0, -1)) c = FSRS.scheduleCard(c, r, t);
  const t = h[h.length - 1][1];
  const s = [1, 2, 3, 4].map((r) => FSRS.scheduleCard(c, r, t).s);
  const sameDay = c && (t - c.last) / DAY < 1;
  for (let r = sameDay ? 1 : 2; r < 4; r++) if (s[r - 1] > s[r] + 1e-9) return 'rating ' + r + ' > ' + (r + 1) + ': ' + s;
});
prop('fsrs: a rating that is not an integer 1..4 is refused', () => pick([0, 5, 2.5, -1, NaN, '3', null]), (r) => {
  try { FSRS.scheduleCard(null, r, 0); } catch (e) { return e instanceof RangeError ? '' : 'wrong error ' + e.name; }
  return 'accepted ' + r;
});
prop('fsrs: recall falls as time passes and is 1 at once', () => [int(1, 5000) / 100, int(0, 400), int(1, 400)], ([s, a, b]) => {
  if (Math.abs(FSRS.retrievability(0, s) - 1) > 1e-12) return 'not 1 at 0';
  const lo = Math.min(a, b), hi = Math.max(a, b);
  if (FSRS.retrievability(hi, s) > FSRS.retrievability(lo, s) + 1e-12) return 'rises';
});

// Fixed points of FSRS-5 itself, so a changed weight, decay or floor fails here and not only in a user's queue.
// First review: stability is the published FSRS-5 default W[rating-1]; difficulty is W4 - e^(W5(g-1)) + 1; 90% target.
prop('fsrs: first review matches the published FSRS-5 defaults', () => int(1, 4), (r) => {
  const c = FSRS.scheduleCard(null, r, 0), S0 = [0.40255, 1.18385, 3.173, 15.69105][r - 1];
  if (Math.abs(c.s - S0) > 1e-9) return 'stability ' + c.s + ' not ' + S0;
  if (Math.abs(c.d - Math.min(10, Math.max(1, 7.1949 - Math.exp(0.5345 * (r - 1)) + 1))) > 1e-9) return 'difficulty ' + c.d;
  if (Math.abs(FSRS.retrievability(c.s, c.s) - 0.9) > 1e-9) return 'recall at one stability is not 90%';
});
// Again, again, again within minutes: stability sinks to its 0.01 floor and stays there; difficulty stays at most 10.
prop('fsrs: repeated Again rests on the stability floor', () => int(30, 60), (k) => {
  let c = null, t = 0;
  for (let i = 0; i < k; i++) { c = FSRS.scheduleCard(c, 1, t); t += 60000; if (c.s < 0.01 || c.d > 10) return 'step ' + i; }
  if (c.s !== 0.01) return 'floor not reached: ' + c.s;
});

// SlySolve: every family, size and seed deals an unsolved board that its solution and its hints both solve.
const deal = () => {
  const f = Sly.FAMILIES[pick(Sly.ORDER)], n = pick(f.sizes), seed = 'p' + int(0, 1e9);
  return { id: f.id, n, seed, noise: Array.from({ length: int(0, n * n) }, () => int(0, n * n - 1)) };
};
prop('slysolve: same seed, same unsolved board; the solution solves it', deal, ({ id, n, seed }) => {
  const f = Sly.FAMILIES[id], a = f.start(seed, n), b = f.start(seed, n);
  if (a.cells.join() !== b.cells.join() || a.solution.join() !== b.solution.join()) return 'not deterministic';
  if (a.cells.length !== n * n) return 'size';
  if (f.solved(a.cells, n)) return 'dealt solved';
  if (!f.solved(Sly.boardOf(f, { seed, size: n, log: a.solution }), n)) return 'solution fails';
});
prop('slysolve: hints finish any game from any position', deal, ({ id, n, seed, noise }) => {
  const f = Sly.FAMILIES[id], log = noise.slice();
  for (let k = 0; k <= 2 * n * n; k++) {             // a cell needs at most p-1 presses; the largest p is 3 (Dials)
    if (f.solved(Sly.boardOf(f, { seed, size: n, log }), n)) return '';
    const h = f.hint(seed, n, log);
    if (!(Number.isInteger(h) && h >= 0 && h < n * n)) return 'hint ' + h + ' on an unsolved board';
    log.push(h);
  }
  return 'not solved after 2*n*n hints';
});
prop('slysolve: from the start, the hints take exactly par presses and the dealt solution no more', deal, ({ id, n, seed }) => {
  const f = Sly.FAMILIES[id], par = f.par(seed, n), log = [];
  if (!(Number.isInteger(par) && par >= 1)) return 'par ' + par;
  if (f.start(seed, n).solution.length !== par) return 'solution ' + f.start(seed, n).solution.length + ' vs par ' + par;
  while (!f.solved(Sly.boardOf(f, { seed, size: n, log }), n)) { if (log.length > par) return 'hints exceed par'; log.push(f.hint(seed, n, log)); }
  if (log.length !== par) return 'hints took ' + log.length + ', par ' + par;
});
prop('slysolve: a move leaves its input alone', deal, ({ id, n, seed, noise }) => {
  const f = Sly.FAMILIES[id], cells = f.start(seed, n).cells, copy = cells.slice();
  f.move(cells, n, noise.length ? noise[0] : 0);
  if (cells.join() !== copy.join()) return 'input changed';
});

// TrimTuck: crops stay inside the image; page ranges come back sorted, unique and in range, or are refused.
const odd = () => pick([int(-50, 500), NaN, undefined, null, '7', -0.5, 1e9, '']);
prop('trimtuck: a clamped crop is inside the image and at least 1x1', () => ({ W: int(1, 400), H: int(1, 400), c: { x: odd(), y: odd(), w: odd(), h: odd() } }), ({ W, H, c }) => {
  const r = TT.clampCrop(c, W, H);
  if (![r.x, r.y, r.w, r.h].every(Number.isInteger)) return 'not integers';
  if (r.x < 0 || r.y < 0 || r.w < 1 || r.h < 1 || r.x + r.w > W || r.y + r.h > H) return JSON.stringify(r);
});
prop('trimtuck: auto-trim finds a box inside the image', () => {
  const w = int(1, 12), h = int(1, 12), px = new Uint8ClampedArray(w * h * 4);
  for (let i = 0; i < px.length; i++) px[i] = rng() < 0.7 ? 255 : int(0, 255);
  return { w, h, px: Array.from(px), tol: int(0, 40) };
}, ({ w, h, px, tol }) => {
  const r = TT.autoTrimBox(Uint8ClampedArray.from(px), w, h, tol);
  if (r.x < 0 || r.y < 0 || r.w < 1 || r.h < 1 || r.x + r.w > w || r.y + r.h > h) return JSON.stringify(r);
});
prop('trimtuck: page ranges are sorted, unique and in range, or refused', () => {
  const total = int(1, 30), parts = [];
  for (let k = int(1, 4); k > 0; k--) parts.push(pick([String(int(0, 33)), int(0, 33) + '-' + int(0, 33), ' ' + int(1, 30) + ' ', 'x', '', '3-']));
  return { total, spec: parts.join(pick([',', ', ', ' , '])) };
}, ({ total, spec }) => {
  let out;
  try { out = TT.parsePageRanges(spec, total); } catch (e) { return e instanceof Error ? '' : 'non-Error throw'; }
  if (!out.length) return 'empty result';
  for (let i = 0; i < out.length; i++) {
    if (!Number.isInteger(out[i]) || out[i] < 0 || out[i] >= total) return 'out of range ' + out[i];
    if (i && out[i] <= out[i - 1]) return 'not sorted and unique';
  }
});

process.exitCode = failed ? 1 : 0;
