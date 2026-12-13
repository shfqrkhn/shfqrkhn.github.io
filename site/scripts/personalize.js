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
  window.omnevumApply = apply;
  window.OmnevumThemeCatalog = CATALOG;
  window.OmnevumThemes = { "precision-slab": 1 };
})();
