/* About and factory reset affordances on hub and apps. */
(function () {
  "use strict";
  var APP = document.documentElement.getAttribute("data-omnevum-app") || "hub";
  var reset = window.OmnevumReset;
  if (!reset) return;
  var PHRASE = "DELETE";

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

  function hubResetFlow() {
    var dlg = ensureAbout();
    dlg.querySelector(".omn-about-body").textContent =
      "Export first if you want a copy. Hub reset removes all app data, demo data, vault records, and service workers on this device.";
    dlg.showModal();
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
        reset.downloadText((APP === "hub" ? "omnevum" : APP) + "-export.json", json);
      }).catch(function () { alert("Could not export."); });
    });
    btnReset.addEventListener("click", function () {
      if (APP === "hub") {
        if (!confirm("Remove all Omnevum data, demo data, and workers on this device?")) return;
        reset.resetOmnevum();
        return;
      }
      dlg.close();
      openFactoryResetDialog();
    });
    return dlg;
  }

  function ensureFactoryResetDialog() {
    var dlg = document.getElementById("omnFactoryReset");
    if (dlg) return dlg;
    dlg = el("dialog", "omn-factory-reset");
    dlg.id = "omnFactoryReset";
    dlg.setAttribute("aria-labelledby", "omnFactoryResetTitle");
    var h = el("h2");
    h.id = "omnFactoryResetTitle";
    h.textContent = "Reset app data";
    var body = el("p", "omn-factory-body",
      "Export first if you want a copy. Reset clears only this app's saved keys and demo data. Built-in offline files stay cached.");
    var exportRow = el("div", "omn-about-actions");
    var btnExport = el("button", "", "Export first");
    btnExport.type = "button";
    exportRow.appendChild(btnExport);
    var label = el("label", "", "Type " + PHRASE + " to confirm");
    var input = el("input");
    input.id = "omnFactoryResetPhrase";
    input.type = "text";
    input.autocomplete = "off";
    input.setAttribute("spellcheck", "false");
    var err = el("p", "omn-factory-err");
    err.setAttribute("role", "alert");
    var actions = el("div", "omn-about-actions");
    var btnGo = el("button", "danger", "Reset now");
    btnGo.type = "button";
    btnGo.disabled = true;
    var btnCancel = el("button", "", "Cancel");
    btnCancel.type = "button";
    actions.append(btnCancel, btnGo);
    dlg.append(h, body, exportRow, label, input, err, actions);
    document.body.appendChild(dlg);
    btnExport.addEventListener("click", function () {
      reset.exportAppData(APP).then(function (json) {
        if (JSON.parse(json).secretWarning) alert(reset.SECRET_WARN);
        reset.downloadText(APP + "-export.json", json);
      }).catch(function () { err.textContent = "Could not export."; });
    });
    input.addEventListener("input", function () {
      btnGo.disabled = input.value.trim() !== PHRASE;
      err.textContent = "";
    });
    btnCancel.addEventListener("click", function () { dlg.close(); input.value = ""; btnGo.disabled = true; });
    btnGo.addEventListener("click", function () {
      if (input.value.trim() !== PHRASE) {
        err.textContent = "Type " + PHRASE + " exactly.";
        return;
      }
      dlg.close();
      wipeApp();
    });
    return dlg;
  }

  function openFactoryResetDialog() {
    var dlg = ensureFactoryResetDialog();
    var input = document.getElementById("omnFactoryResetPhrase");
    if (input) { input.value = ""; }
    var go = dlg.querySelector(".danger");
    if (go) go.disabled = true;
    dlg.showModal();
    if (input) input.focus();
  }

  document.addEventListener("click", function (e) {
    var t = e.target.closest && e.target.closest("[data-omnevum-about]");
    if (!t) return;
    e.preventDefault();
    if (APP === "hub") hubResetFlow();
    else ensureAbout().showModal();
  });

  function wireFactory() {
    var factory = document.getElementById("factory-reset");
    if (!factory || factory.dataset.omnReset) return;
    factory.dataset.omnReset = "1";
    factory.addEventListener("click", function (e) {
      e.preventDefault();
      if (APP === "hub") return;
      openFactoryResetDialog();
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wireFactory);
  else wireFactory();
})();