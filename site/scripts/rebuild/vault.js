/* Omnevum vault. One IndexedDB database, namespaces per app, optional OPFS for large blobs. */
(function (global) {
  "use strict";
  var DB = "OmnevumVault";
  var VER = 1;
  var OPFS_THRESHOLD = 262144;
  var metaK = "vault.meta.v1";

  function req(idb, name) {
    return new Promise(function (resolve, reject) {
      var r = idb.transaction(name, "readonly").objectStore(name);
      var g = r.getAll();
      g.onsuccess = function () { resolve(g.result || []); };
      g.onerror = function () { reject(g.error); };
    });
  }

  function tx(idb, name, mode, fn) {
    return new Promise(function (resolve, reject) {
      var t = idb.transaction(name, mode);
      var st = t.objectStore(name);
      t.oncomplete = function () { resolve(); };
      t.onerror = function () { reject(t.error); };
      t.onabort = function () { reject(t.error || new Error("aborted")); };
      fn(st, t);
    });
  }

  function openDb() {
    return new Promise(function (resolve, reject) {
      var r = indexedDB.open(DB, VER);
      r.onupgradeneeded = function () {
        var db = r.result;
        if (!db.objectStoreNames.contains("records")) {
          db.createObjectStore("records", { keyPath: ["ns", "key"] });
        }
        if (!db.objectStoreNames.contains("blobs")) {
          db.createObjectStore("blobs", { keyPath: ["ns", "key"] });
        }
        if (!db.objectStoreNames.contains("meta")) {
          db.createObjectStore("meta", { keyPath: "key" });
        }
      };
      r.onsuccess = function () { resolve(r.result); };
      r.onerror = function () { reject(r.error); };
    });
  }

  function nsOk(ns) {
    return typeof ns === "string" && /^[a-z0-9][a-z0-9-]{0,62}$/.test(ns);
  }

  var vault = {
    schemaVersion: VER,
    open: openDb,
    get: function (ns, key) {
      if (!nsOk(ns)) return Promise.reject(new Error("bad namespace"));
      return openDb().then(function (db) {
        return new Promise(function (resolve, reject) {
          var t = db.transaction("records", "readonly");
          var g = t.objectStore("records").get([ns, key]);
          g.onsuccess = function () {
            var row = g.result;
            resolve(row ? row.value : undefined);
          };
          g.onerror = function () { reject(g.error); };
        });
      });
    },
    set: function (ns, key, value) {
      if (!nsOk(ns)) return Promise.reject(new Error("bad namespace"));
      return openDb().then(function (db) {
        return tx(db, "records", "readwrite", function (st) {
          st.put({ ns: ns, key: key, value: value, at: new Date().toISOString() });
        });
      });
    },
    remove: function (ns, key) {
      return openDb().then(function (db) {
        return tx(db, "records", "readwrite", function (st) { st.delete([ns, key]); });
      });
    },
    listNamespaces: function () {
      return openDb().then(function (db) {
        return req(db, "records").then(function (rows) {
          var m = {};
          rows.forEach(function (r) {
            if (!m[r.ns]) m[r.ns] = { keys: 0, lastAt: r.at || "" };
            m[r.ns].keys++;
            if ((r.at || "") > m[r.ns].lastAt) m[r.ns].lastAt = r.at;
          });
          return m;
        });
      });
    },
    exportBackup: function (opts) {
      opts = opts || {};
      return openDb().then(function (db) {
        return Promise.all([req(db, "records"), req(db, "meta")]).then(function (parts) {
          var snap = {
            format: "omnevum-vault",
            schemaVersion: VER,
            exportedAt: new Date().toISOString(),
            records: parts[0],
            meta: parts[1],
            localStorage: opts.includeLocal ? snapshotLocal() : undefined
          };
          return JSON.stringify(snap);
        });
      });
    },
    importBackup: function (json, opts) {
      opts = opts || {};
      var data;
      try {
        data = typeof json === "string" ? JSON.parse(json) : json;
      } catch (e) {
        return Promise.reject(new Error("invalid backup"));
      }
      if (!data || data.format !== "omnevum-vault" || !Array.isArray(data.records)) {
        return Promise.reject(new Error("unsupported backup"));
      }
      if (data.records.some(function (r) { return !r || !nsOk(r.ns) || typeof r.key !== "string"; })) {
        return Promise.reject(new Error("invalid vault record"));
      }
      var prefs = opts.mergeLocal && data.localStorage;
      return Promise.resolve().then(function () {
        if (!prefs) return [];
        return global.OmnevumReset.loadMap().then(function (map) {
          return global.OmnevumReset.importKeys(map, prefs);
        });
      }).then(function (keys) {
        return openDb().then(function (db) {
          // Keep the old records and metadata intact if any write fails.
          return new Promise(function (resolve, reject) {
            var t = db.transaction(opts.replace ? ["records", "meta"] : ["records"], "readwrite");
            var st = t.objectStore("records");
            t.onabort = function () { reject(t.error || new Error("aborted")); };
            t.oncomplete = function () {
              var counts = keys.length ? global.OmnevumReset.writePreferences(keys, prefs) :
                { requested: 0, keys: 0, failed: 0 };
              resolve(opts.report ? Object.assign(counts, { records: data.records.length }) : data.records.length);
            };
            try {
              if (opts.replace) {
                st.clear();
                t.objectStore("meta").clear();
              }
              data.records.forEach(function (r) { st.put(r); });
            } catch (e) {
              t.abort();
              reject(e);
            }
          });
        });
      });
    },
    opfsThreshold: OPFS_THRESHOLD,
    clearNamespace: function (ns) {
      if (!nsOk(ns)) return Promise.reject(new Error("bad namespace"));
      return openDb().then(function (db) {
        return req(db, "records").then(function (rows) {
          var hit = rows.filter(function (r) { return r.ns === ns; });
          if (!hit.length) return 0;
          return tx(db, "records", "readwrite", function (st) {
            hit.forEach(function (r) { st.delete([r.ns, r.key]); });
          }).then(function () { return hit.length; });
        });
      });
    },
    wipeAll: function () {
      return openDb().then(function (db) {
        return Promise.all([
          tx(db, "records", "readwrite", function (st) { st.clear(); }),
          tx(db, "meta", "readwrite", function (st) { st.clear(); })
        ]);
      });
    }
  };

  function snapshotLocal() {
    var out = {};
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (/-key-vault-/i.test(k)) continue;
        out[k] = localStorage.getItem(k);
      }
    } catch (e) {}
    return out;
  }

  vault.getMeta = function () {
    return openDb().then(function (db) {
      return new Promise(function (resolve, reject) {
        var g = db.transaction("meta", "readonly").objectStore("meta").get(metaK);
        g.onsuccess = function () { resolve(g.result ? g.result.value : null); };
        g.onerror = function () { reject(g.error); };
      });
    });
  };

  vault.setMeta = function (value) {
    return openDb().then(function (db) {
      return tx(db, "meta", "readwrite", function (st) {
        st.put({ key: metaK, value: value, at: new Date().toISOString() });
      });
    });
  };

  global.OmnevumVault = vault;
})(typeof globalThis !== "undefined" ? globalThis : window);