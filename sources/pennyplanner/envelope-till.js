(function () {
  "use strict";
  var DB = "FrugalFerretDB";
  var cents = 0;

  function idb(js, arg) {
    return new Promise(function (resolve, reject) {
      var req = indexedDB.open(DB);
      req.onerror = function () {
        reject(req.error);
      };
      req.onsuccess = function () {
        var db = req.result;
        var run = function (stores, mode, cb) {
          return new Promise(function (res, rej) {
            var tx = db.transaction(stores, mode);
            var out;
            try {
              out = cb(tx);
            } catch (e) {
              rej(e);
              return;
            }
            tx.oncomplete = function () {
              res(out && out.result !== undefined ? out.result : out);
            };
            tx.onerror = function () {
              rej(tx.error);
            };
          });
        };
        var fn = new Function("db", "run", "arg", "return (async ()=>{" + js + "})()");
        Promise.resolve(fn(db, run, arg))
          .then(function (v) {
            db.close();
            resolve(v);
          })
          .catch(function (e) {
            db.close();
            reject(e);
          });
      };
    });
  }

  function monthStart() {
    var d = new Date();
    return new Date(d.getFullYear(), d.getMonth(), 1);
  }

  function spentForBudget(budget, txns) {
    var tags = budget.tagIds || [];
    if (!tags.length) return 0;
    var start = monthStart();
    var sum = 0;
    txns.forEach(function (t) {
      if (!t || t.amount >= 0) return;
      var dt = t.date instanceof Date ? t.date : new Date(t.date);
      if (dt < start) return;
      var tg = t.tags || [];
      if (tg.some(function (id) {
        return tags.indexOf(id) >= 0;
      })) {
        sum += Math.abs(t.amount);
      }
    });
    return sum;
  }

  function fmt(n) {
    if (!isFinite(n)) return "0.00";
    return n.toFixed(2);
  }

  function disp() {
    return fmt(cents / 100);
  }

  function isHome() {
    var h = (location.hash || "").replace(/^#/, "");
    return !h || h === "/";
  }

  function renderEnvelopes(grid) {
    if (!grid) return;
    return idb(
      "var budgets=await run(['budgets'],'readonly',t=>t.objectStore('budgets').getAll());" +
        "var txns=await run(['transactions'],'readonly',t=>t.objectStore('transactions').getAll());" +
        "return [budgets,txns];"
    ).then(function (pair) {
        var budgets = pair[0] || [];
        var txns = pair[1] || [];
        grid.textContent = "";
        if (!budgets.length) {
          var empty = document.createElement("p");
          empty.className = "pp-env-empty";
          empty.textContent = "No envelopes yet. Add a budget under Planning, or try demo data.";
          grid.appendChild(empty);
          return;
        }
        budgets.forEach(function (b) {
          var spent = spentForBudget(b, txns);
          var cap = Number(b.amount) || 0;
          var pct = cap > 0 ? Math.min(100, (spent / cap) * 100) : spent > 0 ? 100 : 0;
          var left = cap - spent;
          var li = document.createElement("article");
          li.className = "pp-env";
          li.setAttribute("role", "listitem");
          var h = document.createElement("h3");
          h.className = "pp-env-name";
          h.textContent = b.name || "Envelope";
          var sub = document.createElement("p");
          sub.className = "pp-env-amt";
          sub.textContent = "Budget " + fmt(cap);
          var fill = document.createElement("div");
          fill.className = "pp-env-fill" + (pct >= 92 ? " warn" : "");
          fill.setAttribute("aria-hidden", "true");
          var bar = document.createElement("span");
          bar.style.setProperty("--pp-pct", pct + "%");
          bar.style.width = pct + "%";
          fill.appendChild(bar);
          var rest = document.createElement("p");
          rest.className = "pp-env-left";
          rest.textContent = (left >= 0 ? left : 0) === left ? fmt(Math.max(0, left)) + " left" : fmt(0) + " left";
          li.appendChild(h);
          li.appendChild(sub);
          li.appendChild(fill);
          li.appendChild(rest);
          grid.appendChild(li);
        });
    }).catch(function () {
      grid.textContent = "";
    });
  }

  function syncHome() {
    var panel = document.getElementById("pp-env-panel");
    var home = isHome();
    document.body.classList.toggle("pp-envelope-home", home);
    if (panel) panel.hidden = !home;
    if (home) {
      renderEnvelopes(document.getElementById("pp-env-grid"));
    }
  }

  function loadTillCategories(host) {
    if (!host) return;
    host.textContent = "";
    idb("return await run(['budgets'],'readonly',t=>t.objectStore('budgets').getAll());")
      .then(function (budgets) {
        (budgets || []).forEach(function (b) {
          var btn = document.createElement("button");
          btn.type = "button";
          btn.textContent = b.name || "Envelope";
          btn.addEventListener("click", function () {
            commitExpense(b);
          });
          host.appendChild(btn);
        });
        if (!budgets || !budgets.length) {
          var p = document.createElement("p");
          p.className = "mut";
          p.textContent = "Add a budget first.";
          host.appendChild(p);
        }
      })
      .catch(function () {});
  }

  function commitExpense(budget) {
    if (cents <= 0) return;
    var amount = -(cents / 100);
    idb(
      "var accs=await run(['accounts'],'readonly',t=>t.objectStore('accounts').getAll());" +
        "if(!accs.length) throw new Error('no account');" +
        "var rec={accountId:accs[0].id,amount:arg.amount,description:arg.label,date:new Date(),tags:arg.tags,createdAt:new Date()};" +
        "await run(['transactions'],'readwrite',t=>t.objectStore('transactions').add(rec));",
      { amount: amount, label: budget.name || "Expense", tags: budget.tagIds || [] }
    )
      .then(function () {
        if (window.ffBump) {
          try {
            ffBump();
          } catch (e) {}
        }
        closeTill();
        syncHome();
        try {
          window.dispatchEvent(new Event("pp-till-saved"));
        } catch (e) {}
      })
      .catch(function () {});
  }

  function openTill(dlg) {
    cents = 0;
    var d = document.getElementById("pp-till-disp");
    if (d) d.textContent = disp();
    loadTillCategories(document.getElementById("pp-till-cats"));
    if (dlg && typeof dlg.showModal === "function") dlg.showModal();
  }

  function closeTill() {
    var dlg = document.getElementById("pp-till");
    cents = 0;
    if (dlg && typeof dlg.close === "function") dlg.close();
  }

  function wireTill() {
    var dlg = document.getElementById("pp-till");
    var grid = document.getElementById("pp-till-keys");
    var dispEl = document.getElementById("pp-till-disp");
    if (!dlg || !grid) return;

    function paint() {
      if (dispEl) dispEl.textContent = disp();
      var cats = document.getElementById("pp-till-cats");
      if (cats) {
        cats.querySelectorAll("button").forEach(function (b) {
          b.disabled = cents <= 0;
        });
      }
    }

    grid.addEventListener("click", function (ev) {
      var t = ev.target;
      if (!t || t.tagName !== "BUTTON") return;
      var k = t.getAttribute("data-k");
      if (k === "bk") {
        cents = Math.floor(cents / 10);
      } else if (k === "clr") {
        cents = 0;
      } else if (k != null) {
        var d = parseInt(k, 10);
        if (d >= 0 && d <= 9) cents = Math.min(cents * 10 + d, 999999999);
      }
      paint();
    });

    var add = document.getElementById("ff-add");
    if (add) {
      add.addEventListener(
        "click",
        function (e) {
          e.preventDefault();
          e.stopPropagation();
          openTill(dlg);
        },
        true
      );
    }

    var closeBtn = document.getElementById("pp-till-close");
    if (closeBtn) closeBtn.addEventListener("click", closeTill);
    dlg.addEventListener("cancel", function (e) {
      e.preventDefault();
      closeTill();
    });
  }

  function wire() {
    wireTill();
    syncHome();
    window.addEventListener("hashchange", syncHome);
    window.addEventListener("pp-till-saved", syncHome);
    setInterval(function () {
      if (isHome()) renderEnvelopes(document.getElementById("pp-env-grid"));
    }, 8000);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wire);
  else wire();
})();