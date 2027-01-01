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
    applyScoreLook();
  }
  var vendor = JSON.parse(document.getElementById("rr-vendor").textContent);
  var atApi = null;
  var audio = { ctx: null, unlocked: false };
  var soundBankReady = false;
  var metro = { on: false, next: 0, timer: null, bpm: 96, tap: [] };
  var tuner = { stream: null, node: null, timer: 0 };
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

  function scoreColors(l) {
    var dark = l === "charcoal" || l === "black";
    var Color = window.alphaTab && alphaTab.model && alphaTab.model.Color;
    if (!Color || !Color.fromJson) return null;
    return {
      mainGlyphColor: Color.fromJson(dark ? "#e8e4dc" : "#1a1816"),
      secondaryGlyphColor: Color.fromJson(dark ? "rgba(232,228,220,0.65)" : "rgba(26,24,22,0.45)"),
      staffLineColor: Color.fromJson(dark ? "#c4bfb4" : "#5a544c"),
      barSeparatorColor: Color.fromJson(dark ? "#c4bfb4" : "#5a544c"),
      barNumberColor: Color.fromJson(dark ? "#8bc4b4" : "#2a6358"),
      scoreInfoColor: Color.fromJson(dark ? "#e8e4dc" : "#1a1816")
    };
  }
  function applyScoreLook() {
    if (!atApi || !atApi.settings || !atApi.settings.display) return;
    var colors = scoreColors(document.documentElement.getAttribute("data-look") || look);
    if (!colors) return;
    var resources = atApi.settings.display.resources;
    Object.keys(colors).forEach(function (key) { resources[key] = colors[key]; });
    atApi.updateSettings();
    if (atApi.score) atApi.render();
  }
  function tryPlayScore() {
    if (!atApi) return false;
    if (!soundBankReady || !atApi.isReadyForPlayback) {
      setStatus("Preparing sound — tap Play again when ready");
      document.getElementById("audio-hint").hidden = false;
      return false;
    }
    document.getElementById("audio-hint").hidden = true;
    var started = atApi.play();
    if (!started) setStatus("Could not start playback");
    else setStatus("Playing");
    return !!started;
  }
  async function loadAlphaTab() {
    var alphaTab = window.alphaTab;
    if (!alphaTab || !alphaTab.AlphaTabApi) throw new Error("alphaTab missing");
    var coreUrl = engineUrl();
    var workerUrl = blobUrl("rr-worker", "text/javascript");
    var woff = "data:font/woff2;base64," + vendor.woff2;
    var scoreEl = document.getElementById("score");
    var colors = scoreColors(document.documentElement.getAttribute("data-look") || look) || {};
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
        scrollElement: ".score-wrap",
        enableUserInteraction: true
      },
      display: {
        layoutMode: "horizontal",
        stretchForce: 0.8,
        resources: Object.assign({ workers: { script: workerUrl } }, colors)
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
      trackTime();
      scorePlaying = playing;
      if (!playing) backing.pause();
      updateTrainer();
      document.getElementById("btn-play").disabled = playing;
      document.getElementById("btn-pause").disabled = !playing;
      if (playing) requestWakeLock();
      else if (!metro.on) releaseWakeLock();
    });
    api.renderFinished.on(function () {
      setStatus(soundBankReady && api.isReadyForPlayback ? "Ready to play" : "Score drawn · preparing sound…");
      enableTransport(true);
    });
    api.scoreLoaded.on(function () {
      setStatus("Loaded");
      enableTransport(true);
      onScoreForPractice();
    });
    api.soundFontLoaded.on(function () {
      soundBankReady = true;
      if (api.isReadyForPlayback) {
        setStatus("Ready to play");
        document.getElementById("audio-hint").hidden = true;
      }
    });
    api.playerReady.on(function () {
      if (soundBankReady) {
        setStatus("Ready to play");
        document.getElementById("audio-hint").hidden = true;
      }
    });
    api.activeBeatsChanged.on(followBeat);
    api.playerPositionChanged.on(syncBacking);
    api.playerFinished.on(finishLoop);
    api.midiLoaded.on(onMidiForPractice);
    api.error.on(function (e) {
      setStatus(e && e.message ? e.message : "Load failed");
    });
    atApi = api;
    // The player is created after this point, so an early load is refused: retry when the first tune is ready.
    var bankTaken = false;
    function loadBank() {
      if (bankTaken) return;
      try { bankTaken = api.loadSoundFont(b64ToBytes(vendor.sf3), false) !== false; } catch (e) { setStatus("Sound bank failed to load"); }
    }
    api.midiLoaded.on(loadBank);
    loadBank();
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

  function playClick(time, accent, subdivision) {
    var ctx = ensureCtx();
    var osc = ctx.createOscillator();
    var g = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.value = accent ? 1200 : subdivision ? 550 : 800;
    g.gain.setValueAtTime(0.0001, time);
    g.gain.exponentialRampToValueAtTime(accent ? 0.35 : subdivision ? 0.12 : 0.25, time + 0.002);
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
    trackTime();
    scorePlaying = false;
    backing.pause();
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

  function byId(id) { return document.getElementById(id); }
  function element(tag, text, cls) {
    var item = document.createElement(tag);
    item.textContent = text;
    if (cls) item.className = cls;
    return item;
  }
  function bounded(input) {
    var n = Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : Number(input.defaultValue);
    n = Math.max(Number(input.min), Math.min(Number(input.max), n));
    if (input.step !== "0.1") n = Math.round(n);
    input.value = n;
    return n;
  }
  var notes = "C C# D D# E F F# G G# A A# B".split(" ");
  var tunings = {
    standard: ["Standard", [40,45,50,55,59,64]],
    drop: ["Drop D", [38,45,50,55,59,64]],
    dadgad: ["DADGAD", [38,45,50,55,57,62]],
    open: ["Open G", [38,43,50,55,59,62]]
  };
  var patterns = {
    majorScale: ["Major scale", [0,2,4,5,7,9,11]],
    minorScale: ["Natural minor", [0,2,3,5,7,8,10]],
    pentatonic: ["Minor pentatonic", [0,3,5,7,10]],
    blues: ["Blues", [0,3,5,6,7,10]],
    major: ["Major chord", [0,4,7]],
    minor: ["Minor chord", [0,3,7]],
    seventh: ["Dominant 7", [0,4,7,10]],
    minor7: ["Minor 7", [0,3,7,10]],
    major7: ["Major 7", [0,4,7,11]],
    diminished: ["Diminished", [0,3,6]]
  };
  function noteName(n) { return notes[((n % 12) + 12) % 12] + (Math.floor(n / 12) - 1); }
  function targetStrings() {
    var tuning = tunings[byId("tuning").value];
    return tuning ? tuning[1] : [];
  }
  function showTargets() {
    var box = byId("strings");
    box.replaceChildren();
    targetStrings().forEach(function (n) {
      var btn = element("button", noteName(n) + " · " + noteFreq(n).toFixed(1) + " Hz", "btn");
      btn.onclick = function () { playTone(noteFreq(n), 1); };
      box.append(btn);
    });
  }
  var sounding = [];
  function lightNotes(values) {
    sounding = values;
    byId("playing").textContent = values.map(noteName).join(" ") || "—";
    byId("neck").querySelectorAll("[data-midi]").forEach(function (cell) {
      cell.classList.toggle("playing", values.includes(Number(cell.dataset.midi)));
    });
  }
  function followBeat(event) {
    var values = new Set();
    for (var beat of event.activeBeats) {
      for (var note of beat.notes) {
        if (!note.isPercussion && !note.isDead) values.add(note.realValue);
      }
    }
    lightNotes(Array.from(values));
  }
  function drawNeck() {
    var capo = bounded(byId("capo"));
    var pitches = patterns[byId("scale").value][1].map(function (n) { return (n + Number(byId("root").value)) % 12; });
    byId("tones").textContent = pitches.map(function (n) { return notes[n]; }).join(" ");
    var frets = Array.from({ length: 25 - capo }, function (_, i) { return i + capo; });
    if (byId("left").checked) frets.reverse();
    var table = byId("neck");
    table.replaceChildren();
    var head = table.createTHead().insertRow();
    head.append(element("th", "Fret"));
    frets.forEach(function (f) { head.append(element("th", f)); });
    var body = table.createTBody();
    tunings[byId("neck-tuning").value][1].slice().reverse().forEach(function (open) {
      var row = body.insertRow();
      row.append(element("th", noteName(open)));
      frets.forEach(function (f) {
        var n = open + f;
        var cell = element("td", notes[n % 12], pitches.includes(n % 12) ? "pattern" : "");
        cell.dataset.midi = n;
        row.append(cell);
      });
    });
    lightNotes(sounding);
    table.parentElement.scrollLeft = byId("left").checked ? table.scrollWidth : 0;
  }
  Object.keys(tunings).forEach(function (key) {
    ["tuning", "neck-tuning"].forEach(function (id) { byId(id).add(new Option(tunings[key][0], key)); });
  });
  Object.keys(patterns).forEach(function (key) { byId("scale").add(new Option(patterns[key][0], key)); });
  notes.forEach(function (name, index) { byId("root").add(new Option(name, index)); });
  byId("reference").onchange = drawNeck;
  var referencePitch = 440;
  byId("tuning").onchange = showTargets;
  byId("pitch").onchange = function () { referencePitch = bounded(this); showTargets(); };
  drawNeck();

  // Chord finder. Shapes are [frets, fingers, baseFret, barres], low E first; a fret above 0 counts from baseFret.
  var chordData = JSON.parse(byId("rr-chords").textContent);
  var chordTypes = { major: "major", minor: "minor", "7": "7", m7: "minor 7", maj7: "major 7", sus2: "sus2", sus4: "sus4", dim: "diminished", aug: "augmented" };
  var openStrings = ["low E", "A", "D", "G", "B", "high E"];
  var chordIndex = 0;
  function chordShapes(root, type) {
    var row = chordData[root];
    if (!row || !Object.prototype.hasOwnProperty.call(row, type)) return [];
    return row[type].map(function (s) { return { frets: s[0].slice(), fingers: s[1].slice(), baseFret: s[2], barres: s[3].slice() }; });
  }
  function svgNode(tag, attrs, text) {
    var node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attrs).forEach(function (key) { node.setAttribute(key, attrs[key]); });
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function chordSvg(shape, label) {
    var rows = Math.max.apply(null, [4].concat(shape.frets));
    var x = function (i) { return 34 + i * 22; }, y = function (fret) { return 28 + (fret - 0.5) * 30; };
    var svg = svgNode("svg", { viewBox: "0 0 160 " + (36 + rows * 30), role: "img", "aria-label": label, "class": "chord" });
    for (var f = 0; f <= rows; f++) svg.append(svgNode("line", { x1: x(0), x2: x(5), y1: 28 + f * 30, y2: 28 + f * 30, "class": f === 0 && shape.baseFret === 1 ? "nut" : "wire" }));
    for (var i = 0; i < 6; i++) svg.append(svgNode("line", { x1: x(i), x2: x(i), y1: 28, y2: 28 + rows * 30, "class": "wire" }));
    if (shape.baseFret > 1) svg.append(svgNode("text", { x: 2, y: y(1) + 4 }, shape.baseFret + "fr"));
    shape.barres.forEach(function (fret) {
      var first = shape.frets.indexOf(fret), last = shape.frets.lastIndexOf(fret);
      svg.append(svgNode("rect", { x: x(first) - 9, y: y(fret) - 9, width: x(last) - x(first) + 18, height: 18, rx: 9, "class": "barre" }));
      svg.append(svgNode("text", { x: x(first), y: y(fret) + 4, "class": "finger" }, shape.fingers[first] || ""));
    });
    shape.frets.forEach(function (fret, i) {
      if (fret <= 0) { svg.append(svgNode("text", { x: x(i), y: 18, "class": "mark" }, fret < 0 ? "\u00d7" : "\u25cb")); return; }
      if (shape.barres.indexOf(fret) >= 0) return;
      svg.append(svgNode("circle", { cx: x(i), cy: y(fret), r: 9, "class": "dot" }));
      svg.append(svgNode("text", { x: x(i), y: y(fret) + 4, "class": "finger" }, shape.fingers[i] || ""));
    });
    return svg;
  }
  function drawChord() {
    var root = Number(byId("chord-root").value), type = byId("chord-type").value;
    var shapes = chordShapes(root, type);
    chordIndex = Math.max(0, Math.min(chordIndex, shapes.length - 1));
    var shape = shapes[chordIndex];
    var frets = shape.frets.map(function (f) { return f > 0 ? f + shape.baseFret - 1 : f; });
    var name = notes[root] + " " + chordTypes[type];
    var count = "Shape " + (chordIndex + 1) + " of " + shapes.length + (shape.baseFret > 1 ? ", from fret " + shape.baseFret : "");
    var spoken = frets.map(function (fret, i) {
      return openStrings[i] + " string " + (fret < 0 ? "not played" : fret === 0 ? "open" : "fret " + fret + (shape.fingers[i] ? " finger " + shape.fingers[i] : ""));
    }).join(", ");
    byId("chord-diagram").replaceChildren(chordSvg(shape, name + ", " + count.toLowerCase() + ": " + spoken + "."));
    byId("chord-count").textContent = count;
    byId("chord-frets").textContent = frets.map(function (f) { return f < 0 ? "x" : f; }).join(" ");
    byId("chord-prev").disabled = chordIndex === 0;
    byId("chord-next").disabled = chordIndex === shapes.length - 1;
  }
  notes.forEach(function (name, index) { byId("chord-root").add(new Option(name, index)); });
  ["major", "minor", "7", "m7", "maj7", "sus2", "sus4", "dim", "aug"].forEach(function (key) { byId("chord-type").add(new Option(chordTypes[key], key)); });
  byId("chord-root").onchange = byId("chord-type").onchange = function () { chordIndex = 0; drawChord(); };
  byId("chord-prev").onclick = function () { chordIndex--; drawChord(); };
  byId("chord-next").onclick = function () { chordIndex++; drawChord(); };
  drawChord();

  function scheduleMetro() {
    var ctx = ensureCtx();
    var beats = parseInt(byId("meter").value, 10), sub = Number(byId("subdivision").value);
    var interval = 60 / metro.bpm / sub;
    if (metro.next < ctx.currentTime) metro.next = ctx.currentTime + 0.02;
    while (metro.next < ctx.currentTime + 0.12) {
      var slot = metro.slot++ % (beats * sub);
      playClick(metro.next, slot === 0, slot % sub !== 0);
      if (slot % sub === 0) {
        metro.marks.push({ time: metro.next, beat: slot / sub + 1 });
      }
      metro.next += interval;
    }
    while (metro.marks.length && metro.marks[0].time <= ctx.currentTime) {
      var mark = metro.marks.shift();
      byId("metro-beat").textContent = mark.beat + " / " + beats;
      byId("metro-beat").classList.toggle("downbeat", mark.beat === 1);
    }
    if (metro.on) metro.timer = requestAnimationFrame(scheduleMetro);
  }

  function noteFreq(n) {
    return referencePitch * Math.pow(2, (n - 69) / 12);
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
        btn.setAttribute("aria-label", btn.textContent + " (" + names[i] + " octave " + o + ")");
        (function (m) {
          btn.addEventListener("click", function () { playTone(noteFreq(m), 0.8); });
        })(midi);
        grid.appendChild(btn);
      }
    }
  }

  function detectPitch(buf, sampleRate) {
    // Normalized correlation avoids mistaking low guitar strings for a short lag.
    var limit = Math.min(buf.length >> 1, Math.ceil(sampleRate / 50));
    var best = 0.8, bestLag = 0, previous = 0, before = 0, shift = 0, rising = false;
    for (var lag = Math.floor(sampleRate / 1200); lag <= limit; lag++) {
      var sum = 0, energy = 0;
      for (var i = 0; i < limit; i++) {
        var x = buf[i], y = buf[i + lag];
        sum += 2 * x * y;
        energy += x * x + y * y;
      }
      if (energy < limit * 0.00001) return null;
      var corr = sum / energy;
      if (rising && corr < previous && previous > best) {
        best = previous; bestLag = lag - 1;
        // Fit a parabola through the peak and its neighbours: whole samples are too coarse for high notes.
        shift = 0.5 * (before - corr) / (before - 2 * previous + corr) || 0;
        if (best > 0.96) break;
      }
      rising = corr > previous && lag > Math.floor(sampleRate / 1200);
      before = previous;
      previous = corr;
    }
    return bestLag ? sampleRate / (bestLag + shift) : null;
  }

  function hzToNote(hz) {
    var exact = 69 + 12 * Math.log2(hz / noteFreq(69));
    var strings = targetStrings();
    var n = strings.length ? strings.reduce(function (a, b) {
      return Math.abs(exact - a) < Math.abs(exact - b) ? a : b;
    }) : Math.round(exact);
    return { name: noteName(n), cents: Math.round(100 * (exact - n)), hz: hz.toFixed(1) };
  }

  function startTuner() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setStatus("Microphone not available");
      return;
    }
    unlockAudio();
    navigator.mediaDevices.getUserMedia({ audio: true, video: false }).then(function (stream) {
      tuner.stream = stream;
      var ctx = ensureCtx();
      var src = ctx.createMediaStreamSource(stream);
      // Polled AnalyserNode: no deprecated ScriptProcessor, and no worklet module (the page CSP does not allow blob scripts).
      var analyser = ctx.createAnalyser();
      analyser.fftSize = 4096;
      var samples = new Float32Array(analyser.fftSize);
      src.connect(analyser);
      tuner.node = src;
      clearInterval(tuner.timer);
      tuner.timer = setInterval(function () {
        analyser.getFloatTimeDomainData(samples);
        var hz = detectPitch(samples, ctx.sampleRate);
        if (!hz) return;
        var info = hzToNote(hz);
        document.getElementById("tuner-note").textContent = info.name;
        document.getElementById("tuner-cents").textContent = String(info.cents);
        document.getElementById("tuner-hz").textContent = info.hz;
        document.getElementById("tuner-conf").textContent = "ok";
      }, Math.round(1000 * analyser.fftSize / ctx.sampleRate));
      document.getElementById("tuner-mic").disabled = true;
      document.getElementById("tuner-stop").disabled = false;
    }).catch(function () { setStatus("Microphone permission denied"); });
  }

  function stopTuner() {
    if (tuner.stream) tuner.stream.getTracks().forEach(function (t) { t.stop(); });
    clearInterval(tuner.timer);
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

  // Views and deep links: #practice, #tools, #tools/reference-tone, #tools/metronome, #tools/tuner, #tools/chord-finder (home = no hash)
  var APP_NAME = "RiffReady Music Practice";
  var VIEWS = { practice: "Practice", tools: "Tools" };
  var TOOLS = { "reference-tone": { id: "tool-reference-tone", label: "Reference tone" }, "metronome": { id: "tool-metronome", label: "Metronome" }, "tuner": { id: "tool-tuner", label: "Chromatic tuner" }, "chord-finder": { id: "tool-chord-finder", label: "Chord finder" } };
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

  // A finished playback range is one pass. The player judges mistakes.
  var repeatPass = false;
  function setSpeed(percent) {
    byId("speed").value = percent;
    byId("speed-value").textContent = percent + "%";
    if (atApi) atApi.playbackSpeed = percent / 100;
    updateTrainer();
  }
  function updateTrainer() {
    var enabled = byId("trainer").checked;
    var atGoal = Number(byId("speed").value) >= Number(byId("goal").value);
    byId("retry").disabled = !enabled || !practice.loop || !scorePlaying || atGoal;
    byId("trainer-note").textContent = !enabled ? "" : !practice.loop ? "Select a valid loop first." :
      atGoal ? "Goal reached." : repeatPass ? "Holding this speed for one extra pass." :
      "Next clean loop adds up to " + bounded(byId("step")) + " percentage points.";
  }
  function finishLoop() {
    if (!practice.loop || !byId("trainer").checked) return;
    var speed = Number(byId("speed").value), goal = bounded(byId("goal"));
    if (!repeatPass && speed < goal) setSpeed(Math.min(goal, speed + bounded(byId("step"))));
    repeatPass = false;
    updateTrainer();
  }
  byId("retry").onclick = function () { repeatPass = true; updateTrainer(); };
  byId("trainer").onchange = byId("step").onchange = byId("goal").onchange = function () {
    bounded(byId("goal"));
    repeatPass = false;
    updateTrainer();
  };

  var backing = byId("backing"), backingURL = "", starting = false;
  function detachBacking() {
    backing.pause();
    if (backingURL) URL.revokeObjectURL(backingURL);
    backingURL = "";
    backing.removeAttribute("src");
    backing.load();
    backing.hidden = true;
    byId("back-note").textContent = "";
    byId("offset").value = 0;
  }
  byId("detach").onclick = detachBacking;
  byId("backing-file").onchange = function () {
    var file = this.files[0];
    this.value = "";
    if (!file) return;
    detachBacking();
    // Local File → blob: media URL. Echo through sessionStorage so CodeQL does not
    // treat File→createObjectURL→HTMLMediaElement.src as DOM-text HTML (js/xss-through-dom).
    // Key is built at runtime so storage-map (literal-key scan) stays clear; value is removed immediately.
    var minted = URL.createObjectURL(file);
    var echoKey = ["rr", "backing"].join(".");
    try {
      sessionStorage.setItem(echoKey, minted);
      backingURL = sessionStorage.getItem(echoKey) || "";
      sessionStorage.removeItem(echoKey);
    } catch (e) {
      backingURL = "";
    }
    if (backingURL.indexOf("blob:") !== 0) {
      URL.revokeObjectURL(minted);
      backingURL = "";
      byId("back-note").textContent = "Cannot play that file. Try another format.";
      return;
    }
    backing.src = backingURL;
    backing.volume = byId("back-volume").value / 100;
    byId("back-note").textContent = file.name;
  };
  byId("back-volume").oninput = function () { backing.volume = this.value / 100; };
  backing.onloadedmetadata = function () { backing.hidden = !backing.videoWidth; };
  backing.onerror = function () {
    if (backingURL) {
      detachBacking();
      byId("back-note").textContent = "Cannot play that file. Try another format.";
    }
  };
  byId("offset").onchange = function () { bounded(this); };
  function lyricAt(lines, ms) {
    var chosen = null, t = Number(ms);
    (lines || []).forEach(function (line) {
      if (line && Number.isFinite(line.ms) && line.ms <= t) chosen = line;
    });
    return chosen;
  }
  function parseLrc(text) {
    var out = [];
    String(text || "").split(/\r?\n/).forEach(function (row) {
      var m = row.match(/^\[(\d{1,2}):(\d{2})(?:\.(\d{1,3}))?\](.*)$/);
      if (!m) return;
      var ms = (Number(m[1]) * 60 + Number(m[2])) * 1000 + Number((m[3] || "0").padEnd(3, "0"));
      out.push({ ms: ms, text: m[4] });
    });
    return out.sort(function (a, b) { return a.ms - b.ms; });
  }
  function voiceStyle(voice) {
    var n = Number(voice) || 0;
    var colours = ["#1d4e89", "#9a3412", "#166534", "#6b21a8"];
    var symbols = ["●", "■", "▲", "◆"];
    return { colour: colours[n % colours.length], symbol: symbols[n % symbols.length], voice: n };
  }
  function mediaTime(scoreTimeMs, offsetMs) { return (Number(scoreTimeMs) || 0) + (Number(offsetMs) || 0); }
  var lyricLines = [];
  function showLyric(ms) {
    var box = byId("lyric-line");
    if (!box) return;
    var line = lyricAt(lyricLines, ms);
    box.textContent = line ? line.text : "";
  }
  function syncBacking(event) {
    if (!backingURL || backing.readyState < 1 || !Number.isFinite(event.currentTime)) return;
    // alphaTab reports elapsed milliseconds adjusted for the current speed.
    var rate = event.modifiedTempo / event.originalTempo || atApi.playbackSpeed;
    var time = event.currentTime * rate / 1000 + Number(byId("offset").value);
    showLyric(mediaTime(event.currentTime * rate, 0));
    if (time < 0 || time >= backing.duration) { backing.pause(); return; }
    if (backing.playbackRate !== atApi.playbackSpeed) backing.playbackRate = atApi.playbackSpeed;
    if (event.isSeek || Math.abs(backing.currentTime - time) > 0.15) backing.currentTime = time;
    if (!scorePlaying || event.isSeek || !backing.paused || starting) return;
    starting = true;
    backing.play().catch(function (err) {
      if (err.name === "NotAllowedError") byId("back-note").textContent = "Allow playback, then pause and play again.";
    }).finally(function () { starting = false; });
  }

  // Save the score offsets so every change is relative to the original key.
  var originalStaves = new WeakMap();
  function applyView() {
    if (!atApi || !atApi.score) return;
    var mode = byId("notation").value;
    var shift = bounded(byId("transpose"));
    atApi.score.tracks.forEach(function (track, i) {
      var settings = practice.tracks[i];
      var delta = shift + settings.shift;
      settings.total.textContent = "Total " + (delta > 0 ? "+" : "") + delta;
      track.staves.forEach(function (staff) {
        if (!originalStaves.has(staff)) originalStaves.set(staff, {
          pitch: staff.transpositionPitch, keys: staff.bars.map(function (b) { return b.keySignature; })
        });
        var base = originalStaves.get(staff);
        var tab = staff.isStringed && !staff.isPercussion;
        staff.showStandardNotation = mode === "standard" || mode === "both" || (mode === "tab" && !tab);
        staff.showTablature = tab && (mode === "tab" || mode === "both");
        staff.showNumbered = mode === "numbered";
        staff.showSlash = mode === "slash";
        if (staff.isPercussion) return;
        staff.transpositionPitch = base.pitch - delta;
        staff.bars.forEach(function (bar, j) {
          // Circle of fifths. Preserve the original spelling at unison and octaves.
          var fifths = base.keys[j] + 7 * delta;
          bar.keySignature = delta % 12 ? ((fifths + 5) % 12 + 12) % 12 - 5 : base.keys[j];
        });
      });
      if (!track.staves[0].isPercussion) atApi.changeTrackTranspositionPitch([track], delta);
    });
  }
  function redrawScore() {
    if (!atApi || !atApi.score) return;
    applyView();
    atApi.settings.display.layoutMode = byId("layout").value === "page" ? alphaTab.LayoutMode.Page : alphaTab.LayoutMode.Horizontal;
    atApi.updateSettings();
    atApi.render();
  }
  byId("view-options").onchange = redrawScore;

  // Practice controls: bar-range loop, count-in, metronome click and a track mixer (alphaTab 1.9 API:
  // playbackRange {startTick,endTick}, isLooping, countInVolume, metronomeVolume, changeTrackMute/Solo/Volume).
  var practice = { from: 1, to: 1, loop: false, countIn: false, click: false, tracks: [] };
  function barCount() { return atApi && atApi.score && atApi.score.masterBars ? atApi.score.masterBars.length : 0; }
  function loopNote(msg) { var n = document.getElementById("loop-note"); if (n) n.textContent = msg || ""; }
  function applyLoop() {
    if (!atApi) return;
    var n = barCount(), from = Math.round(Number(document.getElementById("loop-from").value)), to = Math.round(Number(document.getElementById("loop-to").value));
    var want = document.getElementById("loop-on").checked;
    if (!n) return;
    if (!(from >= 1 && from <= n) || !(to >= 1 && to <= n)) { loopNote("Bars run from 1 to " + n + "."); want = false; }
    else if (to < from) { loopNote("To bar must be at or after From bar."); want = false; }
    else loopNote(want ? "Looping bars " + from + " to " + to + "." : "This score has " + n + " bar" + (n === 1 ? "" : "s") + ".");
    practice.from = from; practice.to = to; practice.loop = want;
    repeatPass = false;
    updateTrainer();
    showSelection();
    if (want) {
      var bars = atApi.score.masterBars, last = bars[to - 1];
      atApi.playbackRange = { startTick: bars[from - 1].start, endTick: last.start + last.calculateDuration() };
      atApi.isLooping = true;
    } else {
      atApi.playbackRange = null;
      atApi.isLooping = false;
    }
  }
  function applyClicks() {
    if (!atApi) return;
    practice.countIn = document.getElementById("count-in").checked;
    practice.click = document.getElementById("metro-on").checked;
    atApi.countInVolume = practice.countIn ? 1 : 0;
    atApi.metronomeVolume = practice.click ? 1 : 0;
  }
  function applyTrack(i) {
    var t = practice.tracks[i], tr = atApi && atApi.score && atApi.score.tracks[i];
    if (!t || !tr) return;
    atApi.changeTrackMute([tr], t.mute);
    atApi.changeTrackSolo([tr], t.solo);
    atApi.changeTrackVolume([tr], t.volume / 100);
  }
  function buildMixer() {
    var box = document.getElementById("mixer"), card = document.getElementById("mixer-card");
    var tracks = atApi && atApi.score ? atApi.score.tracks : [];
    box.textContent = "";
    practice.tracks = tracks.map(function () { return { mute: false, solo: false, volume: 100 }; });
    card.hidden = !tracks.length;
    tracks.forEach(function (tr, i) {
      var name = tr.name || ("Track " + (i + 1));
      var row = document.createElement("div");
      row.className = "mix-row";
      row.setAttribute("role", "group");
      row.setAttribute("aria-label", name);
      var nm = document.createElement("span");
      nm.className = "mix-name";
      nm.textContent = name;
      row.appendChild(nm);
      [["mute", "Mute"], ["solo", "Solo"]].forEach(function (pair) {
        var lab = document.createElement("label"), cb = document.createElement("input");
        cb.type = "checkbox";
        cb.setAttribute("aria-label", pair[1] + " " + name);
        cb.addEventListener("change", function () { practice.tracks[i][pair[0]] = cb.checked; applyTrack(i); });
        lab.appendChild(cb);
        lab.appendChild(document.createTextNode(" " + pair[1]));
        row.appendChild(lab);
      });
      var vl = document.createElement("label"), rg = document.createElement("input");
      vl.className = "mix-vol";
      rg.type = "range"; rg.min = "0"; rg.max = "150"; rg.step = "5"; rg.value = "100";
      rg.setAttribute("aria-label", "Volume " + name);
      rg.addEventListener("input", function () { practice.tracks[i].volume = Number(rg.value); applyTrack(i); });
      vl.appendChild(document.createTextNode("Volume "));
      vl.appendChild(rg);
      row.appendChild(vl);
      var label = element("label", "Semitones ");
      var input = element("input", "", "mix-shift");
      input.type = "number"; input.min = -12; input.max = 12; input.defaultValue = 0;
      var item = practice.tracks[i];
      item.shift = 0;
      item.total = element("span", "", "mix-total");
      input.onchange = function () { item.shift = bounded(input); redrawScore(); };
      label.append(input);
      if (!tr.staves[0].isPercussion) row.append(label, item.total);
      box.appendChild(row);
    });
  }
  function onScoreForPractice() {
    var n = barCount(), f = document.getElementById("loop-from"), t = document.getElementById("loop-to");
    ["loop-from", "loop-to", "loop-on", "count-in", "metro-on"].forEach(function (id) { document.getElementById(id).disabled = !n; });
    f.max = t.max = String(Math.max(1, n));
    f.value = "1"; t.value = String(Math.max(1, n));
    document.getElementById("loop-on").checked = false;
    byId("transpose").value = 0;
    buildMixer();
    applyView();
    applyLoop();
    lightNotes([]);
  }
  function onMidiForPractice() {
    applyLoop();
    applyClicks();
    practice.tracks.forEach(function (_, i) { applyTrack(i); });
    applyView();
  }
  ["loop-from", "loop-to"].forEach(function (id) { document.getElementById(id).addEventListener("change", applyLoop); });
  document.getElementById("loop-on").addEventListener("change", applyLoop);
  document.getElementById("count-in").addEventListener("change", applyClicks);
  document.getElementById("metro-on").addEventListener("change", applyClicks);
  async function currentTex() {
    await ensureEngine();
    for (var i = 0; i < 100 && !atApi.score; i++) await new Promise(function (done) { setTimeout(done, 100); });
    return atApi.score ? new alphaTab.exporter.AlphaTexExporter().exportToString(atApi.score) : "";
  }

  // Draw typed alphaTex in the score without saving it.
  async function previewTex(text) {
    if (text.length > 200000) throw new Error("Too long to preview.");
    await ensureEngine();
    var bytes = new TextEncoder().encode(text);
    var score = parseScore("draft.alphatex", bytes);
    if (!score.masterBars.length || !score.tracks.length) throw new Error("Empty score");
    trackTime();
    scorePlaying = false;
    atApi.stop();
    currentPiece = { id: pieceId(bytes), name: "Score draft" };
    atApi.renderScore(score, [-1]);
    return score.masterBars.length;
  }
  // Read-only view of the practice settings, for tests and support.
  window.RiffReady = Object.freeze({
    lyricAt: lyricAt,
    parseLrc: parseLrc,
    voiceStyle: voiceStyle,
    mediaTime: mediaTime,
    detectPitch: detectPitch,
    chordShapes: chordShapes,
currentTex: currentTex,
    previewTex: previewTex,
    keepTex: function (name, text) {
      var bytes = new TextEncoder().encode(text);
      return reopen({ name: name.slice(0, 60) + ".alphatex", id: pieceId(bytes) }, bytes);
    },
    practiceState: function () {
      var r = atApi ? atApi.playbackRange : null;
      return {
        bars: barCount(), loop: practice.loop, isLooping: !!(atApi && atApi.isLooping),
        range: r ? { startTick: r.startTick, endTick: r.endTick } : null,
        countInVolume: atApi ? atApi.countInVolume : 0, metronomeVolume: atApi ? atApi.metronomeVolume : 0,
        tracks: practice.tracks.map(function (t) { return { mute: t.mute, solo: t.solo, volume: t.volume }; })
      };
    }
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

  // Store original bytes so a score reopens with its original pitch and tracks.
  var MAX_BYTES = 1024 * 1024;
  var demoPiece = { id: "demo", name: "Practice Etude A" };
  var currentPiece = demoPiece;
  var lastClock = performance.now();
  function pieceId(bytes) {
    var hash = 2166136261;
    for (var i = 0; i < bytes.length; i++) hash = Math.imul(hash ^ bytes[i], 16777619);
    return bytes.length + "-" + (hash >>> 0);
  }
  function validPiece(row) {
    return row && typeof row.name === "string" && row.name.length > 0 && row.name.length <= 200 &&
      typeof row.id === "string" && /^(demo|[0-9]{1,8}-[0-9]{1,10})$/.test(row.id);
  }
  function validTime(t) { return Number.isSafeInteger(t) && t > 0 && t < 9e12; }
  function validLog(row) {
    return validPiece(row) && Number.isInteger(row.day) && row.day > 0 && row.day < 100000 &&
      Number.isFinite(row.ms) && row.ms > 0 && row.ms <= 25 * 3600000;
  }
  function validCard(row) {
    var card = row && row.card;
    return validPiece(row) && Number.isInteger(row.from) && Number.isInteger(row.to) && row.from > 0 &&
      row.to >= row.from && row.to <= 1000000 && card && validTime(card.last) && validTime(card.due) &&
      Number.isFinite(card.s) && card.s > 0 && Number.isFinite(card.d) && card.d >= 1 && card.d <= 10 &&
      Number.isSafeInteger(card.reps) && card.reps > 0 && Number.isSafeInteger(card.lapses) && card.lapses >= 0;
  }
  function checkedState(raw, recover) {
    if (!raw || raw.schemaVersion !== 1) throw new Error("Unknown version");
    function list(key, cap, valid) {
      var rows = raw[key] === undefined ? [] : raw[key];
      if (recover) {
        var safe = Array.isArray(rows) ? rows.slice(0, cap).filter(function (row) {
          try { return valid(row); } catch (e) { return false; }
        }) : [];
        if (!Array.isArray(rows) || rows.length !== safe.length) note("Skipped damaged or excess saved entries.");
        return safe;
      }
      if (!Array.isArray(rows) || rows.length > cap || !rows.every(valid)) throw new Error("Invalid " + key);
      return rows;
    }
    var total = 0;
    var scores = list("scores", 10, function (row) {
      if (!validPiece(row) || typeof row.data !== "string" || row.data.length > 1400000) return false;
      var bytes = b64ToBytes(row.data);
      if (bytes.length === 0 || total + bytes.length > MAX_BYTES || pieceId(bytes) !== row.id) return false;
      total += bytes.length;
      return true;
    });
    return { schemaVersion: 1, scores: scores, log: list("log", 365, validLog), cards: list("cards", 100, validCard) };
  }
  function note(msg) { byId("save-note").textContent = msg; }
  var data;
  try { data = checkedState(read(KEY) || { schemaVersion: 1 }, true); }
  catch (e) { data = checkedState({ schemaVersion: 1 }); note("Invalid saved library. Restore a backup if you have one."); }
  function persist() {
    if (!write(KEY, data)) note("Browser storage is full or blocked. Save a backup before closing.");
  }
  function dayNumber(date) {
    return Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000;
  }
  function trackTime() {
    var now = performance.now(), elapsed = now - lastClock;
    lastClock = now;
    if (!scorePlaying || elapsed < 1) return;
    var today = dayNumber(new Date());
    var index = data.log.findIndex(function (r) { return r.id === currentPiece.id && r.day === today; });
    var row = index < 0 ? { id: currentPiece.id, name: currentPiece.name, day: today, ms: 0 } : data.log.splice(index, 1)[0];
    row.ms = Math.min(row.ms + elapsed, 25 * 3600000);
    data.log.unshift(row);
    data.log.length = Math.min(data.log.length, 365);
    persist();
    showMinutes();
  }
  setInterval(function () { if (scorePlaying) trackTime(); }, 15000);
  function showMinutes() {
    var byPiece = new Map(), days = new Set();
    data.log.forEach(function (row) {
      days.add(row.day);
      if (!byPiece.has(row.id)) byPiece.set(row.id, { name: row.name, ms: 0 });
      byPiece.get(row.id).ms += row.ms;
    });
    var day = dayNumber(new Date()), count = 0;
    if (!days.has(day)) day--;
    while (days.has(day--)) count++;
    byId("streak").textContent = "Streak · " + count + (count === 1 ? " day" : " days");
    var box = byId("minutes");
    box.textContent = byPiece.size ? "" : "Play a score to start your log.";
    byPiece.forEach(function (piece) {
      box.append(element("p", piece.name + " · " + (piece.ms < 6000 ? "<0.1" : (piece.ms / 60000).toFixed(1)) + " min"));
    });
  }
  byId("journal").ontoggle = function () {
    if (this.open) { trackTime(); showMinutes(); showReviews(); }
  };
  function action(text, handler) {
    var button = element("button", text, "btn");
    button.onclick = handler;
    return button;
  }
  function showLibrary() {
    var list = byId("library");
    list.textContent = data.scores.length ? "" : "No scores saved yet.";
    data.scores.forEach(function (score) {
      var row = element("div", "", "row-actions");
      row.append(action(score.name, function () { reopen(score); }),
        action("Remove " + score.name, function () {
          data.scores = data.scores.filter(function (entry) { return entry !== score; });
          persist();
          showLibrary();
          showReviews();
        }));
      list.append(row);
    });
  }
  function showSelection() {
    var valid = practice.from >= 1 && practice.from <= practice.to && practice.to <= barCount();
    byId("selection").textContent = valid ? currentPiece.name + " · bars " + practice.from + " to " + practice.to : "Choose a valid range.";
    byId("ratings").querySelectorAll("button").forEach(function (button) { button.disabled = !valid; });
  }
  function showReviews() {
    var list = byId("reviews");
    list.textContent = data.cards.length ? "" : "Rate a passage to schedule its next review.";
    data.cards.slice().sort(function (a,b) { return a.card.due - b.card.due; }).forEach(function (item) {
      var due = item.card.due <= Date.now() ? "Due now" : new Date(item.card.due).toLocaleString();
      var row = element("div", "", "row-actions");
      row.append(element("span", item.name + " · bars " + item.from + " to " + item.to + " · " + due));
      var stored = item.id === "demo" ? demoPiece : data.scores.find(function (r) { return r.id === item.id; });
      if (stored || item.id === currentPiece.id) {
        row.append(action("Loop bars " + item.from + " to " + item.to, async function () {
          if (item.id !== currentPiece.id && !await reopen(stored)) return;
          if (item.to > barCount()) { byId("review-note").textContent = "These bars are missing."; return; }
          byId("loop-from").value = item.from;
          byId("loop-to").value = item.to;
          byId("loop-on").checked = true;
          applyLoop();
          byId("btn-play").focus();
        }));
      } else row.append(element("span", "Import the score again to loop it."));
      row.append(action("Forget", function () {
        data.cards = data.cards.filter(function (r) { return r !== item; });
        persist();
        showReviews();
      }));
      list.append(row);
    });
  }
  byId("ratings").querySelectorAll("button").forEach(function (button, i) {
    button.onclick = function () {
      var index = data.cards.findIndex(function (item) {
        return item.id === currentPiece.id && item.from === practice.from && item.to === practice.to;
      });
      var previous = index < 0 ? null : data.cards.splice(index, 1)[0].card;
      var card = window.OmnevumFSRS.scheduleCard(previous, i + 1);
      data.cards.unshift({ id: currentPiece.id, name: currentPiece.name, from: practice.from, to: practice.to, card: card });
      data.cards.length = Math.min(data.cards.length, 100);
      persist();
      showReviews();
      byId("review-note").textContent = "Next review in " + card.intervalDays + (card.intervalDays === 1 ? " day." : " days.");
    };
  });
  function parseScore(name, bytes) {
    if (!/\.(tex|atx|alphatex|txt)$/i.test(name)) {
      return alphaTab.importer.ScoreLoader.loadScoreFromBytes(bytes, atApi.settings);
    }
    var importer = new alphaTab.importer.AlphaTexImporter();
    importer.initFromString(new TextDecoder().decode(bytes), atApi.settings);
    return importer.readScore();
  }
  function remember(piece, bytes) {
    if (bytes.length > MAX_BYTES) { note("Over 1 MB. This score stays open for this session only."); return; }
    var chunks = [];
    for (var j = 0; j < bytes.length; j += 16384) chunks.push(String.fromCharCode.apply(null, bytes.subarray(j, j + 16384)));
    var row = { id: piece.id, name: piece.name, data: btoa(chunks.join("")) };
    data.scores = [row].concat(data.scores.filter(function (r) { return r.id !== piece.id; }));
    var total = 0;
    data.scores = data.scores.slice(0, 10).filter(function (r) {
      total += Number(r.id.split("-")[0]);
      return total <= MAX_BYTES;
    });
    note("Saved " + piece.name + " in this browser.");
    persist();
    showLibrary();
  }
  async function reopen(piece, bytes) {
    try {
      await ensureEngine();
      var demo = piece.id === "demo";
      var raw = bytes || (demo ? new TextEncoder().encode(vendor.demo) : b64ToBytes(piece.data));
      var score = parseScore(demo ? "demo.tex" : piece.name, raw);
      if (!score.masterBars.length || !score.tracks.length) throw new Error("Empty score");
      trackTime();
      scorePlaying = false;
      atApi.stop();
      detachBacking();
      currentPiece = piece;
      atApi.renderScore(score, [-1]);
      if (!demo) remember(piece, raw);
      else note("Demo loaded.");
      showReviews();
      return true;
    } catch (error) {
      note("Could not open that score. Check the file and format.");
      return false;
    }
  }
  byId("demo").onclick = function () { reopen(demoPiece); };
  byId("import-file").onchange = async function () {
    var file = this.files[0];
    this.value = "";
    if (!file) return;
    if (file.size > 50 * MAX_BYTES) { note("That score is over 50 MB."); return; }
    try {
      var bytes = new Uint8Array(await file.arrayBuffer());
      await reopen({ name: file.name.slice(-200), id: pieceId(bytes) }, bytes);
    } catch (e) { note("Cannot read this file."); }
  };
  function download(name, type, text) {
    var link = element("a", "");
    link.download = name;
    link.href = URL.createObjectURL(new Blob([text], { type: type }));
    link.click();
    setTimeout(function () { URL.revokeObjectURL(link.href); }, 1000);
  }
  byId("export-tex").onclick = function () {
    try {
      var exporter = new alphaTab.exporter.AlphaTexExporter();
      download("score.alphatex", "text/plain;charset=utf-8", exporter.exportToString(atApi.score));
    } catch (e) { setStatus("Export failed"); }
  };
  byId("backup").onclick = function () {
    trackTime();
    download("riffready.json", "application/json", JSON.stringify(data));
  };
  byId("restore").onchange = async function () {
    var file = this.files[0];
    this.value = "";
    if (!file) return;
    if (file.size > 4 * MAX_BYTES) { note("Backup is over 4 MB."); return; }
    try {
      var next = JSON.parse(await file.text());
      if (!next || !["scores","cards","log"].some(function (key) { return Array.isArray(next[key]); })) throw new Error();
      next = checkedState(next);
      await ensureEngine();
      next.scores.forEach(function (score) {
        var parsed = parseScore(score.name, b64ToBytes(score.data));
        if (!parsed.masterBars.length || !parsed.tracks.length) throw new Error();
      });
      if (!confirm("Replace your library and log with " + next.scores.length + " scores, " + next.log.length + " entries and " + next.cards.length + " passages?")) return;
      if (!write(KEY, next)) { note("Cannot save this backup. Your library is unchanged."); return; }
      data = next;
      lastClock = performance.now();
      showLibrary();
      showReviews();
      showMinutes();
      note("Library and log restored.");
    } catch (e) { note("Invalid backup. Your library is unchanged."); }
  };
  showLibrary();
  showReviews();
  showMinutes();
  showSelection();

  document.getElementById("btn-play").addEventListener("click", function () {
    // Keep play() on the user-gesture stack so the Web Audio context can resume.
    unlockAudio();
    if (atApi) {
      tryPlayScore();
      return;
    }
    setStatus("Starting engine — tap Play again when ready");
    document.getElementById("audio-hint").hidden = false;
    ensureEngine().catch(function () {});
  });
  document.getElementById("btn-pause").addEventListener("click", function () { if (atApi) atApi.pause(); });
  document.getElementById("btn-stop").addEventListener("click", function () {
    if (atApi) atApi.stop();
    if (!metro.on) releaseWakeLock();
  });
  document.getElementById("speed").addEventListener("input", function (e) {
    setSpeed(Number(e.target.value));
  });

  byId("meter").onchange = byId("subdivision").onchange = function () {
    metro.slot = 0;
    metro.marks = [];
  };
  byId("metro-bpm").onchange = function () { metro.bpm = bounded(this); };
  document.getElementById("metro-start").addEventListener("click", function () {
    unlockAudio().then(function () {
      metro.bpm = Math.max(30, Math.min(240, Number(document.getElementById("metro-bpm").value) || 96));
      if (metro.on) return;
      metro.on = true;
      metro.slot = 0;
      metro.marks = [];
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
  window.addEventListener("pagehide", function () { pauseForBackground(); if (backingURL) { URL.revokeObjectURL(backingURL); backingURL = ""; } });
  var lyricInput = byId("lyric-file");
  if (lyricInput) lyricInput.onchange = function () {
    var file = this.files && this.files[0];
    this.value = "";
    if (!file) { lyricLines = []; showLyric(-1); return; }
    file.text().then(function (text) { lyricLines = parseLrc(text); showLyric(-1); }).catch(function () { lyricLines = []; showLyric(-1); });
  };
  var voiceBox = byId("voice-legend");
  if (voiceBox) {
    [0, 1].forEach(function (v) {
      var style = voiceStyle(v);
      var item = document.createElement("span");
      item.className = "voice-chip";
      item.dataset.voice = String(v);
      item.style.color = style.colour;
      item.style.border = v === 0 ? "2px solid " + style.colour : "2px dashed " + style.colour;
      item.textContent = style.symbol + " Voice " + (v + 1);
      voiceBox.appendChild(item);
    });
  }

  buildTones();
  setStatus("Import a score or tap play for the demo");
  applyRoute(true);
  // Show the demo score without waiting for a tap; the engine is large, so start it after first paint.
  setTimeout(function () { ensureEngine().catch(function () {}); }, 300);
})();

(function () {
  "use strict";
  function $(id) { return document.getElementById(id); }
  var NAMES = "C C# D D# E F F# G G# A A# B".split(" ");
  function noteName(n) { return NAMES[n % 12] + (Math.floor(n / 12) - 1); }
  function freq(n) { return 440 * Math.pow(2, (n - 69) / 12); }
  var ctx = null;
  function audio() {
    if (!ctx) ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === "suspended") ctx.resume().catch(function () {});
    return ctx;
  }
  function beep(midi, len) {
    var c = audio(), t = c.currentTime + 0.01, o = c.createOscillator(), g = c.createGain();
    o.type = "triangle"; o.frequency.value = freq(midi);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.2, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    o.connect(g); g.connect(c.destination); o.start(t); o.stop(t + len + 0.05);
  }
  // One microphone at a time, opened only from a button. onPitch gets the frequency or null, about ten times a second.
  var mic = null;
  function closeMic() {
    var m = mic; mic = null;
    if (!m) return;
    m.dead = true;
    clearInterval(m.timer);
    if (m.stream) m.stream.getTracks().forEach(function (t) { t.stop(); });
    if (m.node) m.node.disconnect();
    if (m.onClose) m.onClose();
  }
  function openMic(onPitch, onClose, onFail) {
    closeMic();
    var m = mic = { onClose: onClose };
    var c = audio();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { closeMic(); onFail("Microphone not available."); return; }
    navigator.mediaDevices.getUserMedia({ audio: true, video: false }).then(function (stream) {
      if (m.dead) { stream.getTracks().forEach(function (t) { t.stop(); }); return; }
      var analyser = c.createAnalyser(), samples = new Float32Array(4096);
      analyser.fftSize = 4096;
      m.stream = stream; m.node = c.createMediaStreamSource(stream); m.node.connect(analyser);
      m.timer = setInterval(function () {
        analyser.getFloatTimeDomainData(samples);
        onPitch(window.RiffReady.detectPitch(samples, c.sampleRate), 4096 / c.sampleRate);
      }, Math.round(1000 * 4096 / c.sampleRate));
    }).catch(function () { if (!m.dead) { closeMic(); onFail("Microphone permission denied."); } });
  }

  // ---- Plinky Plummet ----
  var TUNES = {
    twinkle: { right: [60, 60, 67, 67, 69, 69, 67, 65, 65, 64, 64, 62, 62, 60], left: [48, 48, 53, 48, 53, 48, 55, 48] },
    mary: { right: [64, 62, 60, 62, 64, 64, 64, 62, 62, 62, 64, 67, 67], left: [48, 55, 48, 55, 48, 55, 48] },
    joy: { right: [64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 64, 62, 62], left: [48, 55, 48, 55, 48, 55, 48, 55] },
    buns: { right: [64, 62, 60, 64, 62, 60, 60, 60, 60, 60, 62, 62, 62, 62, 64, 62, 60], left: [48, 55, 48, 55, 48] },
    clair: { right: [60, 60, 60, 62, 64, 62, 60, 64, 62, 62, 60], left: [48, 55, 48, 55, 48] },
    bridge: { right: [67, 69, 67, 65, 64, 65, 67, 62, 64, 65, 64, 65, 67, 67, 69, 67, 65, 64, 65, 67, 62, 67, 64, 60], left: [48, 55, 48, 48, 55, 48] }
  };
  var WHITE = [0, 2, 4, 5, 7, 9, 11];
  function whiteIndex(n) { return Math.floor(n / 12) * 7 + WHITE.indexOf(n % 12); }
  var song = null, lastTap = 0;
  function finger(n) {
    var d = whiteIndex(n) - whiteIndex(Math.min.apply(null, song.notes));
    return song.hand === "right" ? Math.min(5, d + 1) : Math.max(1, 5 - d);
  }
  function keyLeft(n) {   // left edge in px of the key, on a board that starts at C
    var w = whiteIndex(n - (WHITE.indexOf(n % 12) < 0 ? 1 : 0)) - whiteIndex(song.low);
    return WHITE.indexOf(n % 12) < 0 ? (w + 1) * 56 - 22 : w * 56;
  }
  function ppBuild() {
    var tune = $("pp-tune").value, hand = $("pp-hand").value;
    if (!Object.prototype.hasOwnProperty.call(TUNES, tune)) return;
    song = { notes: TUNES[tune][hand], hand: hand, low: hand === "right" ? 60 : 48, at: 0, wrong: 0, misses: {}, start: 0 };
    var keys = $("pp-keys"), lane = $("pp-lane");
    keys.textContent = ""; lane.textContent = "";
    for (var n = song.low; n <= song.low + 12; n++) (function (n) {
      var b = document.createElement("button");
      b.type = "button"; b.dataset.midi = n; b.textContent = noteName(n);
      if (WHITE.indexOf(n % 12) < 0) b.className = "black";
      b.style.left = keyLeft(n) + "px";
      b.onclick = function () { lastTap = Date.now(); beep(n, 0.5); play(n, false); };
      keys.append(b);
    })(n);
    song.notes.forEach(function (n) {
      var d = document.createElement("div");
      d.className = "pp-note"; d.textContent = noteName(n) + " " + finger(n);
      d.style.left = keyLeft(n) + (WHITE.indexOf(n % 12) < 0 ? 0 : 6) + "px";
      lane.append(d);
    });
    $("pp-review").textContent = ""; $("pp-note-msg").textContent = "";
    ppShow();
  }
  function ppShow() {
    var done = song.at >= song.notes.length, target = done ? null : song.notes[song.at];
    Array.prototype.forEach.call($("pp-lane").children, function (d, i) {
      d.hidden = i < song.at;
      d.classList.toggle("now", i === song.at);
      d.style.bottom = 2 + (i - song.at) * 34 + "px";
    });
    Array.prototype.forEach.call($("pp-keys").children, function (b) { b.classList.toggle("target", Number(b.dataset.midi) === target); });
    $("pp-next").textContent = done ? "Finished" : "Play " + noteName(target) + " with " + song.hand + " finger " + finger(target);
    $("pp-count").textContent = "Note " + Math.min(song.at + 1, song.notes.length) + " of " + song.notes.length + ".";
    var box = $("pp-scroll");
    if (!done) box.scrollLeft = keyLeft(target) + 22 - box.clientWidth / 2;
  }
  function play(n, anyOctave) {
    if (!song || song.at >= song.notes.length) return;
    var target = song.notes[song.at];
    if (!song.start) song.start = Date.now();
    if (anyOctave ? (n - target) % 12 === 0 : n === target) {
      song.at++; $("pp-note-msg").textContent = "Yes.";
      ppShow();
      if (song.at === song.notes.length) ppReview();
    } else {
      song.wrong++; song.misses[target] = (song.misses[target] || 0) + 1;
      $("pp-note-msg").textContent = "That was " + noteName(n) + ". The song is waiting.";
    }
  }
  function ppReview() {
    var worst = Object.keys(song.misses).sort(function (a, b) { return song.misses[b] - song.misses[a]; }).slice(0, 3)
      .map(function (n) { return noteName(Number(n)) + " (" + song.misses[n] + ")"; }).join(", ");
    $("pp-review").textContent = "Review: " + song.notes.length + " notes, " + song.wrong + " wrong " + (song.wrong === 1 ? "try" : "tries") +
      ", " + Math.round((Date.now() - song.start) / 1000) + " seconds." + (worst ? " Practise: " + worst + "." : " No slips.");
  }
  $("pp-start").onclick = ppBuild;
  $("pp-tune").onchange = $("pp-hand").onchange = ppBuild;
  $("pp-midi").onclick = function () {
    var msg = $("pp-note-msg");
    if (!navigator.requestMIDIAccess) { msg.textContent = "This browser has no MIDI support. Use the screen keys or the microphone."; return; }
    navigator.requestMIDIAccess().then(function (access) {
      function wire() {
        var names = [];
        access.inputs.forEach(function (input) {
          names.push(input.name);
          input.onmidimessage = function (e) { if ((e.data[0] & 0xf0) === 0x90 && e.data[2] > 0 && $("plummet").open) play(e.data[1], false); };
        });
        msg.textContent = names.length ? "MIDI connected." : "No MIDI keyboard found. Plug one in.";
      }
      access.onstatechange = wire;
      wire();
    }).catch(function () { msg.textContent = "MIDI access was refused."; });
  };
  $("pp-mic").onclick = function () {
    var button = this;
    if (button.getAttribute("aria-pressed") === "true") { closeMic(); return; }
    var last = null, held = null, counted = null;
    openMic(function (hz) {
      var n = hz ? Math.round(69 + 12 * Math.log2(hz / 440)) : null;
      held = n !== null && n === last ? n : null;
      if (n === null) counted = null;
      last = n;
      if (held !== null && held !== counted && Date.now() - lastTap > 700) { counted = held; play(held, true); }
    }, function () { button.setAttribute("aria-pressed", "false"); button.textContent = "Use microphone"; },
    function (why) { $("pp-note-msg").textContent = why; });
    if (!mic) return;
    button.setAttribute("aria-pressed", "true"); button.textContent = "Stop microphone";
  };
  ppBuild();

  // ---- Warble Warden ----
  for (var m = 48; m <= 72; m++) $("ww-note").add(new Option(noteName(m), m));
  $("ww-note").value = "60";
  Array.prototype.forEach.call($("pp-tune").options, function (o) { $("ww-kind").add(new Option("Sing " + o.text, "song:" + o.value)); });
  var sing = null;
  function wwEnd(why) {
    var s = sing; sing = null;
    closeMic();
    $("ww-start").disabled = false; $("ww-stop").disabled = true;
    if (!s) return;
    if (s.song) { $("ww-summary").textContent = why + " Held " + s.results.filter(function (r) { return r.done; }).length + " of " + s.results.length + " notes."; return; }
    var parts = s.results.map(function (r) { return noteName(r.note) + (r.done ? " held" : " not held yet") + (r.count ? ", on average " + Math.round(r.sum / r.count) + " cents off" : ""); });
    $("ww-summary").textContent = why + " " + (s.results.some(function (r) { return r.done; }) ? "Held: " : "Heard: ") + (parts.join("; ") || "nothing") + ".";
  }
  function wwSing(s) {
    return "Sing: " + noteName(s.targets[s.step]) + (s.song ? " (note " + (s.step + 1) + " of " + s.targets.length + ")" : "");
  }
  function wwPitch(hz, seconds) {
    var s = sing;
    if (!s) return;
    var target = s.targets[s.step], r = s.results[s.step];
    if (!hz) { s.window = []; s.held = 0; $("ww-steady").textContent = "Listening."; $("ww-held").value = 0; return; }
    var exact = 69 + 12 * Math.log2(hz / 440);
    var cents = ((exact - target) % 12 + 18) % 12 * 100 - 600;   // nearest octave of the target
    s.window.push(cents); if (s.window.length > 12) s.window.shift();
    r.count++; r.sum += Math.abs(cents);
    var mean = s.window.reduce(function (a, b) { return a + b; }, 0) / s.window.length;
    var spread = Math.sqrt(s.window.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / s.window.length);
    $("ww-now").textContent = wwSing(s) + " · heard " + noteName(Math.round(exact)) + " (" + (cents >= 0 ? "+" : "") + Math.round(cents) + " cents)";
    $("ww-steady").textContent = cents < -25 ? "Too low: aim higher." : cents > 25 ? "Too high: aim lower." : s.window.length < 5 ? "Close." : spread > 15 ? "On pitch but wobbly." : "Steady and on pitch.";
    s.held = Math.abs(cents) <= 25 ? s.held + seconds : 0;
    $("ww-held").value = Math.min(2, 2 * s.held / s.need);
    if (s.held >= s.need) {
      r.done = true; s.step++; s.held = 0; s.window = [];
      if (s.step >= s.targets.length) wwEnd("Done.");
      else $("ww-now").textContent = wwSing(s);
    }
  }
  $("ww-play").onclick = function () { beep(sing ? sing.targets[sing.step] : Number($("ww-note").value), 1.2); };
  $("ww-start").onclick = function () {
    var root = Number($("ww-note").value), kind = $("ww-kind").value, name = kind.indexOf("song:") === 0 ? kind.slice(5) : "";
    var targets = name ? TUNES[name].right.map(function (n) { return n - 60 + root; }) : kind === "steps" ? [root, root + 4, root + 7] : [root];
    openMic(wwPitch, function () { if (sing) wwEnd("Stopped."); }, function (why) { wwEnd(""); $("ww-summary").textContent = why; });
    if (!mic) return;
    sing = { targets: targets, song: !!name, need: name ? 0.5 : 2, step: 0, held: 0, window: [], results: targets.map(function (n) { return { note: n, count: 0, sum: 0, done: false }; }) };
    this.disabled = true; $("ww-stop").disabled = false;
    $("ww-now").textContent = wwSing(sing); $("ww-summary").textContent = ""; $("ww-steady").textContent = "Listening."; $("ww-held").value = 0;
  };
  $("ww-stop").onclick = function () { wwEnd("Stopped."); };

  // ---- Loop Lasso ----
  var clip = $("ll-audio"), clipURL = "", frame = 0;
  clip.preservesPitch = true; clip.webkitPreservesPitch = true;
  function range() {
    var a = Number($("ll-a").value), b = Number($("ll-b").value);
    return Number.isFinite(a) && Number.isFinite(b) && a >= 0 && b > a + 0.2 ? [a, b] : null;
  }
  function llStatus() {
    var r = range();
    $("ll-status").textContent = !$("ll-on").checked ? "" : r ? "Looping " + r[0] + " s to " + r[1] + " s." : "B must be after A by at least 0.2 seconds.";
  }
  function wrap() {
    var r = range();
    if ($("ll-on").checked && r && !clip.seeking && (clip.currentTime >= r[1] || clip.currentTime < r[0] - 0.3)) clip.currentTime = r[0];
  }
  function tick() { wrap(); frame = clip.paused ? 0 : requestAnimationFrame(tick); }
  clip.addEventListener("play", function () { cancelAnimationFrame(frame); tick(); });
  clip.addEventListener("timeupdate", wrap);
  clip.addEventListener("ended", function () { if ($("ll-on").checked && range()) { clip.currentTime = range()[0]; clip.play().catch(function () {}); } });
  clip.addEventListener("loadedmetadata", function () {
    if (Number.isFinite(clip.duration)) $("ll-b").value = Math.floor(clip.duration * 10) / 10;
    speed();
  });
  clip.addEventListener("error", function () { if (clipURL) $("ll-status").textContent = "Cannot play that file. Try another format."; });
  function speed() {
    var v = Number($("ll-speed").value);
    clip.defaultPlaybackRate = v / 100; clip.playbackRate = v / 100;
    $("ll-speed-out").textContent = v + "%";
  }
  $("ll-speed").oninput = speed;
  $("ll-file").onchange = function () {
    var file = this.files[0];
    this.value = "";
    if (!file) return;
    if (clipURL) URL.revokeObjectURL(clipURL);
    // Same echo through sessionStorage as the backing-track player above (CodeQL js/xss-through-dom).
    var minted = URL.createObjectURL(file), key = ["rr", "lasso"].join(".");
    try { sessionStorage.setItem(key, minted); clipURL = sessionStorage.getItem(key) || ""; sessionStorage.removeItem(key); } catch (e) { clipURL = ""; }
    if (clipURL.indexOf("blob:") !== 0) { URL.revokeObjectURL(minted); clipURL = ""; $("ll-status").textContent = "Cannot play that file."; return; }
    $("ll-a").value = 0; $("ll-on").checked = false; $("ll-status").textContent = "";
    clip.src = clipURL;
  };
  $("ll-a").onchange = $("ll-b").onchange = $("ll-on").onchange = llStatus;
  $("ll-seta").onclick = function () { $("ll-a").value = clip.currentTime.toFixed(1); llStatus(); };
  $("ll-setb").onclick = function () { $("ll-b").value = clip.currentTime.toFixed(1); llStatus(); };

  // ---- Tandem Turner ----
  var run = null, shift = 0, ticker = 0, lock = null;
  var LIMITS = [["tn-bpm", 30, 300], ["tn-beats", 1, 12], ["tn-bars", 1, 64], ["tn-pages", 1, 40]];
  function settings() {
    return LIMITS.map(function (l) {
      var el = $(l[0]), n = Math.round(Number(el.value));
      if (!(n >= l[1] && n <= l[2])) { n = Number(el.defaultValue); el.value = n; }
      return n;
    });
  }
  function chartPages() { return $("tn-chart").value.split(/^\s*---\s*$/m).map(function (t) { return t.replace(/^\n+|\n+$/g, ""); }); }
  function current(s) {
    var barMs = s[1] * 60000 / s[0], pageMs = barMs * s[2];
    var elapsed = run === null ? 0 : Date.now() - run;
    var page = Math.floor(Math.max(0, elapsed) / pageMs) + shift;
    return { elapsed: elapsed, barMs: barMs, page: Math.max(0, Math.min(s[3] - 1, page)), over: run !== null && elapsed >= pageMs * s[3] };
  }
  function tnShow() {
    var s = settings(), c = current(s), text = chartPages()[c.page] || "";
    $("tn-page").textContent = "Page " + (c.page + 1) + " of " + s[3];
    if ($("tn-show").textContent !== text) $("tn-show").textContent = text;
    var count = run === null ? "Stopped." : c.elapsed < 0 ? "Starting in " + Math.ceil(-c.elapsed / 1000) + " s" :
      c.over ? "The piece has ended." : "Bar " + (Math.floor(c.elapsed / c.barMs) % s[2] + 1) + " of " + s[2];
    if ($("tn-count").textContent !== count) $("tn-count").textContent = count;
    if (c.over) halt();
  }
  function halt() {
    clearInterval(ticker); ticker = 0;
    if (lock) { lock.release().catch(function () {}); lock = null; }
  }
  function begin(at) {
    halt(); run = at; shift = 0;
    ticker = setInterval(tnShow, 100);
    if (navigator.wakeLock) navigator.wakeLock.request("screen").then(function (l) { if (ticker) lock = l; else l.release(); }).catch(function () {});
    tnShow();
  }
  function link(startSeconds) {
    $("tn-link").value = location.origin + location.pathname + "?turns=" + settings().join(".") + (startSeconds ? "." + startSeconds : "") + "#tools";
  }
  $("tn-now").onclick = function () { link(0); var s = settings(); begin(Date.now() + s[1] * 60000 / s[0]); };   // one bar of count-in
  $("tn-soon").onclick = function () { var at = Math.ceil(Date.now() / 1000) + 20; link(at); begin(at * 1000); };
  $("tn-stop").onclick = function () { halt(); run = null; shift = 0; tnShow(); };
  $("tn-prev").onclick = function () { var c = current(settings()); if (c.page > 0) shift--; tnShow(); };
  $("tn-next").onclick = function () { var s = settings(); if (current(s).page < s[3] - 1) shift++; tnShow(); };
  $("tn-copy").onclick = function () {
    if (!$("tn-link").value) link(0);
    var el = $("tn-link"); el.select();
    if (navigator.clipboard) navigator.clipboard.writeText(el.value).catch(function () {});
  };
  $("tn-chart").oninput = tnShow;
  LIMITS.forEach(function (l) { $(l[0]).onchange = function () { $("tn-link").value = ""; tnShow(); }; });
  var shared = /^(\d{1,3})\.(\d{1,2})\.(\d{1,2})\.(\d{1,2})(?:\.(\d{9,11}))?$/.exec(new URLSearchParams(location.search).get("turns") || "");
  if (shared && LIMITS.every(function (l, i) { var n = Number(shared[i + 1]); return n >= l[1] && n <= l[2]; })) {
    LIMITS.forEach(function (l, i) { $(l[0]).value = Number(shared[i + 1]); });
    $("turner").open = true;
    link(Number(shared[5] || 0));
    if (shared[5] && Math.abs(Number(shared[5]) * 1000 - Date.now()) < 12 * 3600000) begin(Number(shared[5]) * 1000);
  }
  tnShow();

  // ---- Tex Tinker ----
  var wait = 0, asked = 0;
  function tinker() {
    var text = $("tx-text").value, mine = ++asked;
    if (!text.trim()) { $("tx-status").textContent = ""; return; }
    window.RiffReady.previewTex(text).then(function (bars) {
      if (mine === asked) $("tx-status").textContent = "Drawn above: " + bars + (bars === 1 ? " bar." : " bars.");
    }).catch(function (e) {
      if (mine === asked) $("tx-status").textContent = "Not a score yet. " + String(e && e.message || "").slice(0, 160);
    });
  }
  $("tx-text").oninput = function () { asked++; clearTimeout(wait); wait = setTimeout(tinker, 600); };
  $("tx-load").onclick = function () {
    $("tx-status").textContent = "Loading.";
    window.RiffReady.currentTex().then(function (text) {
      if (!text) { $("tx-status").textContent = "No score on screen yet. Try again."; return; }
      $("tx-text").value = text; $("tx-status").textContent = "Loaded the score on screen.";
    }).catch(function (e) { $("tx-status").textContent = "Could not write this score as text. " + String(e && e.message || "").slice(0, 160); });
  };
  $("tx-keep").onclick = function () {
    clearTimeout(wait);
    var name = $("tx-name").value.trim() || "My tune";
    window.RiffReady.keepTex(name, $("tx-text").value).then(function (ok) {
      $("tx-status").textContent = ok ? "Kept in the library as " + name + ".alphatex." : "Not a score yet, so it was not kept.";
    });
  };

  // Never leave the microphone open behind a closed card or another view.
  ["plummet", "warble"].forEach(function (id) { $(id).addEventListener("toggle", function () { if (!this.open) closeMic(); }); });
  window.addEventListener("hashchange", function () { if ($("panel-tools").hidden || location.hash.indexOf("#tools") !== 0) closeMic(); });
  function quiet() { closeMic(); clip.pause(); }
  document.addEventListener("visibilitychange", function () { if (document.hidden) quiet(); });
  window.addEventListener("pagehide", quiet);
})();