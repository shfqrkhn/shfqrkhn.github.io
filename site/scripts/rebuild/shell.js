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
            var yours, apps, i, id, a;
            try { yours = JSON.parse(localStorage.getItem("hub.yours.v1") || "null"); } catch (e) { yours = null; }
            try { apps = JSON.parse(document.getElementById("catalogData").textContent).apps; } catch (e) { return null; }
            if (!yours || !Array.isArray(yours.recent)) return null;
            for (i = 0; i < yours.recent.length; i++) {
              id = yours.recent[i] && yours.recent[i].id;
              if (!id) continue;
              for (var j = 0; j < apps.length; j++) {
                a = apps[j];
                if (a.id !== id) continue;
                if (a.archived || a.sensitive || a.form === "remote") break;
                if (typeof a.address !== "string" || a.address.indexOf("./") !== 0) break;
                return { type: "recent", id: id, href: a.address, title: a.title || id, tagline: a.tagline || "" };
              }
            }
            return null;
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

  function renderSuggest(mount, shell) {
    var s = shell.suggestNext();
    mount.textContent = "";
    if (!s) return;
    var card = document.createElement("div");
    card.className = "omn-suggest";
    var link = document.createElement("a");
    link.href = s.href;
    var title = document.createElement("span");
    title.className = "omn-suggest-title";
    title.textContent = "Continue " + s.title;
    link.appendChild(title);
    if (s.tagline) {
      var sub = document.createElement("span");
      sub.className = "omn-suggest-tagline";
      sub.textContent = s.tagline;
      link.appendChild(sub);
    }
    card.appendChild(link);
    mount.appendChild(card);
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
    renderSuggest($("suggestNext"), shell);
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
      function downloadVaultJson(json) {
        if (window.OmnevumReset && typeof window.OmnevumReset.downloadText === "function") {
          window.OmnevumReset.downloadText("omnevum-vault.json", json);
          return;
        }
        var blob = new Blob([json], { type: "application/json" });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "omnevum-vault.json";
        a.click();
        URL.revokeObjectURL(a.href);
      }
      window.omnevumRestorePreflight = function (jsonText) {
        var data;
        try {
          data = JSON.parse(jsonText);
        } catch (e) {
          return Promise.resolve("invalid");
        }
        if (!data || data.format !== "omnevum-vault" || !Array.isArray(data.records)) {
          return Promise.resolve("invalid");
        }
        var vaultMsg = "Replace vault data on this device with this file?";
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
        return shell.vault.importBackup(jsonText, { replace: true, mergeLocal: mergeLocal }).then(function () {
          return "imported";
        }).catch(function () {
          status.textContent = "Restore failed.";
          return "failed";
        });
      };
      back.addEventListener("click", function () {
        shell.vault.exportBackup({ includeLocal: true }).then(function (json) {
          downloadVaultJson(json);
          status.textContent = "Backup saved.";
          if (navigator.share) {
            navigator.share({ files: [new File([json], "omnevum-vault.json", { type: "application/json" })] }).catch(function () {});
          }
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
            else if (r === "cancelled") status.textContent = "Restore cancelled.";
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
