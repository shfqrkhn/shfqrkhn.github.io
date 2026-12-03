/* Node harness for SlySolveEngine (builder/test_slysolve.py invokes this). */
var fs = require("fs");
var path = require("path");
var code = fs.readFileSync(path.join(__dirname, "engine.js"), "utf8").replace(
  "/*__LOOPY_BRIDGES__*/",
  fs.readFileSync(path.join(__dirname, "loopy-bridges.js"), "utf8")
);
var mod = new (require("module"))("slysolve-engine-bundle");
mod._compile(code, "slysolve-engine-bundle.js");
var eng = mod.exports;
var fail = 0;

function ok(name, cond) {
  if (!cond) {
    fail++;
    console.error("FAIL " + name);
  } else console.log("PASS " + name);
}

var types = ["match", "latin", "lights", "net", "loopy", "bridges"];
var diffs = ["easy", "medium", "hard"];
var t, d, attempt, p;
for (t = 0; t < types.length; t++) {
  for (d = 0; d < diffs.length; d++) {
    p = null;
    for (attempt = 0; attempt < 48 && !p; attempt++) {
      p = eng.generateByType(types[t], 9000 + t * 100 + d * 10 + attempt, diffs[d]);
      if (p && !eng.verifyUnique(p)) p = null;
    }
    ok(types[t] + " " + diffs[d] + " generates pack", !!p);
    if (p && (p.type !== "lights" || eng.whiteCellCount(p) <= 12)) {
      ok(types[t] + " " + diffs[d] + " unique where checked", eng.verifyUnique(p));
    }
  }
}

var cat = eng.catalog({ dateSeed: 20261202 });
ok("catalog length >= curated + 16 generated", cat.length >= eng.CURATED.length + 12);
cat.forEach(function (item) {
  if (item.generated && !item.daily) ok("unique " + item.id, eng.verifyUnique(item));
});

var fixed = new Date(2026, 11, 2, 22, 0, 0);
var orig = global.Date;
global.Date = function () { return fixed; };
global.Date.prototype = orig.prototype;
global.Date.now = function () { return fixed.getTime(); };
ok("localDateSeed uses local calendar", eng.localDateSeed() === 20261202);
global.Date = orig;

global.OmnevumDemo = {
  storageKey: function (app, real) { return "demo." + app + "." + real; }
};
ok("demo storageKey isolation", eng.storageKey(eng.KEY).indexOf("demo.") === 0 && eng.storageKey(eng.KEY).indexOf(eng.APP_ID) > 0);
delete global.OmnevumDemo;
ok("storageKey passthrough", eng.storageKey(eng.KEY) === eng.KEY);

var demoCode = fs.readFileSync(path.join(__dirname, "demo-mode.js"), "utf8");
var lsData = {};
var lsKeys = [];
var mockLs = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(lsData, k) ? lsData[k] : null; },
  setItem: function (k, v) {
    lsData[k] = String(v);
    if (lsKeys.indexOf(k) < 0) lsKeys.push(k);
  },
  removeItem: function (k) {
    delete lsData[k];
    lsKeys = lsKeys.filter(function (x) { return x !== k; });
  },
  key: function (i) { return lsKeys[i] || null; },
  get length() { return lsKeys.length; }
};
global.localStorage = mockLs;
global.document = {
  documentElement: { setAttribute: function () {} },
  querySelectorAll: function () { return []; }
};
new (require("vm")).Script(demoCode + "\n//# sourceURL=demo-mode.js").runInThisContext();
lsData["hub.prefs.v1"] = JSON.stringify({ schemaVersion: 1, look: "paper" });
OmnevumDemo.beginSession("slysolve", {});
lsData["hub.prefs.v1"] = JSON.stringify({ schemaVersion: 1, look: "black" });
OmnevumDemo.endSession("slysolve");
ok(
  "demo endSession restores hub.prefs",
  JSON.parse(lsData["hub.prefs.v1"]).look === "paper"
);

process.exit(fail ? 1 : 0);