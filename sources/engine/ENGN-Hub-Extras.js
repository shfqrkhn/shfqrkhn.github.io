// Home-page extras, built into the hub's inline script after ENGN-Calendar.js and the OMN_HOLIDAYS lists.
// Easier reading, reminder files, the big screen and action links. No network use.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var KEY = "hub.prefs.v1";
  var WALL = ["time", "date", "facts", "history", "quote"];

  function el(tag, text, cls) {
    var e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }
  function prefs() {
    try {
      var p = JSON.parse(localStorage.getItem(KEY) || "null");
      return p && typeof p === "object" && !Array.isArray(p) ? p : {};
    } catch (e) { return {}; }
  }
  function keep(name, value) {
    try {
      var p = prefs();
      if (!p.schemaVersion) p.schemaVersion = 1;
      p[name] = value;
      localStorage.setItem(KEY, JSON.stringify(p));
      return true;
    } catch (e) { return false; }
  }
  function save(name, text, type) {
    var a = el("a"), url = URL.createObjectURL(new Blob([text], { type: type }));
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function iso(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }

  /* Legible Llama */
  var easy = $("easyOn");
  function showEasy() { easy.checked = prefs().easy === true; }
  easy.addEventListener("change", function () {
    var ok = keep("easy", easy.checked);
    $("easyNote").textContent = ok ? "" : "Not saved.";
    if (window.omnevumApply) window.omnevumApply();
  });
  showEasy();
  addEventListener("storage", function (e) { if (e.key === KEY || e.key === null) { showEasy(); showWall(); } });

  /* Alarm Albatross */
  $("remindForm").addEventListener("submit", function (e) {
    e.preventDefault();
    var what = $("remindWhat").value.trim(), date = $("remindDate").value, time = $("remindAt").value, note = $("remindNote");
    if (!what || !date || !time) { note.textContent = "Fill in what, date and time."; return; }
    try {
      var text = OmnCalendar.calendarText([{ uid: "alarm-" + Date.now() + "-" + crypto.getRandomValues(new Uint32Array(1))[0], date: date, time: time, title: what,
        alarm: Number($("remindBefore").value), repeat: $("remindRepeat").value }]);
      save("reminder-" + date + ".ics", text, "text/calendar");
      note.textContent = "File made. Open it to add the reminder to your calendar app.";
    } catch (err) { note.textContent = "That date or time could not be used."; }
  });

  /* Wall Walrus */
  var dlg = $("wallDlg"), board = $("wallBoard"), timer = 0, lock = null;
  function wallPrefs() {
    var w = prefs().wall, out = { holiday: "" };
    w = w && typeof w === "object" ? w : {};
    WALL.forEach(function (k) { out[k] = w[k] === true; });
    if (typeof w.holiday === "string" && Object.prototype.hasOwnProperty.call(OMN_HOLIDAYS, w.holiday)) out.holiday = w.holiday;
    return out;
  }
  function showWall() {
    var w = wallPrefs();
    document.querySelectorAll("[data-wall]").forEach(function (b) { b.checked = w[b.getAttribute("data-wall")]; });
    $("wallHoliday").value = w.holiday;
  }
  function storeWall() {
    var w = { holiday: $("wallHoliday").value };
    document.querySelectorAll("[data-wall]").forEach(function (b) { w[b.getAttribute("data-wall")] = b.checked; });
    keep("wall", w);
  }
  document.querySelectorAll("[data-wall]").forEach(function (b) { b.addEventListener("change", storeWall); });
  $("wallHoliday").addEventListener("change", storeWall);
  showWall();

  function weekNumber(now) {  // ISO 8601: the week that holds the year's first Thursday is week 1
    var d = new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()));
    d.setUTCDate(d.getUTCDate() + 4 - (d.getUTCDay() || 7));
    return Math.ceil(((d - Date.UTC(d.getUTCFullYear(), 0, 1)) / 864e5 + 1) / 7);
  }
  function rows() {
    // What the ticked boxes say now, so a browser that blocks storage still shows the choice.
    var on = {}, now = new Date(), out = [];
    document.querySelectorAll("[data-wall]").forEach(function (b) { on[b.getAttribute("data-wall")] = b.checked; });
    if (on.time) out.push([pad(now.getHours()) + ":" + pad(now.getMinutes())]);
    if (on.date) out.push([now.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" })]);
    if (on.facts) {
      var y = now.getFullYear(), day = (Date.UTC(y, now.getMonth(), now.getDate()) - Date.UTC(y, 0, 0)) / 864e5;
      var total = (Date.UTC(y + 1, 0, 1) - Date.UTC(y, 0, 1)) / 864e5;
      out.push(["Day " + day + " of " + total + ", week " + weekNumber(now) + ", " + (total - day) + " days left"]);
    }
    if (on.history) history(out, pad(now.getMonth() + 1), pad(now.getDate()));
    var region = $("wallHoliday").value;
    if (region && OMN_HOLIDAYS[region]) {
      var today = iso(now), next = OMN_HOLIDAYS[region].days.filter(function (d) { return d[0] >= today; })[0];
      out.push([(next ? (next[0] === today ? "Today: " + next[1] : "Next holiday: " + next[1] + ", " + next[0]) : "No later holiday in this list") + " (" + OMN_HOLIDAYS[region].source + ")"]);
    }
    if (on.quote) {
      var q = $("qt"), by = $("qa");
      if (q && q.textContent) out.push([q.textContent + (by && by.textContent ? " (" + by.textContent + ")" : ""), "flap-long"]);
    }
    return out.length ? out : [["Nothing is switched on. Choose what to show in Settings."]];
  }
  // "On this day": this site's own file for the month, asked for only while the box is ticked.
  var months = {};
  function history(out, month, day) {
    var got = months[month];
    if (got === undefined) {
      months[month] = null;
      fetch("./library/onthisday/" + month + ".json").then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
        .then(function (d) { months[month] = d; if (dlg.open) paint(); })
        .catch(function () { months[month] = false; if (dlg.open) paint(); });
    }
    if (got === false) out.push(["On this day could not be loaded."]);
    if (!got || !got[day]) return;
    got[day].forEach(function (e) { out.push([e[0] + ": " + e[1], "flap-long"]); });
    out.push(["On this day: Wikipedia, CC BY-SA 4.0, shortened", "flap-long"]);
  }
  function flaps(text, cls) {
    var row = el("p", null, "flap-row" + (cls ? " " + cls : "")), n = 0;
    row.setAttribute("aria-label", text);
    row.setAttribute("role", "img");
    text.split(/\s+/).forEach(function (word) {
      if (!word) return;
      var w = el("span", null, "flap-word");
      w.setAttribute("aria-hidden", "true");
      Array.from(word).forEach(function (c) {
        var f = el("span", c, "flap");
        f.style.setProperty("--n", n++ % 40);
        w.appendChild(f);
      });
      row.appendChild(w);
    });
    return row;
  }
  function paint() {
    var list = rows();
    while (board.children.length > list.length) board.lastChild.remove();
    list.forEach(function (r, i) {
      var old = board.children[i];
      if (old && old.getAttribute("aria-label") === r[0]) return;  // only a changed row flips
      var row = flaps(r[0], r[1]);
      if (old) board.replaceChild(row, old); else board.appendChild(row);
    });
  }
  function awake() {
    if (!dlg.open || !navigator.wakeLock) return;
    navigator.wakeLock.request("screen").then(function (l) { if (dlg.open) lock = l; else l.release(); }).catch(function () {});
  }
  $("wallOpen").addEventListener("click", function () {
    board.textContent = "";
    Object.keys(months).forEach(function (k) { if (months[k] === false) delete months[k]; });  // try again after a failure
    paint();
    dlg.showModal();
    clearInterval(timer);
    timer = setInterval(paint, 5000);
    awake();
  });
  document.addEventListener("visibilitychange", function () { if (!document.hidden && dlg.open) { paint(); awake(); } });
  $("wallClose").addEventListener("click", function () { dlg.close(); });
  dlg.addEventListener("close", function () {
    clearInterval(timer);
    if (lock) lock.release().catch(function () {});
    lock = null;
  });

  /* Action links: /#do=... opens a view or fills a form. Nothing is saved, sent or downloaded by a link. */
  function act() {
    var p = new URLSearchParams(location.hash.slice(1)), what = p.get("do");
    if (!what) return;
    function go(panel, target) {
      window.omnevumShowPanel(panel);
      var t = $(target);
      if (t) { t.scrollIntoView(); t.focus({ preventScroll: true }); }
    }
    if (what === "find") {
      var box = $("appFilter");
      box.value = (p.get("q") || "").slice(0, 100);
      go("apps", "appFilter");
      box.dispatchEvent(new Event("input", { bubbles: true }));
    } else if (what === "remind") {
      $("remindWhat").value = (p.get("title") || "").slice(0, 120);
      [["date", "remindDate"], ["time", "remindAt"], ["before", "remindBefore"], ["repeat", "remindRepeat"]].forEach(function (f) {
        var v = p.get(f[0]), box = $(f[1]), was = box.value;
        if (v === null) return;
        box.value = v;
        if (box.tagName === "SELECT" && box.value !== v) box.value = was;
      });
      $("remindNote").textContent = "Filled in from a link. Check it, then make the file.";
      go("settings", "remindTitleHead");
    } else if (what === "calendars") go("settings", "calTitle");
    else if (what === "easy") go("settings", "easyOn");
    else if (what === "wall") go("settings", "wallTitle");
  }
  addEventListener("hashchange", act);
  act();
})();
