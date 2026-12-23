/* Shared service-worker update toast. Hub may allow Reload (activate-now); apps stay toast-only. */
(function (global) {
  "use strict";

  function unsaved() {
    try {
      return global.omnevumUnsaved === true;
    } catch (e) {
      return false;
    }
  }

  /**
   * @param {object} opts
   * @param {string} [opts.swPath="./sw.js"]
   * @param {string} [opts.scope="./"]
   * @param {string} [opts.toastId="upd"] create toast if missing when createToast
   * @param {string} [opts.reloadBtnId="updBtn"]
   * @param {boolean} [opts.allowActivate=false] hub Reload → activate-now
   * @param {boolean} [opts.pollUpdate=false] hourly + focus/visibility update()
   * @param {boolean} [opts.reloadOnActivate=false] reload page after controllerchange
   * @param {function(boolean)=} [opts.onWaiting] badge hook
   * @param {function():HTMLElement=} [opts.ensureToast] app-frame toast factory
   * @param {string} [opts.readyMsg]
   * @param {string} [opts.dirtyMsg]
   * @param {function():void=} [opts.onRegisterFail]
   * @param {function():void=} [opts.onFirstController] hub start() after first control
   */
  function attach(opts) {
    opts = opts || {};
    if (!("serviceWorker" in navigator)) return null;
    if (!(location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
      return null;
    }
    var sw = navigator.serviceWorker;
    var had = !!sw.controller;
    var wt = null;
    var reg = null;
    var tick = null;
    var reloaded = false;
    var toastId = opts.toastId || "upd";
    var reloadBtnId = opts.reloadBtnId || "updBtn";
    var allowActivate = !!opts.allowActivate;
    var readyMsg = opts.readyMsg || (allowActivate
      ? "Update ready. Tap Reload to finish."
      : "Update ready on next launch.");
    var dirtyMsg = opts.dirtyMsg || "Update ready. Finish your edit, then close and reopen the app.";

    function toastEl() {
      if (typeof opts.ensureToast === "function") return opts.ensureToast();
      return document.getElementById(toastId);
    }

    function offer(w) {
      wt = w || wt;
      if (!wt) return;
      if (typeof opts.onWaiting === "function") opts.onWaiting(true);
      var u = toastEl();
      if (!u) return;
      u.hidden = false;
      var m = u.querySelector("span");
      var dirty = unsaved();
      if (m) m.textContent = dirty ? dirtyMsg : readyMsg;
      var b = document.getElementById(reloadBtnId);
      if (!b || !allowActivate) return;
      b.hidden = !!dirty;
      if (b._omnBound) return;
      b._omnBound = 1;
      b.addEventListener("click", function () {
        if (unsaved() || !wt) return;
        try {
          wt.postMessage({ type: "activate-now" });
        } catch (e) {}
      });
    }

    function bump() {
      if (!reg) return;
      reg.update().catch(function () {});
    }

    sw.addEventListener("controllerchange", function () {
      if (!had) {
        had = true;
        try {
          sw.controller.postMessage({ type: "save", visit: true });  // this page loaded before the worker could save it
        } catch (e) {}
        if (typeof opts.onFirstController === "function") opts.onFirstController();
        return;
      }
      if (typeof opts.onWaiting === "function") opts.onWaiting(false);
      if (opts.reloadOnActivate && !reloaded && !unsaved()) {
        reloaded = true;
        location.reload();
      }
    });

    try {
      sessionStorage.setItem("hub.sess", "1");
    } catch (e) {}

    sw.register(opts.swPath || "./sw.js", {
      scope: opts.scope || "./",
      updateViaCache: "none"
    }).then(function (r) {
      reg = r;
      if (opts.pollUpdate) {
        bump();
        clearInterval(tick);
        tick = setInterval(bump, 36e5);
        document.addEventListener("visibilitychange", function () {
          if (!document.hidden) bump();
        });
        addEventListener("focus", bump);
      }
      if (r.waiting && sw.controller) offer(r.waiting);
      r.addEventListener("updatefound", function () {
        var w = r.installing;
        if (!w) return;
        w.addEventListener("statechange", function () {
          if (w.state === "installed" && sw.controller) offer(w);
        });
      });
    }).catch(function () {
      if (typeof opts.onRegisterFail === "function") opts.onRegisterFail();
    });

    return { offer: offer, bump: bump };
  }

  global.OmnevumSwUpdate = { attach: attach, unsaved: unsaved };
})(typeof globalThis !== "undefined" ? globalThis : window);
