/* Omnevum look bootstrap: hub.prefs.v1 + optional legacy *.look key, before paint.
   Build replaces @@LOOK_LEGACY@@ with the app's legacy storage key (or empty).
   data-look always updates synchronously so toggles work when storage is blocked and
   when View Transition callbacks are deferred; wipe still runs when the API cooperates.
   omnLook.last is true after a successful set()/clear that stuck in storage (LevelLore UX).
   Optional html[data-omn-look-chrome]:
     bs — also set data-bs-theme light/dark (MusingMug / Bootstrap)
     aa — data-theme light/dark + data-kit look token (AuctionAcademy game chrome)
   Optional window.__omnLookAfterPaint(look) runs after each paint (URL sync, events). */
(function () {
  var K = "@@LOOK_LEGACY@@";
  var H = "hub.prefs.v1";
  var r = document.documentElement;
  var mem = null;
  var last = true;
  var mq = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null;
  function sys() {
    return mq && mq.matches ? "charcoal" : "paper";
  }
  function norm(v) {
    return v === "light" ? "paper" : v === "dark" ? "charcoal" : v === "oled" ? "black" : v;
  }
  function ok(v) {
    return v === "paper" || v === "charcoal" || v === "black" || v === "ink";
  }
  function stored() {
    try {
      var p = JSON.parse(localStorage.getItem(H) || "null");
      var hl = p && !Array.isArray(p) ? norm(p.look) : null;
      if (ok(hl)) return hl;
    } catch (e) {}
    if (K) {
      try {
        var v = norm(localStorage.getItem(K));
        return ok(v) ? v : null;
      } catch (e) {
        return null;
      }
    }
    return null;
  }
  function get() {
    if (ok(mem)) return mem;
    return stored();
  }
  function put(l) {
    mem = l;
    var w = false;
    if (K) {
      try {
        localStorage.setItem(K, l);
        w = true;
      } catch (e) {}
    }
    try {
      var q = localStorage.getItem(H),
        p = null,
        bad = false;
      if (q !== null) {
        try {
          p = JSON.parse(q);
        } catch (e) {
          bad = true;
        }
        if (!bad && (!p || typeof p !== "object" || Array.isArray(p) || (typeof p.schemaVersion === "number" && p.schemaVersion > 1)))
          bad = true;
      }
      if (!bad) {
        if (!p) p = {};
        p.schemaVersion = 1;
        p.look = l;
        localStorage.setItem(H, JSON.stringify(p));
        w = true;
      }
    } catch (e) {}
    return w;
  }
  function motionOk() {
    return r.getAttribute("data-look") !== "ink" && !(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  }
  function paintChrome(t) {
    var mode = r.getAttribute("data-omn-look-chrome") || "";
    if (mode === "aa") {
      r.setAttribute("data-theme", t === "charcoal" || t === "black" ? "dark" : "light");
      r.setAttribute("data-kit", t);
    } else if (mode === "bs") {
      r.setAttribute("data-theme", t);
      r.setAttribute("data-bs-theme", t === "charcoal" || t === "black" ? "dark" : "light");
    } else {
      r.setAttribute("data-theme", t);
    }
  }
  function paint(t) {
    r.setAttribute("data-look", t);
    paintChrome(t);
    var m = document.querySelectorAll('meta[name="theme-color"]');
    for (var i = 0; i < m.length; i++) {
      if (i === 0) {
        m[i].removeAttribute("media");
        m[i].setAttribute(
          "content",
          ({ paper: "#faf8f4", charcoal: "#26241f", black: "#000000", ink: "#ffffff" })[t] || "#faf8f4"
        );
      } else m[i].remove();
    }
    var b = document.getElementById("look");
    if (b) {
      var d = t === "charcoal" || t === "black",
        nx = d ? "Light" : "Dark";
      b.setAttribute("aria-pressed", d ? "true" : "false");
      b.setAttribute("aria-label", "Look: switch to " + nx);
      b.title = "Look: " + (d ? "Dark" : "Light") + " (switch to " + nx + ")";
    }
    if (typeof window.__omnLookAfterPaint === "function") {
      try {
        window.__omnLookAfterPaint(t);
      } catch (e) {}
    }
  }
  function apply(l) {
    var t = l || sys();
    var prev = r.getAttribute("data-look");
    mem = t;
    if (document.startViewTransition && motionOk() && prev && prev !== t) {
      try {
        document.startViewTransition(function () {
          paint(t);
        });
      } catch (e) {}
    }
    if (r.getAttribute("data-look") !== t) paint(t);
    else paintChrome(t);
  }
  apply(get());
  mq && mq.addEventListener && mq.addEventListener("change", function () {
    !stored() && apply(null);
  });
  window.addEventListener("storage", function (e) {
    if (e.key === H || (K && e.key === K) || e.key === null) {
      mem = null;
      apply(get());
    }
  });
  function setLook(l) {
    if (l === null || l === "auto") {
      var w0 = false;
      mem = null;
      if (K) {
        try {
          localStorage.removeItem(K);
          w0 = true;
        } catch (e) {}
      }
      try {
        var p = JSON.parse(localStorage.getItem(H) || "null");
        if (p && typeof p === "object" && !Array.isArray(p)) {
          delete p.look;
          localStorage.setItem(H, JSON.stringify(p));
          w0 = true;
        }
      } catch (e) {}
      apply(null);
      last = w0;
      if (window.omnLook) window.omnLook.last = w0;
      return w0;
    }
    var n = norm(l);
    if (!ok(n)) return false;
    var w = put(n);
    apply(n);
    var a = w && stored() === n;
    last = a;
    if (window.omnLook) window.omnLook.last = a;
    return a;
  }
  function wire() {
    var b = document.getElementById("look");
    if (b) {
      apply(get());
      b.addEventListener("click", function () {
        var c = mem || r.getAttribute("data-look") || get() || sys(),
          l = c === "charcoal" || c === "black" ? "paper" : "charcoal";
        setLook(l);
      });
    }
    var rs = document.getElementById("look-reset");
    if (rs) {
      rs.addEventListener("click", function () {
        setLook(null);
      });
    }
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", wire) : wire();
  window.omnLook = {
    get: function () {
      return get() || sys();
    },
    set: setLook,
    last: last,
  };
})();
