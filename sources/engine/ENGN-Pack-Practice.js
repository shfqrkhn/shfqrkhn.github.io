// Practice on a Library quiz pack. Reuses FSRS-5. Writes packquiz.<id>.reviewlog only when Save progress is ticked.
(function () {
  "use strict";
  var dataEl = document.getElementById("packPractice");
  if (!dataEl || !window.OmnevumFSRS) return;
  var data = JSON.parse(dataEl.textContent), KEY = "packquiz." + data.id + ".reviewlog";
  var save = document.getElementById("save-progress"), status = document.getElementById("practice-status");

  function fsrsQ(id) {
    var h = 2166136261;
    for (var i = 0; i < id.length; i++) {
      h ^= id.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return "1:" + ("00000000" + (h >>> 0).toString(16)).slice(-8);
  }

  function read() {
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) return { v: 1, events: [] };
      var log = JSON.parse(raw);
      return log && log.v === 1 && Array.isArray(log.events) ? log : { v: 1, events: [] };
    } catch (e) { return { v: 1, events: [] }; }
  }

  function dueCount() {
    var events = read().events.filter(function (e) { return window.OmnevumFSRS.validLogEvent(e); });
    return events.length ? window.OmnevumFSRS.dueList(events, Date.now(), 0.9).length : 0;
  }

  function showStatus() {
    if (!status) return;
    var n = dueCount();
    status.textContent = n ? n + " due today" : "Nothing due today";
  }

  function write(event) {
    if (!save || !save.checked) return false;
    var log = read();
    log.events.push(event);
    if (log.events.length > 50000) log.events = log.events.slice(-50000);
    try { localStorage.setItem(KEY, JSON.stringify(log)); } catch (e) { return false; }
    showStatus();
    return true;
  }

  data.questions.forEach(function (question) {
    var check = document.getElementById("check-" + question.id);
    var result = document.getElementById("result-" + question.id);
    var rates = document.getElementById("rates-" + question.id);
    if (!check || !result) return;
    var answered = "";
    var rateable = function (on) {
      if (rates) rates.querySelectorAll("button[data-rate]").forEach(function (b) { b.disabled = !on; });
    };
    check.addEventListener("click", function () {
      rateable(true);
      var given = "", ok = false;
      if (question.type === "choice") {
        var picked = document.querySelector('input[name="' + question.id + '"]:checked');
        given = picked ? picked.value : "";
        ok = given === question.answer;
      } else {
        var box = document.querySelector('input[name="' + question.id + '"]');
        given = box ? box.value.trim() : "";
        ok = given.toLowerCase() === String(question.answer).trim().toLowerCase();
      }
      result.textContent = answered = ok ? "Right" : "Not yet";
      if (rates) rates.hidden = false;
      rates && (rates.dataset.ok = ok ? "1" : "0");
    });
    if (!rates) return;
    rates.addEventListener("click", function (ev) {
      var button = ev.target.closest("button[data-rate]");
      if (!button) return;
      var rating = Number(button.getAttribute("data-rate"));
      var event = { q: fsrsQ(question.id), d: 1, t: Date.now(), ok: rates.dataset.ok === "1" ? 1 : 0, r: rating };
      var kept = write(event);
      result.textContent = answered + (kept ? ". Saved." : save && save.checked ? ". Not saved: storage refused it." : ". Not saved. Tick Save progress to keep ratings.");
      if (kept) rateable(false);
    });
  });

  if (save) {
    try { save.checked = localStorage.getItem(KEY + ".save") === "1"; } catch (e) {}
    save.addEventListener("change", function () {
      try { localStorage.setItem(KEY + ".save", save.checked ? "1" : "0"); } catch (e) {}
    });
  }
  showStatus();
})();
