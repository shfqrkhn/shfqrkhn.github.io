"use strict";
/* Omnevum worker. One scope (/) for the hub and every page. Generated from sw.template.js by build.py: edit the template, not sw.js.
   Offline first, fresh when it can be:
   - install caches only the hub shell (fast; never blocked by a big file) and does not call skipWaiting (takes over on cold launch, or when the hub posts activate-now after Reload)
   - the hub then asks for every page in the background ("precache"), one page at a time, so one failure never blocks the rest; failures are reported, and a tap retries them
   - pages over 5 MB wait for the owner's tap (mobile data), everything else downloads by itself
   - every page has its own cache (app-<slug>-v<version>-<hash>), so an update replaces only that page; the shell cache is named by a release hash of its content
   - a cache is filled all or nothing, and a page counts as saved only when all of its files are stored
   - requests try the network first, but fall back to the saved copy after 3.5 s (slow networks), and straight away when offline
   - updates: hub toast + optional Reload (activate-now); apps toast only; install never auto skipWaiting */
const HUB = "hub-shell-v@@VERSION@@";
const SHELL = @@SHELL@@;
const PAGES = @@PAGES@@;
const KEEP = new Set([HUB].concat(Object.keys(PAGES).map(function (k) { return PAGES[k].cache; })));
const BASE = new URL("./", self.location.href).pathname;
const SLOW = 3500;

// Fill a cache from the network, never from the browser HTTP cache (Pages sends max-age=600), so a new version never stores old bytes.
// Transactional: every file is downloaded first; only then is anything stored, and if a store fails the cache is deleted, so a cache is either
// complete or absent. Each cache name is unique to its content (pages by version and hash, the shell by a release hash), so deleting one never
// touches a cache another worker is using.
function validCacheResponse(res) {
  return !!res && res.ok && (res.type === "basic" || res.type === "cors");
}

function fill(name, urls) {
  return Promise.all(urls.map(function (u) {
    return fetch(new Request(u, { cache: "reload" })).then(function (res) {
      if (!validCacheResponse(res)) throw new Error(u);
      return res.clone().arrayBuffer().then(function (buf) {
        if (!buf || buf.byteLength === 0) throw new Error(u);
        return res;
      });
    });
  })).then(function (rs) {
    return caches.open(name).then(function (c) {
      return Promise.all(rs.map(function (res, i) {
        if (!validCacheResponse(res)) throw new Error(urls[i]);
        return c.put(urls[i], res);
      }));
    }).catch(function (err) {
      return caches.delete(name).then(function () { throw err; }, function () { throw err; });
    });
  });
}

self.addEventListener("install", function (e) {
  e.waitUntil(fill(HUB, SHELL).then(function () {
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
      var slug = slugFromAppCache(k);
      if (!slug) return null;
      var cur = currentAppCacheForSlug(slug);
      if (!cur || cur === k) return null;
      var pk = null;
      Object.keys(PAGES).forEach(function (key) {
        if (PAGES[key].cache === cur) pk = key;
      });
      if (!pk) return null;
      return have(pk, true).then(function (ready) {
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

function cacheFor(url) {
  var seg = url.pathname.slice(BASE.length).split("/").slice(0, 2).join("/");
  return PAGES[seg] ? PAGES[seg].cache : HUB;
}

function race(promise, ms) {
  if (!ms) return promise;
  return new Promise(function (resolve, reject) {
    var t = setTimeout(function () { reject(new Error("slow")); }, ms);
    promise.then(function (r) { clearTimeout(t); resolve(r); }, function (err) { clearTimeout(t); reject(err); });
  });
}

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  var name = cacheFor(url), net = null;
  function go() { if (!net) net = fetch(req); return net; }  // one network request per fetch, shared by the cache path and the fallback below
  e.respondWith(caches.open(name).then(function (cache) {
    return cache.match(req, { ignoreSearch: req.mode === "navigate" }).catch(function () { return undefined; }).then(function (cached) {
      return race(go(), cached ? SLOW : 0).then(function (res) {
        if (res && res.ok) {
          if (!url.search) e.waitUntil(cache.put(req, res.clone()).catch(function () {}));
          else if (req.mode === "navigate") e.waitUntil(cache.put(url.origin + url.pathname, res.clone()).catch(function () {}));  // one entry per address: ?utm=1, ?utm=2 ... share it (navigations match with ignoreSearch), so the cache cannot grow without bound
        }  // other query-stamped requests (update checks) are not stored
        else if (cached) return cached;  // an error answer (404, 5xx, captive portal) never hides a saved copy
        return res;
      }).catch(function () {
        if (cached) return cached;
        if (req.mode === "navigate") {
          if (url.pathname !== BASE && url.pathname !== BASE + "index.html") {
            var seg = url.pathname.slice(BASE.length).replace(/index\.html$/, "").replace(/\/+$/, "");
            if ((PAGES[seg] || SHELL.indexOf("./" + seg + "/") >= 0) && url.pathname !== BASE + seg + "/") return Response.redirect(BASE + seg + "/" + url.search, 302);  // a saved page reached at another form of its address
            return caches.match("./404.html", { cacheName: HUB }).then(function (nf) { return nf || Response.redirect(BASE, 302); });  // 404 forwards old addresses and links home
          }
          return caches.match("./index.html", { cacheName: HUB }).then(function (hub) { return hub || Response.error(); });
        }
        return Response.error();
      });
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

var running = false, again = false, left = 0;  // left: pages this run still has to download; the hub shows "Saving" only while it is above 0
var failed = new Set();  // pages whose last download failed, so the hub can say so and offer a retry

function status() {
  var keys = Object.keys(PAGES), done = 0, bigPending = 0, bad = 0, missing = [];
  return Promise.all(keys.map(function (k) {
    return have(k).then(function (ok) { if (ok) { done++; failed.delete(k); } else { missing.push(k); if (PAGES[k].big) bigPending++; if (failed.has(k)) bad++; } });
  })).then(function () { return { type: "offline", done: done, total: keys.length, bigPending: bigPending, failed: bad, missing: missing.sort(), running: running && left > 0 }; });
}

// Tell every open page the state; if the caches cannot be read, say so instead of staying silent.
function report() {
  return status().then(tell, function () { return tell({ type: "offline", error: true, running: running && left > 0 }); }).catch(function () {});
}

function precache(withBig) {
  if (running) { if (withBig) again = true; return Promise.resolve(); }  // remember a later "include large pages" request instead of dropping it
  running = true; left = 0;
  var keys = Object.keys(PAGES);
  return Promise.all(keys.map(function (k) {
    if (PAGES[k].big && !withBig) return null;
    return have(k, withBig).then(function (ok) { return ok ? null : k; });
  })).then(function (todo) {
    todo = todo.filter(Boolean);
    left = todo.length;
    return (left ? report() : Promise.resolve()).then(function () {
      return todo.reduce(function (chain, k) {
        return chain.then(function () {
          var p = PAGES[k];
          return fill(p.cache, cacheFiles(p, withBig))
            .then(function () {
              failed.delete(k);
              var slug = slugFromAppCache(p.cache);
              if (!slug) return;
              return caches.keys().then(function (keys) {
                var cur = p.cache;
                return Promise.all(keys.filter(function (n) {
                  return /^app-/.test(n) && n !== cur && slugFromAppCache(n) === slug;
                }).map(function (n) { return caches.delete(n); }));
              });
            }, function () { failed.add(k); })  // one failure never blocks the rest, but it is recorded
            .then(function () { left--; return report(); });
        });
      }, Promise.resolve());
    });
  }).then(function () {
    running = false; left = 0;
    var next = again; again = false;
    return report().then(function () { return next ? precache(true) : undefined; });
  }, function () { running = false; left = 0; again = false; return report(); });
}

self.addEventListener("message", function (e) {
  var d = e.data || {};
  if (d.type === "precache") e.waitUntil(precache(!!d.big));
  else if (d.type === "status") e.waitUntil(report());
  else if (d.type === "activate-now") self.skipWaiting();
});
