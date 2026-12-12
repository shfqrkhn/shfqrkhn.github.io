/* About and factory reset affordances on hub and apps. */
(function () {
  "use strict";
  var APP = document.documentElement.getAttribute("data-omnevum-app") || "hub";
  var reset = window.OmnevumReset;
  if (!reset) return;
  var PHRASE = "DELETE";

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  }

  function wipeApp() {
    if (window.OmnevumDemo && typeof window.OmnevumDemo.factoryReset === "function") {
      window.OmnevumDemo.factoryReset(APP, []);
    }
    return reset.resetApp(APP).then(function () {
      location.reload();
    });
  }

  function getCatalogApps() {
    try {
      var node = document.getElementById("catalogData");
      if (!node) return [];
      var data = JSON.parse(node.textContent || "[]");
      var list = Array.isArray(data) ? data : (Array.isArray(data.apps) ? data.apps : []);
      return list.filter(function (a) { return a && a.id && a.title; });
    } catch (e) {
      return [];
    }
  }

  function countKeysForApp(map, appId) {
    var n = 0;
    try {
      for (var i = 0; i < localStorage.length; i++) {
        if (reset.nsForKey(map, localStorage.key(i)) === appId) n++;
      }
    } catch (e) {}
    return n;
  }

  function renderHubApps(container) {
    var listEl = container.querySelector("#omnAppList");
    var statusEl = container.querySelector(".omn-about-status");
    if (!listEl) return;
    var apps = getCatalogApps();
    if (!apps.length) { listEl.hidden = true; return; }
    listEl.hidden = false;
    reset.loadMap().catch(function () { return {}; }).then(function (map) {
      listEl.textContent = "";
      var enriched = apps.map(function (a) {
        return { id: a.id, title: a.title, keys: countKeysForApp(map, a.id) };
      });
      enriched.sort(function (a, b) {
        if ((b.keys > 0) !== (a.keys > 0)) return b.keys > 0 ? 1 : -1;
        return a.title.localeCompare(b.title);
      });
      enriched.forEach(function (app) {
        var li = el("li", "omn-app-row");
        var name = el("span", "omn-app-name", app.title);
        li.appendChild(name);
        if (app.keys > 0) {
          li.appendChild(el("span", "omn-app-badge", app.keys + " saved"));
        }
        var bExp = el("button", "", "Export");
        bExp.type = "button";
        bExp.setAttribute("aria-label", "Export " + app.title + " data");
        bExp.addEventListener("click", function () {
          reset.exportAppData(app.id).then(function (json) {
            if (JSON.parse(json).secretWarning) alert(reset.SECRET_WARN);
            reset.downloadText(app.id + "-export.json", json);
            if (statusEl) statusEl.textContent = "Exported " + app.title + ".";
          }).catch(function () {
            if (statusEl) statusEl.textContent = "Could not export " + app.title + ".";
          });
        });
        var bRes = el("button", "danger", "Reset");
        bRes.type = "button";
        bRes.setAttribute("aria-label", "Reset " + app.title + " data");
        bRes.addEventListener("click", function () {
          if (!confirm("Reset saved data for " + app.title + "? Other apps are not affected.")) return;
          reset.resetApp(app.id).then(function () {
            if (statusEl) statusEl.textContent = "Reset saved data for " + app.title + ".";
            renderHubApps(container);
          }).catch(function () {
            if (statusEl) statusEl.textContent = "Could not reset " + app.title + ".";
          });
        });
        li.append(bExp, bRes);
        listEl.appendChild(li);
      });
    });
  }

  function approxBytes(n) {
    if (typeof n !== "number" || !isFinite(n) || n < 0) return "?";
    var units = ["B", "KB", "MB", "GB"], i = 0, v = n;
    while (v >= 1024 && i < units.length - 1) { v /= 1024; i++; }
    return (i === 0 ? String(Math.round(v)) : v.toFixed(1)) + " " + units[i];
  }

  function mountStorageDurability(status) {
    var block = el("div", "omn-storage-durability");
    var storageLine = el("p", "omn-about-status");
    storageLine.setAttribute("role", "status");
    storageLine.setAttribute("aria-live", "polite");
    var btnProtect = el("button", "", "Protect storage");
    btnProtect.type = "button";
    btnProtect.id = "protectStorage";
    block.append(storageLine, btnProtect);
    function refresh() {
      var st = navigator.storage;
      if (!st) {
        storageLine.textContent = "Persistent storage: not available in this browser.";
        btnProtect.hidden = true;
        return;
      }
      btnProtect.hidden = !st.persist;
      var persistedP = st.persisted ? st.persisted() : Promise.resolve(false);
      var estimateP = st.estimate ? st.estimate().catch(function () { return null; }) : Promise.resolve(null);
      Promise.all([persistedP, estimateP]).then(function (res) {
        var yes = !!res[0];
        var parts = ["Persistent storage: " + (yes ? "yes" : "no")];
        if (res[1]) {
          parts.push("Using about " + approxBytes(res[1].usage || 0) + " of " + approxBytes(res[1].quota || 0));
        }
        storageLine.textContent = parts.join(". ");
        btnProtect.disabled = yes || !st.persist;
      });
    }
    btnProtect.addEventListener("click", function () {
      if (!navigator.storage || !navigator.storage.persist) return;
      navigator.storage.persist().then(function (granted) {
        if (granted && status) status.textContent = "Storage is now protected from automatic cleanup.";
        refresh();
      }).catch(function () {
        if (status) status.textContent = "Could not request protected storage.";
      });
    });
    refresh();
    return block;
  }

  function mountHubData(mount) {
    if (!mount || mount.getAttribute("data-mounted") === "1") return;
    mount.setAttribute("data-mounted", "1");
    var wrap = el("div", "omn-hub-data");
    var body = el("div", "omn-about-body",
      "Clear Yours, export or reset individual apps, or reset everything on this device.");
    var status = el("p", "omn-about-status");
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    var storageDurability = mountStorageDurability(status);
    var hubActions = el("div", "omn-about-actions");
    var btnClearYours = el("button", "", "Clear Yours");
    btnClearYours.type = "button";
    btnClearYours.id = "omnClearYours";
    var btnResetPrefs = el("button", "", "Reset look & prefs");
    btnResetPrefs.type = "button";
    btnResetPrefs.id = "omnResetPrefs";
    hubActions.append(btnClearYours, btnResetPrefs);
    var appList = el("ul", "omn-app-list");
    appList.id = "omnAppList";
    appList.setAttribute("aria-label", "Per-app data controls");
    var actions = el("div", "omn-about-actions");
    var btnExport = el("button", "", "Export all data");
    btnExport.type = "button";
    var btnReset = el("button", "danger", "Reset everything");
    btnReset.type = "button";
    actions.append(btnExport, btnReset);
    wrap.append(body, storageDurability, status, hubActions, appList, actions);
    mount.appendChild(wrap);
    btnClearYours.addEventListener("click", function () {
      if (typeof window.omnevumClearYours === "function") {
        window.omnevumClearYours();
      } else {
        try { localStorage.removeItem("hub.yours.v1"); } catch (e) {}
      }
      status.textContent = "Cleared pinned and recent apps in Yours.";
    });
    btnResetPrefs.addEventListener("click", function () {
      if (!confirm("Reset hub look, accent colour, and text size to defaults?")) return;
      try { localStorage.removeItem("hub.prefs.v1"); } catch (e) {}
      location.reload();
    });
    btnExport.addEventListener("click", function () {
      reset.exportAllData().then(function (json) {
        if (JSON.parse(json).secretWarning) alert(reset.SECRET_WARN);
        reset.downloadText("omnevum-export.json", json);
      }).catch(function () { alert("Could not export."); });
    });
    btnReset.addEventListener("click", function () {
      if (!confirm("Remove all Omnevum data, demo data, and workers on this device?")) return;
      reset.resetOmnevum();
    });
    renderHubApps(wrap);
  }

  function openHubDataSurface() {
    if (typeof window.omnevumShowPanel === "function") {
      window.omnevumShowPanel("settings");
    }
    var hubMount = document.getElementById("omnHubData");
    if (hubMount) mountHubData(hubMount);
    var title = document.getElementById("omnHubDataTitle");
    if (title) title.focus();
  }

  function ensureAbout() {
    var existing = document.getElementById("omnAbout");
    if (existing) return existing;
    var dlg = el("dialog", "omn-about");
    dlg.id = "omnAbout";
    dlg.setAttribute("aria-labelledby", "omnAboutTitle");
    var h = el("h2");
    h.id = "omnAboutTitle";
    h.textContent = APP === "hub" ? "Hub & App Data" : "About this app";
    var body = el("div", "omn-about-body");
    var status = el("p", "omn-about-status");
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    var actions = el("div", "omn-about-actions");
    var btnExport = el("button", "", APP === "hub" ? "Export all data" : "Export data");
    btnExport.type = "button";
    var btnReset = el("button", "danger", APP === "hub" ? "Reset everything" : "Reset app data");
    btnReset.type = "button";
    var btnClose = el("button", "", "Close");
    btnClose.type = "button";
    if (APP === "hub") {
      var hubActions = el("div", "omn-about-actions");
      var btnClearYours = el("button", "", "Clear Yours");
      btnClearYours.type = "button";
      btnClearYours.id = "omnClearYours";
      var btnResetPrefs = el("button", "", "Reset look & prefs");
      btnResetPrefs.type = "button";
      btnResetPrefs.id = "omnResetPrefs";
      hubActions.append(btnClearYours, btnResetPrefs);
      var appList = el("ul", "omn-app-list");
      appList.id = "omnAppList";
      appList.setAttribute("aria-label", "Per-app data controls");
      actions.append(btnExport, btnReset, btnClose);
      dlg.append(h, body, status, hubActions, appList, actions);
      btnClearYours.addEventListener("click", function () {
        if (typeof window.omnevumClearYours === "function") {
          window.omnevumClearYours();
        } else {
          try { localStorage.removeItem("hub.yours.v1"); } catch (e) {}
        }
        status.textContent = "Cleared pinned and recent apps in Yours.";
      });
      btnResetPrefs.addEventListener("click", function () {
        if (!confirm("Reset hub look, accent colour, and text size to defaults?")) return;
        try { localStorage.removeItem("hub.prefs.v1"); } catch (e) {}
        location.reload();
      });
    } else {
      actions.append(btnExport, btnReset, btnClose);
      dlg.append(h, body, actions);
    }
    document.body.appendChild(dlg);
    btnClose.addEventListener("click", function () { dlg.close(); });
    btnExport.addEventListener("click", function () {
      var job = APP === "hub" ? reset.exportAllData() : reset.exportAppData(APP);
      job.then(function (json) {
        if (JSON.parse(json).secretWarning) alert(reset.SECRET_WARN);
        reset.downloadText((APP === "hub" ? "omnevum" : APP) + "-export.json", json);
      }).catch(function () { alert("Could not export."); });
    });
    btnReset.addEventListener("click", function () {
      if (APP === "hub") {
        if (!confirm("Remove all Omnevum data, demo data, and workers on this device?")) return;
        reset.resetOmnevum();
        return;
      }
      dlg.close();
      openFactoryResetDialog();
    });
    return dlg;
  }

  function ensureFactoryResetDialog() {
    var dlg = document.getElementById("omnFactoryReset");
    if (dlg) return dlg;
    dlg = el("dialog", "omn-factory-reset");
    dlg.id = "omnFactoryReset";
    dlg.setAttribute("aria-labelledby", "omnFactoryResetTitle");
    var h = el("h2");
    h.id = "omnFactoryResetTitle";
    h.textContent = "Reset app data";
    var body = el("p", "omn-factory-body",
      "Export first if you want a copy. Reset clears only this app's saved keys and demo data. Built-in offline files stay cached.");
    var exportRow = el("div", "omn-about-actions");
    var btnExport = el("button", "", "Export first");
    btnExport.type = "button";
    exportRow.appendChild(btnExport);
    var label = el("label", "", "Type " + PHRASE + " to confirm");
    var input = el("input");
    input.id = "omnFactoryResetPhrase";
    input.type = "text";
    input.autocomplete = "off";
    input.setAttribute("spellcheck", "false");
    var err = el("p", "omn-factory-err");
    err.setAttribute("role", "alert");
    var actions = el("div", "omn-about-actions");
    var btnGo = el("button", "danger", "Reset now");
    btnGo.type = "button";
    btnGo.disabled = true;
    var btnCancel = el("button", "", "Cancel");
    btnCancel.type = "button";
    actions.append(btnCancel, btnGo);
    dlg.append(h, body, exportRow, label, input, err, actions);
    document.body.appendChild(dlg);
    btnExport.addEventListener("click", function () {
      reset.exportAppData(APP).then(function (json) {
        if (JSON.parse(json).secretWarning) alert(reset.SECRET_WARN);
        reset.downloadText(APP + "-export.json", json);
      }).catch(function () { err.textContent = "Could not export."; });
    });
    input.addEventListener("input", function () {
      btnGo.disabled = input.value.trim() !== PHRASE;
      err.textContent = "";
    });
    btnCancel.addEventListener("click", function () { dlg.close(); input.value = ""; btnGo.disabled = true; });
    btnGo.addEventListener("click", function () {
      if (input.value.trim() !== PHRASE) {
        err.textContent = "Type " + PHRASE + " exactly.";
        return;
      }
      dlg.close();
      wipeApp();
    });
    return dlg;
  }

  function openFactoryResetDialog() {
    var dlg = ensureFactoryResetDialog();
    var input = document.getElementById("omnFactoryResetPhrase");
    if (input) { input.value = ""; }
    var go = dlg.querySelector(".danger");
    if (go) go.disabled = true;
    dlg.showModal();
    if (input) input.focus();
  }

  document.addEventListener("click", function (e) {
    var t = e.target.closest && e.target.closest("[data-omnevum-about]");
    if (!t) return;
    e.preventDefault();
    if (APP === "hub") openHubDataSurface();
    else ensureAbout().showModal();
  });

  function wireFactory() {
    var factory = document.getElementById("factory-reset");
    if (!factory || factory.dataset.omnReset) return;
    factory.dataset.omnReset = "1";
    factory.addEventListener("click", function (e) {
      e.preventDefault();
      if (APP === "hub") return;
      openFactoryResetDialog();
    });
  }
  function wireHubData() {
    if (APP !== "hub") return;
    var hubMount = document.getElementById("omnHubData");
    if (hubMount) mountHubData(hubMount);
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      wireFactory();
      wireHubData();
    });
  } else {
    wireFactory();
    wireHubData();
  }
})();