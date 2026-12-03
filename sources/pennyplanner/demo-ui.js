(function () {
  "use strict";
  var APP = "frugal-ferret";
  var FIXTURE = {
    app: "Frugal Ferret",
    schemaVersion: 12,
    data: {
      accounts: [{ id: 1, name: "Chequing", currency: "CAD" }],
      categories: [
        { id: 1, name: "Groceries" },
        { id: 2, name: "Rent" }
      ],
      transactions: [
        {
          id: 1,
          accountId: 1,
          categoryId: 1,
          amount: -42.5,
          description: "Farm market",
          date: "2026-11-01T12:00:00.000Z"
        }
      ]
    }
  };
  function wire() {
    var demo = window.OmnevumDemo;
    if (!demo) return;
    demo.configure({
      strings: { tourSkip: "Skip", tourNext: "Next", tourDone: "Done" }
    });
    var tryBtn = document.getElementById("try-demo");
    var exitBtn = document.getElementById("exit-demo");
    var banner = document.getElementById("demo-banner");
    var bar = document.querySelector(".ff-demo-bar");
    if (!tryBtn) return;
    function sync() {
      var on = demo.isActive(APP);
      if (banner) {
        banner.hidden = !on;
        banner.textContent = on ? "Demo ledger" : "";
      }
      if (exitBtn) exitBtn.hidden = !on;
      tryBtn.hidden = on;
    }
    tryBtn.addEventListener("click", function () {
      demo.beginSession(APP, {
        banner: "Demo ledger",
        tourSteps: [
          { target: "#ff-add", title: "Till", body: "Tap plus, type an amount, tap an envelope." },
          { target: "#pp-env-grid", title: "Envelopes", body: "Each tile fills toward its budget." }
        ],
        onEnter: function () {
          if (window.ffM && ffM.prep) {
            try {
              ffM.prep(JSON.parse(JSON.stringify(FIXTURE)));
            } catch (e) {}
          }
        }
      });
      sync();
    });
    if (exitBtn) {
      exitBtn.addEventListener("click", function () {
        demo.endSession(APP);
        location.reload();
      });
    }
    sync();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wire);
  else wire();
})();