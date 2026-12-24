// The Library directory page. Reads public files only; writes nothing (no storage, no history).
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var info = JSON.parse($("libraryData").textContent), search = window.OmnevumSearch;
  var library = window.OmnevumLibrary = search.index("index/"), turn = 0;

  function show(found, filtered) {
    var list = $("results");
    list.textContent = "";
    found.shown.forEach(function (e) {
      var li = document.createElement("li"), a = document.createElement("a"), span = document.createElement("span");
      if (/^https:/.test(e.href)) { a.href = e.href; a.target = "_blank"; a.rel = "noopener noreferrer"; }  // hosted elsewhere
      else a.href = "../" + e.href;
      a.textContent = e.title;
      if (e.language && e.language !== "en") a.lang = e.language;
      span.textContent = info.types[e.type] + (e.archived ? ", archived" : "");
      li.append(a, span);
      list.append(li);
    });
    $("browse").hidden = filtered;
    return found.total === found.shown.length ? found.total + (found.total === 1 ? " result" : " results")
      : "Showing " + found.shown.length + " of " + found.total;
  }

  function run() {
    var mine = ++turn, q = $("q").value, filter = { type: $("type").value, subject: $("subject").value };
    if (!search.fold(q) && !filter.type && !filter.subject) {
      show({ total: 0, shown: [] }, false);
      $("status").textContent = "";
      document.body.dataset.done = q;
      return;
    }
    library.load(filter.type).then(function (missing) {
      if (mine !== turn) return;
      var count = show(search.find(library.entries, q, filter), true);
      $("status").textContent = count + (missing ? ". Some descriptions could not load; searching titles for those." : "");
      document.body.dataset.done = q;
    }).catch(function () {
      if (mine === turn) $("status").textContent = "The list could not load. Check the connection, then type again.";
    });
  }

  ["q", "type", "subject"].forEach(function (id) { $(id).addEventListener("input", run); });
  $("find").addEventListener("submit", function (e) { e.preventDefault(); run(); });
  $("find").hidden = false;
})();
