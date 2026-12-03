(function () {
  "use strict";
  var APP_ID = "tooltote-utilities";
  var KEY = "omn.tools.tooltote-utilities.v1";
  var HUB = "hub.prefs.v1";
  var L = ["auto", "paper", "charcoal", "black"];

  function sk(k) {
    var D = globalThis.OmnevumDemo;
    return D && D.storageKey ? D.storageKey(APP_ID, k) : k;
  }

  function r(k) {
    try {
      return JSON.parse(localStorage.getItem(sk(k)) || "null");
    } catch (e) {
      return null;
    }
  }

  function w(k, v) {
    try {
      localStorage.setItem(sk(k), JSON.stringify(v));
    } catch (e) {}
  }

  function view(id) {
    ["secrets", "documents", "text"].forEach(function (v) {
      document.getElementById("panel-" + v).hidden = v !== id;
      document.getElementById("view-" + v).setAttribute("aria-current", v === id ? "page" : "false");
    });
    if (id === "documents" && globalThis.ToolTotePdf && ToolTotePdf.prefetch) {
      ToolTotePdf.prefetch().catch(function () {});
    }
  }

  document.getElementById("view-secrets").addEventListener("click", function () {
    view("secrets");
  });
  document.getElementById("view-documents").addEventListener("click", function () {
    view("documents");
  });
  document.getElementById("view-text").addEventListener("click", function () {
    view("text");
  });

  document.getElementById("look").addEventListener("click", function () {
    var c = document.documentElement.getAttribute("data-look") || "auto";
    var n = L[(L.indexOf(c) + 1) % L.length];
    var p = r(HUB) || { schemaVersion: 1 };
    p.look = n;
    w(HUB, p);
    document.documentElement.setAttribute("data-look", n);
  });

  function clearApp() {
    localStorage.removeItem(sk(KEY));
    document.getElementById("b64-in").value = "";
    document.getElementById("b64-out").value = "";
    document.getElementById("sec-out").textContent = "";
    document.getElementById("pdf-text").textContent = "";
    document.getElementById("pdf-meta").textContent = "";
    document.getElementById("status-line").textContent = "App data cleared.";
  }

  globalThis.ToolTote = { clearApp: clearApp, view: view };

  w(KEY, { schema: 1 });
  view("secrets");
})();