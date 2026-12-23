// Life events, partner and a one-page print summary. Events and the partner are part of the plan (profile.events,
// profile.couple), saved and loaded with it through the store's updateProfile; the planner's engine reads them.
(function () {
  "use strict";
  var host = document.getElementById("nf-life-body");
  if (!host) return;
  var MAX = 20, LABEL_MAX = 40, drawn = "";

  function store() { return window.__nfStore || null; }
  function plan() { var s = store(); return s ? s.getState().profile : null; }
  function grp(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function usd(v) { var d = Math.round(Number(v) || 0); return (d < 0 ? "-$" : "$") + grp(Math.abs(d)); }
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text != null) e.textContent = text;
    return e;
  }
  function say(t) { var m = document.getElementById("nl-msg"); if (m) m.textContent = t; }
  function events(p) { return Array.isArray(p && p.events) ? p.events.filter(function (e) { return e && typeof e === "object"; }) : []; }
  function couple(p) {
    var c = p && p.couple && typeof p.couple === "object" ? p.couple : {};
    var n = function (x) { return typeof x === "number" && isFinite(x) && x >= 0 ? x : 0; };
    return { enabled: c.enabled === true, cppAmount: n(c.cppAmount), oasAmount: n(c.oasAmount), split: c.split === true };
  }
  function cleanLabel(s) { return String(s || "").replace(/[\u0000-\u001f\u007f]/g, "").trim().slice(0, LABEL_MAX); }
  function eventText(e) {
    var what = e.kind === "change"
      ? (e.amount < 0 ? "Spending falls by " + usd(-e.amount) + " a year" : "Spending rises by " + usd(e.amount) + " a year") + " from age " + e.age
      : (e.amount < 0 ? "Money received: " + usd(-e.amount) : "One-time cost: " + usd(e.amount)) + " at age " + e.age;
    return (e.label ? e.label + ": " : "") + what;
  }
  function field(id, label, input, hint) {
    var f = el("div", { class: "nx-f" });
    f.appendChild(el("label", { class: "nx-l", for: id }, label));
    f.appendChild(input);
    if (hint) f.appendChild(el("p", { class: "nx-h", id: id + "-h" }, hint));
    if (hint) input.setAttribute("aria-describedby", id + "-h");
    return f;
  }
  function numInput(id, value, min, max) {
    var i = el("input", { class: "nx-i", id: id, type: "number", inputmode: "decimal", min: String(min), max: String(max), step: "1" });
    i.value = value == null ? "" : String(value);
    return i;
  }
  function check(id, label, on) {
    var w = el("label", { class: "nx-chk", for: id }), i = el("input", { type: "checkbox", id: id });
    i.checked = !!on;
    w.appendChild(i); w.appendChild(el("span", { class: "nx-l" }, label));
    return w;
  }
  function save(patch, msg) {
    var s = store();
    if (!s) { say("The planner has not loaded yet."); return; }
    s.getState().updateProfile(patch);
    render();
    say(msg);
  }

  function render() {
    var a = document.activeElement, fid = a && host.contains(a) ? a.id : "";
    draw();
    var n = fid && document.getElementById(fid);
    if (n) n.focus();
  }
  function draw() {
    var p = plan();
    host.textContent = "";
    if (!p) { host.appendChild(el("p", { class: "nx-h" }, "The planner has not loaded yet.")); return; }
    var ev = events(p), c = couple(p);
    drawn = JSON.stringify([ev, c]);

    host.appendChild(el("h3", { class: "nx-h3", id: "nl-ev-h" }, "One-time costs and spending changes"));
    host.appendChild(el("p", { class: "nx-p" }, "A one-time cost is paid in the year you reach that age (a negative amount is money received, such as an inheritance). A spending change raises or lowers your yearly retirement spending from that age on (for example less travel after 75). Today's dollars. Up to " + MAX + "."));
    var form = el("div", { class: "nx-form" });
    var kind = el("select", { class: "nx-i", id: "nl-kind" });
    [["once", "One-time cost or money received"], ["change", "Spending change from this age"]].forEach(function (o) { var op = el("option", { value: o[0] }, o[1]); kind.appendChild(op); });
    form.appendChild(field("nl-kind", "Kind", kind));
    form.appendChild(field("nl-age", "Age", numInput("nl-age", p.target_retirement_age, 18, 120), "Whole years, 18 to 120."));
    form.appendChild(field("nl-amt", "Amount", numInput("nl-amt", "", -1e9, 1e9), "Below zero: money received, or spending falls."));
    var lab = el("input", { class: "nx-i", id: "nl-label", type: "text", maxlength: String(LABEL_MAX), autocomplete: "off" });
    form.appendChild(field("nl-label", "Name (optional)", lab));
    host.appendChild(form);
    var add = el("button", { class: "nx-btn nx-primary", type: "button", id: "nl-add" }, "Add event");
    add.addEventListener("click", function () { addEvent(kind.value, document.getElementById("nl-age").value, document.getElementById("nl-amt").value, lab.value); });
    host.appendChild(add);

    if (!ev.length) host.appendChild(el("p", { class: "nx-h", id: "nl-none" }, "No events yet. The plan uses the same yearly spending every retirement year."));
    else {
      var ul = el("ul", { class: "nx-ul", id: "nl-list", "aria-labelledby": "nl-ev-h" });
      ev.forEach(function (e, i) {
        var li = el("li", { class: "nl-row" });
        li.appendChild(el("span", null, eventText(e)));
        var rm = el("button", { class: "nx-btn", type: "button", id: "nl-rm-" + i, "aria-label": "Remove " + eventText(e) }, "Remove");
        rm.addEventListener("click", function () { removeEvent(i); });
        li.appendChild(rm);
        ul.appendChild(li);
      });
      host.appendChild(ul);
    }

    host.appendChild(el("h3", { class: "nx-h3" }, "Partner"));
    host.appendChild(el("p", { class: "nx-p" }, "Plan as a couple: your partner is taken to be your age, with their own CPP and OAS on their own tax return. Enter both partners' savings above as one household. Splitting moves up to half of the eligible pension income (workplace pension and bridge at any age; RRSP or RRIF withdrawals from 65) to the partner where that lowers the household's tax (CRA form T1032)."));
    var cbox = check("nl-couple", "Plan as a couple", c.enabled);
    cbox.querySelector("input").addEventListener("change", function (e) { setCouple({ enabled: e.target.checked }, e.target.checked ? "Couple mode on." : "Couple mode off."); });
    host.appendChild(cbox);
    var pf = el("div", { class: "nx-form" });
    var cpp = numInput("nl-pcpp", c.cppAmount, 0, 1e9), oas = numInput("nl-poas", c.oasAmount, 0, 1e9);
    cpp.disabled = oas.disabled = !c.enabled;
    cpp.addEventListener("change", function () { setNum("cppAmount", cpp); });
    oas.addEventListener("change", function () { setNum("oasAmount", oas); });
    pf.appendChild(field("nl-pcpp", "Partner's yearly CPP", cpp, "Starts at your CPP start age."));
    pf.appendChild(field("nl-poas", "Partner's yearly OAS", oas, "Starts at 65; recovery tax applies on their income."));
    host.appendChild(pf);
    var sbox = check("nl-split", "Split eligible pension income", c.split);
    sbox.querySelector("input").disabled = !c.enabled;
    sbox.querySelector("input").addEventListener("change", function (e) { setCouple({ split: e.target.checked }, e.target.checked ? "Pension splitting on." : "Pension splitting off."); });
    host.appendChild(sbox);

    host.appendChild(el("h3", { class: "nx-h3" }, "Print"));
    var pr = el("button", { class: "nx-btn", type: "button", id: "nl-print" }, "Print a one-page summary");
    pr.addEventListener("click", printSummary);
    host.appendChild(pr);
    host.appendChild(el("p", { class: "nx-h", id: "nl-msg", role: "status", "aria-live": "polite" }));
  }

  function addEvent(kind, ageS, amtS, label) {
    var p = plan(); if (!p) return;
    var ev = events(p), age = Number(ageS), amt = Number(amtS);
    if (ev.length >= MAX) { say("Not added: a plan holds up to " + MAX + " events."); return; }
    if (String(ageS).trim() === "" || !Number.isInteger(age) || age < 18 || age > 120) { say("Not added: age must be a whole number from 18 to 120."); return; }
    if (String(amtS).trim() === "" || !isFinite(amt) || amt === 0 || Math.abs(amt) > 1e9) { say("Not added: enter an amount other than zero, up to 1,000,000,000 either way."); return; }
    var e = { kind: kind === "change" ? "change" : "once", age: age, amount: Math.round(amt), label: cleanLabel(label) };
    save({ events: ev.concat([e]) }, "Added: " + eventText(e) + ".");
    var l = document.getElementById("nl-label"), m = document.getElementById("nl-amt");
    if (l) l.value = ""; if (m) m.value = "";
  }
  function removeEvent(i) {
    var p = plan(); if (!p) return;
    var ev = events(p), gone = ev[i];
    if (!gone) return;
    ev = ev.slice(0, i).concat(ev.slice(i + 1));
    save({ events: ev }, "Removed: " + eventText(gone) + ".");
    var next = document.getElementById("nl-rm-" + Math.min(i, ev.length - 1)) || document.getElementById("nl-add");
    if (next) next.focus();
  }
  function setCouple(patch, msg) {
    var p = plan(); if (!p) return;
    var c = couple(p); Object.keys(patch).forEach(function (k) { c[k] = patch[k]; });
    save({ couple: c }, msg);
  }
  function setNum(k, input) {
    var v = Number(input.value);
    if (input.value.trim() === "" || !isFinite(v) || v < 0 || v > 1e9) { say("Not saved: enter an amount from 0 to 1,000,000,000."); return; }
    var patch = {}; patch[k] = Math.round(v);
    setCouple(patch, "Saved the partner's " + (k === "cppAmount" ? "CPP" : "OAS") + ".");
  }

  // One page: the main inputs, the key results and the year table every five years, from the planner's own engine.
  function printSummary() {
    var p = plan(); if (!p || !globalThis.nFIREEngine) { say("The planner has not loaded yet."); return; }
    var box = document.getElementById("nf-print");
    if (!box) { box = el("div", { id: "nf-print" }); document.body.appendChild(box); }
    box.textContent = "";
    var r = globalThis.nFIREEngine.simulate(p), rows = r.projection || [], sm = window.__nfCompare ? window.__nfCompare.summary(p) : null;
    var c = couple(p), ev = events(p);
    box.appendChild(el("h1", null, "NestEggNinja retirement summary"));
    box.appendChild(el("p", null, "Printed " + new Date().toLocaleDateString() + ". Money in today's dollars. Illustration only, not financial, tax or legal advice."));
    var kv = [
      ["Age now", String(p.age)], ["Retire at", String(p.target_retirement_age)], ["Province", String(p.province)],
      ["Yearly income", usd(p.annual_income)], ["Yearly spending", usd(p.annual_spend)], ["Yearly savings", usd(p.annual_savings)],
      ["Savings today", usd((p.assets.rrsp || 0) + (p.assets.tfsa || 0) + (p.assets.non_reg || 0)) + " (RRSP " + usd(p.assets.rrsp) + ", TFSA " + usd(p.assets.tfsa) + ", other " + usd(p.assets.non_reg) + ")"],
      ["CPP and OAS", usd(p.assumptions.cppAmount) + " CPP from " + p.assumptions.cppStartAge + ", " + usd(p.assumptions.oasAmount) + " OAS from 65"],
      ["Workplace pension", p.pension.enabled ? (p.pension.mode === "fixed" ? usd(p.pension.annualAmount) + " a year" : "Worked out from service") + " from " + p.pension.startAge : "None"],
      ["Partner", c.enabled ? usd(c.cppAmount) + " CPP, " + usd(c.oasAmount) + " OAS; pension splitting " + (c.split ? "on" : "off") : "Single plan"],
      ["Growth and inflation", (p.assumptions.growthRate * 100).toFixed(1) + "% growth, " + (p.assumptions.inflationRate * 100).toFixed(1) + "% inflation, plan to age " + p.assumptions.lifespan]
    ];
    if (sm) kv.push(["Financial freedom year", sm.freedom], ["Savings when you retire", sm.atRetire == null ? "Not shown" : usd(sm.atRetire)], ["Money lasts", sm.lasts], ["Savings at end of plan", usd(sm.atEnd)]);
    var t = el("table"), tb = el("tbody");
    kv.forEach(function (x) { var tr = el("tr"); tr.appendChild(el("th", { scope: "row" }, x[0])); tr.appendChild(el("td", null, x[1])); tb.appendChild(tr); });
    t.appendChild(tb); box.appendChild(t);
    if (ev.length) {
      box.appendChild(el("h2", null, "Life events"));
      var ul = el("ul"); ev.forEach(function (e) { ul.appendChild(el("li", null, eventText(e))); }); box.appendChild(ul);
    }
    if (c.enabled) box.appendChild(el("p", null,
      "Both people use the same age and share one pool of savings. The stress test uses the single-person projection and skips life events."));
    box.appendChild(el("h2", null, "Savings by age"));
    var yt = el("table"), h = el("tr");
    ["Age", "Total", "RRSP", "TFSA", "Other"].forEach(function (x) { h.appendChild(el("th", { scope: "col" }, x)); });
    var th = el("thead"); th.appendChild(h); yt.appendChild(th);
    var yb = el("tbody");
    rows.filter(function (x, i) { return i === 0 || x.age % 5 === 0 || i === rows.length - 1; }).forEach(function (x) {
      var tr = el("tr");
      [String(x.age), usd(x.netWorth), usd(x.rrsp), usd(x.tfsa), usd(x.nonReg)].forEach(function (v, i) { tr.appendChild(el(i ? "td" : "th", i ? null : { scope: "row" }, v)); });
      yb.appendChild(tr);
    });
    yt.appendChild(yb); box.appendChild(yt);
    document.body.classList.add("nf-printing");
    var done = function () { document.body.classList.remove("nf-printing"); window.removeEventListener("afterprint", done); };
    window.addEventListener("afterprint", done);
    say("Opening the print dialog for a one-page summary.");
    try { window.print(); } catch (e) { done(); say("This browser blocked printing here. Use Save plan file instead."); }
  }

  // redraw when the plan changes elsewhere (a loaded file, another tab, Undo), unless this panel has focus mid-edit
  function watch() {
    var s = store();
    if (!s || typeof s.subscribe !== "function") { setTimeout(watch, 300); return; }
    s.subscribe(function (st) {
      var p = st.profile;
      if (JSON.stringify([events(p), couple(p)]) === drawn) return;
      render();
    });
    render();
  }
  window.__nfLife = Object.freeze({ eventText: eventText });
  watch();
})();
