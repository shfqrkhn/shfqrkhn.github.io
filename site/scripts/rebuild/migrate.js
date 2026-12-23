/* Lossless migration from localStorage and legacy IndexedDB into OmnevumVault. */
(function (global) {
  "use strict";
  var MAP_URL = "./scripts/rebuild/storage-map.json";
  var FLAG = "omnevum.vault.migrated.v1";

  function loadMap() {
    return fetch(MAP_URL).then(function (r) {
      if (!r.ok) throw new Error("map");
      return r.json();
    });
  }

  function nsForKey(map, key) {
    if (map.exactKeys && map.exactKeys[key]) return map.exactKeys[key];
    if (map.prefixRules) {
      for (var i = 0; i < map.prefixRules.length; i++) {
        var p = map.prefixRules[i];
        if (key.indexOf(p.prefix) === 0) return p.namespace;
      }
    }
    if (map.patternKeys) {
      for (var j = 0; j < map.patternKeys.length; j++) {
        var rule = map.patternKeys[j];
        if (new RegExp(rule.pattern).test(key)) return rule.namespace;
      }
    }
    if (map.courseLocalPrefixes) {
      for (var k = 0; k < map.courseLocalPrefixes.length; k++) {
        var pre = map.courseLocalPrefixes[k];
        if (key.indexOf(pre) === 0 || key.indexOf(pre + ".") === 0) return pre;
      }
    }
    return "unmapped";
  }

  function readLocalSnapshot(map) {
    var rows = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var key = localStorage.key(i);
        var raw = localStorage.getItem(key);
        rows.push({ ns: nsForKey(map, key), key: "ls:" + key, value: { raw: raw }, at: new Date().toISOString() });
      }
    } catch (e) {}
    return rows;
  }

  function copyIdbLegacy(dbName, ns) {
    function openExisting() {
      return new Promise(function (resolve) {
        var created = false;
        var req;
        try {
          req = indexedDB.open(dbName);
        } catch (e) {
          resolve([]);
          return;
        }
        req.onupgradeneeded = function () {
          // Database did not exist yet; abort so we never leave an empty v1 DB behind.
          created = true;
          try { req.transaction.abort(); } catch (e) {}
        };
        req.onsuccess = function () {
          var db = req.result;
          if (created || !db.objectStoreNames.length) {
            db.close();
            resolve([]);
            return;
          }
          var names = [].slice.call(db.objectStoreNames);
          var jobs = names.map(function (sn) {
            return new Promise(function (res) {
              var out = [];
              try {
                var tr = db.transaction(sn, "readonly");
                var st = tr.objectStore(sn);
                var g = st.openCursor();
                g.onsuccess = function () {
                  var cur = g.result;
                  if (cur) {
                    out.push({ key: "idb:" + sn + ":" + JSON.stringify(cur.key), value: cur.value });
                    cur.continue();
                  } else res(out);
                };
                g.onerror = function () { res([]); };
              } catch (e) {
                res([]);
              }
            });
          });
          Promise.all(jobs).then(function (chunks) {
            var rows = [];
            chunks.forEach(function (list) {
              list.forEach(function (item) {
                rows.push({ ns: ns, key: item.key, value: item.value, at: new Date().toISOString() });
              });
            });
            db.close();
            resolve(rows);
          });
        };
        req.onerror = function () { resolve([]); };
      });
    }
    if (typeof indexedDB !== "undefined" && typeof indexedDB.databases === "function") {
      return indexedDB.databases().then(function (list) {
        var found = Array.isArray(list) && list.some(function (info) { return info && info.name === dbName; });
        return found ? openExisting() : [];
      }).catch(openExisting);
    }
    return openExisting();
  }

  function alreadyDone() {
    try {
      return localStorage.getItem(FLAG) === "1";
    } catch (e) {
      return false;
    }
  }

  function markDone() {
    try { localStorage.setItem(FLAG, "1"); } catch (e) {}
  }

  function migrate(opts) {
    opts = opts || {};
    if (!global.OmnevumVault) return Promise.reject(new Error("vault missing"));
    // Copies made before secrets were excluded are removed on every load.
    var purged = loadMap().catch(function () { return {}; }).then(function (map) {
      return global.OmnevumVault.purgeSecrets(map.secretKeys);
    }).catch(function () {});
    if (!opts.force && alreadyDone()) return purged.then(function () { return { skipped: true }; });
    return purged.then(loadMap).then(function (map) {
      var rows = readLocalSnapshot(map);
      var idbJobs = (map.indexedDB || []).map(function (ent) {
        return copyIdbLegacy(ent.dbName, ent.namespace);
      });
      return Promise.all(idbJobs).then(function (parts) {
        parts.forEach(function (list) { rows = rows.concat(list); });
        rows = rows.filter(function (r) { return !global.OmnevumVault.isSecretRecord(r, map.secretKeys); });
        return global.OmnevumVault.open().then(function (db) {
          return new Promise(function (resolve, reject) {
            var t = db.transaction("records", "readwrite");
            var st = t.objectStore("records");
            rows.forEach(function (r) { st.put(r); });
            t.oncomplete = function () {
              markDone();
              global.OmnevumVault.setMeta({ migratedAt: new Date().toISOString(), rows: rows.length }).then(function () {
                resolve({ rows: rows.length, unmapped: rows.filter(function (x) { return x.ns === "unmapped"; }).length });
              });
            };
            t.onerror = function () { reject(t.error); };
          });
        });
      });
    });
  }

  function roundTripSelfTest() {
    if (!global.OmnevumVault) return Promise.reject(new Error("vault missing"));
    var probe = { ns: "rebuild-test", key: "probe", value: { n: 42, t: new Date().toISOString() }, at: new Date().toISOString() };
    return global.OmnevumVault.open().then(function (db) {
      return new Promise(function (resolve, reject) {
        var t = db.transaction("records", "readwrite");
        t.objectStore("records").put(probe);
        t.oncomplete = function () {
          global.OmnevumVault.exportBackup().then(function (json) {
            return global.OmnevumVault.remove("rebuild-test", "probe").then(function () {
              return global.OmnevumVault.importBackup(json, { mergeLocal: false }).then(function () {
                return global.OmnevumVault.get("rebuild-test", "probe").then(function (v) {
                  if (!v || v.n !== 42) reject(new Error("round-trip"));
                  else resolve(true);
                });
              });
            });
          }).catch(reject);
        };
        t.onerror = function () { reject(t.error); };
      });
    });
  }

  global.OmnevumMigrate = { migrate: migrate, roundTripSelfTest: roundTripSelfTest, mapUrl: MAP_URL };
})(typeof globalThis !== "undefined" ? globalThis : window);