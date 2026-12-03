(function () {
  "use strict";
  var Eng = globalThis.SlySolveEngine;
  var APP_ID = Eng.APP_ID;
  var KEY = Eng.KEY;
  var storageKey = Eng.storageKey;
  var HUB = "hub.prefs.v1";
  var LOOKS = ["auto", "paper", "charcoal", "black"];
  var root = document.documentElement;
  var CATALOG = Eng.catalog();

  function read(k) { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } }
  function write(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }

  var Demo = globalThis.OmnevumDemo;
  var data = { schema: 2, puzzleId: CATALOG[0].id, states: {}, undo: [], redo: [], pencil: false };
  var saved = read(storageKey(KEY));
  if (saved && saved.schema === 2) data = saved;
  var look = (read(HUB) || {}).look;
  if (LOOKS.indexOf(look) < 0) look = "auto";
  var focusRC = { r: 0, c: 0 };

  function puzzleById(id) {
    var i;
    for (i = 0; i < CATALOG.length; i++) if (CATALOG[i].id === id) return CATALOG[i];
    return CATALOG[0];
  }
  function persist() { write(storageKey(KEY), data); }
  function stateFor(id) {
    if (!data.states[id]) data.states[id] = { marks: {}, latin: {}, pencils: {}, bulbs: {}, rots: {}, edges: {}, brg: {} };
    return data.states[id];
  }
  function snap() {
    data.undo.push(JSON.stringify(data.states[data.puzzleId] || {}));
    if (data.undo.length > 48) data.undo.shift();
    data.redo = [];
    refreshUndoButtons();
  }
  function refreshUndoButtons() {
    document.getElementById("undo").disabled = !data.undo.length;
    document.getElementById("redo").disabled = !data.redo.length;
  }
  function setStatus(msg, ok) {
    var el = document.getElementById("status");
    el.textContent = msg;
    el.className = "ss-note " + (ok ? "ss-ok" : "ss-bad");
  }
  function paintLook() { root.setAttribute("data-look", look); }

  function filteredCatalog() {
    var type = document.getElementById("filter-type").value;
    var diff = document.getElementById("filter-diff").value;
    return CATALOG.filter(function (p) {
      if (type !== "all" && p.type !== type) return false;
      if (diff !== "all" && p.difficulty !== diff) return false;
      return true;
    });
  }
  function renderPicker() {
    var sel = document.getElementById("puzzle-pick");
    var cur = data.puzzleId;
    var items = filteredCatalog();
    if (!items.length) items = CATALOG;
    sel.textContent = "";
    items.forEach(function (p) {
      var o = document.createElement("option");
      o.value = p.id;
      o.textContent = p.title + (p.daily ? " (today)" : "") + " (" + p.type + ", " + p.difficulty + ")";
      if (p.id === cur) o.selected = true;
      sel.appendChild(o);
    });
    if (!items.some(function (p) { return p.id === cur; }) && items[0]) {
      data.puzzleId = items[0].id;
      persist();
    }
  }

  function netRot(st, p, r, c) {
    var id = r + "-" + c;
    if (st.rots[id] == null) {
      st.rots[id] = (p.startRot && p.startRot[id] != null) ? p.startRot[id] : 0;
    }
    return st.rots[id];
  }

  function renderMatch(p) {
    var st = stateFor(p.id);
    var board = document.getElementById("board");
    board.className = "ss-grid";
    board.textContent = "";
    var table = document.createElement("table");
    var hr = document.createElement("tr");
    hr.appendChild(document.createElement("th"));
    p.cols.forEach(function (c) {
      var th = document.createElement("th"); th.scope = "col"; th.textContent = c; hr.appendChild(th);
    });
    table.appendChild(document.createElement("thead")).appendChild(hr);
    var tbody = document.createElement("tbody");
    p.rows.forEach(function (rowLabel, ri) {
      var tr = document.createElement("tr");
      var th = document.createElement("th"); th.scope = "row"; th.textContent = rowLabel; tr.appendChild(th);
      p.cols.forEach(function (colLabel, ci) {
        var td = document.createElement("td");
        var id = ri + "-" + ci;
        td.className = "ss-cell";
        td.setAttribute("role", "button");
        td.tabIndex = ri === focusRC.r && ci === focusRC.c ? 0 : -1;
        td.setAttribute("aria-label", rowLabel + " with " + colLabel);
        var v = st.marks[id] || "";
        if (v) td.setAttribute("data-v", v);
        td.textContent = v === "yes" ? "Yes" : v === "no" ? "No" : "";
        td.addEventListener("click", function () { focusRC = { r: ri, c: ci }; cycleMatch(p.id, id); });
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    board.appendChild(table);
    var clues = document.getElementById("clues");
    clues.hidden = false;
    clues.textContent = "";
    p.clues.forEach(function (t) {
      var li = document.createElement("li"); li.textContent = t; clues.appendChild(li);
    });
  }

  function renderLatin(p) {
    var st = stateFor(p.id);
    var board = document.getElementById("board");
    var n = p.solution.length;
    board.className = "ss-latin";
    board.style.gridTemplateColumns = "repeat(" + n + ", 1fr)";
    board.textContent = "";
    document.getElementById("clues").hidden = true;
    var r, c, btn, id;
    for (r = 0; r < n; r++) for (c = 0; c < n; c++) {
      id = r + "-" + c;
      btn = document.createElement("button");
      btn.type = "button";
      btn.tabIndex = r === focusRC.r && c === focusRC.c ? 0 : -1;
      btn.setAttribute("aria-label", "Row " + (r + 1) + " column " + (c + 1));
      if (p.givens[id]) {
        btn.setAttribute("data-given", "true");
        btn.textContent = String(p.givens[id]);
        btn.disabled = true;
      } else {
        if (data.pencil && st.pencils[id]) {
          btn.setAttribute("data-pencil", "true");
          btn.textContent = st.pencils[id];
        } else btn.textContent = st.latin[id] ? String(st.latin[id]) : "";
        btn.addEventListener("click", function (ev) {
          var b = ev.currentTarget;
          var pr = parseInt(b.parentElement && b.getAttribute ? 0 : 0, 10);
        });
      }
      btn.setAttribute("data-r", String(r));
      btn.setAttribute("data-c", String(c));
      if (!p.givens[id]) btn.addEventListener("click", (function (rr, cc) {
        return function () { focusRC = { r: rr, c: cc }; cycleLatin(p.id, rr, cc); };
      })(r, c));
      board.appendChild(btn);
    }
  }

  function pipeGlyph(mask) {
    var n = mask & 1, e = mask & 2, s = mask & 4, w = mask & 8;
    if ((n || s) && (e || w)) return (n && s && e && w) ? "+" : (n && e ? "L" : n && w ? "J" : s && e ? "r" : "7");
    if (n && s) return "|";
    if (e && w) return "=";
    return ".";
  }

  function ensureNetState(st, p) {
    var r, c, id;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) {
      id = r + "-" + c;
      if (st.rots[id] == null) st.rots[id] = (p.startRot && p.startRot[id] != null) ? p.startRot[id] : 0;
    }
  }

  function renderNet(p) {
    var st = stateFor(p.id);
    ensureNetState(st, p);
    var board = document.getElementById("board");
    board.className = "ss-lights ss-net";
    board.style.gridTemplateColumns = "repeat(" + p.cols + ", 1fr)";
    board.textContent = "";
    document.getElementById("clues").hidden = true;
    var r, c, btn, id, mask;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) {
      id = r + "-" + c;
      mask = Eng.rotMask(p.tiles[r][c], netRot(st, p, r, c));
      btn = document.createElement("button");
      btn.type = "button";
      btn.tabIndex = r === focusRC.r && c === focusRC.c ? 0 : -1;
      btn.setAttribute("aria-label", "Pipe row " + (r + 1) + " column " + (c + 1) + ", rotation " + netRot(st, p, r, c));
      btn.textContent = pipeGlyph(mask);
      btn.setAttribute("data-r", String(r));
      btn.setAttribute("data-c", String(c));
      (function (rr, cc, cell) {
        cell.addEventListener("click", function () { focusRC = { r: rr, c: cc }; rotateNet(p.id, rr, cc); });
      })(r, c, btn);
      board.appendChild(btn);
    }
  }

  function toggleLoopyEdge(id, ek) {
    snap();
    var st = stateFor(id);
    if (st.edges[ek]) delete st.edges[ek]; else st.edges[ek] = true;
    persist(); paintBoard();
  }
  function renderLoopy(p) {
    var st = stateFor(p.id);
    var board = document.getElementById("board");
    board.className = "ss-loopy";
    board.style.gridTemplateColumns = "repeat(" + p.cols + ", minmax(44px, 1fr))";
    board.textContent = "";
    document.getElementById("clues").hidden = true;
    var r, c, cell, clue, top, left, ek;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) {
      cell = document.createElement("div");
      cell.className = "ss-loopy-cell";
      cell.tabIndex = r === focusRC.r && c === focusRC.c ? 0 : -1;
      clue = p.clues[r][c];
      cell.textContent = clue == null ? "" : String(clue);
      top = document.createElement("button");
      top.type = "button"; top.className = "ss-edge ss-edge-top";
      ek = "h-" + r + "-" + c;
      if (st.edges[ek]) top.setAttribute("data-on", "true");
      (function (ekey) { top.addEventListener("click", function (e) { e.stopPropagation(); toggleLoopyEdge(p.id, ekey); }); })(ek);
      left = document.createElement("button");
      left.type = "button"; left.className = "ss-edge ss-edge-left";
      ek = "v-" + r + "-" + c;
      if (st.edges[ek]) left.setAttribute("data-on", "true");
      (function (ekey) { left.addEventListener("click", function (e) { e.stopPropagation(); toggleLoopyEdge(p.id, ekey); }); })(ek);
      cell.appendChild(top); cell.appendChild(left);
      (function (rr, cc) { cell.addEventListener("click", function () { focusRC = { r: rr, c: cc }; paintBoard(); }); })(r, c);
      board.appendChild(cell);
    }
  }
  function bridgeCount(st, key) { var v = st.brg[key]; return v == null ? 0 : v; }
  function cycleBridge(id, key) {
    snap(); var st = stateFor(id); var v = (bridgeCount(st, key) + 1) % 3;
    if (v) st.brg[key] = v; else delete st.brg[key];
    persist(); paintBoard();
  }
  function renderBridges(p) {
    var st = stateFor(p.id);
    var board = document.getElementById("board");
    board.className = "ss-bridges-wrap";
    board.textContent = "";
    document.getElementById("clues").hidden = true;
    var grid = document.createElement("div");
    grid.className = "ss-bridges";
    grid.style.gridTemplateColumns = "repeat(" + p.cols + ", minmax(36px, 1fr))";
    var map = {}, i;
    for (i = 0; i < p.islands.length; i++) map[p.islands[i].r + "-" + p.islands[i].c] = p.islands[i].n;
    var r, c, btn, id;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) {
      id = r + "-" + c;
      btn = document.createElement("button");
      btn.type = "button";
      if (map[id] != null) { btn.className = "ss-island"; btn.textContent = String(map[id]); }
      else { btn.className = "ss-water"; btn.textContent = ""; }
      (function (rr, cc) { btn.addEventListener("click", function () { focusRC = { r: rr, c: cc }; paintBoard(); }); })(r, c);
      grid.appendChild(btn);
    }
    board.appendChild(grid);
    var links = document.createElement("div");
    links.className = "ss-bridge-links";
    p.pairs.forEach(function (pr, idx) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "ss-bridge-link";
      b.textContent = "Link " + (idx + 1) + ": " + bridgeCount(st, pr.key) + " bridges";
      (function (pk) { b.addEventListener("click", function () { cycleBridge(p.id, pk); }); })(pr.key);
      links.appendChild(b);
    });
    board.appendChild(links);
  }

  function renderLights(p) {
    var st = stateFor(p.id);
    var board = document.getElementById("board");
    board.className = "ss-lights";
    board.style.gridTemplateColumns = "repeat(" + p.cols + ", 1fr)";
    board.textContent = "";
    document.getElementById("clues").hidden = true;
    var rows = p.walls.split("\n"), r, c, btn, id;
    for (r = 0; r < p.rows; r++) for (c = 0; c < p.cols; c++) {
      id = r + "-" + c;
      btn = document.createElement("button");
      btn.type = "button";
      btn.tabIndex = r === focusRC.r && c === focusRC.c ? 0 : -1;
      if (rows[r][c] === "#") {
        btn.setAttribute("data-wall", "true");
        btn.textContent = p.numbers[id] ? String(p.numbers[id]) : "";
        btn.setAttribute("aria-label", "Wall" + (p.numbers[id] ? " clue " + p.numbers[id] : ""));
      } else {
        if (st.bulbs[id]) { btn.setAttribute("data-bulb", "true"); btn.textContent = "Bulb"; }
        else if (Eng.litFromBulbs(st.bulbs, p, r, c)) { btn.setAttribute("data-lit", "true"); btn.textContent = ""; }
        btn.setAttribute("aria-label", "Cell row " + (r + 1) + " column " + (c + 1));
        (function (rr, cc) {
          btn.addEventListener("click", function () { focusRC = { r: rr, c: cc }; toggleBulb(p.id, rr, cc); });
        })(r, c);
      }
      board.appendChild(btn);
    }
  }

  function paintBoard() {
    var p = puzzleById(data.puzzleId);
    document.getElementById("pencil").hidden = p.type !== "latin";
    if (p.type === "match") renderMatch(p);
    else if (p.type === "latin") renderLatin(p);
    else if (p.type === "net") renderNet(p);
    else if (p.type === "loopy") renderLoopy(p);
    else if (p.type === "bridges") renderBridges(p);
    else renderLights(p);
  }
  function paintAll() { paintLook(); renderPicker(); paintBoard(); refreshUndoButtons(); }

  function cycleMatch(id, cell) {
    snap();
    var st = stateFor(id);
    var order = ["", "yes", "no"], cur = st.marks[cell] || "";
    var next = order[(order.indexOf(cur) + 1) % order.length];
    if (next) st.marks[cell] = next; else delete st.marks[cell];
    persist(); paintBoard();
  }
  function cycleLatin(id, r, c) {
    var idc = r + "-" + c, pz = puzzleById(id);
    if (pz.givens[idc]) return;
    snap();
    var st = stateFor(id);
    if (data.pencil) {
      var cur = st.pencils[idc] || "", d, next = "";
      for (d = 1; d <= 4; d++) if (cur.indexOf(String(d)) < 0) next = String(d);
      if (!next) delete st.pencils[idc];
      else if (cur.indexOf(next) >= 0) st.pencils[idc] = cur.replace(next, "");
      else st.pencils[idc] = (cur + next).split("").sort().join("");
    } else {
      var v = st.latin[idc] || 0;
      v = (v % 4) + 1;
      st.latin[idc] = v;
      delete st.pencils[idc];
    }
    persist(); paintBoard();
  }
  function toggleBulb(id, r, c) {
    snap();
    var st = stateFor(id), idc = r + "-" + c;
    if (st.bulbs[idc]) delete st.bulbs[idc]; else st.bulbs[idc] = true;
    persist(); paintBoard();
  }
  function rotateNet(id, r, c) {
    var st = stateFor(id), idc = r + "-" + c, p = puzzleById(id);
    snap();
    var rot = netRot(st, p, r, c);
    st.rots[idc] = (rot + 1) % 4;
    persist(); paintBoard();
  }

  function checkPuzzle() {
    var p = puzzleById(data.puzzleId), st = stateFor(p.id), ok = false;
    if (p.type === "match") {
      ok = true;
      var truth = Object.create(null), i;
      for (i = 0; i < p.yes.length; i++) truth[p.yes[i]] = true;
      var ri, ci, id, rowYes, colYes;
      for (ri = 0; ri < p.rows.length; ri++) {
        rowYes = 0;
        for (ci = 0; ci < p.cols.length; ci++) {
          id = ri + "-" + ci;
          if (st.marks[id] === "yes") {
            if (!truth[id]) ok = false;
            rowYes++;
          } else if (st.marks[id] === "no" && truth[id]) ok = false;
        }
        if (rowYes !== 1) ok = false;
      }
      for (ci = 0; ci < p.cols.length; ci++) {
        colYes = 0;
        for (ri = 0; ri < p.rows.length; ri++) if (st.marks[ri + "-" + ci] === "yes") colYes++;
        if (colYes !== 1) ok = false;
      }
      setStatus(ok ? "Grid matches the clues." : "Not solved yet.", ok);
    } else if (p.type === "latin") {
      ok = true;
      var r, c, v, n = p.solution.length;
      for (r = 0; r < n; r++) for (c = 0; c < n; c++) {
        v = p.givens[r + "-" + c] || st.latin[r + "-" + c];
        if (p.solution[r][c] !== v) ok = false;
      }
      setStatus(ok ? "Latin square complete." : "Some cells are wrong or empty.", ok);
    } else if (p.type === "net") {
      ensureNetState(st, p);
      ok = Eng.netSolved(st.rots, p);
      setStatus(ok ? "Net is connected." : "Rotate tiles until the network links up.", ok);
    } else if (p.type === "loopy") {
      ok = Eng.loopySolved(st.edges, p);
      setStatus(ok ? "Loop matches every clue." : "Not solved yet.", ok);
    } else if (p.type === "bridges") {
      ok = Eng.bridgesSolved(st, p);
      setStatus(ok ? "All islands are linked." : "Not solved yet.", ok);
    } else {
      ok = Eng.lightsSolvedState(st.bulbs, p);
      setStatus(ok ? "Room fully lit with no clashing bulbs." : "Not solved yet.", ok);
    }
  }

  function applyHint() {
    var p = puzzleById(data.puzzleId), st = stateFor(p.id);
    snap();
    if (p.type === "match") {
      var i, id;
      for (i = 0; i < p.yes.length; i++) {
        id = p.yes[i];
        if (st.marks[id] !== "yes") { st.marks[id] = "yes"; persist(); paintBoard(); setStatus("Hint placed.", true); return; }
      }
    } else if (p.type === "latin") {
      var r, c, idc;
      for (r = 0; r < p.solution.length; r++) for (c = 0; c < p.solution.length; c++) {
        idc = r + "-" + c;
        if (!p.givens[idc] && st.latin[idc] !== p.solution[r][c]) {
          st.latin[idc] = p.solution[r][c]; persist(); paintBoard(); setStatus("Hint placed.", true); return;
        }
      }
    } else if (p.type === "net") {
      var rr, cc, nid;
      for (rr = 0; rr < p.rows; rr++) for (cc = 0; cc < p.cols; cc++) {
        nid = rr + "-" + cc;
        if (st.rots[nid] !== p.solutionRot[nid]) {
          st.rots[nid] = p.solutionRot[nid];
          persist(); paintBoard(); setStatus("Hint placed.", true); return;
        }
      }
    } else if (p.type === "loopy" && p.solution) {
      var ek2;
      for (ek2 in p.solution) if (p.solution[ek2] && !st.edges[ek2]) {
        st.edges[ek2] = true; persist(); paintBoard(); setStatus("Hint placed.", true); return;
      }
    } else if (p.type === "bridges" && p.solution) {
      var pk2;
      for (pk2 in p.solution) if ((st.brg[pk2] || 0) !== p.solution[pk2]) {
        st.brg[pk2] = p.solution[pk2]; persist(); paintBoard(); setStatus("Hint placed.", true); return;
      }
    } else {
      var j, bid;
      for (j = 0; j < p.bulbs.length; j++) {
        bid = p.bulbs[j];
        if (!st.bulbs[bid]) { st.bulbs[bid] = true; persist(); paintBoard(); setStatus("Hint placed.", true); return; }
      }
    }
    setStatus("No more hints.", false);
  }

  function clearPuzzle() {
    snap();
    data.states[data.puzzleId] = { marks: {}, latin: {}, pencils: {}, bulbs: {}, rots: {}, edges: {}, brg: {} };
    persist(); paintBoard(); setStatus("Cleared.", false);
  }
  function seedDemoPack() {
    data.puzzleId = "match-tea";
    data.states = {};
    data.undo = []; data.redo = [];
    persist();
  }

  function boardSize(p) {
    if (p.type === "match") return { r: p.rows.length, c: p.cols.length };
    if (p.type === "latin") return { r: p.solution.length, c: p.solution.length };
    return { r: p.rows, c: p.cols };
  }

  function onKey(e) {
    var p = puzzleById(data.puzzleId), sz = boardSize(p);
    if (e.key === "ArrowRight") { focusRC.c = Math.min(sz.c - 1, focusRC.c + 1); paintBoard(); e.preventDefault(); }
    else if (e.key === "ArrowLeft") { focusRC.c = Math.max(0, focusRC.c - 1); paintBoard(); e.preventDefault(); }
    else if (e.key === "ArrowDown") { focusRC.r = Math.min(sz.r - 1, focusRC.r + 1); paintBoard(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { focusRC.r = Math.max(0, focusRC.r - 1); paintBoard(); e.preventDefault(); }
    else if (e.key === " " || e.key === "Enter") {
      e.preventDefault();
      if (p.type === "match") cycleMatch(p.id, focusRC.r + "-" + focusRC.c);
      else if (p.type === "latin") cycleLatin(p.id, focusRC.r, focusRC.c);
      else if (p.type === "net") rotateNet(p.id, focusRC.r, focusRC.c);
      else if (p.type === "loopy") toggleLoopyEdge(p.id, "h-" + focusRC.r + "-" + focusRC.c);
      else if (p.type === "bridges" && p.pairs[0]) cycleBridge(p.id, p.pairs[0].key);
      else toggleBulb(p.id, focusRC.r, focusRC.c);
    } else if (p.type === "latin" && !data.pencil && e.key >= "1" && e.key <= "4") {
      var idc = focusRC.r + "-" + focusRC.c;
      if (puzzleById(p.id).givens[idc]) return;
      snap();
      var st = stateFor(p.id);
      st.latin[idc] = parseInt(e.key, 10);
      persist(); paintBoard();
    }
  }

  globalThis.SlySolve = { seedDemoPack: seedDemoPack, catalog: function () { return CATALOG; }, APP_ID: APP_ID };

  document.getElementById("board").addEventListener("keydown", onKey);
  document.getElementById("filter-type").addEventListener("change", function () { renderPicker(); paintBoard(); });
  document.getElementById("filter-diff").addEventListener("change", function () { renderPicker(); paintBoard(); });
  document.getElementById("puzzle-pick").addEventListener("change", function (e) {
    data.puzzleId = e.target.value;
    focusRC = { r: 0, c: 0 };
    persist(); paintAll(); setStatus("", false);
  });
  document.getElementById("look").addEventListener("click", function () {
    look = LOOKS[(LOOKS.indexOf(look) + 1) % LOOKS.length];
    var hub = read(HUB) || { schemaVersion: 1 }; hub.look = look; write(HUB, hub); paintLook();
  });
  document.getElementById("export").addEventListener("click", function () {
    var a = document.createElement("a");
    a.download = "slysolve-backup.json";
    a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    a.click(); URL.revokeObjectURL(a.href);
  });
  document.getElementById("undo").addEventListener("click", function () {
    if (!data.undo.length) return;
    data.redo.push(JSON.stringify(data.states[data.puzzleId]));
    data.states[data.puzzleId] = JSON.parse(data.undo.pop());
    persist(); paintBoard(); refreshUndoButtons();
  });
  document.getElementById("redo").addEventListener("click", function () {
    if (!data.redo.length) return;
    data.undo.push(JSON.stringify(data.states[data.puzzleId]));
    data.states[data.puzzleId] = JSON.parse(data.redo.pop());
    persist(); paintBoard(); refreshUndoButtons();
  });
  document.getElementById("pencil").addEventListener("click", function () {
    data.pencil = !data.pencil;
    document.getElementById("pencil").setAttribute("aria-pressed", data.pencil ? "true" : "false");
    paintBoard();
  });
  document.getElementById("hint").addEventListener("click", applyHint);
  document.getElementById("check").addEventListener("click", checkPuzzle);
  document.getElementById("clear").addEventListener("click", clearPuzzle);

  function reloadFromStore() {
    saved = read(storageKey(KEY));
    if (saved && saved.schema === 2) data = saved;
    else {
      data = { schema: 2, puzzleId: CATALOG[0].id, states: {}, undo: [], redo: [], pencil: false };
    }
    paintAll();
  }

  function tourAdapter() {
  var host = null;
    function ensureHost() {
      if (host) return host;
      host = document.createElement("div");
      host.id = "demo-tour";
      host.className = "ss-tour";
      host.hidden = true;
      document.body.appendChild(host);
      return host;
    }
    return {
      close: function () {
        var h = document.getElementById("demo-tour");
        if (h) h.hidden = true;
      },
      showStep: function (step, i, total, ctl) {
        var h = ensureHost();
        h.hidden = false;
        h.textContent = "";
        var p = document.createElement("p");
        p.textContent = (step.title ? step.title + ". " : "") + (step.body || "");
        h.appendChild(p);
        var bar = document.createElement("div");
        bar.className = "ss-toolbar";
        var skip = document.createElement("button");
        skip.type = "button";
        skip.textContent = ctl.labels.skip;
        skip.addEventListener("click", ctl.onSkip);
        var next = document.createElement("button");
        next.type = "button";
        next.textContent = ctl.isLast ? ctl.labels.done : ctl.labels.next;
        next.addEventListener("click", ctl.onNext);
        bar.appendChild(skip);
        bar.appendChild(next);
        h.appendChild(bar);
      }
    };
  }

  Demo._uiSetDemoActive = function (appId, on, meta) {
    var banner = document.getElementById("demo-banner");
    var exitBtn = document.getElementById("exit-demo");
    var tryBtn = document.getElementById("try-demo");
    if (banner) {
      banner.hidden = !on;
      banner.textContent = (meta && meta.label) || "Demo mode";
    }
    if (exitBtn) exitBtn.hidden = !on;
    if (tryBtn) tryBtn.hidden = !!on;
  };

  Demo.onAfterExit = function () { reloadFromStore(); };

  function startDemo() {
    Demo.beginSession(APP_ID, {
      banner: { label: "Demo mode. Sample puzzles only." },
      onEnter: function () {
        seedDemoPack();
        reloadFromStore();
      },
      tourSteps: [
        { target: "#filter-type", title: "Filter", body: "Narrow puzzle types." },
        { target: "#puzzle-pick", title: "Pick", body: "Choose a sample puzzle." },
        { target: "#board", title: "Board", body: "Use keys or taps to solve." },
        { target: "#check", title: "Check", body: "Verify your answer." }
      ],
      adapter: tourAdapter()
    });
  }

  document.getElementById("try-demo").addEventListener("click", startDemo);
  document.getElementById("exit-demo").addEventListener("click", function () { Demo.endSession(APP_ID); });
  document.getElementById("factory-reset").addEventListener("click", function () {
    if (!window.confirm("Delete all SlySolve data on this device?")) return;
    Demo.factoryReset(APP_ID, [KEY]);
    reloadFromStore();
  });

  if (Demo.isActive(APP_ID)) Demo._uiSetDemoActive(APP_ID, true, { label: "Demo mode. Sample puzzles only." });
  else if (saved && saved.schema < 2 && saved.schema >= 1) {
    data = {
      schema: 2,
      puzzleId: data.puzzleId,
      states: saved.states || {},
      undo: [],
      redo: [],
      pencil: false
    };
    persist();
  }

  paintAll();
})();