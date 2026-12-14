/* Omnevum personalization. Applies Look from hub prefs; theme is always Precision slab.
   Loaded at the end of the page head so nothing flashes. Safe when storage is blocked: the page keeps its own look.
   Stored in localStorage "hub.prefs.v1" as {schemaVersion, look, theme:"precision-slab", hue:null, size:null}.
   A page that saves its own look merges look only; theme stays Precision slab. */
(function () {
  "use strict";
  var K = "hub.prefs.v1";
  var THEME = "precision-slab";
  var d = document.documentElement;
  var LOOKS = { auto: 1, paper: 1, charcoal: 1, black: 1 };
  var CATALOG = [
    ["precision-slab", "Precision slab", "Flat extruded panels, instrument labels, compact chrome"]
  ];
  try {
    var set = Storage.prototype.setItem;
    Storage.prototype.setItem = function (k, v) {
      if (k === K && this === window.localStorage) {
        try {
          var o = JSON.parse(v);
          var p = JSON.parse(this.getItem(K) || "null") || {};
          if (o.look === undefined && p.look !== undefined) o.look = p.look;
          o.theme = THEME;
          o.hue = null;
          o.size = null;
          v = JSON.stringify(o);
        } catch (e) {}
      }
      return set.call(this, k, v);
    };
  } catch (e) {}
  function read() {
    try {
      return JSON.parse(localStorage.getItem(K) || "null") || {};
    } catch (e) {
      return {};
    }
  }
  function apply() {
    var p = read();
    d.style.removeProperty("--hue");
    d.style.removeProperty("font-size");
    if (LOOKS[p.look]) d.setAttribute("data-look", p.look);
    d.setAttribute("data-omn-theme", THEME);
  }
  apply();
  window.addEventListener("storage", function (e) {
    if (e.key === K || e.key === null) apply();
  });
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
  window.OmnevumThemeCatalog = CATALOG;
  window.OmnevumThemes = { "precision-slab": 1 };
})();
