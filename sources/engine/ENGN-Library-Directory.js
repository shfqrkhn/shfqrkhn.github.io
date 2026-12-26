// The Library directory page. Reads public files only; writes nothing (no storage, no history).
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var info = JSON.parse($("libraryData").textContent), search = window.OmnevumSearch;
  var library = window.OmnevumLibrary = search.index("index/"), turn = 0;

  function show(found, filtered, none) {
    var list = $("results");
    list.textContent = "";
    found.shown.forEach(function (e) {
      var li = document.createElement("li"), a = document.createElement("a"), span = document.createElement("span");
      if (/^https:/.test(e.href)) { a.href = e.href; a.target = "_blank"; a.rel = "noopener noreferrer"; }  // hosted elsewhere
      else a.href = "../" + e.href;
      a.textContent = e.title;
      if (e.language && e.language !== "en") a.lang = e.language;
      span.textContent = info.types[e.type] + (e.course ? ", " + e.course : "") + (e.archived ? ", archived" : "");
      if (e.course) li.className = "lesson";
      li.append(a, span);
      list.append(li);
    });
    $("browse").hidden = filtered;
    if (filtered && !found.total) return none;
    return found.total === found.shown.length ? found.total + (found.total === 1 ? " result" : " results")
      : "Showing " + found.shown.length + " of " + found.total;
  }

  function run() {
    var mine = ++turn, q = $("q").value, filter = { type: $("type").value, subject: $("subject").value };
    if (!search.fold(q) && !filter.type && !filter.subject) {
      show({ total: 0, shown: [] }, false, "");
      $("status").textContent = "";
      document.body.dataset.done = q;
      return;
    }
    // Titles show as soon as they are read; the lesson text, a larger file, may follow.
    function draw(missing, lost, waiting) {
      var none = waiting ? "" : lost ? "No title matches" : "Not in the Library";
      var count = show(search.find(library.entries, q, filter), true, none);
      $("status").textContent = count + (missing ? ". Some descriptions could not load; searching titles for those." : "")
        + (lost ? ". Lessons could not load; titles are still searched." : "")
        + (waiting ? (count ? ". " : "") + "Searching lessons\u2026" : "");
      if (!waiting) document.body.dataset.done = q;
    }
    function failed() {
      if (mine === turn) $("status").textContent = "The list could not load. Check the connection, then type again.";
    }
    library.load(filter.type).then(function (missing) {
      if (mine !== turn) return;
      var wanted = info.lessons && (!filter.type || filter.type === "lessons");
      draw(missing, false, wanted);
      if (wanted) return library.loadLessons().then(function (lost) { if (mine === turn) draw(missing, lost, false); });
    }).catch(failed);
  }

  // Continue and reviews, from the progress each course saved in this browser.
  var courses = [], loading = null, example = false;

  function saved() {
    try { return Object.keys(localStorage).some(function (k) {
      return /\.progress$/.test(k) || k === "pmquiz.reviewlog" || /^packquiz\..+\.reviewlog$/.test(k);
    }); }
    catch (e) { return false; }
  }

  function invented() {
    var p = function (n) { return (n < 10 ? "0" : "") + n; };
    var day = function (ago) { var d = new Date(Date.now() - ago * 864e5); return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate()); };
    var saved = {};
    courses.filter(function (c) { return c.kind === "kd" && c.lessons.length > 1 && c.cards.length > 2; }).slice(0, 2)
      .forEach(function (c, i) {
        var done = {}, q = {};
        done[c.lessons[0][0]] = true;
        c.cards.slice(0, 3 - i).forEach(function (id) { q[id] = "review"; });
        saved[c.key + ".progress"] = JSON.stringify({ v: 2, first: day(9), done: done, q: q, days: [day(i + 1)] });
      });
    return function (key) { return Object.prototype.hasOwnProperty.call(saved, key) ? saved[key] : null; };
  }

  function link(a, href, text) { a.href = "../" + href; a.textContent = text; return a; }

  function progress() {
    var found = window.OmnevumShelf.summary(courses, example ? invented() : function (key) { return localStorage.getItem(key); }, new Date());
    var next = found.next, due = found.due, list = $("reviews").querySelector("ul");
    $("continue").hidden = !next;
    if (next) link($("continue").querySelector("a"), next.href, next.lesson ? next.title + ": " + next.lesson : next.title);
    $("reviews").hidden = !due.total;
    var count = due.courses.length, quizzes = due.courses.filter(function (c) { return c.kind === "quiz"; }).length;
    var one = count === 1;
    $("reviews").querySelector("p").textContent = due.total + " (from " + count + " "
      + (!quizzes ? (one ? "course" : "courses") : quizzes === count ? (one ? "quiz" : "quizzes") : "courses and quizzes") + ")";
    list.textContent = "";
    due.courses.forEach(function (c) {
      var li = document.createElement("li"), span = document.createElement("span");
      span.textContent = c.n + " due";
      li.append(link(document.createElement("a"), c.href, c.title), span);
      list.append(li);
    });
    $("example").textContent = example ? "Exit example" : "See an example";
    $("example").setAttribute("aria-pressed", String(example));
  }

  // The course list is fetched only when there is progress to read, or the example is asked for.
  function withCourses() {
    loading = loading || Promise.all([
      fetch("index/courses.json").then(function (r) { if (!r.ok) throw new Error(); return r.json(); }),
      fetch("index/quizzes.json").then(function (r) { return r.ok ? r.json() : []; }).catch(function () { return []; })
    ]).then(function (found) { courses = found[0].concat(found[1]); });
    return loading.then(progress).catch(function () {  // the shelves and search still work
      loading = null;
      if (example) { example = false; $("status").textContent = "The example could not load."; }
    });
  }
  $("example").hidden = false;
  $("example").addEventListener("click", function () {
    example = !example;
    $("status").textContent = example ? "Showing an invented example. Nothing is saved." : "";
    withCourses();
  });
  window.addEventListener("pageshow", function () { if (courses.length || saved()) withCourses(); });  // also back from a course

  ["q", "type", "subject"].forEach(function (id) { $(id).addEventListener("input", run); });
  $("find").addEventListener("submit", function (e) { e.preventDefault(); run(); });
  $("find").hidden = false;
})();
