/* OmnevumResume: restore where the user left off. One local key per app, schema 1.
   attach(id) saves scroll position (debounced + on pagehide) and restores it after load.
   Storage failures are silent no-ops: resume is a courtesy, never a gate. */
(function () {
  "use strict";
  var PREFIX = "omn.resume.";
  function read(id) {
    try {
      var s = JSON.parse(localStorage.getItem(PREFIX + id + ".v1") || "null");
      if (!s || s.schemaVersion !== 1 || typeof s.y !== "number" || !(s.y >= 0)) return null;
      return s;
    } catch (e) { return null; }
  }
  function save(id) {
    try {
      localStorage.setItem(PREFIX + id + ".v1", JSON.stringify({ schemaVersion: 1, y: Math.round(window.scrollY || 0), at: new Date().toISOString() }));
    } catch (e) { /* private mode, quota: resume is optional */ }
  }
  window.OmnevumResume = {
    attach: function (id) {
      if (!id || typeof id !== "string") return false;
      var t = null;
      function queue() { clearTimeout(t); t = setTimeout(function () { save(id); }, 250); }
      window.addEventListener("scroll", queue, { passive: true });
      window.addEventListener("pagehide", function () { save(id); });
      function restore() {
        var s = read(id);
        if (s && s.y > 0 && Math.abs((window.scrollY || 0) - s.y) > 4) window.scrollTo(0, s.y);
      }
      if (document.readyState === "complete") requestAnimationFrame(restore);
      else window.addEventListener("load", function () { requestAnimationFrame(restore); });
      return true;
    }
  };
})();
