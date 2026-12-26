// What the Library knows from saved course progress: where to carry on and what is due. It reads and never writes.
// The rules for what counts as a saved answer are the course engine's own (ENGN-KD-App clean() and migP()).
(function (g) {
  "use strict";
  var DAY = /^(\d{4})-(\d\d)-(\d\d)$/;

  function obj(v) { return v && typeof v === "object" && !Array.isArray(v) ? v : {}; }
  function list(v) { return Array.isArray(v) ? v : []; }
  function own(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  function dayMs(s) {
    var m = typeof s === "string" && DAY.exec(s);
    if (!m || +m[1] < 2000 || +m[1] > 2100) return 0;
    var d = new Date(+m[1], +m[2] - 1, +m[3]);
    return d.getMonth() === +m[2] - 1 && d.getDate() === +m[3] ? d.getTime() : 0;
  }

  function fmt(d) {
    var p = function (n) { return (n < 10 ? "0" : "") + n; };
    return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
  }

  function stored(read, key) {
    try {
      var text = read(key);
      return text === null || text === undefined ? null : text;
    } catch (e) { return undefined; }
  }

  // A course that changed its id keeps the answers saved under the old one.
  function renamed(record, prevCh) {
    if (!prevCh) return record;
    var from = prevCh[0], to = prevCh[1];
    ["done", "q", "qd"].forEach(function (part) {
      var saved = obj(record[part]), out = {};
      Object.keys(saved).forEach(function (old) {
        var next = old === from ? to : (old.indexOf(from + ":") === 0 ? to + old.slice(from.length) : null);
        if (next === null) out[old] = saved[old];
        else if (!own(saved, next)) out[next] = saved[old];
      });
      record[part] = out;
    });
    return record;
  }

  function record(course, read) {
    var text = stored(read, course.key + ".progress"), moved = false;
    if (text === null && course.prev) { text = stored(read, course.prev + ".progress"); moved = true; }
    if (!text) return null;
    try {
      var o = JSON.parse(text);
      if (!o || typeof o !== "object" || (o.v !== 1 && o.v !== 2) || !dayMs(o.first)) return null;
      return moved ? renamed(o, course.prevCh) : o;
    } catch (e) { return null; }
  }

  // Only the fields the due rule reads, kept or dropped as the course engine's clean() would.
  function cleaned(c) {
    var out = { b: c.b, d: c.d };
    if (typeof c.s === "number" && isFinite(c.s) && c.s > 0 && c.s <= 36500) out.s = c.s;
    if (dayMs(c.last)) out.last = c.last;
    return out;
  }

  function kd(course, read, now) {
    var o = record(course, read);
    if (!o) return null;
    var done = obj(o.done), q = obj(o.q), qd = obj(o.qd), today = fmt(now), due = 0, last = 0, started = false;
    list(course.cards).forEach(function (id) {
      var rating = own(q, id) ? q[id] : null;
      if (rating !== "got" && rating !== "review") return;
      var saved = own(qd, id) ? obj(qd[id]) : {};
      var card = Number.isInteger(saved.b) && saved.b >= 1 && saved.b <= 5 && dayMs(saved.d)
        ? cleaned(saved) : g.OmnevumKdDue.legacyCard(o.first);
      if (g.OmnevumKdDue.dueDay(rating, card, today) <= today) due++;
    });
    // A time still to come (the clock was wrong) says nothing about which course was studied last.
    var when = function (t) { if (t <= now.getTime() + 60000) last = Math.max(last, t); };
    list(o.days).forEach(function (d) { when(dayMs(d)); });
    list(o.log).forEach(function (e) { if (Number.isSafeInteger(obj(e).at)) when(e.at); });
    if (Number.isSafeInteger(o.at)) when(o.at);  // a chapter finished by reading
    var next = null;
    list(course.lessons).forEach(function (lesson) {
      if (own(done, lesson[0]) && done[lesson[0]] === true) started = true;
      else if (!next) next = lesson;
    });
    if (started) when(dayMs(o.first));
    return { due: due, last: last, dueHref: course.href + "#drill",
      next: next && { title: course.title, lesson: next[1], href: course.href + "#c-" + next[0] } };
  }

  function fsrsQ(id) {
    var h = 2166136261;
    for (var i = 0; i < id.length; i++) {
      h ^= id.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return "1:" + ("00000000" + (h >>> 0).toString(16)).slice(-8);
  }

  function pmq(course, read, now) {
    var log, retention;
    try {
      log = JSON.parse(stored(read, "pmquiz.reviewlog"));
      retention = parseFloat(stored(read, "pmquiz.retention"));
    } catch (e) { return null; }
    var seen = {}, events = [], last = 0;
    list(obj(log).events).forEach(function (e) {
      if (!g.OmnevumFSRS.validLogEvent(e)) return;
      var key = e.q + "|" + e.t + "|" + e.ok + "|" + e.r;
      if (own(seen, key)) return;
      seen[key] = true;
      events.push(e);
      if (e.t <= now.getTime() + 60000) last = Math.max(last, e.t);
    });
    if (!events.length) return null;
    if ([0.8, 0.85, 0.9, 0.95].indexOf(retention) < 0) retention = 0.9;
    return { due: g.OmnevumFSRS.dueList(events, now.getTime(), retention).length, last: last, dueHref: course.href + "#review",
      next: { title: course.title, lesson: null, href: course.href } };
  }

  function pack(item, read, now) {
    var log;
    try { log = JSON.parse(stored(read, "packquiz." + item.id + ".reviewlog")); }
    catch (e) { return null; }
    var seen = {}, events = [], last = 0, known = {};
    list(item.questions).forEach(function (id) { known[fsrsQ(id)] = true; });
    list(obj(log).events).forEach(function (e) {
      if (!g.OmnevumFSRS.validLogEvent(e) || (item.questions && !known[e.q])) return;
      var key = e.q + "|" + e.t + "|" + e.ok + "|" + e.r;
      if (own(seen, key)) return;
      seen[key] = true;
      events.push(e);
      if (e.t <= now.getTime() + 60000) last = Math.max(last, e.t);
    });
    if (!events.length) return null;
    return { due: g.OmnevumFSRS.dueList(events, now.getTime(), 0.9).length, last: last,
      dueHref: item.href + "#practice",
      next: { title: item.title, lesson: null, href: item.href } };
  }

  function summary(courses, read, now) {
    var due = { total: 0, courses: [] }, next = null, latest = 0;
    list(courses).forEach(function (course) {
      var found = course.kind === "quiz" ? pack(course, read, now)
        : (course.kind === "pmq" ? pmq : kd)(course, read, now);
      if (!found) return;
      if (found.due) {
        due.total += found.due;
        due.courses.push({ title: course.title, href: found.dueHref || course.href, n: found.due, kind: course.kind });
      }
      if (found.next && found.last > latest) { latest = found.last; next = found.next; }
    });
    return { next: next, due: due };
  }

  g.OmnevumShelf = Object.freeze({ summary: summary });
})(typeof globalThis !== "undefined" ? globalThis : this);
