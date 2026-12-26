// Title search over small static files: a plain scan, no index library. Entries carry folded text built once by prepare().
(function (root) {
  "use strict";
  var LIMIT = 50;

  // The same result as fold() in builder/search_index.py: letters and digits of any script, accents removed.
  var LATIN = { "œ": "oe", "æ": "ae", "ø": "o", "ł": "l", "đ": "d", "ß": "ss" };

  function fold(text) {
    return String(text).toLowerCase().replace(/[œæøłđß]/g, function (c) { return LATIN[c]; }).normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  }

  function prepare(e) {
    e.names = [e.title].concat(e.old || []).map(fold);
    e.head = " " + e.names.join(" ");
    e.near = e.head + " " + fold((e.subjects || []).join(" "));
    e.words = fold(e.words || "");
    return e;
  }

  // One insertion, deletion, substitution or swap of neighbours.
  function close(a, b) {
    if (Math.abs(a.length - b.length) > 1) return false;
    var i = 0;
    while (i < a.length && a[i] === b[i]) i++;
    if (a.length === b.length) return a.slice(i + 1) === b.slice(i + 1) ||
      (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
    return a.length > b.length ? a.slice(i + 1) === b.slice(i) : a.slice(i) === b.slice(i + 1);
  }

  function tier(e, q, tokens) {
    var starts = function (text) { return tokens.every(function (t) { return text.indexOf(" " + t) >= 0; }); };
    if (e.names.indexOf(q) >= 0) return 0;
    if (e.names.some(function (n) { return n.indexOf(q) === 0; })) return 1;
    if (starts(e.head)) return 2;
    if (starts(e.near)) return 3;
    var all = e.near + " " + e.words;
    return tokens.every(function (t) { return all.indexOf(t) >= 0; }) ? 4 : -1;
  }

  function order(a, b) {
    return a.rank - b.rank || (a.e.title.length - b.e.title.length) || (a.e.title < b.e.title ? -1 : a.e.title > b.e.title ? 1 : 0);
  }

  // Synonym Sniffer: a small hand-written list of related everyday words, so a search can find a page that says it
  // another way. It is a word list on this device, not an understanding of meaning.
  var RELATED = [
    "money budget spending expense finance accounting", "workout gym exercise lifting fitness strength",
    "weather forecast rain clothes outfit", "recipe cooking cook meal kitchen food", "todo task chore reminder",
    "journal diary notebook mood", "radio music station listen", "game puzzle play", "course lesson study learn class",
    "photo picture image camera", "sleep relax calm focus", "quiz exam test practice flashcard",
    "label sticker print", "trip travel packing holiday"
  ].map(function (line) { return line.split(" "); });

  function related(token) {
    var plain = token.length > 3 && token.charAt(token.length - 1) === "s" ? token.slice(0, -1) : token;
    var out = [token];
    RELATED.forEach(function (group) { if (group.indexOf(token) >= 0 || group.indexOf(plain) >= 0) out = out.concat(group); });
    return out;
  }

  function find(entries, query, filter) {
    var q = fold(query), tokens = q ? q.split(" ") : [], found = [];
    // Something was typed but no letter or digit: nothing matches. Only an empty query lists everything.
    if (!q && String(query).trim()) return { total: 0, shown: [] };
    var pool = entries.filter(function (e) {
      return (!filter.type || e.type === filter.type) && (!filter.subject || (e.subjects || []).indexOf(filter.subject) >= 0);
    });
    pool.forEach(function (e) {
      var rank = q ? tier(e, q, tokens) : 4;
      // Within one kind of match, a title of the Library comes before a lesson.
      if (rank >= 0) found.push({ e: e, rank: rank + (e.archived ? 0.5 : 0) + (e.type === "lessons" ? 0.25 : 0) });
    });
    // Nothing matched: allow one typo in each word of four letters or more.
    if (!found.length && q) {
      var memo = tokens.map(function () { return new Map(); });
      pool.forEach(function (e) {
        // A lesson is found by its text too, so a typo is allowed there as well.
        var words = (e.type === "lessons" ? e.head + " " + e.words : e.head).split(" ");
        var ok = tokens.every(function (t, i) {
          return words.some(function (w) {
            var hit = memo[i].get(w);
            if (hit === undefined) memo[i].set(w, hit = w.indexOf(t) === 0 || (t.length >= 4 && close(t, w)));
            return hit;
          });
        });
        if (ok) found.push({ e: e, rank: e.type === "lessons" ? 5.25 : 5 });
      });
    }
    // Few results: add entries that use a related word, after everything that matched what was typed.
    if (found.length < 5 && tokens.length) {
      var alts = tokens.map(related);
      if (alts.some(function (a) { return a.length > 1; })) {
        var have = new Set(found.map(function (f) { return f.e; }));
        pool.forEach(function (e) {
          if (have.has(e)) return;
          var all = e.near + " " + e.words + " ";
          if (alts.every(function (a) { return a.some(function (w) { return all.indexOf(" " + w + " ") >= 0 || all.indexOf(" " + w + "s ") >= 0; }); }))
            found.push({ e: e, rank: 6 + (e.type === "lessons" ? 0.25 : 0) });
        });
      }
    }
    found.sort(order);
    return { total: found.length, shown: found.slice(0, LIMIT).map(function (f) { return f.e; }) };
  }

  function json(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(url); return r.json(); });
  }

  // The files under `base`. Titles are needed; descriptions are extra, so a description file that fails is reported
  // and asked for again next time.
  function index(base) {
    var titles = null, list = null, words = {}, lessons = null;
    var self = { entries: [] };
    function loadTitles() {
      if (!titles) titles = json(base + "titles.json").then(function (rows) {
        self.entries = rows.map(function (r) {
          return prepare({ title: r[0], href: r[1], type: r[2], language: r[3], subjects: r[4], old: r[5], archived: r[6] === 1 });
        });
      }).catch(function (e) { titles = null; throw e; });
      return titles;
    }
    function loadWords(type) {
      var missing = false;
      if (!list) list = json(base + "shards.json").catch(function () { list = null; return null; });
      return list.then(function (shards) {
        if (!shards) return true;
        return Promise.all(shards.filter(function (s) { return !type || s.type === type; }).map(function (s) {
          if (!words[s.file]) words[s.file] = json(base + s.file).then(function (found) {
            self.entries.forEach(function (e) { if (Object.prototype.hasOwnProperty.call(found, e.href)) e.words = fold(found[e.href]); });
          }).catch(function () { delete words[s.file]; missing = true; });
          return words[s.file];
        })).then(function () { return missing; });
      });
    }
    // The text of every lesson, fetched once when first asked for. Resolves to true when it could not be read.
    self.loadLessons = function () {
      if (!lessons) lessons = loadTitles().then(function () { return json(base + "lessons.json"); }).then(function (rows) {
        rows.forEach(function (r) {
          self.entries.push(prepare({ type: "lessons", href: r[0], title: r[1], course: r[2], words: r[3], subjects: [] }));
        });
        return false;
      }).catch(function () { lessons = null; return true; });
      return lessons;
    };
    // Resolves to true when some descriptions are missing; rejects when the titles themselves cannot be read.
    self.load = function (type) { return loadTitles().then(function () { return loadWords(type); }); };
    return self;
  }

  root.OmnevumSearch = { fold: fold, prepare: prepare, find: find, index: index };
})(typeof self !== "undefined" ? self : globalThis);
