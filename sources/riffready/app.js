(function () {
  "use strict";
  var APP_ID = "riffready-music-practice";
  var KEY = "omn.apps.riffready-music-practice.v1";
  var HUB = "hub.prefs.v1";
  var LOOKS = ["auto", "paper", "charcoal", "black"];
  var vendor = JSON.parse(document.getElementById("rr-vendor").textContent);
  var samples = vendor.samples || [];
  var atApi = null;
  var audio = { ctx: null, unlocked: false };
  var metro = { on: false, next: 0, timer: null, bpm: 96, tap: [] };
  var tuner = { stream: null, node: null, anim: 0 };
  var wake = { sentinel: null };
  var scorePlaying = false;
  var transposeSemi = 0;
  var loopOn = false;
  var activeSampleId = null;

  function read(k) {
    try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; }
  }
  function write(k, v) {
    try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; }
  }
  function prefKey() {
    return OmnevumDemo.storageKey(APP_ID, KEY);
  }
  function loadPrefs() {
    return read(prefKey()) || {};
  }
  function savePrefs(patch) {
    var p = loadPrefs();
    Object.keys(patch).forEach(function (k) { p[k] = patch[k]; });
    write(prefKey(), p);
  }
  var look = (read(HUB) || {}).look;
  if (LOOKS.indexOf(look) < 0) look = "auto";
  document.documentElement.setAttribute("data-look", look);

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

  function sampleById(id) {
    for (var i = 0; i < samples.length; i++) {
      if (samples[i].id === id) return samples[i];
    }
    return samples[0] || null;
  }

  function applyLoopState() {
    if (!atApi) return;
    var box = document.getElementById("loop-on");
    loopOn = !!(box && box.checked);
    if (loopOn && atApi.endTick > 0) {
      var end = Math.max(480, Math.floor(atApi.endTick / 3));
      atApi.playbackRange = { startTick: 0, endTick: end };
      atApi.isLooping = true;
    } else {
      atApi.playbackRange = null;
      atApi.isLooping = false;
    }
    savePrefs({ loopOn: loopOn });
  }

  function applyTranspose() {
    if (!atApi) return;
    try { atApi.setChannelTranspositionPitch(0, transposeSemi); } catch (e) {}
    var el = document.getElementById("transpose-val");
    if (el) el.textContent = String(transposeSemi);
    savePrefs({ transposeSemi: transposeSemi });
  }

  function afterScoreReady() {
    applyTranspose();
    applyLoopState();
    enableTransport(true);
  }

  function loadSampleTex(tex, sampleMeta) {
    return ensureEngine().then(function () {
      atApi.tex(tex);
      if (sampleMeta) {
        activeSampleId = sampleMeta.id;
        var lic = document.getElementById("sample-license");
        if (lic) lic.textContent = sampleMeta.license || "";
        savePrefs({ sampleId: sampleMeta.id });
      }
      setStatus("Loaded sample");
    });
  }

  function buildSampleList() {
    var list = document.getElementById("sample-list");
    if (!list || !samples.length) return;
    list.textContent = "";
    samples.forEach(function (s) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn sample-btn";
      btn.textContent = s.title;
      btn.setAttribute("aria-label", s.title + ". " + (s.hint || ""));
      btn.setAttribute("data-demo-tour", "sample");
      (function (meta) {
        btn.addEventListener("click", function () {
          loadSampleTex(meta.tex, meta).catch(function () {});
        });
      })(s);
      list.appendChild(btn);
    });
  }

  OmnevumDemo.configure({
    strings: { tourSkip: "Skip tour", tourNext: "Next", tourDone: "Play" }
  });

  function riffreadyDemoUi() {
    var strip = document.getElementById("rr-demo-strip");
    var exitBtn = document.getElementById("rr-demo-exit");
    var dlg = document.getElementById("rr-tour");
    var titleEl = document.getElementById("rr-tour-title");
    var bodyEl = document.getElementById("rr-tour-body");
    var nextBtn = document.getElementById("rr-tour-next");
    var skipBtn = document.getElementById("rr-tour-skip");
    var tourCtl = null;

    function closeTour() {
      if (dlg && dlg.open) dlg.close();
      OmnevumDemo.clearHighlights();
    }

    exitBtn.addEventListener("click", function () {
      OmnevumDemo.endSession(APP_ID);
    });

    return {
      showStep: function (step, i, total, ctl) {
        tourCtl = ctl;
        titleEl.textContent = step.title || "";
        bodyEl.textContent = step.body || "";
        skipBtn.textContent = ctl.labels.skip;
        nextBtn.textContent = ctl.isLast ? ctl.labels.done : ctl.labels.next;
        if (!dlg._rrWired) {
          dlg._rrWired = true;
          nextBtn.addEventListener("click", function () { if (tourCtl) tourCtl.onNext(); });
          skipBtn.addEventListener("click", function () { if (tourCtl) tourCtl.onSkip(); });
          dlg.addEventListener("cancel", function (e) {
            e.preventDefault();
            if (tourCtl) tourCtl.onSkip();
          });
          dlg.addEventListener("keydown", function (e) {
            if (e.key === "Escape") { e.preventDefault(); if (tourCtl) tourCtl.onSkip(); }
          });
        }
        if (typeof dlg.showModal === "function") dlg.showModal();
        nextBtn.focus();
      },
      close: closeTour
    };
  }

  var rrDemoAdapter = riffreadyDemoUi();

  OmnevumDemo._uiSetDemoActive = function (appId, on, meta) {
    if (appId !== APP_ID) return;
    var strip = document.getElementById("rr-demo-strip");
    if (!strip) return;
    strip.hidden = !on;
    if (on && meta) {
      if (meta.title) document.getElementById("rr-demo-strip-title").textContent = meta.title;
      if (meta.body) document.getElementById("rr-demo-strip-body").textContent = meta.body;
    }
  };

  var TOUR = [
    { title: "Setlist", body: "Pick a sample tab. Public domain or original only.", target: "#sample-list", panel: "practice" },
    { title: "Playback", body: "Play the piece. Tap once to wake audio.", target: "#btn-play", panel: "practice" },
    { title: "Slow down", body: "Drag speed while you learn a passage.", target: "#speed", panel: "practice" },
    { title: "Loop a phrase", body: "Repeat the opening bars until it sticks.", target: "#loop-on", panel: "practice" },
    { title: "Transpose", body: "Shift pitch in semitones without retuning.", target: "#transpose-up", panel: "practice" },
    { title: "Metronome", body: "Lock tempo by number or tap.", target: "#metro-bpm", panel: "tools" },
    { title: "Tune", body: "Use reference tones or an optional mic.", target: "#tone-grid", panel: "tools" }
  ];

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
        enableUserInteraction: true,
        soundFont: b64ToBytes(vendor.sf3).buffer
      },
      display: {
        layoutMode: "horizontal",
        stretchForce: 0.8,
        resources: { workers: { script: workerUrl } }
      }
    };
    if (alphaTab.Environment) alphaTab.Environment.scriptFile = coreUrl;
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
      afterScoreReady();
    });
    api.scoreLoaded.on(function () {
      setStatus("Loaded");
      afterScoreReady();
    });
    api.error.on(function (e) {
      setStatus(e && e.message ? e.message : "Load failed");
    });
    atApi = api;
    var startTex = vendor.demo;
    var prefs = loadPrefs();
    if (prefs.sampleId) {
      var sm = sampleById(prefs.sampleId);
      if (sm) startTex = sm.tex;
    }
    transposeSemi = Number(prefs.transposeSemi) || 0;
    loopOn = !!prefs.loopOn;
    var loopBox = document.getElementById("loop-on");
    if (loopBox) loopBox.checked = loopOn;
    api.tex(startTex);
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
    look = LOOKS[(LOOKS.indexOf(look) + 1) % LOOKS.length];
    if (!OmnevumDemo.isActive(APP_ID)) {
      var p = read(HUB) || { schemaVersion: 1 };
      p.look = look;
      write(HUB, p);
    }
    document.documentElement.setAttribute("data-look", look);
  });

  document.querySelectorAll(".tab").forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.querySelectorAll(".tab").forEach(function (b) { b.classList.remove("on"); b.removeAttribute("aria-current"); });
      document.querySelectorAll(".panel").forEach(function (p) { p.classList.remove("on"); p.hidden = true; });
      btn.classList.add("on");
      btn.setAttribute("aria-current", "page");
      var panel = document.getElementById("panel-" + btn.getAttribute("data-panel"));
      panel.classList.add("on");
      panel.hidden = false;
    });
  });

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
  document.getElementById("loop-on").addEventListener("change", applyLoopState);
  document.getElementById("transpose-down").addEventListener("click", function () {
    transposeSemi = Math.max(-12, transposeSemi - 1);
    applyTranspose();
  });
  document.getElementById("transpose-up").addEventListener("click", function () {
    transposeSemi = Math.min(12, transposeSemi + 1);
    applyTranspose();
  });
  document.getElementById("transpose-reset").addEventListener("click", function () {
    transposeSemi = 0;
    applyTranspose();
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

  buildSampleList();
  buildTones();
  (function () {
    var initPrefs = loadPrefs();
    if (initPrefs.sampleId) {
      var sm0 = sampleById(initPrefs.sampleId);
      if (sm0) {
        var lic = document.getElementById("sample-license");
        if (lic) lic.textContent = sm0.license || "";
      }
    }
  })();

  OmnevumDemo.onAfterExit = function () { window.location.reload(); };

  var practiceRoom = {
    banner: { title: "Practice room", body: "Demo scores only. Your imports stay separate." },
    tourSteps: TOUR,
    adapter: rrDemoAdapter,
    onEnter: function () {
      var first = samples[0];
      if (first) loadSampleTex(first.tex, first).catch(function () {});
    },
    onDone: function () { setStatus("Demo tour finished"); }
  };
  OmnevumDemo.registerBeginHooks(APP_ID, practiceRoom);
  document.getElementById("omnDemoEntry").addEventListener("click", function () {
    OmnevumDemo.beginSession(APP_ID, practiceRoom);
  });

  if (OmnevumDemo.isActive(APP_ID)) {
    OmnevumDemo._uiSetDemoActive(APP_ID, true, {
      title: "Practice room",
      body: "Demo scores only. Your imports stay separate."
    });
  }

  function exportAppData() {
    var payload = {
      app: APP_ID,
      schemaVersion: 1,
      exportedAt: new Date().toISOString(),
      prefs: loadPrefs()
    };
    try {
      if (atApi && atApi.score && typeof atApi.score.toAlphaTex === "function") {
        payload.currentScoreAlphaTex = atApi.score.toAlphaTex();
      }
    } catch (e) {}
    var a = document.createElement("a");
    a.download = "riffready-backup.json";
    a.href = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }));
    a.click();
    URL.revokeObjectURL(a.href);
    setStatus("Exported");
  }

  document.getElementById("export-app-data").addEventListener("click", exportAppData);

  document.getElementById("factory-reset").addEventListener("click", function () {
    if (this.dataset.omnReset) return;
    var exported = window.confirm(
      "Export first if you need a backup (use Export data). Delete all RiffReady data on this device?"
    );
    if (!exported) return;
    if (window.prompt("Type DELETE") !== "DELETE") return;
    OmnevumDemo.factoryReset(APP_ID, [KEY]);
    window.location.reload();
  });

  setStatus("");
})();
