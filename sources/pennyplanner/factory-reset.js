(function () {
  "use strict";
  var NS = "frugal-ferret";
  function wipeLs() {
    var keys = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (!k) continue;
        if (k === "pennyplanner.tz" || k === "frugalferret.look" || /^nfire_/.test(k)) keys.push(k);
      }
    } catch (e) {}
    keys.forEach(function (k) {
      try {
        localStorage.removeItem(k);
      } catch (e) {}
    });
  }
  function delDb(name) {
    return new Promise(function (res) {
      try {
        var q = indexedDB.deleteDatabase(name);
        q.onsuccess = q.onerror = q.onblocked = function () {
          res();
        };
      } catch (e) {
        res();
      }
    });
  }
  function run() {
  var msg = "Erase all PennyPlanner data on this device? This cannot be undone.";
    if (!window.confirm(msg)) return;
    Promise.all([delDb("FrugalFerretDB"), delDb("nFireDB")]).then(function () {
      wipeLs();
      if (window.OmnevumDemo && OmnevumDemo.endSession) OmnevumDemo.endSession(NS);
      location.reload();
    });
  }
  document.addEventListener("DOMContentLoaded", function () {
    var btn = document.getElementById("factory-reset");
    if (btn) btn.addEventListener("click", run);
  });
})();