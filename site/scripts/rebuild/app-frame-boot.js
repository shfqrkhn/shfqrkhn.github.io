/* One script tag for hash-only CSP pages: loads frame CSS, themes, and reset vault chain from this origin only. */
(function () {
  "use strict";
  var cur = document.currentScript;
  if (!cur || !cur.src) return;
  var base = cur.src.replace(/[^/]+$/, "");
  var chain = ["vault.js", "reset.js", "reset-ui.js", "demo-mode.js", "sw-update.js", "app-frame.js"];

  function loadScript(src, next) {
    var el = document.createElement("script");
    el.src = base + src;
    el.onload = function () { if (next) next(); };
    el.onerror = function () { if (next) next(); };
    document.head.appendChild(el);
  }

  function walk(i) {
    if (i >= chain.length) return;
    loadScript(chain[i], function () { walk(i + 1); });
  }

  ["tokens.css", "app-frame.css", "themes.css"].forEach(function (href) {
    var link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = base + href;
    document.head.appendChild(link);
  });
  walk(0);
})();
