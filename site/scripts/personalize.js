/* Omnevum personalization. Applies Look from hub prefs or OS system setting; theme is always Precision slab.
   Loaded at the end of the page head so nothing flashes. Safe when storage is blocked: toggles in memory cleanly.
   Stored in localStorage "hub.prefs.v1" as {schemaVersion, look, theme:"precision-slab", hue:null, size:null}. */
(function () {
  "use strict";
  var K = "hub.prefs.v1";
  var THEME = "precision-slab";
  var d = document.documentElement;
  var ACTIVE = ["paper", "charcoal"];
  var VALID = { paper: 1, charcoal: 1, black: 1, ink: 1 };
  var LEGACY_LOOK = { light: "paper", dark: "charcoal", oled: "black" };
  var memLook = null;
  var CATALOG = [
    ["precision-slab", "Precision slab", "Flat extruded panels, instrument labels, compact chrome"]
  ];
  function sys() {
    try {
      return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "charcoal" : "paper";
    } catch (e) {
      return "paper";
    }
  }
  function norm(v) {
    if (typeof v !== "string") return null;
    v = LEGACY_LOOK[v] || v;
    return VALID[v] ? v : null;
  }
  try {
    var set = Storage.prototype.setItem;
    Storage.prototype.setItem = function (k, v) {
      if (k === K && this === window.localStorage) {
        try {
          var o = JSON.parse(v);
          if (o && typeof o === "object" && !Array.isArray(o)) {
            var p = JSON.parse(this.getItem(K) || "null");
            if (!p || typeof p !== "object" || Array.isArray(p)) p = {};
            if (o.look === null || o.look === "auto") {
              delete o.look;
            } else {
              var look = o.look === undefined ? p.look : o.look;
              var n = norm(look);
              if (n) o.look = n;
            }
            o.theme = THEME;
            o.hue = null;
            o.size = null;
            v = JSON.stringify(o);
          }
        } catch (e) {}
      }
      return set.call(this, k, v);
    };
  } catch (e) {}
  function read() {
    try {
      var o = JSON.parse(localStorage.getItem(K) || "null");
      return o && typeof o === "object" && !Array.isArray(o) ? o : {};
    } catch (e) {
      return {};
    }
  }
  function resolved() {
    return memLook || norm(read().look) || sys();
  }
  function syncButtons(active) {
    var dark = active === "charcoal" || active === "black";
    var nextLabel = dark ? "Look: switch to Light" : "Look: switch to Dark";
    var nextTitle = dark ? "Switch to Light look" : "Switch to Dark look";
    var btns = document.querySelectorAll("button#look, [data-omn-look-toggle]");
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      b.setAttribute("aria-pressed", dark ? "true" : "false");
      b.setAttribute("aria-label", nextLabel);
      b.setAttribute("title", nextTitle);
      if (b.closest(BAR) && b.getAttribute("data-omn-cap") !== "Look") b.setAttribute("data-omn-cap", "Look");
    }
  }
  function apply() {
    var lk = resolved();
    d.style.removeProperty("--hue");
    d.style.removeProperty("font-size");
    if (d.getAttribute("data-look") !== lk) d.setAttribute("data-look", lk);
    d.setAttribute("data-omn-theme", THEME);
    var cs = document.querySelector('meta[name="color-scheme"]');
    if (cs) cs.content = lk === "charcoal" || lk === "black" ? "dark" : "light";
    syncButtons(lk);
  }
  function saveLook(v) {
    if (v === null || v === "auto") {
      memLook = null;
      var ok0 = false;
      try {
        var raw0 = localStorage.getItem(K), p0 = raw0 !== null ? JSON.parse(raw0) : {};
        if (p0 && typeof p0 === "object" && !Array.isArray(p0) && !(typeof p0.schemaVersion === "number" && p0.schemaVersion > 1)) {
          if (!Number.isInteger(p0.schemaVersion) || p0.schemaVersion < 1) p0.schemaVersion = 1;
          p0.look = null; p0.theme = THEME; p0.hue = null; p0.size = null;
          localStorage.setItem(K, JSON.stringify(p0)); ok0 = true;
        }
      } catch (e) {}
      apply();
      return ok0;
    }
    var lk = norm(v);
    if (!lk) return false;
    memLook = lk;
    var ok = false;
    try {
      var raw = localStorage.getItem(K);
      var p = {};
      if (raw !== null) {
        p = JSON.parse(raw);
        if (!p || typeof p !== "object" || Array.isArray(p) || (typeof p.schemaVersion === "number" && p.schemaVersion > 1)) {
          apply();
          return false;
        }
      }
      if (!Number.isInteger(p.schemaVersion) || p.schemaVersion < 1) p.schemaVersion = 1;
      p.look = lk;
      p.theme = THEME;
      p.hue = null;
      p.size = null;
      localStorage.setItem(K, JSON.stringify(p));
      memLook = null;
      ok = true;
    } catch (e) {
      ok = false;
    }
    apply();
    return ok;
  }
  function toggleLook() {
    var cur = d.getAttribute("data-look") || resolved();
    var next = cur === "charcoal" || cur === "black" ? "paper" : "charcoal";
    saveLook(next);
    return next;
  }
  function bindButton(btn) {
    if (!btn || btn.getAttribute("data-omn-look-bound") === "1") return;
    btn.setAttribute("data-omn-look-bound", "1");
    btn.addEventListener("click", function () { toggleLook(); });
    syncButtons(resolved());
  }
  apply();
  window.addEventListener("storage", function (e) {
    if (e.key === K || e.key === null) {
      memLook = null;
      apply();
    }
  });
  try {
    var mq = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)");
    if (mq && mq.addEventListener) {
      mq.addEventListener("change", function () {
        if (!memLook && !norm(read().look)) apply();
      });
    }
  } catch (e) {}
  /* Header: one-word button captions, titles that break only between words, and a stacked title when the row is too
     crowded, so every app keeps its header buttons on one row */
  var BAR = "header, .ph, .top, .omni-bar, .omn-bar, .strip, .topbar, .lfa-bar";
  var TITLE = ":scope > :is(h1, .ttl, .brand, .title, .omni-title, .omn-name)";
  var WORD = { retirement: "Plan", copies: "Export" };
  function headerButton(b) {
    return b.classList && b.classList.contains("ib") && !b.classList.contains("sm") && b.id !== "back-to-hub" && b.closest(BAR);
  }
  function caption(b) {
    var sel = b.querySelector(":scope > select");
    var n = b.getAttribute("aria-label") || b.getAttribute("title") || (sel && (sel.getAttribute("aria-label") || "Look")) || "";
    var w = n.split(/[:(]/)[0].trim().split(/\s+/)[0] || "";
    w = WORD[w.toLowerCase()] || w;
    if (w && b.getAttribute("data-omn-cap") !== w) b.setAttribute("data-omn-cap", w);
  }
  function softBreaks(t) {
    var it = document.createTreeWalker(t, NodeFilter.SHOW_TEXT), n, ns = [];
    while ((n = it.nextNode())) if (/[a-z][A-Z]/.test(n.nodeValue)) ns.push(n);
    ns.forEach(function (n) {
      var parts = n.nodeValue.replace(/([a-z])([A-Z])/g, "$1\u0001$2").split("\u0001"), f = document.createDocumentFragment();
      parts.forEach(function (p, i) { if (i) f.appendChild(document.createElement("wbr")); f.appendChild(document.createTextNode(p)); });
      n.parentNode.replaceChild(f, n);
    });
  }
  function bars() {
    return Array.prototype.filter.call(document.querySelectorAll(BAR), function (h) { return h.querySelector(":scope > #back-to-hub, :scope > .ib"); });
  }
  function title(h) {
    var t = h.querySelector(TITLE);
    if (t) return t;
    for (var i = 0; i < h.children.length; i++) {
      var c = h.children[i];
      if (c.id === "back-to-hub" || c.classList.contains("ib") || c.classList.contains("appic") || c.tagName.toLowerCase() === "svg") continue;
      if (c.offsetParent && c.textContent.trim()) return c;
    }
    return null;
  }
  function fit() {
    bars().forEach(function (h) {
      var t = title(h);
      if (!t) return;
      h.removeAttribute("data-omn-stack");
      if (t.clientWidth < 72 || t.scrollWidth > t.clientWidth + 1) h.setAttribute("data-omn-stack", "");
    });
  }
  function captions() {
    var bs = document.querySelectorAll(".ib");
    for (var i = 0; i < bs.length; i++) if (headerButton(bs[i])) caption(bs[i]);
  }
  function watch() {
    apply();
    captions();
    bars().forEach(function (h) { var t = title(h); if (t) { t.setAttribute("data-omn-title", ""); try { softBreaks(t); } catch (e) {} } });
    fit();
    var q = 0;
    function later() { if (!q) q = requestAnimationFrame(function () { q = 0; fit(); }); }
    window.addEventListener("resize", later);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(later);
    try {
      new MutationObserver(function (ms) {
        for (var i = 0; i < ms.length; i++) {
          if (ms[i].type === "attributes") { if (headerButton(ms[i].target)) caption(ms[i].target); }
          else if (ms[i].addedNodes.length) { captions(); return; }
        }
      }).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ["aria-label", "title"] });
    } catch (e) {}
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", watch);
  else watch();
  window.omnevumApply = apply;
  window.OmnevumLook = {
    looks: ACTIVE,
    sys: sys,
    resolve: resolved,
    get: function () { return norm(read().look); },
    set: saveLook,
    toggle: toggleLook,
    label: function (lk) { return lk === "charcoal" || lk === "black" ? "Dark" : "Light"; },
    bind: bindButton
  };
  window.OmnevumThemeCatalog = CATALOG;
  window.OmnevumThemes = { "precision-slab": 1 };
})();
