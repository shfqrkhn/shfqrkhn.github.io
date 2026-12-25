"use strict";
/* Omnevum worker. One scope (/) for the hub and every page. Generated from sw.template.js by build.py: edit the template, not sw.js.
   Offline first, fresh when it can be:
   - install caches only the hub shell (fast; never blocked by a big file) and does not call skipWaiting (takes over on cold launch, or when the hub posts activate-now after Reload)
   - nothing else downloads by itself: a page is saved when it is visited or when the person asks ("save"), one page at a time, so one
     failure never blocks the rest; failures are reported and can be retried; a run can be cancelled, and it stops when space runs out
   - pages an earlier release had saved are kept up to date ("precache")
   - every page has its own cache (app-<slug>-v<version>-<hash>), so an update replaces only that page; the shell cache is named by a release hash of its content
   - a page counts as saved only when all of its files are stored; a failed or cancelled fill takes back only what it added
   - only bytes this release was built from are stored (SHA-256 per file): an older worker never saves a newer file over its own
   - requests try the network first, but fall back to the saved copy after 3.5 s (slow networks), and straight away when offline
   - updates: hub toast + optional Reload (activate-now); apps toast only; install never auto skipWaiting */
const HUB = "hub-shell-v@@VERSION@@";
const RETIRED = [/*@@RETIRED@@*/]; // pages merged into another: their saved copies are deleted
const SHELL_DIGESTS = @@SHELL_DIGESTS@@;
const SHELL = @@SHELL@@;
const PAGES = @@PAGES@@;
const KEEP = new Set([HUB].concat(Object.keys(PAGES).map(function (k) { return PAGES[k].cache; })));
const BASE = new URL("./", self.location.href).pathname;
const SLOW = 3500;

// Fill a cache from the network, never from the browser HTTP cache (Pages sends max-age=600), so a new version never stores old bytes.
// Every file is downloaded and checked first; only then is anything stored. If a store fails or the run is cancelled, what this run added is
// deleted and copies saved earlier stay.
function validCacheResponse(res) {
  return !!res && res.ok && (res.type === "basic" || res.type === "cors");
}

// Resolves true when the response holds exactly the bytes this release was built from.
function asBuilt(res, digest) {
  return res.clone().arrayBuffer().then(function (buf) {
    return crypto.subtle.digest("SHA-256", buf);
  }).then(function (d) {
    return "sha256-" + btoa(String.fromCharCode.apply(null, new Uint8Array(d))) === digest;
  });
}

function fill(name, urls, digests, signal) {
  function cancelled() { return !!signal && signal.aborted; }
  return Promise.all(urls.map(function (u) {
    return fetch(new Request(u, { cache: "reload", signal: signal })).then(function (res) {
      if (!validCacheResponse(res)) throw new Error(u);
      return asBuilt(res, digests[u]).then(function (same) {
        if (!same) throw new Error(u);
        return res;
      });
    });
  })).then(function (rs) {
    return caches.open(name).then(function (c) {
      return Promise.all(urls.map(function (u) { return c.match(u); })).then(function (had) {
        if (cancelled()) throw new Error("cancelled");
        return Promise.allSettled(rs.map(function (res, i) { return c.put(urls[i], res); })).then(function (out) {
          var bad = out.find(function (o) { return o.status === "rejected"; });
          if (!bad && !cancelled()) return;
          return Promise.all(urls.filter(function (u, i) { return !had[i]; }).map(function (u) { return c.delete(u); }))
            .then(function () { return c.keys(); })
            .then(function (left) { return left.length ? null : caches.delete(name); })
            .then(function () { throw bad ? bad.reason : new Error("cancelled"); });
        });
      });
    });
  });
}

self.addEventListener("install", function (e) {
  e.waitUntil(fill(HUB, SHELL, SHELL_DIGESTS).then(function () {
    return shellComplete();
  }));
});

function shellComplete() {
  return caches.open(HUB).then(function (c) {
    return Promise.all(SHELL.map(function (u) { return c.match(u); }));
  }).then(function (rs) { return rs.every(Boolean); });
}

function slugFromAppCache(name) {
  var m = /^app-([^-]+)-/.exec(name || "");
  return m ? m[1] : null;
}

function currentAppCacheForSlug(slug) {
  var cur = null;
  Object.keys(PAGES).forEach(function (pk) {
    var n = PAGES[pk].cache;
    if (n.indexOf("app-" + slug + "-") === 0) cur = n;
  });
  return cur;
}

function dropSupersededAppCaches() {
  return caches.keys().then(function (keys) {
    var drops = [];
    return Promise.all(keys.map(function (k) {
      if (KEEP.has(k) || k === HUB || !/^app-/.test(k)) return null;
      // the digit keeps a retired "x" from taking a live "x-viewer" with it
      if (RETIRED.some(function (s) { return k.indexOf("app-" + s + "-v") === 0 && /^\d/.test(k.slice(s.length + 6)); })) { drops.push(k); return null; }
      var slug = slugFromAppCache(k);
      if (!slug) return null;
      var cur = currentAppCacheForSlug(slug);
      if (!cur || cur === k) return null;
      var pk = null;
      Object.keys(PAGES).forEach(function (key) {
        if (PAGES[key].cache === cur) pk = key;
      });
      if (!pk) return null;
      return holdsHeavy(pk).then(function (heavy) { return have(pk, heavy); }).then(function (ready) {
        if (ready) drops.push(k);
      });
    })).then(function () {
      return Promise.all(drops.map(function (k) { return caches.delete(k); }));
    });
  });
}

self.addEventListener("activate", function (e) {
  e.waitUntil(
    shellComplete().then(function (shellOk) {
      if (!shellOk) return null;
      return caches.keys().then(function (keys) {
        return Promise.all(keys.filter(function (k) {
          return KEEP.has(k) || k === HUB ? false : /^hub-shell-/.test(k);
        }).map(function (k) { return caches.delete(k); }));
      });
    }).then(function () { return dropSupersededAppCaches(); })
      .then(function () { return self.clients.claim(); })
  );
});

function segOf(url) {
  var parts = url.pathname.slice(BASE.length).split("/");
  var mode = parts.slice(0, 3).join("/");  // a mode under apps/<host>/ is its own page
  return PAGES[mode] ? mode : parts.slice(0, 2).join("/");
}

function cacheFor(url) {
  var seg = segOf(url);
  return PAGES[seg] ? PAGES[seg].cache : HUB;
}

function race(promise, ms) {
  if (!ms) return promise;
  return new Promise(function (resolve, reject) {
    var t = setTimeout(function () { reject(new Error("slow")); }, ms);
    promise.then(function (r) { clearTimeout(t); resolve(r); }, function (err) { clearTimeout(t); reject(err); });
  });
}

// The copy an earlier release saved for the same page ("app-<slug>-v..."). It is served only when the current cache has nothing and the
// network gives nothing, so an update whose page download failed does not take the page away offline.
function olderCopy(name, req) {
  if (!/^app-/.test(name)) return Promise.resolve(undefined);
  var prefix = name.replace(/-v[^-]+-[^-]+$/, "-v");
  return caches.keys().then(function (keys) {
    return keys.filter(function (k) { return k !== name && k.indexOf(prefix) === 0; }).reduce(function (found, k) {
      return found.then(function (hit) {
        return hit || caches.match(req, { cacheName: k, ignoreSearch: req.mode === "navigate" });
      });
    }, Promise.resolve(undefined));
  }).catch(function () { return undefined; });
}

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  var name = cacheFor(url), net = null;
  // "dir/", "dir/index.html" and "dir/?x" are one saved file.
  var path = url.pathname.slice(BASE.length).replace(/(^|\/)index\.html$/, "$1"), canonical = url.origin + BASE + path;
  var page = PAGES[segOf(url)], digest = (page ? page.digests : SHELL_DIGESTS)["./" + path];
  var navigation = req.mode === "navigate", ignore = { ignoreSearch: navigation };
  function go() { if (!net) net = fetch(req); return net; }  // one network request per fetch, shared by the cache path and the fallback below
  e.respondWith(caches.open(name).then(function (cache) {
    return cache.match(req, ignore).then(function (hit) { return hit || (digest ? cache.match(canonical, ignore) : undefined); })
      .catch(function () { return undefined; }).then(function (cached) {
      return race(go(), cached ? SLOW : 0).then(function (res) {
        if (res && res.ok) {
          // Stored only if it is the file this release was built from; other query-stamped requests (update checks) are not stored.
          if (digest && (!url.search || navigation)) {
            var copy = res.clone();
            e.waitUntil(asBuilt(copy, digest).then(function (same) { if (same) return cache.put(canonical, copy); }).catch(function () {}));
          }
          if (navigation) e.waitUntil(visited(url));
        }
        else if (cached) return cached;  // an error answer (404, 5xx, captive portal) never hides a saved copy
        else return olderCopy(name, req).then(function (old) { return old || res; });
        return res;
      }).catch(function () {
        if (cached) return cached;
        return olderCopy(name, req).then(function (old) { return old || lost(); });
      });
      function lost() {
        if (req.mode === "navigate") {
          if (url.pathname !== BASE && url.pathname !== BASE + "index.html") {
            var seg = url.pathname.slice(BASE.length).replace(/index\.html$/, "").replace(/\/+$/, "");
            if ((PAGES[seg] || SHELL.indexOf("./" + seg + "/") >= 0) && url.pathname !== BASE + seg + "/") return Response.redirect(BASE + seg + "/" + url.search, 302);  // a saved page reached at another form of its address
            return caches.match("./404.html", { cacheName: HUB }).then(function (nf) { return nf || Response.redirect(BASE, 302); });  // 404 forwards old addresses and links home
          }
          return caches.match("./index.html", { cacheName: HUB }).then(function (hub) { return hub || Response.error(); });
        }
        return Response.error();
      }
    });
  }).catch(function () { return go(); }));  // broken or evicted storage (caches.open or a lookup fails): use the network instead of failing every request
});

function tell(msg) {
  return self.clients.matchAll({ includeUncontrolled: true }).then(function (list) { list.forEach(function (c) { c.postMessage(msg); }); });
}

function requiredFiles(p) {
  return p.files || [p.start];
}

function cacheFiles(p, withHeavy) {
  var f = requiredFiles(p).slice();
  if (withHeavy && p.heavy) f = f.concat(p.heavy);
  return f;
}

// A page counts as saved when every required file is in its cache (heavy sidecars wait for a tap to save).
function have(key, withHeavy) {
  var p = PAGES[key];
  return caches.open(p.cache).then(function (c) {
    return Promise.all(cacheFiles(p, !!withHeavy).map(function (f) { return c.match(f); }));
  }).then(function (rs) { return rs.every(Boolean); });
}

var running = false, left = 0;  // left: pages this run still has to download; the hub shows "Saving" only while it is above 0
var queue = [], stop = false, full = false;  // full: the last run ran out of space
var asked = new Set();  // queued pages the person asked for: only these add heavy files that were not saved before
var active = null;  // the download in progress, so cancel and remove can stop it
var failed = new Set();  // pages whose last download failed, so the hub can say so and offer a retry
var finished = Promise.resolve();

function prefixOf(key) { return PAGES[key].cache.replace(/-v[^-]+-[^-]+$/, "-v"); }
function kindOf(key) { return key.split("/")[0]; }

function status() {
  var keys = Object.keys(PAGES).sort(), done = 0, bigPending = 0, bad = 0, missing = [], packs = {};
  return Promise.all(keys.map(function (k) {
    return have(k, true).then(function (ok) {
      var kind = kindOf(k), pack = packs[kind] || (packs[kind] = { kind: kind, total: 0, saved: 0, bytes: 0, need: 0 });
      pack.total++;
      pack.bytes += PAGES[k].bytes || 0;
      if (ok) { done++; pack.saved++; failed.delete(k); }
      else { missing.push(k); pack.need += PAGES[k].bytes || 0; if (PAGES[k].big) bigPending++; if (failed.has(k)) bad++; }
    });
  })).then(function () {
    return { type: "offline", done: done, total: keys.length, bigPending: bigPending, failed: bad, missing: missing.sort(), running: running && left > 0,
      quota: full, packs: Object.keys(packs).sort().map(function (k) { return packs[k]; }) };
  });
}

// Tell every open page the state; if the caches cannot be read, say so instead of staying silent.
function report() {
  return status().then(tell, function () { return tell({ type: "offline", error: true, running: running && left > 0 }); }).catch(function () {});
}

function dropOthers(key) {
  var prefix = prefixOf(key), cur = PAGES[key].cache;
  return caches.keys().then(function (names) {
    return Promise.all(names.filter(function (n) { return n !== cur && n.indexOf(prefix) === 0; }).map(function (n) { return caches.delete(n); }));
  });
}

// True when some release of this page has a heavy file saved, so an update must fetch it again.
function holdsHeavy(key) {
  var heavy = PAGES[key].heavy;
  if (!heavy || !heavy.length) return Promise.resolve(false);
  var prefix = prefixOf(key);
  return caches.keys().then(function (names) {
    return Promise.all(names.filter(function (n) { return n.indexOf(prefix) === 0; }).map(function (n) {
      return caches.open(n).then(function (c) { return Promise.all(heavy.map(function (u) { return c.match(u); })); });
    }));
  }).then(function (found) { return found.some(function (rs) { return rs.some(Boolean); }); });
}

function saveOne(key, explicit) {
  var p = PAGES[key], run = active = { key: key, stop: new AbortController() };
  return (explicit ? Promise.resolve(true) : holdsHeavy(key)).then(function (heavy) {
    return have(key, heavy).then(function (ok) {
      if (ok) return;
      return fill(p.cache, cacheFiles(p, heavy), p.digests, run.stop.signal).then(function () { failed.delete(key); return dropOthers(key); }, function (err) {
        if (run.stop.signal.aborted) return;  // cancelled or removed: not a failure
        failed.add(key);  // one failure never blocks the rest, but it is recorded
        if (err && err.name === "QuotaExceededError") { full = true; queue = []; }
      });
    });
  });
}

// Add pages to the run in progress, or start one. Resolves when the run ends.
function save(keys, explicit) {
  stop = false;
  keys.forEach(function (k) {
    if (!PAGES[k]) return;
    if (explicit) asked.add(k);
    if (queue.indexOf(k) < 0) queue.push(k);
  });
  if (running) { left = queue.length + 1; return finished; }
  running = true; full = false; left = queue.length;
  function step() {
    if (stop || !queue.length) return Promise.resolve();
    var key = queue.shift();
    left = queue.length + 1;
    return saveOne(key, asked.delete(key)).then(function () { left = queue.length; return report(); }).then(step);
  }
  finished = report().then(step).then(end, end);
  return finished;
  function end() { running = false; left = 0; queue = []; stop = false; active = null; asked.clear(); return report(); }
}

// Pages an earlier release had saved (or a first visit left partly saved) are completed; nothing else downloads by itself.
function refresh() {
  return caches.keys().then(function (names) {
    return Promise.all(Object.keys(PAGES).map(function (k) {
      var prefix = prefixOf(k);
      return Promise.all(names.filter(function (n) { return n.indexOf(prefix) === 0; }).map(function (n) {
        return caches.open(n).then(function (c) { return c.keys(); }).then(function (entries) { return entries.length; });
      })).then(function (counts) { return counts.some(Boolean) ? k : null; });
    }));
  }).then(function (keys) {
    keys = keys.filter(Boolean);
    return keys.length ? save(keys) : report();
  });
}

// Drop the saved copies of some pages, every release of them. Records in storage and databases are never touched.
function remove(keys) {
  queue = queue.filter(function (k) { return keys.indexOf(k) < 0; });
  keys.forEach(function (k) { asked.delete(k); });
  if (active && keys.indexOf(active.key) >= 0) active.stop.abort();
  return caches.keys().then(function (names) {
    var prefixes = keys.map(prefixOf);
    return Promise.all(names.filter(function (n) {
      return prefixes.some(function (p) { return n.indexOf(p) === 0; });
    }).map(function (n) { return caches.delete(n); }));
  }).then(function () { full = false; keys.forEach(function (k) { failed.delete(k); }); return report(); });
}

function visited(url) {
  var key = segOf(url), p = PAGES[key];
  return p && p.files && !p.big ? save([key]) : Promise.resolve();
}

function chosen(d) {
  return Object.keys(PAGES).filter(function (k) { return d.all || (d.kind && kindOf(k) === d.kind) || (d.keys && d.keys.indexOf(k) >= 0); });
}

// Page caches left by earlier releases: what they are and which cache replaced them (null: the page has no current one). Read only.
function legacyCaches() {
  return caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return /^app-/.test(k) && !KEEP.has(k); }).map(function (k) {
      return caches.open(k).then(function (c) { return c.keys(); }).then(function (entries) {
        return { name: k, current: currentAppCacheForSlug(slugFromAppCache(k)), entries: entries.length };
      });
    }));
  }).then(function (rows) { return tell({ type: "legacy-caches", caches: rows }); });
}

self.addEventListener("message", function (e) {
  var d = e.data || {};
  if (d.type === "precache") e.waitUntil(d.big ? save(Object.keys(PAGES), true) : refresh());  // big: an older hub page's tap for everything
  else if (d.type === "save" && d.visit) {  // a page on its first visit: it loaded before this worker could see it
    var key = e.source && segOf(new URL(e.source.url));
    if (PAGES[key] && !PAGES[key].big) e.waitUntil(save([key]));
  }
  else if (d.type === "save") e.waitUntil(save(chosen(d), true));
  else if (d.type === "remove") e.waitUntil(remove(chosen(d)));
  else if (d.type === "cancel") { stop = true; queue = []; asked.clear(); if (active) active.stop.abort(); e.waitUntil(report()); }
  else if (d.type === "status") e.waitUntil(report());
  else if (d.type === "activate-now") self.skipWaiting();
  else if (d.type === "legacy-caches") e.waitUntil(legacyCaches());
});
