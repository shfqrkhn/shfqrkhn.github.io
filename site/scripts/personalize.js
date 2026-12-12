/* Omnevum personalization. Applies look, visual theme, accent hue, and text size from hub prefs.
   Loaded at the end of the page head so nothing flashes. Safe when storage is blocked: the page keeps its own look.
   Stored in localStorage "hub.prefs.v1" as {schemaVersion, look, theme, hue (0-359 or null), size (90, 115, 130 or null)}.
   A page that saves its own look keeps hue, size, and theme, because writes to that key are merged. */
(function () {
  "use strict";
  var K = "hub.prefs.v1";
  var d = document.documentElement;
  var h0 = d.style.getPropertyValue("--hue");
  var f0 = d.style.fontSize;
  var LOOKS = { auto: 1, paper: 1, charcoal: 1, black: 1 };
  /* Single catalog: id, label, blurb. Hub Settings mounts from this; apply() validates ids only. */
  var CATALOG = [
    ["precision-slab", "Precision slab", "Flat extruded panels, instrument labels, compact chrome"],
    ["kit-evolution", "Kit evolution", "Current Omnevum language, tightened"],
    ["isometric", "Isometric", "Extruded square slabs"],
    ["flat-square", "Flat square", "Hard modular grid"],
    ["hybrid", "Hybrid", "Isometric hub, softer apps"],
    ["atelier", "Atelier", "Handmade paper craft"],
    ["instrument", "Instrument", "Precision panel readouts"],
    ["personalities", "Personalities", "Per-app accent character"],
    ["quiet-type", "Quiet type", "Typographic modernism"],
    ["desktop-spread", "Desktop spread", "Wide desk gutters"],
    ["soft-night", "Soft night", "Calm dark chrome"],
    ["compact-chrome", "Compact chrome", "Dense header tools"],
    ["playful-util", "Playful util", "Quiet joy, still sharp"]
  ];
  var THEMES = {};
  CATALOG.forEach(function (t) {
    THEMES[t[0]] = 1;
  });
  try {
    var set = Storage.prototype.setItem;
    Storage.prototype.setItem = function (k, v) {
      if (k === K && this === window.localStorage) {
        try {
          var o = JSON.parse(v);
          var p = JSON.parse(this.getItem(K) || "null") || {};
          ["hue", "size", "look", "theme"].forEach(function (f) {
            if (o[f] === undefined && p[f] !== undefined) o[f] = p[f];
          });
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
    if (Number.isInteger(p.hue) && p.hue >= 0 && p.hue < 360) d.style.setProperty("--hue", String(p.hue));
    else if (h0) d.style.setProperty("--hue", h0);
    else d.style.removeProperty("--hue");
    if ([90, 115, 130].indexOf(p.size) >= 0) d.style.fontSize = p.size + "%";
    else if (f0) d.style.fontSize = f0;
    else d.style.removeProperty("font-size");
    if (LOOKS[p.look]) d.setAttribute("data-look", p.look);
    if (THEMES[p.theme]) d.setAttribute("data-omn-theme", p.theme);
    else if (!d.getAttribute("data-omn-theme")) d.setAttribute("data-omn-theme", "precision-slab");
  }
  apply();
  window.addEventListener("storage", function (e) {
    if (e.key === K || e.key === null) apply();
  });
  window.omnevumApply = apply;
  window.OmnevumThemeCatalog = CATALOG;
  window.OmnevumThemes = THEMES;
})();
