/* About and factory reset affordances on hub and apps. */
(function () {
  "use strict";
  var APP = document.documentElement.getAttribute("data-omnevum-app") || "hub";
  var reset = window.OmnevumReset;
  if (!reset) return;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  }

  function wipeApp() {
    if (window.OmnevumDemo && typeof window.OmnevumDemo.factoryReset === "function") {
      window.OmnevumDemo.factoryReset(APP, []);
    }
    return reset.resetApp(APP).then(function () {
      location.reload();
    });
  }

  function ensureAbout() {
    var existing = document.getElementById("omnAbout");
    if (existing) return existing;
    var dlg = el("dialog", "omn-about");
    dlg.id = "omnAbout";
    dlg.setAttribute("aria-labelledby", "omnAboutTitle");
    var h = el("h2");
    h.id = "omnAboutTitle";
    h.textContent = APP === "hub" ? "About this hub" : "About this app";
    var body = el("div", "omn-about-body");
    var actions = el("div", "omn-about-actions");
    var btnExport = el("button", "", "Export data");
    btnExport.type = "button";
    var btnReset = el("button", "danger", APP === "hub" ? "Reset everything" : "Reset app data");
    btnReset.type = "button";
    var btnClose = el("button", "", "Close");
    btnClose.type = "button";
    actions.append(btnExport, btnReset, btnClose);
    dlg.append(h, body, actions);
    document.body.appendChild(dlg);
    btnClose.addEventListener("click", function () { dlg.close(); });
    btnExport.addEventListener("click", function () {
      var job = APP === "hub" ? reset.exportAllData() : reset.exportAppData(APP);
      job.then(function (json) {
        if (JSON.parse(json).secretWarning) alert(reset.SECRET_WARN);
        reset.downloadText(APP + "-export.json", json);
      }).catch(function () { alert("Could not export."); });
    });
    btnReset.addEventListener("click", function () {
      var msg = APP === "hub"
        ? "Remove all Omnevum data and service workers on this device?"
        : "Remove all saved data for this app on this device?";
      if (!confirm(msg)) return;
      if (APP === "hub") reset.resetOmnevum();
      else wipeApp();
    });
    return dlg;
  }

  function confirmResetApp() {
    if (APP === "hub") return;
    var msg = "Remove all saved data for this app on this device? Built-in library files stay cached for offline use.";
    if (!confirm(msg)) return;
    wipeApp();
  }

  document.addEventListener("click", function (e) {
    var t = e.target.closest && e.target.closest("[data-omnevum-about]");
    if (!t) return;
    e.preventDefault();
    ensureAbout().showModal();
  });

  function wireFactory() {
    var factory = document.getElementById("factory-reset");
    if (!factory || factory.dataset.omnReset) return;
    factory.dataset.omnReset = "1";
    factory.addEventListener("click", function (e) {
      e.preventDefault();
      confirmResetApp();
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wireFactory);
  else wireFactory();
})();