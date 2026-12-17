// Compare two plans: keep the plan on screen as A or B (this device only) and show both side by side, worked out by the same
// engine the planner uses (globalThis.nFIREEngine.simulate). "Open in planner" goes through the store's importData, so a
// slot is checked like a plan file, the plan it replaces is backed up and Undo load is offered.
(function () {
  "use strict";
  var host = document.getElementById("nf-compare-body");
  if (!host) return;
  var KEY = "nfire_compare", SLOTS = ["A", "B"], NAME_MAX = 40;
  var state = read();

  function read() {
    var empty = { v: 1, slots: [null, null] };
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) return empty;
      var o = JSON.parse(raw, function (k, v) { if (k === "__proto__" || k === "constructor" || k === "prototype") throw new Error("unsafe key"); return v; });
      if (!o || !Array.isArray(o.slots)) return empty;
      return { v: 1, slots: [0, 1].map(function (i) { return okSlot(o.slots[i]) ? o.slots[i] : null; }) };
    } catch (e) { return empty; }
  }
  function okSlot(s) {
    return !!s && typeof s === "object" && typeof s.name === "string" && s.profile && typeof s.profile === "object" && !Array.isArray(s.profile)
      && s.profile.assets && typeof s.profile.assets === "object" && typeof s.profile.age === "number";
  }
  function write() {
    try { localStorage.setItem(KEY, JSON.stringify(state)); return true; } catch (e) { return false; }
  }
  function store() { return window.__nfStore || null; }
  function copyPlan(p) { var c = JSON.parse(JSON.stringify(p || {})); delete c.id; delete c.rev; delete c.updated_at; return c; }
  function cleanName(s, i) { var n = String(s || "").replace(/[\u0000-\u001f\u007f]/g, "").trim().slice(0, NAME_MAX); return n || "Plan " + SLOTS[i]; }
  function grp(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function usd(v) { var d = Math.round(Number(v) || 0); return (d < 0 ? "-$" : "$") + grp(Math.abs(d)); }
  function signed(v) { var d = Math.round(v); return d === 0 ? "same" : (d > 0 ? "+" : "-") + usd(Math.abs(d)).replace("-", ""); }
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text != null) e.textContent = text;
    return e;
  }
  function say(t) { var m = document.getElementById("nc-msg"); if (m) m.textContent = t; }

  // Key results of one plan, from the planner's own engine; money is in today's dollars, as the planner shows it.
  function summary(p) {
    var r = globalThis.nFIREEngine.simulate(p), rows = r.projection || [], retire = Number(p.target_retirement_age);
    var start = (Number(p.assets.rrsp) || 0) + (Number(p.assets.tfsa) || 0) + (Number(p.assets.non_reg) || 0);
    var before = rows.filter(function (x) { return x.age === retire - 1; })[0];
    var out = rows.filter(function (x) { return x.age >= retire && x.netWorth <= 0; })[0], last = rows[rows.length - 1];
    var fy = r.freedomYear;
    return {
      age: p.age, retire: retire, province: p.province, income: Number(p.annual_income) || 0, spend: Number(p.annual_spend) || 0,
      savings: Math.min(Number(p.annual_savings) || 0, Number(p.annual_income) || 0), start: start,
      freedom: typeof fy === "number" ? fy + " (age " + (p.age + fy - r.baseYear) + ")" : "Not reached",
      atRetire: retire > p.age && before ? before.netWorth : null,
      lasts: out ? "Runs out at age " + out.age : last ? "Lasts past age " + last.age : "No projection",
      outAge: out ? out.age : null,
      atEnd: last ? last.netWorth : 0, endAge: last ? last.age : null
    };
  }

  var ROWS = [
    ["Age now", "age", "n"], ["Retire at", "retire", "n"], ["Province", "province", "t"],
    ["Annual income", "income", "$"], ["Annual spending", "spend", "$"], ["Annual savings", "savings", "$"], ["Savings today", "start", "$"],
    ["Financial freedom year", "freedom", "t"], ["Savings when you retire", "atRetire", "$"], ["Money lasts", "lasts", "t"], ["Savings at end of plan", "atEnd", "$"]
  ];

  // Rebuild the panel, keeping focus, and any half-typed name, on the control that had it.
  function render() {
    var a = document.activeElement, fid = a && host.contains(a) ? a.id : "", typed = a && a.tagName === "INPUT" && host.contains(a) ? a.value : null;
    draw();
    var n = fid && document.getElementById(fid);
    if (n) { if (typed !== null) n.value = typed; n.focus(); }
  }
  function draw() {
    host.textContent = "";
    var grid = el("div", { class: "nx-form" });
    SLOTS.forEach(function (L, i) {
      var s = state.slots[i], f = el("div", { class: "nx-f" });
      f.appendChild(el("label", { class: "nx-l", for: "nc-name-" + L }, "Name for plan " + L));
      var inp = el("input", { class: "nx-i", id: "nc-name-" + L, type: "text", maxlength: String(NAME_MAX), autocomplete: "off" });
      inp.value = s ? s.name : "Plan " + L;
      inp.addEventListener("change", function () {
        if (!state.slots[i]) return;
        state.slots[i].name = cleanName(inp.value, i); inp.value = state.slots[i].name;
        var ok = write();
        // Redraw after the focus move that ended the edit (Tab or a click), so focus lands where the person sent it.
        setTimeout(function () { render(); say(ok ? "Renamed plan " + L + "." : "Not saved: this browser refused to store the comparison."); }, 0);
      });
      f.appendChild(inp);
      var save = el("button", { class: "nx-btn", type: "button", id: "nc-save-" + L }, "Keep the plan on screen as " + L);
      save.addEventListener("click", function () { keep(i, inp.value); });
      var open = el("button", { class: "nx-btn", type: "button", id: "nc-open-" + L }, "Open " + L + " in the planner");
      open.disabled = !s;
      open.addEventListener("click", function () { openIn(i); });
      var row = el("div", { class: "nx-tog" }); row.appendChild(save); row.appendChild(open);
      f.appendChild(row);
      f.appendChild(el("p", { class: "nx-h", id: "nc-when-" + L }, s ? "Kept " + new Date(s.savedAt).toLocaleString() + "." : "Empty."));
      grid.appendChild(f);
    });
    host.appendChild(grid);
    host.appendChild(el("p", { class: "nx-h", id: "nc-assumptions" },
      "Couple projections use the same age for both people and combine their savings. The stress test uses the single-person projection and skips life events."));
    host.appendChild(el("p", { class: "nx-h", id: "nc-msg", role: "status", "aria-live": "polite" }));
    var a = state.slots[0], b = state.slots[1];
    if (!a || !b) { host.appendChild(el("p", { class: "nx-p", id: "nc-empty" }, "Keep a plan as A, change the inputs above, then keep it as B to see both side by side.")); return; }
    var sa, sb;
    try { sa = summary(a.profile); sb = summary(b.profile); } catch (e) { host.appendChild(el("p", { class: "nx-p" }, "These kept plans could not be worked out: " + ((e && e.message) || e))); return; }
    host.appendChild(el("p", { class: "nx-h", id: "nc-cap" }, "Two plans side by side. Money in today's dollars, from the planner's own projection. Illustration, not advice."));
    var wrap = el("div", { class: "nx-tw", role: "region", "aria-label": "Plan comparison", tabindex: "0" });
    var t = el("table", { class: "nx-t", id: "nc-table", "aria-describedby": "nc-cap" });
    var hr = el("tr");
    [["Result", ""], [a.name, "nc-col-a"], [b.name, "nc-col-b"], ["B minus A", ""]].forEach(function (h) { var th = el("th", { scope: "col" }, h[0]); hr.appendChild(th); });
    var th = el("thead"); th.appendChild(hr); t.appendChild(th);
    var tb = el("tbody");
    ROWS.forEach(function (r) {
      var tr = el("tr"), va = sa[r[1]], vb = sb[r[1]];
      tr.appendChild(el("th", { scope: "row" }, r[0]));
      var NA = "Not shown: retire age is not after age now";
      tr.appendChild(el("td", null, r[2] === "$" ? (va === null ? NA : usd(va)) : String(va)));
      tr.appendChild(el("td", null, r[2] === "$" ? (vb === null ? NA : usd(vb)) : String(vb)));
      var diff = r[2] === "$" && (va === null || vb === null) ? "not comparable" : r[2] === "$" ? signed(vb - va) : r[2] === "n" ? (vb - va === 0 ? "same" : (vb - va > 0 ? "+" : "") + (vb - va) + " years") : (va === vb ? "same" : "differs");
      tr.appendChild(el("td", null, diff));
      tb.appendChild(tr);
    });
    t.appendChild(tb); wrap.appendChild(t); host.appendChild(wrap);
  }

  function keep(i, name) {
    var s = store();
    if (!s) { say("The planner has not loaded yet."); return; }
    state.slots[i] = { name: cleanName(name, i), savedAt: Date.now(), profile: copyPlan(s.getState().profile) };
    var ok = write();
    render();
    say(ok ? "Kept the plan on screen as " + SLOTS[i] + "." : "Kept as " + SLOTS[i] + " for this tab only: this browser refused to store it.");
  }
  function openIn(i) {
    var s = store(), slot = state.slots[i];
    if (!s || !slot) return;
    var file = new File([JSON.stringify({ app: "nFIRE", schemaVersion: 1, data: slot.profile })], "plan-" + SLOTS[i] + ".json", { type: "application/json" });
    s.getState().importData(file);
    say("Opening " + slot.name + " in the planner. Undo load above brings back the plan you had.");
  }

  window.addEventListener("storage", function (e) { if (e.key === KEY) { state = read(); render(); } });
  window.__nfCompare = Object.freeze({ state: function () { return JSON.parse(JSON.stringify(state)); }, summary: function (p) { return summary(p); } });
  render();
})();
