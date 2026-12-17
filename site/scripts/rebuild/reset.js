/* Shared factory reset. Offline; nothing leaves the device. */
(function (global) {
  "use strict";
  var MAP_URL = "scripts/rebuild/storage-map.json";
  var MANIFEST_URL = "scripts/rebuild/app-manifests.json";
  var SECRET_WARN = "Export omitted encrypted API key vault entries. Back up keys from the app settings if you still need them.";

  function resolveUrl(path) {
    var tag = document.querySelector('script[src*="rebuild/reset.js"]');
    if (tag) {
      var base = tag.src.replace(/[^/]+$/, "");
      return base + path.replace(/^\.\//, "").replace(/^scripts\/rebuild\//, "");
    }
    var depth = (location.pathname.match(/\//g) || []).length;
    return (depth > 1 ? "../".repeat(depth - 1) : "./") + path;
  }

  function loadMap() {
    return fetch(resolveUrl(MAP_URL)).then(function (r) {
      if (!r.ok) throw new Error("map");
      return r.json();
    });
  }

  function loadManifest() {
    return fetch(resolveUrl(MANIFEST_URL)).then(function (r) {
      if (!r.ok) throw new Error("manifest");
      return r.json();
    });
  }

  function nsForKey(map, key) {
    if (map.exactKeys && Object.prototype.hasOwnProperty.call(map.exactKeys, key)) return map.exactKeys[key];
    if (map.prefixRules) {
      for (var i = 0; i < map.prefixRules.length; i++) {
        if (key.indexOf(map.prefixRules[i].prefix) === 0) return map.prefixRules[i].namespace;
      }
    }
    if (map.patternKeys) {
      for (var j = 0; j < map.patternKeys.length; j++) {
        if (new RegExp(map.patternKeys[j].pattern).test(key)) return map.patternKeys[j].namespace;
      }
    }
    if (map.courseLocalPrefixes) {
      for (var k = 0; k < map.courseLocalPrefixes.length; k++) {
        var pre = map.courseLocalPrefixes[k];
        if (key === pre || key.indexOf(pre + ".") === 0) return pre;
      }
    }
    if (key.indexOf("hub.") === 0 || key.indexOf("omnevum.") === 0) return "hub";
    return null;
  }

  function nsForSessionKey(map, key) {
    var sess = map.sessionKeys || {};
    if (sess[key]) return sess[key];
    return nsForKey(map, key);
  }

  function importKeys(map, local, appId) {
    return Object.keys(local).filter(function (k) {
      if (typeof local[k] !== "string" || isSecret(map, k) || k === "hub.lastexport.v1") return false;
      var ns = nsForKey(map, k);
      return ns != null && (!appId || ns === appId);
    });
  }

  function storageUsage(map) {
    var usage = Object.create(null);
    var encoder = new TextEncoder();
    for (var i = 0; i < localStorage.length; i++) {
      var key = localStorage.key(i);
      if (key === null || isSecret(map, key)) continue;
      var app = nsForKey(map, key);
      var value = localStorage.getItem(key);
      if (app == null || value === null) continue;
      var stats = usage[app] || (usage[app] = { count: 0, bytes: 0 });
      stats.count++;
      stats.bytes += encoder.encode(key).length + encoder.encode(value).length;
    }
    return usage;
  }

  function writePreferences(keys, values) {
    var written = 0;
    keys.forEach(function (key) {
      try { localStorage.setItem(key, values[key]); written++; } catch (e) {}
    });
    return { requested: keys.length, keys: written, failed: keys.length - written };
  }

  function restoreSummary(r) {
    if (r.failed) {
      return "Restored " + r.keys + " of " + r.requested +
        " saved items. This browser could not save " + r.failed + ".";
    }
    return "Restored " + r.keys + " saved item" + (r.keys === 1 ? "" : "s") +
      (r.records ? " and " + r.records + " vault record" + (r.records === 1 ? "" : "s") : "") + ".";
  }

  function isSecret(map, key) {
    var list = map.secretKeys || [];
    if (list.indexOf(key) >= 0) return true;
    return /-key-vault-/i.test(key);
  }

  function clearLocalForNs(map, ns) {
    var keys = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (nsForKey(map, k) === ns) keys.push(k);
      }
    } catch (e) {}
    keys.forEach(function (k) {
      try { localStorage.removeItem(k); } catch (e) {}
    });
    return keys.length;
  }

  function clearSessionForNs(map, ns) {
    var n = 0;
    try {
      var keys = [];
      for (var i = 0; i < sessionStorage.length; i++) keys.push(sessionStorage.key(i));
      keys.forEach(function (k) {
        if (nsForSessionKey(map, k) === ns) {
          sessionStorage.removeItem(k);
          n++;
        }
      });
    } catch (e) {}
    return n;
  }

  function deleteLegacyIdb(map, ns) {
    var names = (map.indexedDB || []).filter(function (row) {
      return row.namespace === ns || row.legacyAppId === ns;
    }).map(function (row) { return row.dbName; });
    return Promise.all(names.map(function (name) {
      return new Promise(function (resolve) {
        try {
          var req = indexedDB.deleteDatabase(name);
          req.onsuccess = req.onerror = req.onblocked = function () { resolve(); };
        } catch (e) { resolve(); }
      });
    }));
  }

  function cachePrefixForApp(manifest, appId) {
    var row = (manifest.apps || []).find(function (a) { return a.id === appId; });
    return row && row.slug ? "app-" + row.slug + "-" : null;
  }

  function clearCachesForPrefix(prefix) {
    if (!prefix || !global.caches) return Promise.resolve(0);
    return caches.keys().then(function (keys) {
      var hit = keys.filter(function (k) { return k.indexOf(prefix) === 0; });
      return Promise.all(hit.map(function (k) { return caches.delete(k); })).then(function () { return hit.length; });
    });
  }

  function redactLocal(map, appId) {
    var snap = { localStorage: {}, omittedSecrets: [] };
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (nsForKey(map, k) !== appId) continue;
        if (isSecret(map, k)) {
          snap.omittedSecrets.push(k);
          continue;
        }
        snap.localStorage[k] = localStorage.getItem(k);
      }
    } catch (e) {}
    if (snap.omittedSecrets.length) snap.secretWarning = SECRET_WARN;
    return snap;
  }

  function exportAppData(appId, map) {
    var snap = redactLocal(map, appId);
    snap.format = "omnevum-app-export";
    snap.appId = appId;
    snap.exportedAt = new Date().toISOString();
    var vault = global.OmnevumVault;
    if (vault && vault.open) {
      return vault.open().then(function (db) {
        return new Promise(function (resolve, reject) {
          var g = db.transaction("records", "readonly").objectStore("records").getAll();
          g.onsuccess = function () {
            snap.vaultRecords = (g.result || []).filter(function (r) { return r.ns === appId; });
            resolve(JSON.stringify(snap, null, 2));
          };
          g.onerror = function () { reject(g.error); };
        });
      }).catch(function () { return JSON.stringify(snap, null, 2); });
    }
    return Promise.resolve(JSON.stringify(snap, null, 2));
  }

  function exportAllData(map) {
    var snap = { format: "omnevum-export", exportedAt: new Date().toISOString(), localStorage: {}, omittedSecrets: [] };
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (isSecret(map, k)) { snap.omittedSecrets.push(k); continue; }
        snap.localStorage[k] = localStorage.getItem(k);
      }
    } catch (e) {}
    if (snap.omittedSecrets.length) snap.secretWarning = SECRET_WARN;
    return global.OmnevumVault && global.OmnevumVault.exportBackup
      ? global.OmnevumVault.exportBackup({ includeLocal: false }).then(function (vaultJson) {
          var v = JSON.parse(vaultJson);
          v.localStorage = snap.localStorage;
          v.omittedSecrets = snap.omittedSecrets;
          if (snap.secretWarning) v.secretWarning = snap.secretWarning;
          return JSON.stringify(v, null, 2);
        })
      : Promise.resolve(JSON.stringify(snap, null, 2));
  }

  /** Restore any hub export: one app ("omnevum-app-export"), all keys
   * ("omnevum-export") or a full vault file ("omnevum-vault"). Secrets are
   * never written. ask(message) confirms; it defaults to window.confirm. */
  function importData(text, ask) {
    ask = ask || function (m) { return global.confirm(m); };
    var data;
    try { data = JSON.parse(text); } catch (e) { return Promise.resolve({ result: "invalid" }); }
    if (!data || typeof data !== "object") return Promise.resolve({ result: "invalid" });
    var fmt = data.format;
    if (fmt === "omnevum-vault") {
      if (typeof global.omnevumRestorePreflight === "function") {
        return global.omnevumRestorePreflight(text).then(function (r) { return Object.assign({ kind: "vault" }, typeof r === "string" ? { result: r } : r); });
      }
      return Promise.resolve({ result: "invalid" });
    }
    if (fmt !== "omnevum-app-export" && fmt !== "omnevum-export") return Promise.resolve({ result: "invalid" });
    var local = data.localStorage && typeof data.localStorage === "object" ? data.localStorage : {};
    return loadMap().then(function (map) {
      var appId = fmt === "omnevum-app-export" ? String(data.appId || "") : null;
      if (fmt === "omnevum-app-export" && !/^[a-z0-9][a-z0-9._-]{0,63}$/i.test(appId)) return { result: "invalid" };
      var keys = importKeys(map, local, appId);
      var recs = appId && Array.isArray(data.vaultRecords)
        ? data.vaultRecords.filter(function (r) { return r && r.ns === appId && typeof r.key === "string"; })
        : [];
      if (!keys.length && !recs.length) return { result: "empty" };
      var what = appId ? "saved data for " + appId : "saved settings and data for every app in the file";
      var msg = "Restore " + what + " from this file? " + keys.length + " saved item" + (keys.length === 1 ? "" : "s") +
        (recs.length ? " and " + recs.length + " vault record" + (recs.length === 1 ? "" : "s") : "") +
        " will overwrite what is on this device." + (appId ? " Other apps are not affected." : "");
      if (!ask(msg)) return { result: "cancelled" };
      var job = recs.length && global.OmnevumVault && global.OmnevumVault.importBackup
        ? global.OmnevumVault.importBackup({ format: "omnevum-vault", records: recs }, { replace: false })
        : Promise.resolve(0);
      return job.then(function (n) {
        var prefs = writePreferences(keys, local);
        return Object.assign(prefs, { result: prefs.failed ? "partial" : "imported",
          kind: appId ? "app" : "all", appId: appId, records: n || 0 });
      });
    });
  }

  function downloadText(filename, text) {
    var a = document.createElement("a");
    a.download = filename;
    a.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
    a.click();
    URL.revokeObjectURL(a.href);
  }

  /** Single download entry: alert when the JSON marks omitted secrets, then save. */
  function exportWithAlert(jsonOrPromise, filename) {
    return Promise.resolve(jsonOrPromise).then(function (json) {
      if (typeof json !== "string") json = JSON.stringify(json, null, 2);
      try {
        if (JSON.parse(json).secretWarning) alert(SECRET_WARN);
      } catch (e) {}
      downloadText(filename, json);
      return json;
    });
  }

  /** Vault panel complete backup (vault records + localStorage snapshot). */
  function exportVaultComplete() {
    if (!global.OmnevumVault || !global.OmnevumVault.exportBackup) {
      return Promise.reject(new Error("vault"));
    }
    return loadMap().then(exportAllData);
  }

  function resetApp(appId) {
    return Promise.all([loadMap(), loadManifest()]).then(function (parts) {
      var map = parts[0];
      var manifest = parts[1];
      clearLocalForNs(map, appId);
      clearSessionForNs(map, appId);
      var jobs = [deleteLegacyIdb(map, appId)];
      if (global.OmnevumVault && global.OmnevumVault.clearNamespace) {
        jobs.push(global.OmnevumVault.clearNamespace(appId).catch(function () { return 0; }));
      }
      var prefix = appId === "hub" ? null : cachePrefixForApp(manifest, appId);
      if (prefix) jobs.push(clearCachesForPrefix(prefix));
      return Promise.all(jobs);
    });
  }

  function resetOmnevum() {
    return loadMap().then(function (map) {
      try { localStorage.clear(); } catch (e) {}
      try { sessionStorage.clear(); } catch (e) {}
      var idb = (map.indexedDB || []).map(function (r) { return r.dbName; });
      idb.push("OmnevumVault");
      return Promise.all(idb.map(function (name) {
        return new Promise(function (resolve) {
          try {
            var req = indexedDB.deleteDatabase(name);
            req.onsuccess = req.onerror = req.onblocked = function () { resolve(); };
          } catch (e) { resolve(); }
        });
      }));
    }).then(function () {
      if (!global.caches) return;
      return caches.keys().then(function (keys) {
        return Promise.all(keys.map(function (k) { return caches.delete(k); }));
      });
    }).then(function () {
      if (!("serviceWorker" in navigator)) return location.replace("./");
      return navigator.serviceWorker.getRegistrations().then(function (regs) {
        return Promise.all(regs.map(function (r) { return r.unregister(); }));
      }).then(function () { location.replace("./"); });
    });
  }

  global.OmnevumReset = {
    loadMap: loadMap,
    importKeys: importKeys,
    nsForKey: nsForKey,
    storageUsage: storageUsage,
    writePreferences: writePreferences,
    restoreSummary: restoreSummary,
    exportAppData: function (appId) { return loadMap().then(function (m) { return exportAppData(appId, m); }); },
    exportAllData: function () { return loadMap().then(exportAllData); },
    exportVaultComplete: exportVaultComplete,
    exportWithAlert: exportWithAlert,
    importData: importData,
    downloadText: downloadText,
    resetApp: resetApp,
    resetOmnevum: resetOmnevum,
    SECRET_WARN: SECRET_WARN
  };
})(typeof globalThis !== "undefined" ? globalThis : window);