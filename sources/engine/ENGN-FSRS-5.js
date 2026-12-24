/*
 * Omnevum shared FSRS-5 spaced-repetition engine (ENGN-FSRS-5.js).
 * Promoted from ProjectPopQuiz (PMQ_FSRS) with lossless ladder migration for
 * Knowledge Distiller (KD-App) and legacy Leitner box progress states.
 *
 * Algorithm reference: Open Spaced Repetition FSRS-5
 * (github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm):
 * - Forgetting curve of FSRS-4.5 (DECAY -0.5, FACTOR 19/81)
 * - Initial stability w[G - 1] and initial difficulty w4 - e^(w5 * (G - 1)) + 1
 * - Linear-damped difficulty update with mean reversion to D0(4)
 * - Stability after success / failure as in FSRS-4.5/v4
 * - Same-day short-term stability as in FSRS-5
 * - Target retention 0.9 by default (scheduleCard, replay and dueList take an optional one), whole days, deterministic (no random fuzz)
 * Zero external dependencies.
 */
(function (global) {
  "use strict";

  var W = Object.freeze([
    0.40255, 1.18385, 3.173, 15.69105,
    7.1949, 0.5345, 1.4604, 0.0046,
    1.54575, 0.1192, 1.01925,
    1.9395, 0.11, 0.29605, 2.2698,
    0.2315, 2.9898,
    0.51655, 0.6621
  ]);
  var DECAY = -0.5;
  var FACTOR = 19 / 81;
  var RETENTION = 0.9;
  var DAY = 86400000;
  var LADDER_INTERVALS = Object.freeze([1, 3, 7, 21, 60]);

  function clampD(d) {
    return Math.min(10, Math.max(1, d));
  }

  function d0(g) {
    return W[4] - Math.exp(W[5] * (g - 1)) + 1;
  }

  function retrievability(elapsedDays, stability) {
    var t = Math.max(0, Number(elapsedDays) || 0);
    var s = Math.max(0.01, Number(stability) || 0.01);
    return Math.pow(1 + FACTOR * t / s, DECAY);
  }

  function interval(stability, targetRetention) {
    var s = Math.max(0.01, Number(stability) || 0.01);
    var ret = typeof targetRetention === "number" && targetRetention > 0 && targetRetention < 1
      ? targetRetention
      : RETENTION;
    return Math.min(36500, Math.max(1, Math.round(s / FACTOR * (Math.pow(ret, 1 / DECAY) - 1))));
  }

  function parseDateMs(value, fallbackMs) {
    if (typeof value === "number" && Number.isFinite(value)) {
      return value;
    }
    if (typeof value === "string") {
      var isoDay = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value.trim());
      if (isoDay) {
        return Date.UTC(Number(isoDay[1]), Number(isoDay[2]) - 1, Number(isoDay[3]));
      }
      var parsed = Date.parse(value);
      if (Number.isFinite(parsed)) {
        return parsed;
      }
    }
    return fallbackMs;
  }

  function step(card, rating, nowMs) {
    if (!Number.isInteger(rating) || rating < 1 || rating > 4) {
      throw new RangeError("FSRS rating must be an integer 1..4");
    }
    var t = typeof nowMs === "number" && Number.isFinite(nowMs) ? nowMs : Date.now();
    if (!card || typeof card !== "object" || typeof card.s !== "number" || !Number.isFinite(card.s)) {
      return {
        s: W[rating - 1],
        d: clampD(d0(rating)),
        last: t,
        reps: 1,
        lapses: rating === 1 ? 1 : 0
      };
    }
    var prevLast = typeof card.last === "number" && Number.isFinite(card.last) ? card.last : t;
    var el = Math.max(0, (t - prevLast) / DAY);
    var r = retrievability(el, card.s);
    var prevD = typeof card.d === "number" && Number.isFinite(card.d) ? clampD(card.d) : clampD(d0(3));
    var dp = prevD + (-W[6] * (rating - 3)) * (10 - prevD) / 9;
    var dn = clampD(W[7] * d0(4) + (1 - W[7]) * dp);
    var sn;
    if (el < 1) {
      sn = card.s * Math.exp(W[17] * (rating - 3 + W[18]));
    } else if (rating === 1) {
      sn = W[11] * Math.pow(prevD, -W[12]) * (Math.pow(card.s + 1, W[13]) - 1) * Math.exp(W[14] * (1 - r));
    } else {
      sn = card.s * (
        Math.exp(W[8]) *
        (11 - prevD) *
        Math.pow(card.s, -W[9]) *
        (Math.exp(W[10] * (1 - r)) - 1) *
        (rating === 2 ? W[15] : 1) *
        (rating === 4 ? W[16] : 1) +
        1
      );
    }
    var prevReps = Number.isInteger(card.reps) && card.reps >= 0 ? card.reps : 0;
    var prevLapses = Number.isInteger(card.lapses) && card.lapses >= 0 ? card.lapses : 0;
    return {
      s: Math.max(0.01, sn),
      d: dn,
      last: t,
      reps: prevReps + 1,
      lapses: prevLapses + (rating === 1 ? 1 : 0)
    };
  }

  function scheduleCard(card, rating, now, targetRetention) {
    var t = typeof now === "number" && Number.isFinite(now) ? now : Date.now();
    var next = step(card, rating, t);
    var ivl = interval(next.s, targetRetention);
    next.intervalDays = ivl;
    next.due = next.last + ivl * DAY;
    next.state = rating === 1 ? "relearning" : "review";
    if (card && typeof card === "object") {
      if (card.id !== undefined) next.id = card.id;
      if (card.q !== undefined) next.q = card.q;
    }
    return next;
  }

  function migrateLadderState(legacyCard, now) {
    var nowMs = typeof now === "number" && Number.isFinite(now) ? now : Date.now();
    if (!legacyCard || typeof legacyCard !== "object") {
      throw new TypeError("legacyCard must be an object");
    }
    // Idempotent pass-through when already in FSRS-5 shape.
    if (
      typeof legacyCard.s === "number" && Number.isFinite(legacyCard.s) &&
      typeof legacyCard.d === "number" && Number.isFinite(legacyCard.d) &&
      typeof legacyCard.last === "number" && Number.isFinite(legacyCard.last) &&
      typeof legacyCard.due === "number" && Number.isFinite(legacyCard.due)
    ) {
      var copy = {
        s: legacyCard.s,
        d: clampD(legacyCard.d),
        last: legacyCard.last,
        due: legacyCard.due,
        reps: Number.isInteger(legacyCard.reps) && legacyCard.reps >= 0 ? legacyCard.reps : 0,
        lapses: Number.isInteger(legacyCard.lapses) && legacyCard.lapses >= 0 ? legacyCard.lapses : 0,
        intervalDays: Number.isInteger(legacyCard.intervalDays) && legacyCard.intervalDays >= 1
          ? legacyCard.intervalDays
          : interval(legacyCard.s),
        state: legacyCard.state || "review"
      };
      if (legacyCard.migratedFrom !== undefined) copy.migratedFrom = legacyCard.migratedFrom;
      if (legacyCard.legacyBox !== undefined) copy.legacyBox = legacyCard.legacyBox;
      if (legacyCard.id !== undefined) copy.id = legacyCard.id;
      if (legacyCard.q !== undefined) copy.q = legacyCard.q;
      return copy;
    }

    var rawBox = legacyCard.box !== undefined ? legacyCard.box : legacyCard.b;
    var numericBox = Number.isFinite(Number(rawBox)) ? Math.floor(Number(rawBox)) : 1;
    var box = Math.min(LADDER_INTERVALS.length, Math.max(1, numericBox));
    var intervalDays = LADDER_INTERVALS[box - 1];
    // At RETENTION = 0.9 and FACTOR = 19/81, interval(s) = round(s), so s = intervalDays preserves spacing.
    var s = Math.max(W[0], intervalDays);
    var defaultDue = nowMs + intervalDays * DAY;
    var dueInput = legacyCard.due !== undefined ? legacyCard.due : legacyCard.d;
    var due = parseDateMs(dueInput, defaultDue);
    var last = parseDateMs(legacyCard.last, due - intervalDays * DAY);
    var reps = Number.isInteger(legacyCard.reps) && legacyCard.reps >= 0
      ? legacyCard.reps
      : (numericBox <= 0 ? 0 : box);
    var lapses = Number.isInteger(legacyCard.lapses) && legacyCard.lapses >= 0
      ? legacyCard.lapses
      : (legacyCard.status === "review" ? 1 : 0);
    var d = clampD(d0(3) + Math.min(2, lapses * 0.5) - (box - 1) * 0.25);

    var out = {
      s: s,
      d: d,
      last: last,
      due: due,
      reps: reps,
      lapses: lapses,
      intervalDays: intervalDays,
      state: reps > 0 ? "review" : "new",
      migratedFrom: "ladder",
      legacyBox: box
    };
    if (legacyCard.id !== undefined) out.id = legacyCard.id;
    if (legacyCard.q !== undefined) out.q = legacyCard.q;
    return out;
  }

  function replay(events, targetRetention) {
    var rated = [];
    (events || []).forEach(function (e, i) {
      if (e && Number.isInteger(e.r) && e.r >= 1 && e.r <= 4) {
        rated.push({ e: e, i: i });
      }
    });
    rated.sort(function (a, b) {
      return (a.e.t - b.e.t) ||
        (a.e.q < b.e.q ? -1 : a.e.q > b.e.q ? 1 : 0) ||
        (a.e.r - b.e.r) ||
        (a.i - b.i);
    });
    var cards = new Map();
    rated.forEach(function (item) {
      var e = item.e;
      var c = step(cards.get(e.q) || null, e.r, e.t);
      c.q = e.q;
      c.intervalDays = interval(c.s, targetRetention);
      c.due = c.last + c.intervalDays * DAY;
      c.state = e.r === 1 ? "relearning" : "review";
      cards.set(e.q, c);
    });
    return cards;
  }

  // A ProjectPopQuiz review-log event. Here so the app and the Library accept exactly the same ones.
  const LOG_KEYS = ["q", "d", "t", "ok", "r"];
  function validLogEvent(e) {
    return !!e && typeof e === "object" && !Array.isArray(e)
      && Object.keys(e).every(k => LOG_KEYS.includes(k))
      && typeof e.q === "string" && /^[1-8]:[0-9a-f]{8}$/.test(e.q)
      && Number.isInteger(e.d) && e.d >= 1 && e.d <= 8 && e.q.charAt(0) === String(e.d)
      && Number.isSafeInteger(e.t) && e.t > 0 && e.t < 4102444800000
      && (e.ok === undefined || e.ok === 0 || e.ok === 1)
      && (e.r === undefined || e.r === 1 || e.r === 2 || e.r === 3 || e.r === 4)
      && (e.ok !== undefined || e.r !== undefined);
  }

  function dueList(events, now, targetRetention) {
    var t = typeof now === "number" && Number.isFinite(now) ? now : Date.now();
    return Array.from(replay(events, targetRetention).values())
      .filter(function (c) { return c.due <= t; })
      .sort(function (a, b) { return (a.due - b.due) || (a.q < b.q ? -1 : 1); });
  }

  var api = Object.freeze({
    W: W,
    DECAY: DECAY,
    FACTOR: FACTOR,
    RETENTION: RETENTION,
    DAY: DAY,
    LADDER_INTERVALS: LADDER_INTERVALS,
    retrievability: retrievability,
    interval: interval,
    scheduleCard: scheduleCard,
    migrateLadderState: migrateLadderState,
    replay: replay,
    dueList: dueList,
    validLogEvent: validLogEvent
  });

  if (global && typeof global === "object") {
    global.OmnevumFSRS = api;
  }
  if (typeof module === "object" && module && module.exports) {
    module.exports = api;
  }
})(typeof window !== "undefined" ? window : (typeof globalThis !== "undefined" ? globalThis : this));
