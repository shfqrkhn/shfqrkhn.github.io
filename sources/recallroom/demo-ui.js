(function () {
  "use strict";
  var APP_ID = "recallroom-flashcards";
  var KEY = "omn.apps.recallroom-flashcards.v1";
  var Demo = globalThis.OmnevumDemo;
  if (!Demo) return;

  function sk(k) {
    return Demo.storageKey(APP_ID, k);
  }

  Demo._uiSetDemoActive = function (appId, on, meta) {
    var banner = document.getElementById("demo-banner");
    var exitBtn = document.getElementById("exit-demo");
    var tryBtn = document.getElementById("try-demo");
    if (banner) {
      banner.hidden = !on;
      banner.textContent = (meta && meta.label) || "Demo mode";
    }
    if (exitBtn) exitBtn.hidden = !on;
    if (tryBtn) tryBtn.hidden = !!on;
  };

  Demo.onAfterExit = function () {
    if (globalThis.RecallRoom && RecallRoom.reloadFromStore) RecallRoom.reloadFromStore();
  };

  function tourAdapter() {
    var host = null;
    return {
      close: function () {
        var h = document.getElementById("demo-tour");
        if (h) h.hidden = true;
      },
      showStep: function (step, i, total, ctl) {
        if (!host) {
          host = document.createElement("div");
          host.id = "demo-tour";
          host.className = "card";
          document.body.appendChild(host);
        }
        host.hidden = false;
        host.textContent = "";
        var p = document.createElement("p");
        p.textContent = (step.title ? step.title + ". " : "") + (step.body || "");
        host.appendChild(p);
        var bar = document.createElement("div");
        bar.className = "row";
        var skip = document.createElement("button");
        skip.type = "button";
        skip.className = "btn";
        skip.textContent = ctl.labels.skip;
        skip.addEventListener("click", ctl.onSkip);
        var next = document.createElement("button");
        next.type = "button";
        next.className = "btn pri";
        next.textContent = ctl.isLast ? ctl.labels.done : ctl.labels.next;
        next.addEventListener("click", ctl.onNext);
        bar.appendChild(skip);
        bar.appendChild(next);
        host.appendChild(bar);
      }
    };
  }

  function seedDemo() {
    var now = new Date().toISOString();
    var demo = {
      schema: 1,
      decks: [
        {
          id: "demo-deck",
          title: "Demo deck",
          cards: [
            {
              id: "c1",
              front: "What stays on device?",
              back: "Your decks and review schedule.",
              due: now,
              intervalDays: 0,
              reps: 0
            },
            {
              id: "c2",
              front: "How do backups travel?",
              back: "JSON export and import only.",
              due: now,
              intervalDays: 1,
              reps: 1
            },
            {
              id: "c3",
              front: "Good grade effect?",
              back: "Interval doubles up to one year.",
              due: now,
              intervalDays: 0,
              reps: 0
            }
          ]
        }
      ]
    };
    try {
      localStorage.setItem(sk(KEY), JSON.stringify(demo));
    } catch (e) {}
    if (RecallRoom.reloadFromStore) RecallRoom.reloadFromStore();
  }

  function startDemo() {
    Demo.beginSession(APP_ID, {
      banner: { label: "Demo mode. Sample deck only." },
      onEnter: seedDemo,
      onStep: function (step) {
        var node = step && step.target ? document.querySelector(step.target) : null;
        if (node && node.id && node.id.indexOf("view-") === 0) node.click();
      },
      tourSteps: [
        { target: "#view-decks", title: "Decks", body: "Create decks and edit card fronts and backs." },
        { target: "#view-review", title: "Review", body: "Due cards queue here with simple spacing." },
        { target: "#export-backup", title: "Backup", body: "Export or import a JSON file offline." }
      ],
      adapter: tourAdapter()
    });
  }

  document.getElementById("try-demo").addEventListener("click", startDemo);
  document.getElementById("exit-demo").addEventListener("click", function () {
    Demo.endSession(APP_ID);
  });
  document.getElementById("factory-reset").addEventListener("click", function () {
    if (!confirm("Delete all RecallRoom data on this device?")) return;
    Demo.factoryReset(APP_ID, [KEY]);
    if (RecallRoom.reloadFromStore) RecallRoom.reloadFromStore();
  });

  if (Demo.isActive(APP_ID)) Demo._uiSetDemoActive(APP_ID, true, { label: "Demo mode. Sample deck only." });
})();