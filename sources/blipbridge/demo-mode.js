/* Omnevum demo data engine (P-24). Bundled in IntelInsight; keep aligned with sources/engine/demo-mode.js. */
(function (global) {
  "use strict";
  var ACTIVE_KEY = "omn.demo.active.v1";
  var DATA_PREFIX = "omn.demo.data.";
  var frame = null;
  var beginHooks = {};
  var tourStrings = { tourSkip: "Skip", tourNext: "Next", tourDone: "Done" };

  function registerBeginHooks(appId, hooks) {
    if (!appId) return;
    beginHooks[appId] = hooks || {};
    try {
      document.dispatchEvent(new CustomEvent("OmnevumDemoReady", { detail: { appId: appId } }));
    } catch (e) {}
  }

  function resolveBeginHooks(appId) {
    return beginHooks[appId] || null;
  }

  function read(k) {
    try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; }
  }
  function write(k, v) {
    try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; }
  }

  function configure(patch) {
    if (patch && patch.strings) {
      Object.keys(patch.strings).forEach(function (k) {
        tourStrings[k] = patch.strings[k];
      });
    }
  }

  function attachFrame(api) {
    frame = api || null;
    if (frame && typeof frame.bindExitDemo === "function") {
      frame.bindExitDemo(function () {
        var id = typeof frame.getAppId === "function" ? frame.getAppId() : null;
        if (id) endSession(id);
      });
    }
    return frame;
  }

  function isActive(appId) {
    var a = read(ACTIVE_KEY);
    return !!(a && a[appId]);
  }

  function dataPrefix(appId) {
    return DATA_PREFIX + appId + ".";
  }


  function vaultNamespace(appId, realNs) {
    if (!isActive(appId)) return realNs;
    return realNs + "-demo";
  }

  function purgeDemoVault(realNs) {
    var demoNs = realNs + "-demo";
    var V = global.OmnevumVault;
    if (!V || typeof V.remove !== "function") return;
    try {
      indexedDB.open("OmnevumVault", 1).onsuccess = function (ev) {
        var db = ev.target.result;
        var g = db.transaction("records", "readonly").objectStore("records").getAll();
        g.onsuccess = function () {
          (g.result || []).forEach(function (row) {
            if (row && row.ns === demoNs) V.remove(demoNs, row.key);
          });
        };
      };
    } catch (e) {}
  }

  function storageKey(appId, realKey) {
    if (!isActive(appId)) return realKey;
    return dataPrefix(appId) + realKey;
  }

  function listDataKeys(appId) {
    var p = dataPrefix(appId);
    var keys = [];
    var i;
    for (i = 0; i < localStorage.length; i++) {
      var k = localStorage.key(i);
      if (k && k.indexOf(p) === 0) keys.push(k);
    }
    return keys;
  }

  function listAllDemoKeys() {
    var keys = [];
    var i;
    for (i = 0; i < localStorage.length; i++) {
      var k = localStorage.key(i);
      if (k && (k === ACTIVE_KEY || k.indexOf(DATA_PREFIX) === 0)) keys.push(k);
    }
    return keys;
  }

  function enter(appId) {
    listDataKeys(appId).forEach(function (k) { localStorage.removeItem(k); });
    var a = read(ACTIVE_KEY) || {};
    a[appId] = true;
    write(ACTIVE_KEY, a);
  }

  function exit(appId) {
    purgeDemoVault(appId);
    listDataKeys(appId).forEach(function (k) { localStorage.removeItem(k); });
    var a = read(ACTIVE_KEY);
    if (!a || !a[appId]) return;
    delete a[appId];
    if (Object.keys(a).length) write(ACTIVE_KEY, a);
    else localStorage.removeItem(ACTIVE_KEY);
  }

  function setDemoUi(appId, on, meta) {
    if (frame && typeof frame.setDemoActive === "function") {
      frame.setDemoActive(!!on, meta || {});
      return;
    }
    if (global.OmnevumDemo && typeof global.OmnevumDemo._uiSetDemoActive === "function") {
      global.OmnevumDemo._uiSetDemoActive(appId, !!on, meta || {});
    }
  }

  function endSession(appId) {
    exit(appId);
    setDemoUi(appId, false);
    var hook = global.OmnevumDemo && global.OmnevumDemo.onAfterExit;
    if (typeof hook === "function") hook(appId);
  }

  function beginSession(appId, hooks) {
    hooks = hooks || {};
    enter(appId);
    setDemoUi(appId, true, hooks.banner);
    if (hooks.onEnter) hooks.onEnter();
    if (hooks.tourSteps) runTour(appId, hooks.tourSteps, hooks);
    return true;
  }

  function factoryReset(appId, realKeys) {
    exit(appId);
    (realKeys || []).forEach(function (k) {
      if (k) localStorage.removeItem(k);
    });
  }

  function clearAllDemo() {
    listAllDemoKeys().forEach(function (k) { localStorage.removeItem(k); });
  }

  function clearHighlights() {
    document.querySelectorAll("[data-demo-tour]").forEach(function (n) {
      n.classList.remove("omn-demo-focus");
    });
  }

  function highlightTarget(step) {
    clearHighlights();
    if (!step || !step.target) return null;
    var node = document.querySelector(step.target);
    if (!node) return null;
    if (frame && typeof frame.focusTarget === "function") {
      frame.focusTarget(step.target, { panel: step.panel });
    } else {
      node.classList.add("omn-demo-focus");
      if (step.panel) {
        var tab = document.querySelector('.tab[data-panel="' + step.panel + '"]');
        if (tab) tab.click();
      }
    }
    return node;
  }

  function runTour(appId, steps, hooks) {
    if (!steps || !steps.length) return;
    hooks = hooks || {};
    var idx = 0;

    function finish() {
      clearHighlights();
      if (frame && typeof frame.closeTour === "function") frame.closeTour();
      else if (hooks.adapter && hooks.adapter.close) hooks.adapter.close();
      if (hooks.onDone) hooks.onDone();
    }

    function show(i) {
      var step = steps[i];
      if (!step) {
        finish();
        return;
      }
      var node = highlightTarget(step);
      if (hooks.onStep) hooks.onStep(step, node);
      var labels = {
        skip: tourStrings.tourSkip,
        next: tourStrings.tourNext,
        done: tourStrings.tourDone
      };
      var isLast = i >= steps.length - 1;
      if (frame && typeof frame.openTourStep === "function") {
        frame.openTourStep(
          { title: step.title || "", body: step.body || "" },
          {
            isLast: isLast,
            labels: labels,
            onNext: function () { show(i + 1); },
            onSkip: finish
          }
        );
      } else if (hooks.adapter && hooks.adapter.showStep) {
        hooks.adapter.showStep(step, i, steps.length, {
          onNext: function () { show(i + 1); },
          onSkip: finish,
          labels: labels,
          isLast: isLast
        });
      } else if (hooks.onDone) {
        hooks.onDone();
      }
    }

    show(0);
  }

  function demoEntry(appId) {
    if (!appId) return false;
    var hooks = resolveBeginHooks(appId) || {};
    return beginSession(appId, hooks);
  }

  global.OmnevumDemo = {
    configure: configure,
    attachFrame: attachFrame,
    registerBeginHooks: registerBeginHooks,
    ACTIVE_KEY: ACTIVE_KEY,
    DATA_PREFIX: DATA_PREFIX,
    isActive: isActive,
    storageKey: storageKey,
    vaultNamespace: vaultNamespace,
    enter: enter,
    exit: exit,
    beginSession: beginSession,
    endSession: endSession,
    runTour: runTour,
    factoryReset: factoryReset,
    clearAllDemo: clearAllDemo,
    highlightTarget: highlightTarget,
    clearHighlights: clearHighlights,
    open: function () {
      var id = frame && typeof frame.getAppId === "function" ? frame.getAppId() : null;
      if (!id) return false;
      return demoEntry(id);
    }
  };
})(typeof window !== "undefined" ? window : globalThis);