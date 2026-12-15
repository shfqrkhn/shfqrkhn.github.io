(function () {
  "use strict";
  var KEY = "omn.apps.riffready-music-practice.v1";
  var HUB = "hub.prefs.v1";
  var LOOKS = ["paper", "charcoal"];
  function sysLook() { return !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches) ? "charcoal" : "paper"; }
  function normLook(v) { return v === "light" ? "paper" : v === "dark" ? "charcoal" : v === "oled" ? "black" : v; }
  function readLook() { var p = read(HUB); if (!p || typeof p !== "object" || Array.isArray(p)) return null; var l = normLook(p.look); return (LOOKS.indexOf(l) >= 0 || l === "black" || l === "ink") ? l : null; }
  function applyLook(l) {
    document.documentElement.setAttribute("data-look", l);
    var b = document.getElementById("look");
    if (b) { var d = l === "charcoal" || l === "black", nx = d ? "Light" : "Dark"; b.setAttribute("aria-pressed", d ? "true" : "false"); b.setAttribute("aria-label", "Look: switch to " + nx); b.title = "Look: " + (d ? "Dark" : "Light") + " (switch to " + nx + ")"; }
  }
  var vendor = JSON.parse(document.getElementById("rr-vendor").textContent);
  var atApi = null;
  var audio = { ctx: null, unlocked: false };
  var metro = { on: false, next: 0, timer: null, bpm: 96, tap: [] };
  var tuner = { stream: null, node: null, anim: 0 };
  var wake = { sentinel: null };
  var scorePlaying = false;

  function read(k) {
    try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; }
  }
  function write(k, v) {
    try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; }
  }
  var look = readLook() || sysLook();
  applyLook(look);

  function b64ToBytes(b64) {
    var bin = atob(b64);
    var out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  function blobUrl(id, mime) {
    var el = document.getElementById(id);
    return URL.createObjectURL(new Blob([el.textContent], { type: mime || "text/javascript" }));
  }

  function engineUrl() {
    var el = document.getElementById("rr-engine");
    if (!el || !el.textContent) throw new Error("engine missing");
    return URL.createObjectURL(new Blob([el.textContent], { type: "text/javascript" }));
  }

  async function loadAlphaTab() {
    var alphaTab = window.alphaTab;
    if (!alphaTab || !alphaTab.AlphaTabApi) throw new Error("alphaTab missing");
    var coreUrl = engineUrl();
    var workerUrl = blobUrl("rr-worker", "text/javascript");
    var woff = "data:font/woff2;base64," + vendor.woff2;
    var scoreEl = document.getElementById("score");
    var settings = {
      core: {
        fontDirectory: null,
        useWorkers: true,
        smuflFontSources: { woff2: woff },
        workerFile: workerUrl,
        scriptFile: coreUrl,
        useWorkers: false
      },
      player: {
        enablePlayer: true,
        enableCursor: true,
        enableUserInteraction: true
      },
      display: {
        layoutMode: "horizontal",
        stretchForce: 0.8,
        resources: { workers: { script: workerUrl } }
      }
    };
    if (alphaTab.Environment) alphaTab.Environment.scriptFile = coreUrl;
    // The synth runs in a worker made from the embedded engine text (the page CSP allows blob workers but not
    // importScripts of a blob). Playback uses the ScriptProcessor output because the CSP does not allow worklet modules.
    var engineText = document.getElementById("rr-engine").textContent;
    var workerSrc = URL.createObjectURL(new Blob([engineText + "\n;alphaTab.Environment.initializeWorker();"], { type: "text/javascript" }));
    alphaTab.Environment.initializeMain(function () { return new Worker(workerSrc); }, function () { return Promise.resolve(); });
    settings.player.outputMode = alphaTab.PlayerOutputMode ? alphaTab.PlayerOutputMode.WebAudioScriptProcessor : 1;
    var api = new alphaTab.AlphaTabApi(scoreEl, settings);
    api.playerStateChanged.on(function (s) {
      var playing = s && (s.state === 1 || s.state === "playing");
      scorePlaying = playing;
      document.getElementById("btn-play").disabled = playing;
      document.getElementById("btn-pause").disabled = !playing;
      if (playing) requestWakeLock();
      else if (!metro.on) releaseWakeLock();
    });
    api.renderFinished.on(function () {
      setStatus("Score ready");
      enableTransport(true);
    });
    api.scoreLoaded.on(function () {
      setStatus("Loaded");
      enableTransport(true);
    });
    api.error.on(function (e) {
      setStatus(e && e.message ? e.message : "Load failed");
    });
    atApi = api;
    try { api.loadSoundFont(b64ToBytes(vendor.sf3), false); } catch (e) { setStatus("Sound bank failed to load"); }
    api.tex(vendor.demo);
    return api;
  }

  function setStatus(msg) {
    var el = document.getElementById("status");
    if (el) el.textContent = msg || "";
  }

  function enableTransport(ok) {
    ["btn-play", "btn-pause", "btn-stop", "speed", "export-tex"].forEach(function (id) {
      var n = document.getElementById(id);
      if (n) n.disabled = !ok && id !== "export-tex" ? true : false;
    });
    if (ok) document.getElementById("export-tex").disabled = !atApi;
  }

  function ensureCtx() {
    if (!audio.ctx) audio.ctx = new (window.AudioContext || window.webkitAudioContext)();
    return audio.ctx;
  }

  function unlockAudio() {
    var ctx = ensureCtx();
    if (ctx.state === "suspended") return ctx.resume().then(function () { audio.unlocked = true; });
    audio.unlocked = true;
    return Promise.resolve();
  }

  function playTone(freq, duration) {
    return unlockAudio().then(function () {
      var ctx = audio.ctx;
      var t0 = ctx.currentTime + 0.02;
      var osc = ctx.createOscillator();
      var g = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = freq;
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(0.2, t0 + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + duration);
      osc.connect(g);
      g.connect(ctx.destination);
      osc.start(t0);
      osc.stop(t0 + duration + 0.05);
    });
  }

  function playClick(time, accent) {
    var ctx = ensureCtx();
    var osc = ctx.createOscillator();
    var g = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.value = accent ? 1200 : 800;
    g.gain.setValueAtTime(0.0001, time);
    g.gain.exponentialRampToValueAtTime(accent ? 0.35 : 0.25, time + 0.002);
    g.gain.exponentialRampToValueAtTime(0.0001, time + 0.05);
    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(time);
    osc.stop(time + 0.06);
  }

  function releaseWakeLock() {
    var s = wake.sentinel;
    wake.sentinel = null;
    if (s) s.release().catch(function () {});
  }

  function requestWakeLock() {
    if (wake.sentinel || document.visibilityState !== "visible" || !navigator.wakeLock) return;
    navigator.wakeLock.request("screen").then(function (s) {
      wake.sentinel = s;
      s.addEventListener("release", function () {
        if (wake.sentinel === s) wake.sentinel = null;
      });
    }).catch(function () {});
  }

  function pauseForBackground() {
    if (atApi) {
      try { atApi.pause(); } catch (e) {}
    }
    scorePlaying = false;
    if (metro.on) {
      metro.on = false;
      if (metro.timer) cancelAnimationFrame(metro.timer);
      metro.timer = null;
      metro.next = 0;
      document.getElementById("metro-start").disabled = false;
      document.getElementById("metro-stop").disabled = true;
    }
    stopTuner();
    if (audio.ctx && audio.ctx.state === "running") audio.ctx.suspend().catch(function () {});
    releaseWakeLock();
  }

  function scheduleMetro() {
    var ctx = ensureCtx();
    var beat = 60 / metro.bpm;
    if (metro.next <= 0 || metro.next < ctx.currentTime) metro.next = ctx.currentTime + beat;
    while (metro.next < ctx.currentTime + 0.12) {
      var beatIndex = Math.round((metro.next - ctx.currentTime) / beat);
      playClick(metro.next, beatIndex % 4 === 0);
      metro.next += beat;
    }
    if (metro.on) metro.timer = requestAnimationFrame(scheduleMetro);
  }

  function noteFreq(n) {
    return 440 * Math.pow(2, (n - 69) / 12);
  }

  function buildTones() {
    var names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
    var grid = document.getElementById("tone-grid");
    grid.textContent = "";
    for (var o = 3; o <= 5; o++) {
      for (var i = 0; i < 12; i++) {
        var midi = 12 * (o + 1) + i;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = names[i] + o;
        btn.setAttribute("aria-label", names[i] + " octave " + o);
        (function (m) {
          btn.addEventListener("click", function () { playTone(noteFreq(m), 0.8); });
        })(midi);
        grid.appendChild(btn);
      }
    }
  }

  function detectPitch(buf, sampleRate) {
    var size = buf.length;
    var bestLag = -1;
    var best = 0;
    for (var lag = 32; lag < size / 2; lag++) {
      var sum = 0;
      for (var i = 0; i < size - lag; i++) sum += buf[i] * buf[i + lag];
      if (sum > best) { best = sum; bestLag = lag; }
    }
    if (bestLag <= 0) return null;
    var hz = sampleRate / bestLag;
    if (hz < 50 || hz > 1200) return null;
    return hz;
  }

  function hzToNote(hz) {
    var n = Math.round(69 + 12 * Math.log2(hz / 440));
    var names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
    var name = names[((n % 12) + 12) % 12];
    var oct = Math.floor(n / 12) - 1;
  var cents = Math.round((1200 * Math.log2(hz / noteFreq(n))));
    return { name: name + oct, cents: cents, hz: hz.toFixed(1), n: n };
  }

  function startTuner() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setStatus("Microphone not available");
      return;
    }
    navigator.mediaDevices.getUserMedia({ audio: true, video: false }).then(function (stream) {
      tuner.stream = stream;
      var ctx = ensureCtx();
      var src = ctx.createMediaStreamSource(stream);
      var proc = ctx.createScriptProcessor(4096, 1, 1);
      proc.onaudioprocess = function (e) {
        var ch = e.inputBuffer.getChannelData(0);
        var hz = detectPitch(ch, ctx.sampleRate);
        if (!hz) return;
        var info = hzToNote(hz);
        document.getElementById("tuner-note").textContent = info.name;
        document.getElementById("tuner-cents").textContent = String(info.cents);
        document.getElementById("tuner-hz").textContent = info.hz;
        document.getElementById("tuner-conf").textContent = "ok";
      };
      src.connect(proc);
      proc.connect(ctx.destination);
      tuner.node = proc;
      document.getElementById("tuner-mic").disabled = true;
      document.getElementById("tuner-stop").disabled = false;
    }).catch(function () { setStatus("Microphone permission denied"); });
  }

  function stopTuner() {
    if (tuner.stream) tuner.stream.getTracks().forEach(function (t) { t.stop(); });
    if (tuner.node) try { tuner.node.disconnect(); } catch (e) {}
    tuner.stream = null;
    tuner.node = null;
    document.getElementById("tuner-mic").disabled = false;
    document.getElementById("tuner-stop").disabled = true;
  }

  document.getElementById("look").addEventListener("click", function () {
    var cur = document.documentElement.getAttribute("data-look") || look;
    look = (cur === "charcoal" || cur === "black") ? "paper" : "charcoal";
    var p = read(HUB); if (!p || typeof p !== "object" || Array.isArray(p)) p = { schemaVersion: 1 };
    p.schemaVersion = 1;
    p.look = look;
    write(HUB, p);
    applyLook(look);
  });
  window.addEventListener("storage", function (e) {
    if (e.key === HUB || e.key === null) { look = readLook() || sysLook(); applyLook(look); }
  });
  try {
    var mq = window.matchMedia && matchMedia("(prefers-color-scheme: dark)");
    if (mq && mq.addEventListener) mq.addEventListener("change", function () { if (!readLook()) { look = sysLook(); applyLook(look); } });
  } catch (e) {}

  // Views and deep links: #practice, #tools, #tools/reference-tone, #tools/metronome, #tools/tuner (home = no hash)
  var APP_NAME = "RiffReady Music Practice";
  var VIEWS = { practice: "Practice", tools: "Tools" };
  var TOOLS = { "reference-tone": { id: "tool-reference-tone", label: "Reference tone" }, "metronome": { id: "tool-metronome", label: "Metronome" }, "tuner": { id: "tool-tuner", label: "Chromatic tuner" } };
  var lastHash = null;

  function showView(name) {
    document.querySelectorAll(".tab").forEach(function (b) {
      var on = b.getAttribute("data-panel") === name;
      b.classList.toggle("on", on);
      if (on) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    });
    document.querySelectorAll(".panel").forEach(function (p) {
      var on = p.id === "panel-" + name;
      p.classList.toggle("on", on);
      p.hidden = !on;
    });
  }
  function setTitle(part) { document.title = part ? part + " \u00b7 " + APP_NAME : APP_NAME; }
  function focusEl(el) {
    if (!el) return;
    el.setAttribute("tabindex", "-1");
    try { el.focus(); } catch (e) {}
    if (el.scrollIntoView) el.scrollIntoView({ block: "start" });
  }
  function replaceHash(h) {
    try { history.replaceState(null, "", h || location.pathname + location.search); } catch (e) {}
    lastHash = location.hash;
  }
  function applyRoute(initial) {
    var h = location.hash;
    if (!initial && h === lastHash) return;
    lastHash = h;
    var raw = "";
    try { raw = decodeURIComponent(h.slice(1)); } catch (e) { raw = "\u0000"; }
    if (!raw) { showView("practice"); setTitle(null); if (!initial) focusEl(document.getElementById("practice-h")); return; }
    var seg = raw.toLowerCase().split("/"), view = seg[0], item = seg.slice(1).join("/");
    if (!Object.prototype.hasOwnProperty.call(VIEWS, view)) {
      if (document.getElementById(raw)) return; // in-page anchor such as the skip link
      showView("practice"); setTitle(null); replaceHash("");
      setStatus("That link did not match a page here. Showing Practice.");
      return;
    }
    showView(view);
    if (view === "tools" && item) {
      var t = Object.prototype.hasOwnProperty.call(TOOLS, item) ? TOOLS[item] : null;
      if (t) { setTitle(t.label + " \u00b7 Tools"); if (!initial) focusEl(document.getElementById(t.id)); else document.getElementById(t.id).scrollIntoView(); return; }
      setStatus("That tool was not found. Showing Tools.");
      replaceHash("#tools");
    } else if (item) {
      setStatus("That link was only partly recognised. Showing " + VIEWS[view] + ".");
      replaceHash("#" + view);
    }
    setTitle(VIEWS[view]);
    if (!initial) focusEl(document.getElementById(view === "practice" ? "practice-h" : "tools-h"));
  }
  function go(view, item) {
    var h = "#" + view + (item ? "/" + item : "");
    if (location.hash !== h) history.pushState(null, "", h);
    applyRoute(false);
  }
  document.querySelectorAll(".tab").forEach(function (btn) {
    btn.addEventListener("click", function () { go(btn.getAttribute("data-panel")); });
  });
  window.addEventListener("popstate", function () { applyRoute(false); });
  window.addEventListener("hashchange", function () { applyRoute(false); });

  var engineReady = null;
  function ensureEngine() {
    if (!engineReady) {
      engineReady = loadAlphaTab().catch(function (e) {
        engineReady = null;
        setStatus(e && e.message ? e.message : "Engine failed to start");
        throw e;
      });
    }
    return engineReady;
  }

  document.getElementById("import-file").addEventListener("change", function (ev) {
    var f = ev.target.files && ev.target.files[0];
    if (!f) return;
    if (f.size > 50 * 1024 * 1024) { setStatus("That file is over 50 MB. Choose a smaller score."); ev.target.value = ""; return; }
    var reader = new FileReader();
    reader.onload = function () {
      ensureEngine().then(function () {
        try {
          var name = (f.name || "").toLowerCase();
          if (name.endsWith(".tex") || name.endsWith(".atx")) atApi.tex(String(reader.result));
          else atApi.load(new Uint8Array(reader.result));
          setStatus("Imported");
        } catch (e) {
          setStatus("Import failed");
        }
      }).catch(function () {});
    };
    reader.onerror = function () { setStatus("Could not read that file."); };
    reader.readAsArrayBuffer(f);
    ev.target.value = "";
  });

  document.getElementById("export-tex").addEventListener("click", function () {
    if (!atApi) return;
    try {
      var tex = atApi.score ? atApi.score.toAlphaTex() : vendor.demo;
      var a = document.createElement("a");
      a.download = "score.alphatex";
      a.href = URL.createObjectURL(new Blob([tex], { type: "text/plain;charset=utf-8" }));
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) {
      setStatus("Export failed");
    }
  });

  document.getElementById("btn-play").addEventListener("click", function () {
    unlockAudio().then(function () {
      document.getElementById("audio-hint").hidden = true;
      return ensureEngine();
    }).then(function () {
      if (atApi) atApi.play();
    }).catch(function () {});
  });
  document.getElementById("btn-pause").addEventListener("click", function () { if (atApi) atApi.pause(); });
  document.getElementById("btn-stop").addEventListener("click", function () {
    if (atApi) atApi.stop();
    if (!metro.on) releaseWakeLock();
  });
  document.getElementById("speed").addEventListener("input", function (e) {
    if (atApi) atApi.playbackSpeed = Number(e.target.value) / 100;
  });

  document.getElementById("metro-start").addEventListener("click", function () {
    unlockAudio().then(function () {
      metro.bpm = Math.max(30, Math.min(240, Number(document.getElementById("metro-bpm").value) || 96));
      metro.on = true;
      metro.next = audio.ctx.currentTime + 0.05;
      document.getElementById("metro-start").disabled = true;
      document.getElementById("metro-stop").disabled = false;
      requestWakeLock();
      scheduleMetro();
    });
  });
  document.getElementById("metro-stop").addEventListener("click", function () {
    metro.on = false;
    if (metro.timer) cancelAnimationFrame(metro.timer);
    metro.timer = null;
    metro.next = 0;
    document.getElementById("metro-start").disabled = false;
    document.getElementById("metro-stop").disabled = true;
    if (!scorePlaying) releaseWakeLock();
  });
  document.getElementById("metro-tap").addEventListener("click", function () {
    var now = Date.now();
    metro.tap = metro.tap.filter(function (t) { return now - t < 3000; });
    metro.tap.push(now);
    if (metro.tap.length >= 2) {
      var gaps = [];
      for (var i = 1; i < metro.tap.length; i++) gaps.push(metro.tap[i] - metro.tap[i - 1]);
      var avg = gaps.reduce(function (a, b) { return a + b; }, 0) / gaps.length;
      var bpm = Math.round(60000 / avg);
      bpm = Math.max(30, Math.min(240, bpm));
      document.getElementById("metro-bpm").value = bpm;
      metro.bpm = bpm;
    }
  });

  document.getElementById("tuner-mic").addEventListener("click", startTuner);
  document.getElementById("tuner-stop").addEventListener("click", stopTuner);

  document.addEventListener("visibilitychange", function () {
    if (document.hidden) pauseForBackground();
    else requestWakeLock();
  });
  window.addEventListener("pagehide", pauseForBackground);

  buildTones();
  setStatus("Import a score or tap play for the demo");
  applyRoute(true);
  // Show the demo score without waiting for a tap; the engine is large, so start it after first paint.
  setTimeout(function () { ensureEngine().catch(function () {}); }, 300);
})();