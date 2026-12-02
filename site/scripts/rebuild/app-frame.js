/* Omnevum app frame: back-to-hub, update toast (#36), factory reset (reset-ui), demo slot (OmnevumDemo from bc-3dcb6de7), a11y baseline. */
(function () {
  "use strict";
  var APP = document.documentElement.getAttribute("data-omnevum-app");
  if (!APP || APP === "hub") return;

  function $(id) {
    return document.getElementById(id);
  }

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.documentElement.setAttribute("data-omn-reduce-motion", "");
  }

  function ensureToast() {
    var u = $("omnUpd");
    if (u) return u;
    u = document.createElement("div");
    u.id = "omnUpd";
    u.className = "omn-upd-toast";
    u.setAttribute("role", "status");
    u.setAttribute("aria-live", "polite");
    u.hidden = true;
    u.appendChild(document.createElement("span"));
    document.body.appendChild(u);
    return u;
  }

  var back = $("back-to-hub") || document.querySelector('a.ib[href="../"], a[href="../../"]');
  if (back) {
    back.classList.add("omn-frame-home");
    if (!back.getAttribute("aria-label")) back.setAttribute("aria-label", "Back to hub");
  }

  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
    var sw = navigator.serviceWorker;
    var had = !!sw.controller;
    var ok = false;
    var reloaded = false;
    var wt = null;
    function unsaved() {
      try {
        return window.omnevumUnsaved === true;
      } catch (e) {
        return false;
      }
    }
    function newSession() {
      try {
        return !sessionStorage.getItem("hub.sess");
      } catch (e) {
        return true;
      }
    }
    try {
      sessionStorage.setItem("hub.sess", "1");
    } catch (e) {}
    function offer(w) {
      wt = w || wt;
      if (!wt) return;
      var u = ensureToast();
      if (newSession() && !unsaved()) {
        ok = true;
        wt.postMessage({ type: "skip-waiting" });
        return;
      }
      u.hidden = false;
      var m = u.querySelector("span");
      if (m) {
        m.textContent = unsaved()
          ? "Update ready. Finish your edit, then reopen the app."
          : "Update ready on next launch.";
      }
    }
    sw.addEventListener("controllerchange", function () {
      if (!had) {
        had = true;
        return;
      }
      if (ok && !reloaded && !unsaved()) {
        reloaded = true;
        location.reload();
      }
    });
    sw.register("../../sw.js", { scope: "../../", updateViaCache: "none" })
      .then(function (r) {
        if (r.waiting && sw.controller) offer(r.waiting);
        r.addEventListener("updatefound", function () {
          var w = r.installing;
          if (!w) return;
          w.addEventListener("statechange", function () {
            if (w.state === "installed" && sw.controller) offer(w);
          });
        });
      })
      .catch(function () {});
  }

  if (!document.querySelector("[data-omnevum-about]")) {
    var about = document.createElement("button");
    about.type = "button";
    about.className = "omn-frame-about";
    about.setAttribute("data-omnevum-about", "");
    about.setAttribute("aria-label", "About and reset");
    about.textContent = "About";
    var ph = document.querySelector(".ph");
    if (ph) ph.appendChild(about);
  }

  if (!$("omnDemoEntry")) {
    var demo = document.createElement("button");
    demo.type = "button";
    demo.id = "omnDemoEntry";
    demo.className = "omn-frame-demo";
    demo.hidden = true;
    demo.textContent = "Demo";
    demo.setAttribute("aria-label", "Try demo");
    demo.addEventListener("click", function () {
      if (window.OmnevumDemo && typeof window.OmnevumDemo.open === "function") window.OmnevumDemo.open();
    });
    var host = back && back.parentElement;
    if (host) host.appendChild(demo);
    function showDemo() {
      demo.hidden = false;
    }
    document.addEventListener("OmnevumDemoReady", showDemo);
    if (window.OmnevumDemo) showDemo();
  }
})();