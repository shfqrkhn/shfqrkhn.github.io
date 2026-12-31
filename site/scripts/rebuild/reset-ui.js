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

  /** "About <name>": the page's registered name (the build sets data-omnevum-title), else its title, else its id. */
  function appName() {
    var named = document.documentElement.getAttribute("data-omnevum-title");
    return named || (document.title || "").replace(/\s+v\d[\w.-]*$/, "") || APP;
  }

  function wipeApp() {
    if (window.OmnevumDemo && typeof window.OmnevumDemo.factoryReset === "function") {
      window.OmnevumDemo.factoryReset(APP, []);
    }
    return reset.resetApp(APP).then(function (result) {
      if (!result.blocked.length) location.reload();
      return result;
    });
  }

  function getCatalogApps(field) {
    try {
      var node = document.getElementById("catalogData");
      if (!node) return [];
      var data = JSON.parse(node.textContent || "[]");
      var list = field ? (Array.isArray(data[field]) ? data[field] : [])
        : Array.isArray(data) ? data : (Array.isArray(data.apps) ? data.apps : []);
      return list.filter(function (a) { return a && a.id && a.title; });
    } catch (e) {
      return [];
    }
  }

  function renderHubApps(container) {
    var listEl = container.querySelector("#omnAppList");
    var statusEl = container.querySelector("#omnAppDataStatus");
    if (!listEl) return;
    var apps = getCatalogApps();
    if (!apps.length) { listEl.hidden = true; return; }
    listEl.hidden = false;
    reset.loadMap().catch(function () { return {}; }).then(function (map) {
      var retired = getCatalogApps("retired"); // pages since removed: listed only while their data is here
      return Promise.all(retired.map(function (a) {
        return reset.holdsData(map, a.id).catch(function () { return true; });
      })).then(function (held) {
        fill(map, apps.concat(retired.filter(function (a, i) { return held[i]; })));
      });
    });

    function fill(map, apps) {
      listEl.textContent = "";
      var usage;
      try { usage = reset.storageUsage(map); } catch (e) {}
      var enriched = apps.map(function (a) {
        var stats = usage && usage[a.id];
        return { id: a.id, title: a.title, keys: stats ? stats.count : 0, bytes: stats ? stats.bytes : 0 };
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
          li.appendChild(el("span", "omn-app-badge", app.keys + " saved · " + app.bytes.toLocaleString() + " B in local storage"));
        }
        var bExp = el("button", "", "Back up");
        bExp.type = "button";
        bExp.setAttribute("aria-label", "Back up " + app.title + " data");
        bExp.addEventListener("click", function () {
          reset.exportWithAlert(reset.exportAppData(app.id), app.id + "-export.json").then(function (json) {
            var unread = reset.unreadNote(JSON.parse(json));
            if (statusEl) statusEl.textContent = "Backed up " + app.title + "." + (unread ? " " + unread : "");
          }).catch(function () {
            if (statusEl) statusEl.textContent = "Could not back up " + app.title + ".";
          });
        });
        var bRes = el("button", "danger", "Reset app data");
        bRes.type = "button";
        bRes.setAttribute("aria-label", "Reset app data for " + app.title);
        bRes.addEventListener("click", function () {
          var kept = reset.rescueNote(map, app.id);
          if (!confirm("Reset saved data for " + app.title + "? Other apps are not affected." + (kept ? " " + kept : ""))) return;
          reset.resetApp(app.id).then(function (result) {
            if (result.blocked.length) {
              if (statusEl) statusEl.textContent = reset.blockedSummary(result);
              return;
            }
            if (statusEl) statusEl.textContent = "Reset saved data for " + app.title + ".";
            renderHubApps(container);
          }).catch(function () {
            if (statusEl) statusEl.textContent = "Could not reset " + app.title + ".";
          });
        });
        li.append(bExp, bRes);
        listEl.appendChild(li);
      });
    }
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
    var hint = el("p", "omn-about-status");
    hint.textContent = "Asks this browser not to erase Omnevum data when disk space is low. It is not a backup — still use Back up all apps.";
    var btnProtect = el("button", "", "Ask browser to keep data");
    btnProtect.type = "button";
    btnProtect.id = "protectStorage";
    btnProtect.title = "Request lasting storage so the browser is less likely to clear this site under storage pressure";
    block.append(storageLine, hint, btnProtect);
    function refresh() {
      var st = navigator.storage;
      if (!st) {
        storageLine.textContent = "Keep-data request: not available in this browser.";
        btnProtect.hidden = true;
        return;
      }
      btnProtect.hidden = !st.persist;
      var persistedP = st.persisted ? st.persisted() : Promise.resolve(false);
      var estimateP = st.estimate ? st.estimate().catch(function () { return null; }) : Promise.resolve(null);
      Promise.all([persistedP, estimateP]).then(function (res) {
        var yes = !!res[0];
        var parts = [yes
          ? "Keep-data request: granted (browser should prefer other sites when clearing space)"
          : "Keep-data request: not granted (browser may clear this site when storage is low)"];
        if (res[1]) {
          parts.push("Using about " + approxBytes(res[1].usage || 0) + " of " + approxBytes(res[1].quota || 0));
        }
        storageLine.textContent = parts.join(". ");
        btnProtect.disabled = yes || !st.persist;
        btnProtect.textContent = yes ? "Keep-data request already granted" : "Ask browser to keep data";
      });
    }
    btnProtect.addEventListener("click", function () {
      if (!navigator.storage || !navigator.storage.persist) return;
      navigator.storage.persist().then(function (granted) {
        if (status) {
          status.textContent = granted
            ? "Browser agreed to prefer keeping Omnevum data when clearing space. Still back up."
            : "Browser kept best-effort storage. Back up regularly.";
        }
        refresh();
      }).catch(function () {
        if (status) status.textContent = "Could not ask the browser to keep data.";
      });
    });
    refresh();
    return block;
  }

  /* "Last exported": the hub keeps the day of the last full export (hub.lastexport.v1) and, after 30 days or
     when there is none, adds a gentle line under Back up all apps. No popup, no timer. */
  var LAST_KEY = "hub.lastexport.v1", NUDGE_DAYS = 30;
  function localDay(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function readLastExport() {
    try {
      var o = JSON.parse(localStorage.getItem(LAST_KEY) || "null");
      if (!o || typeof o !== "object" || typeof o.day !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(o.day)) return null;
      var p = o.day.split("-"), d = new Date(+p[0], +p[1] - 1, +p[2]);
      return isNaN(d) || localDay(d) !== o.day ? null : d;
    } catch (e) { return null; }
  }
  function saveLastExport() {
    try { localStorage.setItem(LAST_KEY, JSON.stringify({ schemaVersion: 1, day: localDay(new Date()) })); } catch (e) {}
  }
  function hasSavedData() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf("hub.") !== 0 && k.indexOf("omnevum.") !== 0) return true;
      }
    } catch (e) {}
    return false;
  }
  function renderLastExport(line) {
    var d = readLastExport(), now = new Date(), msg;
    if (!d) {
      msg = "Last full export: none on this device.";
      if (hasSavedData()) msg += " Back up all apps to keep a copy of your apps' data.";
    } else {
      var days = Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - d) / 86400000);
      msg = "Last full export: " + localDay(d) + (days <= 0 ? " (today)." : days === 1 ? " (yesterday)." : " (" + days + " days ago).");
      if (days > NUDGE_DAYS) msg += " It has been over " + NUDGE_DAYS + " days; export again to keep a fresh copy.";
    }
    line.textContent = msg;
  }

  /* Older builds had a second backup button that kept its date in the vault; show the later of the two. */
  function adoptVaultDate(line) {
    var vault = window.OmnevumVault;
    if (!vault || !vault.getMeta) return;
    vault.getMeta().then(function (meta) {
      var d = meta && meta.lastBackup ? new Date(meta.lastBackup) : null;
      var have = readLastExport();
      if (!d || isNaN(d) || d > new Date() || (have && localDay(have) >= localDay(d))) return;
      localStorage.setItem(LAST_KEY, JSON.stringify({ schemaVersion: 1, day: localDay(d) }));
      renderLastExport(line);
    }).catch(function () {});
  }

  function statusLine(id) {
    var p = el("p", "omn-about-status");
    p.id = id;
    p.setAttribute("role", "status");
    p.setAttribute("aria-live", "polite");
    return p;
  }

  function pointer(title, text) {
    var section = el("section", "omn-pointer");
    section.append(el("h4", "", title), el("p", "", text));
    return section;
  }

  function mountHubData(mount) {
    var appData = document.getElementById("omnAppData");
    if (!mount || !appData || mount.getAttribute("data-mounted") === "1") return;
    mount.setAttribute("data-mounted", "1");

    var keep = pointer("Keep", "Your data lives only on this device. Back up now and then.");
    var status = statusLine("omnHubDataStatus");
    var keepActions = el("div", "omn-about-actions");
    var btnExport = el("button", "", "Back up all apps");
    btnExport.type = "button";
    keepActions.append(btnExport);
    var lastLine = el("p", "omn-about-status");
    lastLine.id = "omnLastExport";
    renderLastExport(lastLine);
    adoptVaultDate(lastLine);
    keep.append(keepActions, status, lastLine, mountStorageDurability(status));

    // Sharing sends the file off the device, so it is its own button, never automatic.
    var share = el("button", "", "Share backup (not encrypted)");
    share.type = "button";
    var shareFile = null;
    share.addEventListener("click", function () {
      navigator.share({ files: [shareFile] }).catch(function () {});
    });
    function offerShare(json) {
      if (!navigator.share || !navigator.canShare) return;
      shareFile = new File([json], "omnevum-export.json", { type: "application/json" });
      if (navigator.canShare({ files: [shareFile] })) keepActions.appendChild(share);
      else share.remove();
    }

    var move = pointer("Move", "New phone, or a newly installed copy? An installed copy keeps its own data: " +
      "use Back up all apps here, then Restore backup there.");
    var moveActions = el("div", "omn-about-actions");
    var btnImport = el("button", "", "Restore backup");
    btnImport.type = "button";
    btnImport.id = "omnImportData";
    var impFile = document.createElement("input");
    impFile.type = "file";
    impFile.accept = ".json,application/json";
    impFile.hidden = true;
    impFile.id = "omnImportFile";
    impFile.setAttribute("aria-label", "Choose an Omnevum export file");
    moveActions.append(btnImport, impFile);
    var moveStatus = statusLine("omnMoveStatus");
    move.append(moveActions, moveStatus);

    var remind = pointer("Remind", "These apps can't alert you while they're closed. " +
      "Add the date to your calendar and let that remind you.");
    mount.append(keep, move, remind);

    var wrap = el("div", "omn-hub-data");
    var appStatus = statusLine("omnAppDataStatus");
    var hubActions = el("div", "omn-about-actions");
    var btnClearYours = el("button", "", "Clear Yours");
    btnClearYours.type = "button";
    btnClearYours.id = "omnClearYours";
    hubActions.append(btnClearYours);
    var appList = el("ul", "omn-app-list");
    appList.id = "omnAppList";
    appList.setAttribute("aria-label", "Per-app data controls");
    var actions = el("div", "omn-about-actions");
    var btnReset = el("button", "danger", "Reset everything");
    btnReset.type = "button";
    actions.append(btnReset);
    wrap.append(el("p", "", "Back up or reset one app, or reset everything."), appStatus, hubActions, appList, actions);
    appData.appendChild(wrap);
    btnClearYours.addEventListener("click", function () {
      if (typeof window.omnevumClearYours === "function") {
        window.omnevumClearYours();
      } else {
        try { localStorage.removeItem("hub.yours.v1"); } catch (e) {}
      }
      appStatus.textContent = "Cleared pinned and recent apps in Yours.";
    });
    btnExport.addEventListener("click", function () {
      reset.exportWithAlert(reset.exportAllData(), "omnevum-export.json").then(function (json) {
        offerShare(json);
        var file = JSON.parse(json), omitted = file.omittedDatabases, unread = reset.unreadNote(file);
        // A backup with a hole in it is not the last full export.
        if (omitted || unread) {
          status.textContent = (omitted ? "Backup saved without " + omitted.join(", ") + ". Use that app's own backup." : "Backup saved.") +
            (unread ? " " + unread : "");
          return;
        }
        status.textContent = "Backup saved.";
        saveLastExport();
        renderLastExport(lastLine);
      }).catch(function () {
        alert("Could not export.");
      });
    });
    btnImport.addEventListener("click", function () { impFile.click(); });
    impFile.addEventListener("change", function () {
      var f = impFile.files && impFile.files[0];
      impFile.value = "";
      if (!f) return;
      f.text().then(function (text) { return reset.importData(text); }).then(function (r) {
        if (r.result === "imported" && r.kind === "vault") { location.reload(); return; }
        if (r.result === "imported" || r.result === "partial") {
          moveStatus.textContent = reset.restoreSummary(r) +
            (r.kind === "vault" ? " Vault records were restored." : "") +
            (r.failed ? " Free some storage, then retry." : "") + " Reload other open app tabs before editing.";
          renderHubApps(wrap);
        } else if (r.result === "cancelled") { moveStatus.textContent = "Import cancelled."; btnImport.focus(); }
        else if (r.result === "empty") moveStatus.textContent = "That file has no saved data to restore.";
        else if (r.result === "failed") moveStatus.textContent = "Import failed. Check the backup before trying again.";
        else moveStatus.textContent = "That is not an Omnevum export or backup file.";
      }).catch(function () { moveStatus.textContent = "Import failed."; });
    });
    btnReset.addEventListener("click", function () {
      reset.loadMap().catch(function () { return {}; }).then(function (map) {
        var also = reset.rescueNote(map);
        if (!confirm("Remove all Omnevum data, demo data, and workers on this device?" +
          (also ? " This also deletes " + also : ""))) return;
        return reset.resetOmnevum().then(function (result) {
          if (result.blocked.length) appStatus.textContent = reset.blockedSummary(result, "of Omnevum");
        });
      }).catch(function () { appStatus.textContent = "Could not reset."; });
    });
    renderHubApps(wrap);
  }

  function openHubDataSurface() {
    if (typeof window.omnevumShowPanel === "function") {
      window.omnevumShowPanel("settings");
    }
    var hubMount = document.getElementById("omnHubData");
    if (hubMount) mountHubData(hubMount);
    var title = document.getElementById("omnPointersTitle");
    if (title) title.focus();
  }

  /** App-only About dialog. Hub backup and restore live in Settings, Pocket Pointers. */
  function ensureAbout() {
    if (APP === "hub") return null;
    var existing = document.getElementById("omnAbout");
    if (existing) return existing;
    var dlg = el("dialog", "omn-about");
    dlg.id = "omnAbout";
    dlg.setAttribute("aria-labelledby", "omnAboutTitle");
    var h = el("h2");
    h.id = "omnAboutTitle";
    h.textContent = "About " + appName();
    var body = el("div", "omn-about-body");
    var capFn = window.OmnevumFrameCaps && typeof window.OmnevumFrameCaps.resolve === "function"
      ? window.OmnevumFrameCaps.resolve
      : function () { return { appearance: true, about: true, "export": true, reset: true }; };
    var caps = capFn(["appearance", "about", "export", "reset"]);
    var actions = el("div", "omn-about-actions");
    var btnExport = null;
    if (caps["export"]) {
      btnExport = el("button", "", "Back up");
      btnExport.type = "button";
      actions.append(btnExport);
    }
    var btnReset = null;
    if (caps.reset) {
      btnReset = el("button", "danger", "Reset app data");
      btnReset.type = "button";
      actions.append(btnReset);
    }
    var btnClose = el("button", "", "Close");
    btnClose.type = "button";
    actions.append(btnClose);
    dlg.append(h, body, actions);
    document.body.appendChild(dlg);
    dlg._updateMeta = function () {
      // A downloaded copy has no home page beside it, and its data is not the site's.
      var copy = location.protocol === "file:";
      var link = el("a", "", "Pocket Pointers");
      link.href = (copy ? "https://shfqrkhn.github.io/" : "../../") + "#pointers";
      body.textContent = "Data stays on this device. Back up saves this app's data to a file. Restore backup, moving and installing: see ";
      body.append(link, " on Omnevum home." + (copy ? " This downloaded copy keeps its own data, separate from the site's." : ""));
    };
    dlg._updateMeta();
    btnClose.addEventListener("click", function () { dlg.close(); });
    if (btnExport) {
      btnExport.addEventListener("click", function () {
        reset.exportWithAlert(reset.exportAppData(APP), APP + "-export.json").catch(function () {
          alert("Could not export.");
        });
      });
    }
    if (btnReset) {
      btnReset.addEventListener("click", function () {
        dlg.close();
        openFactoryResetDialog();
      });
    }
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
      "Back up first if you want a copy. Reset clears this app's saved data, demo data and any export copies it made. Built-in offline files stay cached.");
    var kept = el("p", "omn-factory-body");
    var exportRow = el("div", "omn-about-actions");
    var btnExport = el("button", "", "Back up first");
    btnExport.type = "button";
    exportRow.appendChild(btnExport);
    var label = el("label", "", "Type " + PHRASE + " to confirm");
    label.setAttribute("for", "omnFactoryResetPhrase");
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
    dlg.append(h, body, kept, exportRow, label, input, err, actions);
    dlg._kept = kept;
    document.body.appendChild(dlg);
    btnExport.addEventListener("click", function () {
      reset.exportWithAlert(reset.exportAppData(APP), APP + "-export.json").catch(function () {
        err.textContent = "Could not export.";
      });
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
      btnGo.disabled = true;
      wipeApp().then(function (result) {
        if (!result.blocked.length) return dlg.close();
        err.textContent = reset.blockedSummary(result);
        btnGo.disabled = false;
      }, function () {
        err.textContent = "Could not reset.";
        btnGo.disabled = false;
      });
    });
    return dlg;
  }

  function openFactoryResetDialog() {
    var dlg = ensureFactoryResetDialog();
    var input = document.getElementById("omnFactoryResetPhrase");
    if (input) { input.value = ""; }
    var go = dlg.querySelector(".danger");
    if (go) go.disabled = true;
    reset.loadMap().then(function (map) { dlg._kept.textContent = reset.rescueNote(map, APP); }, function () {});
    dlg.showModal();
    if (input) input.focus();
  }

  document.addEventListener("click", function (e) {
    var t = e.target.closest && e.target.closest("[data-omnevum-about]");
    if (!t) return;
    e.preventDefault();
    if (APP === "hub") {
      openHubDataSurface();
      return;
    }
    var aboutDlg = ensureAbout();
    if (aboutDlg && typeof aboutDlg._updateMeta === "function") aboutDlg._updateMeta();
    aboutDlg.showModal();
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