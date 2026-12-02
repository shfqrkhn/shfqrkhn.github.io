/* Node harness: demo session leaves real vault and prefs byte-identical. */
var fs = require("fs");
var path = require("path");
var vm = require("vm");

function ok(name, cond) {
  if (!cond) {
    console.error("FAIL " + name);
    process.exitCode = 1;
  } else console.log("PASS " + name);
}

var store = Object.create(null);
var local = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null; },
  setItem: function (k, v) { store[k] = String(v); },
  removeItem: function (k) { delete store[k]; },
  key: function (i) { return Object.keys(store)[i] || null; },
  get length() { return Object.keys(store).length; }
};

var vault = Object.create(null);
var idb = {
  open: function () {
  return {
    onsuccess: null,
    result: {
      transaction: function () {
        return {
          objectStore: function () {
            return {
              getAll: function () {
                return { onsuccess: null, onerror: null, result: Object.keys(vault).map(function (k) {
                  var p = k.split("\0");
                  return { ns: p[0], key: p[1], value: vault[k] };
                }) };
              }
            };
          }
        };
      }
    }
  };
  }
};

function snapStore() { return JSON.stringify(store); }
function snapRealVault() {
  var o = {};
  Object.keys(vault).forEach(function (k) {
    var p = k.split("\0");
    if (p[0] === "intelinsight") o[k] = vault[k];
  });
  return JSON.stringify(o);
}

var KEY = "omn.apps.intelinsight-workbench.v1";
var DEFEND_KEY = "omn.apps.intelinsight-workbench.defend.v1";
store[KEY] = JSON.stringify({ schema: 1, lastCaseId: "real-case", sessionOnly: false });
store[DEFEND_KEY] = JSON.stringify({ schema: 1, entries: { live: { status: "done", note: "Real user note." } } });
vault["intelinsight\0case:real-case"] = JSON.stringify({ id: "real-case", question: "Real", records: [] });

var ctx = {
  console: console,
  localStorage: local,
  indexedDB: idb,
  globalThis: {},
  window: {},
  document: {
    querySelectorAll: function () { return []; },
    dispatchEvent: function () { return true; }
  },
  Promise: Promise,
  OmnevumVault: {
    set: function (ns, key, val) {
      vault[ns + "\0" + key] = JSON.stringify(val);
      return Promise.resolve();
    },
    get: function (ns, key) {
      var raw = vault[ns + "\0" + key];
      return Promise.resolve(raw ? JSON.parse(raw) : undefined);
    },
    remove: function (ns, key) {
      delete vault[ns + "\0" + key];
      return Promise.resolve();
    }
  }
};
ctx.globalThis = ctx;
ctx.window = ctx;

var dmCode = fs.readFileSync(path.join(__dirname, "demo-mode.js"), "utf8");
vm.runInNewContext(dmCode, ctx, { filename: "demo-mode.js" });
var Demo = ctx.OmnevumDemo;

var beforeStore = snapStore();
var beforeVault = snapRealVault();

Demo.beginSession("intelinsight", {
  onEnter: function () {
    var sk = Demo.storageKey("intelinsight", KEY);
    var ns = Demo.vaultNamespace("intelinsight", "intelinsight");
    var sample = { id: "demo-case", question: "Demo", records: [{ id: "d1" }] };
    vault[ns + "\0case:" + sample.id] = JSON.stringify(sample);
    local.setItem(sk, JSON.stringify({ schema: 1, lastCaseId: sample.id }));
  }
});
Demo.endSession("intelinsight");

ok("real localStorage unchanged", snapStore() === beforeStore);
ok("real vault unchanged", snapRealVault() === beforeVault);
ok("demo vault namespace used while active", function () {
  Demo.beginSession("intelinsight", {});
  var ns = Demo.vaultNamespace("intelinsight", "intelinsight");
  var active = ns === "intelinsight-demo";
  Demo.endSession("intelinsight");
  return active;
}());

if (process.exitCode) process.exit(process.exitCode);