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
  /* Legible Llama: the easier-reading choice made on the hub ("easy": true in hub.prefs.v1). A constructed
     stylesheet needs no CSP allowance. The font is used where the page or the device already has it. */
  var EASY = "html[data-easy]{font-size:118.75%!important}" +
    "html[data-easy] body{font-family:'Atkinson Hyperlegible Next','Atkinson Hyperlegible',Verdana,Tahoma,sans-serif!important;" +
    "line-height:1.7!important;letter-spacing:.02em;word-spacing:.08em;overflow-wrap:break-word}" +
    "html[data-easy] :is(p,li,dd,dt,td,th,label,summary,button,input,select,textarea){font-family:inherit!important;line-height:1.6!important}" +
    "html[data-easy] button.ib[data-omn-cap]{font-family:system-ui,sans-serif!important;letter-spacing:0;word-spacing:0;width:auto!important;max-width:none!important}";
  var easySheet = null;
  function easy() {
    var on = read().easy === true;
    if (on) d.setAttribute("data-easy", "");
    else d.removeAttribute("data-easy");
    try {
      if (on && !easySheet) {
        easySheet = new CSSStyleSheet();
        easySheet.replaceSync(EASY);
        document.adoptedStyleSheets = document.adoptedStyleSheets.concat(easySheet);
      }
    } catch (e) {}
  }
  function apply() {
    var lk = resolved();
    easy();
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
  var SVGNS = "http://www.w3.org/2000/svg";
  var HELP_ICON = ["M3 12a9 9 0 1 0 18 0a9 9 0 0 0 -18 0", "M12 16v.01", "M12 13a2 2 0 0 0 .914 -3.782a1.98 1.98 0 0 0 -2.414 .483"];
  var MENU_ICON = ["M4 6l16 0", "M4 12l16 0", "M4 18l16 0"];
  function icon(paths) {
    var s = document.createElementNS(SVGNS, "svg");
    s.setAttribute("class", "tb");
    s.setAttribute("viewBox", "0 0 24 24");
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("focusable", "false");
    paths.forEach(function (d) {
      var p = document.createElementNS(SVGNS, "path");
      p.setAttribute("d", d);
      s.appendChild(p);
    });
    return s;
  }
  /* The bar's name is the short brand word ("FlexxFiles"); the rest of the title ("Workout Log") stays in the heading
     for screen readers and wide screens, and the theme hides it on phones so the title never wraps to 3 or 4 lines */
  function shorten(t) {
    if (t.querySelector(".omn-desc")) return;
    var it = document.createTreeWalker(t, NodeFilter.SHOW_TEXT), n, m;
    while ((n = it.nextNode())) {
      if (!n.nodeValue.trim()) continue;
      m = /^(\s*\S*[a-z][A-Z]\S*)(\s+\S[\s\S]*)$/.exec(n.nodeValue);
      if (m) {
        var d = document.createElement("span");
        d.className = "omn-desc";
        d.textContent = m[2];
        n.nodeValue = m[1];
        n.parentNode.insertBefore(d, n.nextSibling);
      }
      return;
    }
  }
  function label(e) {
    return (e.getAttribute("aria-label") || e.getAttribute("title") || e.textContent || "").trim();
  }
  function isHelp(e) { return /^help$/i.test(label(e)) || e.getAttribute("href") === "#help"; }
  function isLook(e) { return e.id === "look" || /^look\b/i.test(label(e)); }
  function controls(h) {
    return Array.prototype.filter.call(h.children, function (c) {
      if (c.id === "back-to-hub") return true;
      if (c.matches(TITLE.replace(":scope > ", "")) || c.hasAttribute("data-omn-title")) return false;
      return c.classList.contains("ib") || /^(a|button|select)$/i.test(c.tagName) && c.getBoundingClientRect().width > 0;
    });
  }
  /* One order in every app: Home, the page's own controls, Help, Look. The course readers' text Help link and Menu
     button take the same square slab as every other header button. Moving nodes keeps their listeners. */
  function normalize(h) {
    var help = h.querySelector(":scope > a.help[href='#help']:not(.ib)");
    if (help) {
      var name = (help.textContent || "").trim() || "Help";
      help.classList.remove("back");
      help.classList.add("ib");
      help.setAttribute("aria-label", name);
      help.setAttribute("title", name);
      help.textContent = "";
      help.appendChild(icon(HELP_ICON));
    }
    var menu = h.querySelector(":scope > #menu:not(.ib)");
    if (menu) {
      menu.classList.add("ib");
      menu.setAttribute("title", "Menu");
      menu.insertBefore(icon(MENU_ICON), menu.firstChild);
    }
    var all = controls(h), hp = all.filter(isHelp)[0], lk = all.filter(isLook)[0];
    if (!hp && !lk) return;
    var rest = all.filter(function (c) { return c !== hp && c !== lk; }), at = all.indexOf(lk), ok = true;
    if (lk && (at !== all.length - 1 || (hp && all.indexOf(hp) !== at - 1))) ok = false;
    if (hp && !lk && all.indexOf(hp) !== all.length - 1) ok = false;
    if (ok) return;
    var anchor = rest[rest.length - 1];
    if (!anchor) return;
    if (hp) { anchor.insertAdjacentElement("afterend", hp); anchor = hp; }
    if (lk) anchor.insertAdjacentElement("afterend", lk);
  }
  /* True when every header control sits on the Home row (a phone must never show a second row of buttons) */
  function oneRow(h) {
    var tops = controls(h).map(function (c) { return c.getBoundingClientRect(); }).filter(function (r) { return r.width > 0; }).map(function (r) { return r.top; });
    return !tops.length || Math.max.apply(null, tops) - Math.min.apply(null, tops) < 8;
  }
  /* Fit, in this order: title beside the buttons; title on its own row above them (data-omn-stack); slabs squeezed
     to 44 px (data-omn-tight) when even that leaves the buttons on two rows. The buttons never leave their row. */
  function fit() {
    bars().forEach(function (h) {
      var t = title(h);
      h.removeAttribute("data-omn-stack");
      h.removeAttribute("data-omn-tight");
      if (!oneRow(h) || (t && (t.clientWidth < 48 || t.scrollWidth > t.clientWidth + 1))) h.setAttribute("data-omn-stack", "");
      if (!oneRow(h)) h.setAttribute("data-omn-tight", "");
    });
  }
  function captions() {
    var bs = document.querySelectorAll(".ib");
    for (var i = 0; i < bs.length; i++) if (headerButton(bs[i])) caption(bs[i]);
  }
  function tidy() {
    captions();
    bars().forEach(function (h) {
      var app = d.getAttribute("data-omnevum-app") !== "hub";
      if (app) normalize(h);
      var t = title(h);
      if (t) { t.setAttribute("data-omn-title", ""); if (app) shorten(t); else { try { softBreaks(t); } catch (e) {} } }
    });
    captions();
  }
  function watch() {
    apply();
    tidy();
    fit();
    var q = 0;
    function later() { if (!q) q = requestAnimationFrame(function () { q = 0; tidy(); fit(); }); }
    window.addEventListener("resize", later);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(later);
    try {
      new MutationObserver(function (ms) {
        for (var i = 0; i < ms.length; i++) {
          if (ms[i].type === "attributes") { if (headerButton(ms[i].target)) caption(ms[i].target); }
          else if (ms[i].addedNodes.length || ms[i].type === "characterData") {
            var at = ms[i].target.nodeType === 1 ? ms[i].target : ms[i].target.parentElement;
            if (at && at.closest(BAR)) { later(); return; }
            for (var j = 0; j < ms[i].addedNodes.length; j++) {
              var an = ms[i].addedNodes[j];
              if (an.nodeType === 1 && (an.matches(BAR) || an.querySelector(BAR))) { later(); return; }
            }
          }
        }
      }).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["aria-label", "title"] });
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
