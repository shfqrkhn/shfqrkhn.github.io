(function () {
  "use strict";
  var APP_ID = "intelinsight";
  var KEY = "omn.apps.intelinsight-workbench.v1";
  var DEFEND_KEY = "omn.apps.intelinsight-workbench.defend.v1";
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
    if (globalThis.IntelInsight && typeof IntelInsight.reloadFromStore === "function") {
      IntelInsight.reloadFromStore();
    }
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
        var skip = document.createElement("button");
        skip.type = "button";
        skip.textContent = ctl.labels.skip;
        skip.addEventListener("click", ctl.onSkip);
        var next = document.createElement("button");
        next.type = "button";
        next.textContent = ctl.isLast ? ctl.labels.done : ctl.labels.next;
        next.addEventListener("click", ctl.onNext);
        bar.appendChild(skip);
        bar.appendChild(next);
        host.appendChild(bar);
      }
    };
  }

  function seedDemoCase() {
    var sample = {
      id: "demo-case",
      schema: 1,
      question: "Demo: what sources support this claim?",
      scope: "Synthetic training case only",
      revision: 1,
      records: [
        { id: "demo-1", kind: "note", title: "Sample note", body: "Offline demo record.", created: new Date().toISOString() }
      ],
      custody: [],
      purpose: []
    };
    var vaultNs = Demo.vaultNamespace(APP_ID, "intelinsight");
    var chain = Promise.resolve();
    if (globalThis.OmnevumVault && OmnevumVault.set) {
      chain = OmnevumVault.set(vaultNs, "case:" + sample.id, sample);
    }
    chain.then(function () {
      try {
        localStorage.setItem(sk(KEY), JSON.stringify({ schema: 1, lastCaseId: sample.id, sessionOnly: false }));
        localStorage.setItem(
          sk(DEFEND_KEY),
          JSON.stringify({
            schema: 1,
            checklist: "Demo only: fictional progress notes.",
            entries: {
              "ca-drop": { status: "waiting", note: "Fictional persona. No real data." }
            }
          })
        );
      } catch (e) {}
      if (globalThis.IntelInsight && typeof IntelInsight.reloadFromStore === "function") {
        IntelInsight.reloadFromStore();
      }
    });
  }

  function startDemo() {
    Demo.beginSession(APP_ID, {
      banner: { label: "Demo mode. Sample case only." },
      onEnter: seedDemoCase,
      tourSteps: [
        { target: "#mode-tools", title: "Tools", body: "Hash, domain and CSV helpers run offline." },
        { target: "#mode-case", title: "Case", body: "Records and custody log stay on this device." },
        { target: "#mode-defend", title: "Defend", body: "Link-only removal directory. Copy URLs yourself. Notes stay in demo storage." },
        { target: "#tool-run", title: "Run", body: "Try a tool on your own input." }
      ],
      adapter: tourAdapter()
    });
  }

  var tryBtn = document.getElementById("try-demo");
  var exitBtn = document.getElementById("exit-demo");
  var resetBtn = document.getElementById("factory-reset");
  if (tryBtn) tryBtn.addEventListener("click", startDemo);
  if (exitBtn) exitBtn.addEventListener("click", function () { Demo.endSession(APP_ID); });
  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      if (!confirm("Delete all IntelInsight data on this device?")) return;
      Demo.factoryReset(APP_ID, [KEY, DEFEND_KEY]);
      var btn = document.getElementById("case-reset");
      if (btn) btn.click();
    });
  }
  if (Demo.isActive(APP_ID)) Demo._uiSetDemoActive(APP_ID, true, { label: "Demo mode. Sample case only." });

  var academyBtn = document.getElementById("academy-open");
  if (academyBtn) {
    academyBtn.addEventListener("click", function () {
      if (!window.confirm("Open verificationhandbook.com in a new tab? That site is not Omnevum and may see your IP.")) return;
      window.open("https://verificationhandbook.com/", "_blank", "noopener");
    });
  }
})();