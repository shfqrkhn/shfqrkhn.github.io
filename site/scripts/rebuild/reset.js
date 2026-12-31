/* Shared factory reset. Offline; nothing leaves the device. */
(function (global) {
  "use strict";
  var MAP_URL = "scripts/rebuild/storage-map.json";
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
    // A downloaded single file carries the map: fetch cannot read a file beside it.
    if (global.OMNEVUM_STORAGE_MAP) return Promise.resolve(global.OMNEVUM_STORAGE_MAP);
    return fetch(resolveUrl(MAP_URL)).then(function (r) {
      if (!r.ok) throw new Error("map");
      return r.json();
    });
  }

  function nsForKey(map, key) {
    if (map.exactKeys && Object.prototype.hasOwnProperty.call(map.exactKeys, key)) return map.exactKeys[key];
    if (typeof key === "string" && key.slice(-7) === ".unread") return nsForKey(map, key.slice(0, -7));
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
      // ff_gen is this device's "data was replaced" marker, never data.
      if (typeof local[k] !== "string" || isSecret(map, k) || isMarker(map, k) || k === "hub.lastexport.v1" || k === "ff_gen") return false;
      var ns = nsForKey(map, k);
      return ns != null && (!appId || ns === appId);
    });
  }

  function storageUsage(map) {
    var usage = Object.create(null);
    var encoder = new TextEncoder();
    for (var i = 0; i < localStorage.length; i++) {
      var key = localStorage.key(i);
      if (key === null || isSecret(map, key) || isMarker(map, key)) continue;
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
    var out = [];
    if (r.failedDatabases) {
      out.push("Could not restore " + r.failedDatabases + " app database" + (r.failedDatabases === 1 ? "" : "s") + "." +
        (r.blockedDatabases ? " Close other Omnevum tabs, then retry." : ""));
    }
    if (r.failed) {
      out.push("Restored " + r.keys + " of " + r.requested +
        " saved items. This browser could not save " + r.failed + ".");
    }
    if (out.length) return out.join(" ");
    return "Restored " + r.keys + " saved item" + (r.keys === 1 ? "" : "s") +
      (r.records ? " and " + r.records + " vault record" + (r.records === 1 ? "" : "s") : "") + ".";
  }

  function isSecret(map, key) {
    var list = map.secretKeys || [];
    if (list.indexOf(key) >= 0) return true;
    return /-key-vault-/i.test(key);
  }

  /* Reset keeps a rescue database and leaves this note for the app: do not read the copy back. */
  function isMarker(map, key) {
    return (map.rescueDatabases || []).some(function (r) { return r.marker === key; });
  }

  function rescueRows(map, appId) {
    return (map.rescueDatabases || []).filter(function (r) { return !appId || r.namespace === appId; });
  }

  /** What an app reset keeps or shares with another app (appId), or what "Reset everything" also deletes (no appId). */
  function rescueNote(map, appId) {
    var notes = rescueRows(map, appId).map(function (r) { return appId ? r.keptNote : r.label; });
    if (appId && map.resetNotes) notes.push(map.resetNotes[appId]);
    return notes.filter(Boolean).join(" ");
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

  /* App databases travel with exports, so that reset never deletes what a backup did not hold.
   * Rows whose key names a secret stay on the device: never exported, never overwritten. */
  var SECRET_ROW = /api.?key|secret|token|password/i;
  var VIEWS = ["Int8Array", "Uint8Array", "Uint8ClampedArray", "Int16Array", "Uint16Array",
    "Int32Array", "Uint32Array", "Float32Array", "Float64Array"];

  function secretRow(key, value) {
    var name = typeof key === "string" ? key : value && typeof value.key === "string" ? value.key : "";
    return SECRET_ROW.test(name);
  }

  function bytesToText(buffer) {
    var bytes = new Uint8Array(buffer), s = "";
    for (var i = 0; i < bytes.length; i += 32768) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
    return btoa(s);
  }

  function textToBytes(text) {
    var s = atob(text), bytes = new Uint8Array(s.length);
    for (var i = 0; i < s.length; i++) bytes[i] = s.charCodeAt(i);
    return bytes;
  }

  /* JSON cannot hold every stored value. Tag the ones we know and refuse the rest. */
  function encode(v) {
    if (v === null || typeof v === "string" || typeof v === "boolean") return v;
    if (typeof v === "number" && isFinite(v)) return v;
    if (v === undefined) return { $idb: "undefined" };
    if (v instanceof Date) return { $idb: "Date", v: v.getTime() };
    if (v instanceof ArrayBuffer) return { $idb: "ArrayBuffer", v: bytesToText(v) };
    if (VIEWS.indexOf(v.constructor && v.constructor.name) >= 0) {
      return { $idb: v.constructor.name, v: bytesToText(v.buffer.slice(v.byteOffset, v.byteOffset + v.byteLength)) };
    }
    if (Array.isArray(v)) return v.map(encode);
    var proto = Object.getPrototypeOf(v);
    if ((proto === Object.prototype || proto === null) && !("$idb" in v)) {
      var out = {};
      Object.keys(v).forEach(function (k) { out[k] = encode(v[k]); });
      return out;
    }
    throw new Error("unsupported value");
  }

  function decode(v) {
    if (!v || typeof v !== "object") return v;
    if (Array.isArray(v)) return v.map(decode);
    if (v.$idb === "undefined") return undefined;
    if (v.$idb === "Date") return new Date(v.v);
    if (v.$idb === "ArrayBuffer") return textToBytes(v.v).buffer;
    if (VIEWS.indexOf(v.$idb) >= 0) return new global[v.$idb](textToBytes(v.v).buffer);
    var out = {};
    Object.keys(v).forEach(function (k) {
      Object.defineProperty(out, k, { value: decode(v[k]), enumerable: true, writable: true, configurable: true });
    });
    return out;
  }

  function existingDatabases() {
    if (!global.indexedDB || !indexedDB.databases) return Promise.reject(new Error("databases"));
    return indexedDB.databases().then(function (rows) {
      var found = Object.create(null);
      rows.forEach(function (r) { found[r.name] = r.version; });
      return found;
    });
  }

  function mappedDatabases(map, appId) {
    return (map.indexedDB || []).filter(function (row) {
      return !appId || row.namespace === appId;
    }).map(function (row) { return row.dbName; });
  }

  /* A blocked request cannot be cancelled. Once reported as blocked it must do nothing when the other
   * tab closes: abort the upgrade and close the connection. */
  function openDatabase(name, version, upgrade) {
    return new Promise(function (resolve, reject) {
      var r = version ? indexedDB.open(name, version) : indexedDB.open(name);
      var blocked = false;
      r.onupgradeneeded = function () {
        if (blocked) r.transaction.abort();
        else if (upgrade) upgrade(r.result, r.transaction);
      };
      r.onsuccess = function () { if (blocked) r.result.close(); else resolve(r.result); };
      r.onerror = function () { reject(r.error); };
      r.onblocked = function () { blocked = true; reject(new Error("blocked")); };
    });
  }

  /* Every store with its indexes and rows, as stored. */
  function readDatabase(name) {
    return openDatabase(name).then(function (db) {
      var names = Array.prototype.slice.call(db.objectStoreNames);
      var stores = [], reads = [];
      return new Promise(function (resolve, reject) {
        if (!names.length) return resolve();
        var t = db.transaction(names, "readonly");
        names.forEach(function (storeName) {
          var st = t.objectStore(storeName);
          // Index details can only be read while the transaction is open.
          var indexes = Array.prototype.map.call(st.indexNames, function (n) {
            var x = st.index(n);
            return { name: n, keyPath: x.keyPath, unique: x.unique, multiEntry: x.multiEntry };
          });
          reads.push({ name: storeName, st: st, indexes: indexes, values: st.getAll(), keys: st.getAllKeys() });
        });
        t.oncomplete = function () { resolve(); };
        t.onabort = function () { reject(t.error); };
      }).then(function () {
        reads.forEach(function (read) {
          var st = read.st;
          var rows = read.values.result.map(function (value, i) { return [read.keys.result[i], value]; });
          stores.push({ name: read.name, keyPath: st.keyPath, autoIncrement: st.autoIncrement,
            indexes: read.indexes, rows: rows });
        });
        db.close();
        return { name: name, version: db.version, stores: stores };
      }).catch(function (e) { db.close(); throw e; });
    });
  }

  function dumpDatabase(name, omittedSecrets) {
    return readDatabase(name).then(function (all) {
      all.stores.forEach(function (s) {
        s.rows = s.rows.filter(function (r) {
          if (!secretRow(r[0], r[1])) return true;
          omittedSecrets.push(name + "/" + s.name + "/" + String(r[0]));
          return false;
        }).map(function (r) { return [encode(r[0]), encode(r[1])]; });
      });
      return all;
    });
  }

  function addDatabases(map, appId, snap) {
    var wanted = mappedDatabases(map, appId);
    snap.databases = [];
    return existingDatabases().then(function (found) {
      return wanted.filter(function (n) { return n in found; }).reduce(function (chain, name) {
        return chain.then(function () {
          return dumpDatabase(name, snap.omittedSecrets).then(function (dump) { snap.databases.push(dump); });
        }).catch(function () { (snap.omittedDatabases = snap.omittedDatabases || []).push(name); });
      }, Promise.resolve());
    }, function () {
      if (wanted.length) snap.omittedDatabases = wanted;
    }).then(function () {
      if (snap.omittedSecrets.length) snap.secretWarning = SECRET_WARN;
      return snap;
    });
  }

  /* Only databases the storage map gives to this app are ever written. */
  function usableDatabases(map, list, appId) {
    var allowed = mappedDatabases(map, appId);
    return (Array.isArray(list) ? list : []).filter(function (d) {
      return d && allowed.indexOf(d.name) >= 0 && d.version > 0 && Array.isArray(d.stores) && d.stores.length &&
        d.stores.every(function (s) { return s && typeof s.name === "string" && Array.isArray(s.rows); });
    });
  }

  function addIndexes(st, indexes) {
    (indexes || []).forEach(function (x) {
      if (!st.indexNames.contains(x.name)) {
        st.createIndex(x.name, x.keyPath, { unique: !!x.unique, multiEntry: !!x.multiEntry });
      }
    });
  }

  function newStore(db, spec) {
    var st = db.createObjectStore(spec.name, { keyPath: spec.keyPath, autoIncrement: !!spec.autoIncrement });
    addIndexes(st, spec.indexes);
    return st;
  }

  function putRow(st, row) {
    if (st.keyPath === null) st.put(row[1], row[0]);
    else st.put(row[1]);
  }

  /* Stores and rows go in with the one upgrade transaction: the database appears whole or not at all. */
  function createDatabase(all) {
    return openDatabase(all.name, all.version, function (db) {
      all.stores.forEach(function (s) {
        var st = newStore(db, s);
        s.rows.forEach(function (row) { putRow(st, row); });
      });
    }).then(function (db) { db.close(); });
  }

  /* Replace the rows of a database that is at or below the file's version. Secret rows stay. */
  function writeDatabase(dump) {
    return openDatabase(dump.name, dump.version, function (db, t) {
      dump.stores.forEach(function (s) {
        if (db.objectStoreNames.contains(s.name)) addIndexes(t.objectStore(s.name), s.indexes);
        else newStore(db, s);
      });
    }).then(function (db) {
      return new Promise(function (resolve, reject) {
        var t = db.transaction(dump.stores.map(function (s) { return s.name; }), "readwrite");
        t.oncomplete = function () { resolve(); };
        t.onabort = function () { reject(t.error || new Error("aborted")); };
        dump.stores.forEach(function (s) {
          var st = t.objectStore(s.name);
          var keys = st.getAllKeys();
          keys.onsuccess = function () {
            try {
              keys.result.forEach(function (key) { if (!secretRow(key)) st.delete(key); });
              s.rows.forEach(function (row) { putRow(st, row); });
            } catch (e) { t.abort(); }
          };
        });
      }).then(function () { db.close(); }, function (e) { db.close(); throw e; });
    });
  }

  /* Opening one version higher and aborting at once succeeds only when no other tab holds the database.
   * deleteDatabase cannot be probed: a blocked delete stays queued and runs later. */
  function onlyThisTab(name, version) {
    return openDatabase(name, version + 1, function (db, t) { t.abort(); }).then(
      function (db) { db.close(); },
      function (e) { if (e && e.message === "blocked") throw e; });
  }

  /* Names of the mapped databases that exist now and that another tab holds open. Changes nothing. */
  function heldByOtherTabs(names) {
    return existingDatabases().then(function (found) {
      return names.filter(function (n) { return n in found; }).reduce(function (chain, name) {
        return chain.then(function (held) {
          return onlyThisTab(name, found[name]).then(function () { return held; },
            function () { held.push(name); return held; });
        });
      }, Promise.resolve([]));
    }, function () { return []; });
  }

  /* A delete another tab still blocks stays queued and finishes when that tab closes: report it. */
  function deleteDatabases(names) {
    var out = { pending: [], failed: [] };
    return Promise.all(names.map(function (name) {
      return new Promise(function (resolve) {
        try {
          var req = indexedDB.deleteDatabase(name);
          req.onsuccess = function () { resolve(); };
          req.onerror = function () { out.failed.push(name); resolve(); };
          req.onblocked = function () { out.pending.push(name); resolve(); };
        } catch (e) { out.failed.push(name); resolve(); }
      });
    })).then(function () { return out; });
  }

  /* Export copies in the origin-private file system, one folder per mapped row. */
  function removeFolders(map, appId) {
    var rows = (map.opfs || []).filter(function (r) { return !appId || r.namespace === appId; });
    if (!rows.length || !global.navigator || !navigator.storage || !navigator.storage.getDirectory) {
      return Promise.resolve([]);
    }
    return navigator.storage.getDirectory().then(function (root) {
      return rows.reduce(function (chain, row) {
        return chain.then(function (failed) {
          return root.removeEntry(row.dir, { recursive: true }).then(function () { return failed; }, function (e) {
            if (!e || e.name !== "NotFoundError") failed.push("opfs:" + row.dir);
            return failed;
          });
        });
      }, Promise.resolve([]));
    }, function () { return []; });
  }

  function databaseNames(map, appId) {
    var names = (map.indexedDB || []).filter(function (row) {
      return !appId || row.namespace === appId || row.legacyAppId === appId;
    }).map(function (row) { return row.dbName; });
    return appId ? names : names.concat(rescueRows(map).map(function (r) { return r.dbName; }));
  }

  /** Whether this device still holds anything of appId: saved items, a database or a private folder. */
  function holdsData(map, appId) {
    var usage = storageUsage(map)[appId];
    if (usage && usage.count) return Promise.resolve(true);
    var names = databaseNames(map, appId);
    var dbs = !names.length ? Promise.resolve(false)
      : !(global.indexedDB && indexedDB.databases) ? Promise.resolve(true) // cannot ask: offer the row
      : indexedDB.databases().then(function (list) {
          return list.some(function (d) { return names.indexOf(d.name) >= 0; });
        }).catch(function () { return true; });
    return dbs.then(function (found) {
      var rows = (map.opfs || []).filter(function (r) { return r.namespace === appId; });
      if (found || !rows.length || !(global.navigator && navigator.storage && navigator.storage.getDirectory)) return found;
      return navigator.storage.getDirectory().then(function (root) {
        return Promise.all(rows.map(function (r) {
          return root.getDirectoryHandle(r.dir).then(function () { return true; }, function () { return false; });
        })).then(function (hits) { return hits.indexOf(true) >= 0; });
      }, function () { return false; });
    });
  }

  function blockedResult(held, pending, failed) {
    return { blocked: held.concat(pending, failed), held: held, pending: pending };
  }

  /** The line to show when reset could not finish. scope names whose tabs to close. */
  function blockedSummary(r, scope) {
    if (!r || !r.blocked || !r.blocked.length) return "";
    var close = "Close other tabs " + (scope || "of this app");
    if (r.held && r.held.length) return close + ", then reset again. Nothing was deleted.";
    if (r.pending && r.pending.length) return close + "; this finishes when they close.";
    return "Could not remove " + r.blocked.join(", ") + ". " + close + ", then reset again.";
  }

  function safetyCopy(map, name) {
    var row = (map.indexedDB || []).find(function (x) { return x.dbName === name; });
    return exportAppData(row.namespace, map).then(function (json) {
      var copy = JSON.parse(json);
      if (unreadNote(copy) || (copy.omittedDatabases || []).indexOf(name) >= 0) throw new Error("no safety copy");
      var file = "omnevum-before-restore-" + name + ".json";
      downloadText(file, json);
      return file;
    });
  }

  /* The file holds an older schema than the installed one. Writing it into the newer database would skip
   * the app's upgrade, so rebuild the database at the file's version. Any error puts the old data back. */
  function rebuildOlder(map, dump, version, say) {
    var name = dump.name;
    return safetyCopy(map, name).then(function (file) {
      return onlyThisTab(name, version).then(function () { return readDatabase(name); }).then(function (previous) {
        previous.stores.forEach(function (old) {
          var secrets = old.rows.filter(function (r) { return secretRow(r[0], r[1]); });
          if (!secrets.length) return;
          var into = dump.stores.find(function (s) { return s.name === old.name; });
          if (!into) throw new Error("a saved key has no place in the older data");
          into.rows = into.rows.concat(secrets);
        });
        return new Promise(function (resolve, reject) {
          var r = indexedDB.deleteDatabase(name);
          r.onsuccess = function () { resolve(); };
          r.onerror = function () { reject(r.error); };
          r.onblocked = function () {
            say("Keep this page open and close the other tabs. If this page is closed first, restore " +
              file + " to get your current data back.");
          };
        }).then(function () {
          return createDatabase(dump).catch(function (e) {
            return createDatabase(previous).then(function () { throw e; });
          });
        });
      });
    });
  }

  function restoreDatabase(map, dump, version, say) {
    var decoded = { name: dump.name, version: dump.version, stores: dump.stores.map(function (s) {
      var rows = s.rows.map(function (r) { return [decode(r[0]), decode(r[1])]; })
        .filter(function (r) { return !secretRow(r[0], r[1]); });
      return { name: s.name, keyPath: s.keyPath, autoIncrement: s.autoIncrement, indexes: s.indexes, rows: rows };
    }) };
    return version > dump.version ? rebuildOlder(map, decoded, version, say) : writeDatabase(decoded);
  }

  /* Open budget tabs compare this value before they write: ids they hold may now name other records. */
  function markReplaced(name) {
    if (name !== "FrugalFerretDB") return;
    try { localStorage.setItem("ff_gen", Date.now().toString(36) + Math.random().toString(36).slice(2, 9)); } catch (e) {}
  }

  /** Replace app databases from a backup. Resolves with the number restored, failed and held by another tab. */
  function restoreDatabases(map, list, appId, say) {
    say = say || function (m) { global.alert(m); };
    var dumps = usableDatabases(map, list, appId);
    var out = { databases: 0, failedDatabases: 0, blockedDatabases: 0 };
    if (!dumps.length) return Promise.resolve(out);
    return existingDatabases().then(function (found) {
      return dumps.reduce(function (chain, dump) {
        return chain.then(function () {
          return restoreDatabase(map, dump, found[dump.name], say).then(function () {
            out.databases++;
            markReplaced(dump.name);
          });
        }).catch(function (e) {
          out.failedDatabases++;
          if (e && e.message === "blocked") out.blockedDatabases++;
        });
      }, Promise.resolve());
    }).then(function () { return out; }, function () {
      out.failedDatabases = dumps.length;
      return out;
    });
  }

  // vault.js loads first on every page. Without it, leave out only what could hold a header secret,
  // and say so: an export that silently comes out empty is followed by a reset.
  function keep(snap, k, value) {
    var vault = global.OmnevumVault;
    if (vault && vault.scrub) snap.localStorage[k] = vault.scrub(value);
    else if (String(value).indexOf("extraHeaders") < 0) snap.localStorage[k] = value;
    else snap.omittedSecrets.push(k);
  }

  function redactLocal(map, appId) {
    var snap = { localStorage: {}, omittedSecrets: [] };
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (nsForKey(map, k) !== appId) continue;
        if (isMarker(map, k)) continue;
        if (isSecret(map, k)) {
          snap.omittedSecrets.push(k);
          continue;
        }
        keep(snap, k, localStorage.getItem(k));
      }
    } catch (e) { snap.omittedLocalStorage = true; }
    if (snap.omittedSecrets.length) snap.secretWarning = SECRET_WARN;
    return snap;
  }

  function exportAppData(appId, map) {
    var snap = redactLocal(map, appId);
    snap.format = "omnevum-app-export";
    snap.appId = appId;
    snap.exportedAt = new Date().toISOString();
    var vault = global.OmnevumVault;
    function finish() {
      return addDatabases(map, appId, snap).then(function () { return JSON.stringify(snap, null, 2); });
    }
    if (vault && vault.open) {
      return vault.open().then(function (db) {
        return new Promise(function (resolve, reject) {
          var g = db.transaction("records", "readonly").objectStore("records").getAll();
          g.onsuccess = function () {
            snap.vaultRecords = (g.result || []).filter(function (r) {
              return r.ns === appId && !vault.isSecretRecord(r, map.secretKeys);
            }).map(vault.scrub);
            resolve();
          };
          g.onerror = function () { reject(g.error); };
        });
      }).then(finish, unread);
    }
    return unread();
    function unread() {
      snap.omittedVault = true;
      return finish();
    }
  }

  function exportAllData(map) {
    var snap = { format: "omnevum-export", exportedAt: new Date().toISOString(), localStorage: {}, omittedSecrets: [] };
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (isMarker(map, k)) continue;
        if (isSecret(map, k)) { snap.omittedSecrets.push(k); continue; }
        keep(snap, k, localStorage.getItem(k));
      }
    } catch (e) { snap.omittedLocalStorage = true; }
    return addDatabases(map, null, snap).then(function () {
      if (!global.OmnevumVault || !global.OmnevumVault.exportBackup) {
        snap.omittedVault = true;
        return JSON.stringify(snap, null, 2);
      }
      return global.OmnevumVault.exportBackup({ includeLocal: false, secretKeys: map.secretKeys }).then(function (vaultJson) {
        var v = JSON.parse(vaultJson);
        ["localStorage", "databases", "omittedSecrets", "omittedDatabases", "omittedLocalStorage", "secretWarning"].forEach(function (k) {
          if (snap[k] !== undefined) v[k] = snap[k];
        });
        return JSON.stringify(v, null, 2);
      });
    });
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
      var dbs = usableDatabases(map, data.databases, appId);
      if (!keys.length && !recs.length && !dbs.length) return { result: "empty" };
      var what = appId ? "saved data for " + appId : "saved settings and data for every app in the file";
      var msg = "Restore " + what + " from this file? " + keys.length + " saved item" + (keys.length === 1 ? "" : "s") +
        (recs.length ? " and " + recs.length + " vault record" + (recs.length === 1 ? "" : "s") : "") +
        (dbs.length ? " and " + dbs.length + " app database" + (dbs.length === 1 ? "" : "s") : "") +
        " will overwrite what is on this device." + (appId ? " Other apps are not affected." : "");
      if (!ask(msg)) return { result: "cancelled" };
      var job = recs.length && global.OmnevumVault && global.OmnevumVault.importBackup
        ? global.OmnevumVault.importBackup({ format: "omnevum-vault", records: recs }, { replace: false })
        : Promise.resolve(0);
      return job.then(function (n) {
        return restoreDatabases(map, dbs, appId).then(function (restored) {
          var prefs = writePreferences(keys, local);
          return Object.assign(prefs, restored, {
            result: prefs.failed || restored.failedDatabases ? "partial" : "imported",
            kind: appId ? "app" : "all", appId: appId, records: n || 0 });
        });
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

  /** The parts of an export that could not be read, as a sentence; empty when all were. */
  function unreadNote(file) {
    var parts = [file.omittedLocalStorage && "browser storage", file.omittedVault && "the Omnevum vault"].filter(Boolean);
    return parts.length ? "It is not complete: " + parts.join(" and ") + " could not be read. Try again." : "";
  }

  /** Single download entry: alert when the JSON marks omitted secrets, then save. */
  function exportWithAlert(jsonOrPromise, filename) {
    return Promise.resolve(jsonOrPromise).then(function (json) {
      if (typeof json !== "string") json = JSON.stringify(json, null, 2);
      try {
        var parsed = JSON.parse(json);
        if (parsed.secretWarning) alert(SECRET_WARN);
        var unread = unreadNote(parsed);
        if (unread) alert(unread);
        if (parsed.omittedDatabases) {
          alert("This export could not include: " + parsed.omittedDatabases.join(", ") +
            ". Use that app's own backup before you reset it.");
        }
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

  /** Delete one app's saved data. Resolves {blocked: [names]}: empty when done. If another tab holds one of
   * its databases open, nothing is deleted. The rescue database stays; the app is told not to read it back. */
  function resetApp(appId) {
    return loadMap().then(function (map) {
      var names = databaseNames(map, appId);
      return heldByOtherTabs(names).then(function (held) {
        if (held.length) return blockedResult(held, [], []);
        clearLocalForNs(map, appId);
        clearSessionForNs(map, appId);
        rescueRows(map, appId).forEach(function (r) {
          if (r.marker) { try { localStorage.setItem(r.marker, new Date().toISOString()); } catch (e) {} }
        });
        var vault = global.OmnevumVault && global.OmnevumVault.clearNamespace
          ? global.OmnevumVault.clearNamespace(appId).catch(function () { return 0; })
          : Promise.resolve(0);
        return Promise.all([deleteDatabases(names), removeFolders(map, appId), vault]).then(function (parts) {
          return blockedResult([], parts[0].pending, parts[0].failed.concat(parts[1]));
        });
      });
    });
  }

  /** Delete everything, rescue databases included, then reload. Resolves {blocked: [names]} without deleting
   * anything when another tab holds a database open. */
  function resetOmnevum() {
    return loadMap().then(function (map) {
      var names = databaseNames(map, null).concat("OmnevumVault");
      return heldByOtherTabs(names).then(function (held) {
        if (held.length) return blockedResult(held, [], []);
        try { localStorage.clear(); } catch (e) {}
        try { sessionStorage.clear(); } catch (e) {}
        return Promise.all([deleteDatabases(names), removeFolders(map, null)]).then(function (parts) {
          return blockedResult([], parts[0].pending, parts[0].failed.concat(parts[1]));
        });
      }).then(function (result) {
        // A pending delete has not happened: say so instead of reloading.
        if (result.blocked.length) return result;
        return (global.caches ? caches.keys().then(function (keys) {
          return Promise.all(keys.map(function (k) { return caches.delete(k); }));
        }) : Promise.resolve()).then(function () {
          if (!("serviceWorker" in navigator)) return;
          return navigator.serviceWorker.getRegistrations().then(function (regs) {
            return Promise.all(regs.map(function (r) { return r.unregister(); }));
          });
        }).then(function () {
          location.replace("./");
          return result;
        });
      });
    });
  }

  global.OmnevumReset = {
    loadMap: loadMap,
    importKeys: importKeys,
    nsForKey: nsForKey,
    storageUsage: storageUsage,
    holdsData: holdsData,
    writePreferences: writePreferences,
    restoreSummary: restoreSummary,
    exportAppData: function (appId) { return loadMap().then(function (m) { return exportAppData(appId, m); }); },
    exportAllData: function () { return loadMap().then(exportAllData); },
    exportVaultComplete: exportVaultComplete,
    exportWithAlert: exportWithAlert,
    unreadNote: unreadNote,
    importData: importData,
    restoreDatabases: function (list) { return loadMap().then(function (m) { return restoreDatabases(m, list, null); }); },
    downloadText: downloadText,
    resetApp: resetApp,
    resetOmnevum: resetOmnevum,
    blockedSummary: blockedSummary,
    rescueNote: function (map, appId) { return rescueNote(map, appId); },
    SECRET_WARN: SECRET_WARN
  };
})(typeof globalThis !== "undefined" ? globalThis : window);
