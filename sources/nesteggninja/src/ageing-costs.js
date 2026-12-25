// Ageing costs planner (clean-room Omnevum estimator). See ageing-costs-engine.js for figures.
(function () {
  "use strict";
  var host = document.getElementById("nf-ageing-body");
  if (!host || !globalThis.nfAgeingCosts) return;
  var KEY = "nfire_ageing";
  var eng = globalThis.nfAgeingCosts;
  var PROVS = eng.meta.provinces.map(function (p) {
    return [p, p];
  });

  function read() {
    try {
      var o = JSON.parse(localStorage.getItem(KEY) || "null");
      return o && typeof o === "object" ? o : {};
    } catch (e) {
      return {};
    }
  }
  function write(o) {
    try {
      localStorage.setItem(KEY, JSON.stringify(o));
      return true;
    } catch (e) {
      return false;
    }
  }

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      e.setAttribute(k, attrs[k]);
    });
    if (text != null) e.textContent = text;
    return e;
  }
  function field(id, label, input, hint) {
    var f = el("div", { class: "nx-f" });
    f.appendChild(el("label", { class: "nx-l", for: id }, label));
    f.appendChild(input);
    if (hint) f.appendChild(el("p", { class: "nx-h", id: id + "-h" }, hint));
    if (hint) input.setAttribute("aria-describedby", id + "-h");
    return f;
  }
  function select(id, opts, val) {
    var s = el("select", { class: "nx-i", id: id });
    opts.forEach(function (o) {
      var op = el("option", { value: o[0] }, o[1]);
      if (o[0] === val) op.selected = true;
      s.appendChild(op);
    });
    return s;
  }
  function chk(id, label, on) {
    var w = el("label", { class: "nx-chk", for: id });
    var i = el("input", { type: "checkbox", id: id });
    i.checked = !!on;
    w.appendChild(i);
    w.appendChild(el("span", { class: "nx-l" }, label));
    return w;
  }
  function grp(n) {
    return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  }
  function usd(v) {
    var d = Math.round(Number(v) || 0);
    return (d < 0 ? "-$" : "$") + grp(Math.abs(d));
  }
  function catLabel(k) {
    return (
      { food: "Food", housing: "Housing", transport: "Transport", homeCare: "Home care", otherLiving: "Other living" }[k] || k
    );
  }
  function store() {
    return window.__nfStore || null;
  }
  function say(t) {
    var m = document.getElementById("na-msg");
    if (m) m.textContent = t;
  }

  function fromSaved(saved) {
    return {
      household: saved.household === 2 ? 2 : 1,
      province: saved.province && eng.meta.provinces.indexOf(saved.province) >= 0 ? saved.province : "ON",
      health: saved.health || "good",
      homeCare: saved.homeCare || "none",
      standard: saved.standard || "moderate",
      all: !!saved.all,
    };
  }
  var def = fromSaved(read());

  function inputs() {
    return {
      household: +document.getElementById("na-house").value === 2 ? 2 : 1,
      province: document.getElementById("na-prov").value,
      health: document.getElementById("na-health").value,
      homeCare: document.getElementById("na-care").value,
      standard: document.getElementById("na-std").value,
      allStandards: document.getElementById("na-all").checked,
    };
  }

  function drawResult(box, r) {
    box.textContent = "";
    var c = r.chosen;
    box.appendChild(
      el(
        "p",
        { class: "nx-p" },
        "Annual total for " +
          c.standard +
          " living (" +
          (r.household === 2 ? "household of 2" : "one person") +
          ", " +
          r.province +
          "): " +
          usd(c.total)
      )
    );
    var tbl = el("table", { class: "nx-lt" });
    tbl.appendChild(el("caption", { class: "nx-cap" }, "Category breakdown (CAD per year)"));
    var thead = el("thead");
    var hr = el("tr");
    hr.appendChild(el("th", { scope: "col" }, "Category"));
    hr.appendChild(el("th", { scope: "col" }, "Amount"));
    thead.appendChild(hr);
    tbl.appendChild(thead);
    var tb = el("tbody");
    eng.meta.categories.forEach(function (k) {
      var tr = el("tr");
      tr.appendChild(el("th", { scope: "row" }, catLabel(k)));
      tr.appendChild(el("td", null, usd(c.categories[k])));
      tb.appendChild(tr);
    });
    var trT = el("tr");
    trT.appendChild(el("th", { scope: "row" }, "Total"));
    trT.appendChild(el("td", null, usd(c.total)));
    tb.appendChild(trT);
    tbl.appendChild(tb);
    box.appendChild(tbl);

    if (r.standards) {
      var t2 = el("table", { class: "nx-lt" });
      t2.appendChild(el("caption", { class: "nx-cap" }, "All three CES-style living standards"));
      var th2 = el("thead");
      var h2 = el("tr");
      ["Standard", "Annual total"].forEach(function (x) {
        h2.appendChild(el("th", { scope: "col" }, x));
      });
      th2.appendChild(h2);
      t2.appendChild(th2);
      var b2 = el("tbody");
      r.standards.forEach(function (row) {
        var tr = el("tr");
        tr.appendChild(el("th", { scope: "row" }, row.standard));
        tr.appendChild(el("td", null, usd(row.total)));
        b2.appendChild(tr);
      });
      t2.appendChild(b2);
      box.appendChild(t2);
    }

    var apply = el("button", { class: "nx-btn nx-primary", type: "button", id: "na-apply" }, "Use " + usd(c.total) + " as yearly spending in the planner");
    apply.addEventListener("click", function () {
      var s = store();
      if (!s) {
        say("The planner has not loaded yet.");
        return;
      }
      s.getState().updateProfile({ annual_spend: c.total });
      say("Yearly spending set to " + usd(c.total) + ". Check the assumptions form above.");
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
    box.appendChild(apply);
  }

  function render() {
    host.textContent = "";
    var form = el("div", { class: "nx-form" });
    form.appendChild(
      field(
        "na-house",
        "Household size",
        select(
          "na-house",
          [
            ["1", "1 person"],
            ["2", "2 people"],
          ],
          String(def.household)
        )
      )
    );
    form.appendChild(field("na-prov", "Province or territory", select("na-prov", PROVS, def.province)));
    form.appendChild(
      field(
        "na-health",
        "Health status (self-rated)",
        select(
          "na-health",
          [
            ["good", "Good"],
            ["fair", "Fair"],
            ["poor", "Poor"],
          ],
          def.health
        ),
        "Affects out-of-pocket health and personal-care spending in this illustration."
      )
    );
    form.appendChild(
      field(
        "na-care",
        "Paid home care (hours per week)",
        select(
          "na-care",
          [
            ["none", "None"],
            ["low", "Low (about 3)"],
            ["med", "Medium (about 10)"],
            ["high", "High (about 22)"],
          ],
          def.homeCare
        ),
        "Illustrative hours billed at a rounded public/private blended rate, not a care plan."
      )
    );
    form.appendChild(
      field(
        "na-std",
        "Living standard",
        select(
          "na-std",
          [
            ["modest", "Modest (CES-style)"],
            ["moderate", "Moderate (CES-style)"],
            ["comfortable", "Comfortable (CES-style)"],
          ],
          def.standard
        ),
        "Named for the Canadian Elder Standard research bands; amounts here are Omnevum estimates only."
      )
    );
    host.appendChild(form);
    host.appendChild(chk("na-all", "Show all three living standards", def.all));
    var out = el("div", { id: "na-out", "aria-live": "polite" });
    host.appendChild(out);
    host.appendChild(el("p", { class: "nx-h", id: "na-meta", role: "note" }, eng.meta.label + " As-of " + eng.meta.asOf + "."));

    function recalc() {
      var v = inputs();
      def = Object.assign(def, v, { all: v.allStandards });
      write(def);
      drawResult(out, eng.estimate(v));
    }
    host.querySelectorAll("select,#na-all").forEach(function (n) {
      n.addEventListener("change", recalc);
    });
    recalc();
  }

  render();
  // get and set carry these inputs in and out of the plan file
  window.__nfAgeingPanel = {
    refresh: render,
    get: function () {
      var o = read();
      return Object.keys(o).length ? o : void 0;
    },
    set: function (v) {
      if (!v || typeof v !== "object") return;
      def = fromSaved(v);
      write(def);
      render();
    },
  };
})();