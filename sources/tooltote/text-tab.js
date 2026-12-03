(function () {
  "use strict";
  var enc = new TextEncoder();
  var dec = new TextDecoder();

  function toB64(s) {
    var bytes = enc.encode(s);
    var bin = "";
    bytes.forEach(function (b) {
      bin += String.fromCharCode(b);
    });
    return btoa(bin);
  }

  function fromB64(s) {
  try {
    var bin = atob(s.replace(/\s+/g, ""));
    var bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return dec.decode(bytes);
  } catch (e) {
    return "Invalid base64 input.";
  }
  }

  function runEnc() {
    document.getElementById("b64-out").value = toB64(document.getElementById("b64-in").value || "");
  }

  function runDec() {
    document.getElementById("b64-out").value = fromB64(document.getElementById("b64-in").value || "");
  }

  function swap() {
    var a = document.getElementById("b64-in");
    var b = document.getElementById("b64-out");
    var t = a.value;
    a.value = b.value;
    b.value = t;
  }

  document.getElementById("b64-enc").addEventListener("click", runEnc);
  document.getElementById("b64-dec").addEventListener("click", runDec);
  document.getElementById("b64-swap").addEventListener("click", swap);
})();