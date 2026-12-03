(function () {
  "use strict";
  var APP_STEM = "APPS-TOOL-ToolTote-v0.1.0";
  var pdfMod = null;
  var doc = null;
  var numPages = 0;

  function pdfUrls() {
    var base = new URL(".", document.baseURI);
    return {
      lib: new URL("./" + APP_STEM + ".pdf.min.mjs", base).href,
      worker: new URL("./" + APP_STEM + ".pdf.worker.min.mjs", base).href
    };
  }

  function ensurePdfJs() {
    if (pdfMod) return Promise.resolve(pdfMod);
    var urls = pdfUrls();
    return import(urls.lib).then(function (mod) {
      mod.GlobalWorkerOptions.workerSrc = urls.worker;
      pdfMod = mod;
      return mod;
    });
  }

  function setMeta(msg) {
    document.getElementById("pdf-meta").textContent = msg || "";
  }

  function showPageText(pageNum) {
    if (!doc) return;
    var n = Math.min(Math.max(1, pageNum), numPages);
    document.getElementById("pdf-page").value = n;
    doc.getPage(n).then(function (page) {
      return page.getTextContent();
    }).then(function (tc) {
      var text = (tc.items || []).map(function (it) {
        return it.str;
      }).join(" ");
      document.getElementById("pdf-text").textContent = text || "(no text on this page)";
    }).catch(function () {
      document.getElementById("pdf-text").textContent = "Could not read this page.";
    });
  }

  function openFile(file) {
    if (!file) return;
    setMeta("Loading PDF.js…");
    ensurePdfJs().then(function (mod) {
      setMeta("Opening " + file.name + "…");
      return file.arrayBuffer().then(function (buf) {
        return mod.getDocument({ data: buf, isEvalSupported: false }).promise;
      });
    }).then(function (pdf) {
      doc = pdf;
      numPages = pdf.numPages;
      setMeta(file.name + ": " + numPages + " page(s).");
      showPageText(1);
    }).catch(function () {
      setMeta("Could not open PDF.");
      document.getElementById("pdf-text").textContent = "";
    });
  }

  document.getElementById("pdf-open").addEventListener("click", function () {
    document.getElementById("pdf-pick").click();
  });
  document.getElementById("pdf-pick").addEventListener("change", function (e) {
    openFile(e.target.files[0]);
    e.target.value = "";
  });
  document.getElementById("pdf-prev").addEventListener("click", function () {
    var n = parseInt(document.getElementById("pdf-page").value, 10) || 1;
    showPageText(n - 1);
  });
  document.getElementById("pdf-next").addEventListener("click", function () {
    var n = parseInt(document.getElementById("pdf-page").value, 10) || 1;
    showPageText(n + 1);
  });
  document.getElementById("pdf-page").addEventListener("change", function (e) {
    showPageText(parseInt(e.target.value, 10) || 1);
  });

  globalThis.ToolTotePdf = { prefetch: ensurePdfJs };
})();