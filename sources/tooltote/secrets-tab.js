(function () {
  "use strict";
  var WORDS = globalThis.ToolToteWords || [];
  var CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*-_+=?";

  function randInt(max) {
    var buf = new Uint32Array(1);
    crypto.getRandomValues(buf);
    return buf[0] % max;
  }

  function pickWord() {
    return WORDS[randInt(WORDS.length)] || "word";
  }

  function pickChar() {
    return CHARS[randInt(CHARS.length)];
  }

  function generate() {
    var style = document.getElementById("sec-style").value;
    var count = parseInt(document.getElementById("sec-words").value, 10) || 5;
    var out = [];
    if (style === "chars") {
      for (var i = 0; i < Math.max(12, count * 3); i++) out.push(pickChar());
      return { text: out.join(""), bits: Math.max(12, count * 3) * 6 };
    }
    for (var j = 0; j < count; j++) out.push(pickWord());
    return { text: out.join(" "), bits: count * 10 };
  }

  function strengthLabel(bits) {
    if (bits >= 60) return "Strong for offline backup.";
    if (bits >= 45) return "Moderate. Add a word for backups.";
    return "Short sample only.";
  }

  function roll() {
    var g = generate();
    document.getElementById("sec-out").textContent = g.text;
    document.getElementById("sec-strength").textContent = strengthLabel(g.bits);
  }

  function copyOut() {
    var t = document.getElementById("sec-out").textContent;
    if (!t) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(function () {
        document.getElementById("status-line").textContent = "Passphrase copied.";
      });
    }
  }

  document.getElementById("sec-roll").addEventListener("click", roll);
  document.getElementById("sec-copy").addEventListener("click", copyOut);
  globalThis.ToolToteSecrets = { roll: roll };
})();