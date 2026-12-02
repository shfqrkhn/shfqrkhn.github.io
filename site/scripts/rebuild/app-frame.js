/* Omnevum app frame: hub link, update toast (#36), reset (#35 slice), demo entry (sources/engine/demo-mode.js / #46), WCAG 2.2 AA baseline. */
(function () {
  "use strict";
  var APP = document.documentElement.getAttribute("data-omnevum-app");
  if (!APP || APP === "hub") return;
  var demo = window.OmnevumDemo;

  function $(id) {
    return document.getElementById(id);
  }

  function appendToBody(node) {
    if (!node) return;
    if (document.body) document.body.appendChild(node);
    else document.addEventListener("DOMContentLoaded", function () {
      if (node.parentNode !== document.body) document.body.appendChild(node);
    }, { once: true });
  }

  function whenDomReady(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn, { once: true });
    else fn();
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
    var span = document.createElement("span");
    u.appendChild(span);
    appendToBody(u);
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

  var banner = null;
  function ensureBanner() {
    if (banner) return banner;
    banner = document.createElement("div");
    banner.id = "omnDemoBanner";
    banner.className = "omn-demo-banner";
    banner.setAttribute("role", "status");
    banner.hidden = true;
    var msg = document.createElement("p");
    msg.id = "omnDemoBannerMsg";
    banner.appendChild(msg);
    var exit = document.createElement("button");
    exit.type = "button";
    exit.id = "omnExitDemo";
    exit.className = "omn-frame-demo";
    exit.textContent = "Exit demo";
    exit.setAttribute("aria-label", "Exit demo mode");
    banner.appendChild(exit);
    appendToBody(banner);
    return banner;
  }

  var tour = null;
  var tourTitle = null;
  var tourBody = null;
  var tourSkip = null;
  var tourNext = null;
  function ensureTour() {
    if (tour) return tour;
    tour = document.createElement("dialog");
    tour.id = "omnDemoTour";
    tour.className = "omn-demo-tour";
    tour.setAttribute("aria-labelledby", "omnDemoTourTitle");
    tourTitle = document.createElement("h2");
    tourTitle.id = "omnDemoTourTitle";
    tourBody = document.createElement("p");
    var actions = document.createElement("div");
    actions.className = "omn-demo-tour-actions";
    tourSkip = document.createElement("button");
    tourSkip.type = "button";
    tourNext = document.createElement("button");
    tourNext.type = "button";
    actions.append(tourSkip, tourNext);
    tour.append(tourTitle, tourBody, actions);
    appendToBody(tour);
    return tour;
  }

  var onExitDemo = null;

  whenDomReady(function () {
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
  });

  if (demo && typeof demo.attachFrame === "function") {
    demo.attachFrame({
      getAppId: function () {
        return APP;
      },
      bindExitDemo: function (fn) {
        onExitDemo = fn;
        whenDomReady(function () {
          ensureBanner();
          var btn = $("omnExitDemo");
          if (btn) {
            btn.onclick = function () {
              if (typeof onExitDemo === "function") onExitDemo();
            };
          }
        });
      },
      setDemoActive: function (active, meta) {
        var b = ensureBanner();
        b.hidden = !active;
        document.documentElement.toggleAttribute("data-omn-demo-active", !!active);
        var m = $("omnDemoBannerMsg");
        if (m && meta) {
          m.textContent = meta.title || meta.body || (active ? "Demo mode" : "");
        }
        var entry = $("omnDemoEntry");
        if (entry) entry.hidden = !!active;
      },
      openTourStep: function (step, controls) {
        var d = ensureTour();
        tourTitle.textContent = (step && step.title) || "";
        tourBody.textContent = (step && step.body) || "";
        var labels = (controls && controls.labels) || {};
        tourSkip.textContent = labels.skip || "Skip";
        tourNext.textContent = controls && controls.isLast ? labels.done || "Done" : labels.next || "Next";
        tourSkip.onclick = function () {
          d.close();
          if (controls && controls.onSkip) controls.onSkip();
        };
        tourNext.onclick = function () {
          d.close();
          if (controls && controls.onNext) controls.onNext();
        };
        if (typeof d.showModal === "function") d.showModal();
        else d.setAttribute("open", "");
      },
      closeTour: function () {
        if (tour) {
          tour.close();
          tour.removeAttribute("open");
        }
        if (demo && typeof demo.clearHighlights === "function") demo.clearHighlights();
      },
      focusTarget: function (selector, opts) {
        if (!selector) return null;
        var node = document.querySelector(selector);
        if (!node) return null;
        if (opts && opts.panel) {
          var tab = document.querySelector('.tab[data-panel="' + opts.panel + '"]');
          if (tab) tab.click();
        }
        node.classList.add("omn-demo-focus");
        try {
          node.focus({ preventScroll: false });
        } catch (e) {
          node.focus();
        }
        return node;
      }
    });
  }

  whenDomReady(function () {
    if (!$("omnDemoEntry")) {
      var entry = document.createElement("button");
      entry.type = "button";
      entry.id = "omnDemoEntry";
      entry.className = "omn-frame-demo";
      entry.hidden = true;
      entry.textContent = "Demo";
      entry.setAttribute("aria-label", "Try demo");
      entry.addEventListener("click", function () {
        if (!demo) return;
        if (typeof demo.open === "function") demo.open();
        else if (typeof demo.beginSession === "function") demo.beginSession(APP, {});
      });
      var backBtn = $("back-to-hub") || document.querySelector('a.ib[href="../"], a[href="../../"]');
      var host = backBtn && backBtn.parentElement;
      if (host) host.appendChild(entry);
      function showDemo() {
        if (document.documentElement.getAttribute("data-omn-demo") === "ready") entry.hidden = false;
      }
      document.addEventListener("OmnevumDemoReady", showDemo);
      if (document.documentElement.getAttribute("data-omn-demo") === "ready") showDemo();
    }
    document.dispatchEvent(new CustomEvent("OmnevumFrameReady", { detail: { appId: APP } }));
  });
})();