(function () {
  "use strict";
  var APP_ID = "blipbridge-device-companion";
  var KEY = "omn.apps.blipbridge-device-companion.v1";
  var STATE_KEY = "omn.apps.blipbridge-device-companion.state.v1";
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
    if (globalThis.BlipBridge && BlipBridge.reloadFromStore) BlipBridge.reloadFromStore();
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

  function seedDemo() {
    var demoState = {
      paired: true,
      deviceName: "Demo lamp bridge",
      batteryPct: 72,
      lastSeen: new Date().toISOString(),
      irProfiles: [{ id: "demo-light", label: "Desk light", code: "RC5:0x35" }],
      meshChannels: [{ id: "demo", label: "Demo mesh", nodes: 2 }],
      outbox: [{ id: "d1", channel: "demo", body: "Hello from demo node", at: new Date().toISOString(), status: "sent" }],
      files: [{ path: "/demo/status.json", size: 128, mtime: new Date().toISOString() }]
    };
    try {
      localStorage.setItem(sk(STATE_KEY), JSON.stringify(demoState));
      localStorage.setItem(sk(KEY), JSON.stringify({ schema: 1, demo: true }));
    } catch (e) {}
    if (BlipBridge.reloadFromStore) BlipBridge.reloadFromStore();
  }

  function startDemo() {
    Demo.beginSession(APP_ID, {
      banner: { label: "Demo mode. Simulated device only." },
      onEnter: seedDemo,
      onStep: function (step) {
        var node = step && step.target ? document.querySelector(step.target) : null;
        if (node && node.id && node.id.indexOf("view-") === 0) node.click();
      },
      tourSteps: [
        { target: "#view-remote", title: "Remote", body: "Saved infrared profiles. Live send waits for owner transport test." },
        { target: "#view-mesh", title: "Mesh", body: "Queue messages offline. MeshCore path only in v1." },
        { target: "#view-deck", title: "Deck", body: "Read-only status and file names from the device." },
        { target: "#pair-sim", title: "Pair", body: "Demo uses fictional hardware. Storage stays in the demo prefix." }
      ],
      adapter: tourAdapter()
    });
  }

  document.getElementById("try-demo").addEventListener("click", startDemo);
  document.getElementById("exit-demo").addEventListener("click", function () {
    Demo.endSession(APP_ID);
  });
  document.getElementById("factory-reset").addEventListener("click", function () {
    if (!confirm("Delete all BlipBridge data on this device?")) return;
    Demo.factoryReset(APP_ID, [KEY, STATE_KEY]);
    if (BlipBridge.reloadFromStore) BlipBridge.reloadFromStore();
  });

  if (Demo.isActive(APP_ID)) Demo._uiSetDemoActive(APP_ID, true, { label: "Demo mode. Simulated device only." });
})();