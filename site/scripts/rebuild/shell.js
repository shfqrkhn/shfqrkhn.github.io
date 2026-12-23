/* Omnevum shell services (Phase 6 default: active without preview flag). */
(function (global) {
  "use strict";
  var MANIFESTS = "./scripts/rebuild/app-manifests.json";
  var bootPromise = null;

  function enabled() {
    return true;
  }

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = src;
      s.onload = function () { resolve(); };
      s.onerror = function () { reject(new Error(src)); };
      document.head.appendChild(s);
    });
  }

  function boot() {
    if (bootPromise) return bootPromise;
    var ready = global.OmnevumVault
      ? Promise.resolve()
      : loadScript("./scripts/rebuild/vault.js");
    bootPromise = ready
      .then(function () {
        return global.OmnevumMigrate
          ? Promise.resolve()
          : loadScript("./scripts/rebuild/migrate.js");
      })
      .then(function () {
        return fetch(MANIFESTS).then(function (r) {
          if (!r.ok) throw new Error(MANIFESTS);
          return r.json();
        });
      })
      .then(function (manifests) {
        global.OmnevumShell = {
          schemaVersion: 1,
          manifests: manifests,
          vault: global.OmnevumVault,
          migrate: global.OmnevumMigrate,
          theme: {
            applyLook: function (look) {
              var m = look === "light" ? "paper" : look === "dark" ? "charcoal" : look === "oled" ? "black" : look;
              if (m === "auto" || !m) {
                m = (global.matchMedia && global.matchMedia("(prefers-color-scheme: dark)").matches) ? "charcoal" : "paper";
              }
              if (["paper", "charcoal", "black", "ink"].indexOf(m) >= 0) {
                document.documentElement.setAttribute("data-look", m);
              }
            },
            readPrefs: function () {
              try {
                return JSON.parse(localStorage.getItem("hub.prefs.v1") || "null") || {};
              } catch (e) {
                return {};
              }
            }
          }
        };
        return global.OmnevumShell;
      })
      .catch(function (err) {
        bootPromise = null;
        throw err;
      });
    return bootPromise;
  }

  global.OmnevumShellLoader = { enabled: enabled, boot: boot };
})(typeof globalThis !== "undefined" ? globalThis : window);

/* Hub vault panel (Phase 6 default). Kept in shell.js so check_site.py need not list a separate script. */
(function () {
  "use strict";

  function $(id) {
    return document.getElementById(id);
  }

  function appLabel(ns, manifests) {
    if (!manifests || !manifests.apps) return ns;
    for (var i = 0; i < manifests.apps.length; i++) {
      var a = manifests.apps[i];
      if (a.storageNamespace === ns || a.id === ns) return a.title;
    }
    return ns;
  }

  function renderSummary(mount, namespaces, manifests) {
    var ul = document.createElement("ul");
    ul.className = "omn-vault";
    var names = Object.keys(namespaces).sort();
    if (!names.length) {
      var empty = document.createElement("li");
      empty.textContent = "No vault rows yet.";
      ul.appendChild(empty);
    }
    names.forEach(function (ns) {
      var li = document.createElement("li");
      li.textContent = appLabel(ns, manifests) + ": " + namespaces[ns].keys + " keys";
      ul.appendChild(li);
    });
    mount.appendChild(ul);
  }

  function mountUI(shell) {
    var sec = $("rebuildPrev");
    var mount = $("rebuildVaultMount");
    if (!sec || !mount || mount.getAttribute("data-mounted") === "1") return;
    mount.setAttribute("data-mounted", "1");
    sec.hidden = false;
    return shell.vault.listNamespaces().then(function (ns) {
      renderSummary(mount, ns, shell.manifests);
      var wrap = document.createElement("div");
      wrap.className = "omn-about-actions";
      var back = document.createElement("button");
      back.type = "button";
      back.className = "omn-btn";
      back.textContent = "Back up";
      var restore = document.createElement("button");
      restore.type = "button";
      restore.className = "omn-btn omn-ghost";
      restore.textContent = "Restore";
      var inp = document.createElement("input");
      inp.type = "file";
      inp.accept = "application/json,.json";
      inp.setAttribute("aria-label", "Choose vault backup file");
      inp.hidden = true;
      var status = document.createElement("p");
      status.id = "rebuildVaultStatus";
      status.setAttribute("aria-live", "polite");
      status.style.fontSize = ".9rem";
      status.style.marginTop = "var(--s2)";
      // Sharing sends the file off the device, so it is its own button, never automatic.
      var share = document.createElement("button");
      share.type = "button";
      share.className = "omn-btn omn-ghost";
      share.textContent = "Share backup (not encrypted)";
      var shareFile = null;
      share.addEventListener("click", function () {
        navigator.share({ files: [shareFile] }).catch(function () {});
      });
      function offerShare(json) {
        if (!navigator.share || !navigator.canShare) return;
        shareFile = new File([json], "omnevum-vault.json", { type: "application/json" });
        if (navigator.canShare({ files: [shareFile] })) wrap.insertBefore(share, restore);
        else share.remove();
      }
      window.omnevumRestorePreflight = function (jsonText) {
        var data;
        try {
          data = JSON.parse(jsonText);
        } catch (e) {
          return Promise.resolve("invalid");
        }
        if (!data || data.format !== "omnevum-vault" || !Array.isArray(data.records) || !shell.vault.versionOk(data)) {
          return Promise.resolve("invalid");
        }
        var vaultMsg = "Replace vault and app data on this device with this file?";
        if (data.records.length) {
          vaultMsg += " The file contains " + data.records.length + " records.";
        }
        if (!window.confirm(vaultMsg)) {
          restore.focus();
          return Promise.resolve("cancelled");
        }
        var mergeLocal = false;
        if (data.localStorage !== null && typeof data.localStorage === "object") {
          mergeLocal = window.confirm("Also restore hub/app preferences keys from the file?");
        }
        return shell.vault.importBackup(jsonText, { replace: true, mergeLocal: mergeLocal, report: true }).then(function (summary) {
          var apps = data.databases && window.OmnevumReset
            ? window.OmnevumReset.restoreDatabases(data.databases) : Promise.resolve({});
          return apps.then(function (restored) {
            Object.assign(summary, restored);
            if (summary.failed || summary.failedDatabases) return Object.assign(summary, { result: "partial" });
            return "imported";
          });
        }).catch(function () {
          status.textContent = "Restore failed.";
          return "failed";
        });
      };
      back.addEventListener("click", function () {
        var job = window.OmnevumReset && typeof window.OmnevumReset.exportVaultComplete === "function"
          ? window.OmnevumReset.exportVaultComplete()
          : shell.vault.exportBackup({ includeLocal: true });
        job.then(function (json) {
          return window.OmnevumReset.exportWithAlert(json, "omnevum-vault.json");
        }).then(function (json) {
          offerShare(json);
          var file = JSON.parse(json), omitted = file.omittedDatabases;
          // A backup with a hole in it is not the last backup.
          if (omitted || file.omittedLocalStorage) {
            status.textContent = (omitted ? "Backup saved without " + omitted.join(", ") + ". Use that app's own backup." : "Backup saved.") +
              (file.omittedLocalStorage ? " It is not complete: browser storage could not be read. Try again." : "");
            return;
          }
          status.textContent = "Backup saved.";
          return shell.vault.setMeta({ lastBackup: new Date().toISOString() });
        }).catch(function () {
          status.textContent = "Backup failed.";
        });
      });
      restore.addEventListener("click", function () {
        inp.click();
      });
      inp.addEventListener("change", function () {
        var f = inp.files && inp.files[0];
        inp.value = "";
        if (!f) return;
        var reader = new FileReader();
        reader.onload = function () {
          window.omnevumRestorePreflight(reader.result).then(function (r) {
            if (r === "imported") window.location.reload();
            else if (r && r.result === "partial") {
              status.textContent = window.OmnevumReset.restoreSummary(r) + " Vault records were restored." +
                (r.failed ? " Free some storage, then retry." : "");
            } else if (r === "cancelled") status.textContent = "Restore cancelled.";
            else if (r !== "failed") status.textContent = "Restore failed.";
          });
        };
        reader.readAsText(f);
      });
      wrap.appendChild(back);
      wrap.appendChild(restore);
      wrap.appendChild(inp);
      mount.appendChild(wrap);
      mount.appendChild(status);
      return shell.vault.getMeta().then(function (meta) {
        if (meta && meta.lastBackup) {
          status.textContent = "Last backup: " + meta.lastBackup.slice(0, 16).replace("T", " ");
        }
      });
    });
  }

  function start() {
    if (!window.OmnevumShellLoader || !OmnevumShellLoader.enabled()) return;
    OmnevumShellLoader.boot()
      .then(function (shell) {
        return shell.migrate.migrate({}).then(function () {
          return shell;
        });
      })
      .then(mountUI)
      .catch(function () {});
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
