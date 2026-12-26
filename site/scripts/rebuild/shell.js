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

  /** Vault-format restore, used by Settings, Restore backup (OmnevumReset.importData). */
  function mountRestore(shell) {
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
      if (!window.confirm(vaultMsg)) return Promise.resolve("cancelled");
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
        return "failed";
      });
    };
  }

  function start() {
    if (!window.OmnevumShellLoader || !OmnevumShellLoader.enabled()) return;
    OmnevumShellLoader.boot()
      .then(function (shell) {
        return shell.migrate.migrate({}).then(function () {
          return shell;
        });
      })
      .then(mountRestore)
      .catch(function () {});
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
