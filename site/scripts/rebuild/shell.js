/* Omnevum shell services. Loads behind the current hub until omnevum.shell.preview is set. */
(function (global) {
  "use strict";
  var PREVIEW = "omnevum.shell.preview";
  var MANIFESTS = "./scripts/rebuild/app-manifests.json";

  function enabled() {
    try {
      return localStorage.getItem(PREVIEW) === "1";
    } catch (e) {
      return false;
    }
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
    return loadScript("./scripts/rebuild/vault.js")
      .then(function () { return loadScript("./scripts/rebuild/migrate.js"); })
      .then(function () { return fetch(MANIFESTS).then(function (r) { return r.json(); }); })
      .then(function (manifests) {
        global.OmnevumShell = {
          schemaVersion: 1,
          manifests: manifests,
          vault: global.OmnevumVault,
          migrate: global.OmnevumMigrate,
          theme: {
            applyLook: function (look) {
              if (["auto", "paper", "charcoal", "black"].indexOf(look) >= 0) {
                document.documentElement.setAttribute("data-look", look);
              }
            },
            readPrefs: function () {
              try {
                return JSON.parse(localStorage.getItem("hub.prefs.v1") || "null") || {};
              } catch (e) {
                return {};
              }
            }
          },
          suggestNext: function () {
            var yours;
            try {
              yours = JSON.parse(localStorage.getItem("hub.yours.v1") || "null");
            } catch (e) {
              yours = null;
            }
            if (yours && Array.isArray(yours.recent) && yours.recent[0]) {
              return { type: "recent", id: yours.recent[0].id };
            }
            return null;
          }
        };
        return global.OmnevumShell;
      });
  }

  if (enabled()) {
    boot().catch(function () {});
  }

  global.OmnevumShellLoader = { enabled: enabled, boot: boot, previewKey: PREVIEW };
})(typeof globalThis !== "undefined" ? globalThis : window);