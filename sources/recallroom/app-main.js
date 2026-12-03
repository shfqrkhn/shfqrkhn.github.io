(function () {
  "use strict";
  var APP_ID = "recallroom-flashcards";
  var KEY = "omn.apps.recallroom-flashcards.v1";
  var HUB = "hub.prefs.v1";
  var L = ["auto", "paper", "charcoal", "black"];
  var state = { schema: 1, decks: [] };
  var selectedDeckId = null;
  var reviewPointer = { deckId: null, cardId: null, revealed: false };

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

  function uid() {
    return "id-" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);
  }

  function load() {
    var d = r(KEY);
    if (d && d.schema === 1 && Array.isArray(d.decks)) state = d;
    else state = { schema: 1, decks: [] };
  }

  function save() {
    w(KEY, state);
  }

  function emptyStore() {
    state = { schema: 1, decks: [] };
    selectedDeckId = null;
    reviewPointer = { deckId: null, cardId: null, revealed: false };
    save();
  }

  function dayStart(d) {
    var x = new Date(d);
    x.setHours(0, 0, 0, 0);
    return x;
  }

  function isDue(card) {
    if (!card.due) return true;
    return dayStart(card.due) <= dayStart(new Date());
  }

  function dueCards() {
    var out = [];
    state.decks.forEach(function (deck) {
      (deck.cards || []).forEach(function (card) {
        if (isDue(card)) out.push({ deck: deck, card: card });
      });
    });
    out.sort(function (a, b) {
      return (a.card.due || "") < (b.card.due || "") ? -1 : 1;
    });
    return out;
  }

  function nextInterval(card, good) {
    var interval = card.intervalDays || 0;
    if (!good) return 1;
    if (interval < 1) return 1;
    if (interval === 1) return 3;
    return Math.min(interval * 2, 365);
  }

  function schedule(card, good) {
    var days = nextInterval(card, good);
    card.intervalDays = days;
    card.reps = (card.reps || 0) + 1;
    var due = new Date();
    due.setDate(due.getDate() + days);
    card.due = due.toISOString();
  }

  function view(id) {
    ["decks", "review", "backup"].forEach(function (v) {
      document.getElementById("panel-" + v).hidden = v !== id;
      var tab = document.getElementById("view-" + v);
      if (tab) tab.setAttribute("aria-current", v === id ? "page" : "false");
    });
  }

  function setStatus(msg) {
    var el = document.getElementById("status-line");
    if (el) el.textContent = msg;
  }

  function renderDecks() {
    var list = document.getElementById("deck-list");
    var count = document.getElementById("deck-count");
    if (!list) return;
    list.textContent = "";
    count.textContent = state.decks.length + " deck" + (state.decks.length === 1 ? "" : "s");
    state.decks.forEach(function (deck) {
      var li = document.createElement("li");
      var row = document.createElement("div");
      row.className = "row";
      var pick = document.createElement("button");
      pick.type = "button";
      pick.className = "btn" + (selectedDeckId === deck.id ? " pri" : "");
      pick.textContent = deck.title + " (" + (deck.cards || []).length + " cards)";
      pick.onclick = function () {
        selectedDeckId = deck.id;
        renderDecks();
        renderCards();
      };
      var del = document.createElement("button");
      del.type = "button";
      del.className = "btn dan";
      del.textContent = "Delete deck";
      del.onclick = function () {
        if (!confirm("Delete deck and all cards?")) return;
        state.decks = state.decks.filter(function (d) {
          return d.id !== deck.id;
        });
        if (selectedDeckId === deck.id) selectedDeckId = null;
        save();
        renderDecks();
        renderCards();
        renderReview();
      };
      row.appendChild(pick);
      row.appendChild(del);
      li.appendChild(row);
      list.appendChild(li);
    });
    var editor = document.getElementById("deck-editor");
    if (editor) editor.hidden = !selectedDeckId;
    var title = document.getElementById("editor-deck-title");
    if (title && selectedDeckId) {
      var d = state.decks.find(function (x) {
        return x.id === selectedDeckId;
      });
      title.textContent = d ? "Cards in " + d.title : "Cards";
    }
  }

  function deckById(id) {
    return state.decks.find(function (d) {
      return d.id === id;
    });
  }

  function renderCards() {
    var list = document.getElementById("card-list");
    if (!list) return;
    list.textContent = "";
    var deck = selectedDeckId ? deckById(selectedDeckId) : null;
    if (!deck) return;
    (deck.cards || []).forEach(function (card) {
      var li = document.createElement("li");
      var front = document.createElement("p");
      front.textContent = "Front: " + card.front;
      var back = document.createElement("p");
      back.className = "mut";
      back.textContent = "Back: " + card.back;
      var row = document.createElement("div");
      row.className = "row";
      var edit = document.createElement("button");
      edit.type = "button";
      edit.className = "btn";
      edit.textContent = "Edit";
      edit.onclick = function () {
        var nf = prompt("Front", card.front);
        if (nf === null) return;
        var nb = prompt("Back", card.back);
        if (nb === null) return;
        card.front = nf.trim() || card.front;
        card.back = nb.trim() || card.back;
        save();
        renderCards();
      };
      var del = document.createElement("button");
      del.type = "button";
      del.className = "btn dan";
      del.textContent = "Delete";
      del.onclick = function () {
        deck.cards = deck.cards.filter(function (c) {
          return c.id !== card.id;
        });
        save();
        renderCards();
        renderReview();
      };
      row.appendChild(edit);
      row.appendChild(del);
      li.appendChild(front);
      li.appendChild(back);
      li.appendChild(row);
      list.appendChild(li);
    });
  }

  function clearReviewUi() {
    reviewPointer = { deckId: null, cardId: null, revealed: false };
    document.getElementById("card-front-view").hidden = true;
    document.getElementById("card-back-view").hidden = true;
    document.getElementById("review-actions").hidden = true;
    document.getElementById("reveal-card").hidden = false;
    document.getElementById("grade-again").hidden = true;
    document.getElementById("grade-good").hidden = true;
  }

  function showCurrentReview() {
    var queue = dueCards();
    var line = document.getElementById("review-queue");
    if (!queue.length) {
      line.textContent = "Nothing due. Add cards or wait for the next due date.";
      clearReviewUi();
      return;
    }
    var item = queue[0];
    if (!reviewPointer.cardId) {
      reviewPointer = { deckId: item.deck.id, cardId: item.card.id, revealed: false };
    }
    var deck = deckById(reviewPointer.deckId);
    var card = deck && (deck.cards || []).find(function (c) {
      return c.id === reviewPointer.cardId;
    });
    if (!card || !isDue(card)) {
      reviewPointer = { deckId: null, cardId: null, revealed: false };
      showCurrentReview();
      return;
    }
    line.textContent = queue.length + " card" + (queue.length === 1 ? "" : "s") + " due. Deck: " + deck.title + ".";
    var frontEl = document.getElementById("card-front-view");
    var backEl = document.getElementById("card-back-view");
    frontEl.hidden = false;
    backEl.hidden = !reviewPointer.revealed;
    frontEl.textContent = card.front;
    backEl.textContent = card.back;
    document.getElementById("review-actions").hidden = false;
    document.getElementById("reveal-card").hidden = reviewPointer.revealed;
    document.getElementById("grade-again").hidden = !reviewPointer.revealed;
    document.getElementById("grade-good").hidden = !reviewPointer.revealed;
  }

  function renderReview() {
    showCurrentReview();
  }

  function grade(good) {
    var deck = deckById(reviewPointer.deckId);
    if (!deck) return;
    var card = (deck.cards || []).find(function (c) {
      return c.id === reviewPointer.cardId;
    });
    if (!card) return;
    schedule(card, good);
    save();
    reviewPointer = { deckId: null, cardId: null, revealed: false };
    renderReview();
    renderDecks();
    renderCards();
    setStatus(good ? "Scheduled next review." : "Card returns tomorrow.");
  }

  function exportBackup() {
    var pack = {
      format: "recallroom-backup",
      schema: 1,
      exported: new Date().toISOString(),
      data: state
    };
    var js = JSON.stringify(pack, null, 2);
    var a = document.createElement("a");
    a.download = "recallroom-backup.json";
    a.href = URL.createObjectURL(new Blob([js], { type: "application/json" }));
    a.click();
    setStatus("Backup file saved.");
  }

  function importBackup(obj) {
    if (!obj || obj.format !== "recallroom-backup" || !obj.data || obj.data.schema !== 1) {
      setStatus("Invalid backup file.");
      return;
    }
    state = obj.data;
    selectedDeckId = null;
    reviewPointer = { deckId: null, cardId: null, revealed: false };
    save();
    paint();
    setStatus("Backup imported.");
  }

  function paint() {
    renderDecks();
    renderCards();
    renderReview();
  }

  function reloadFromStore() {
    load();
    paint();
    return Promise.resolve();
  }

  globalThis.RecallRoom = {
    APP_ID: APP_ID,
    KEY: KEY,
    reloadFromStore: reloadFromStore,
    paint: paint,
    emptyStore: emptyStore
  };

  document.getElementById("view-decks").onclick = function () {
    view("decks");
  };
  document.getElementById("view-review").onclick = function () {
    view("review");
    renderReview();
  };
  document.getElementById("view-backup").onclick = function () {
    view("backup");
  };
  document.getElementById("deck-add").onsubmit = function (ev) {
    ev.preventDefault();
    var input = document.getElementById("deck-title");
    var title = (input.value || "").trim();
    if (!title) return;
    state.decks.push({ id: uid(), title: title, cards: [] });
    input.value = "";
    save();
    renderDecks();
    setStatus("Deck added.");
  };
  document.getElementById("card-add").onsubmit = function (ev) {
    ev.preventDefault();
    var deck = selectedDeckId ? deckById(selectedDeckId) : null;
    if (!deck) return;
    var front = document.getElementById("card-front").value.trim();
    var back = document.getElementById("card-back").value.trim();
    if (!front || !back) return;
    deck.cards.push({
      id: uid(),
      front: front,
      back: back,
      due: new Date().toISOString(),
      intervalDays: 0,
      reps: 0
    });
    document.getElementById("card-front").value = "";
    document.getElementById("card-back").value = "";
    save();
    renderCards();
    renderDecks();
    renderReview();
    setStatus("Card added.");
  };
  document.getElementById("reveal-card").onclick = function () {
    reviewPointer.revealed = true;
    showCurrentReview();
  };
  document.getElementById("grade-again").onclick = function () {
    grade(false);
  };
  document.getElementById("grade-good").onclick = function () {
    grade(true);
  };
  document.getElementById("export-backup").onclick = exportBackup;
  document.getElementById("import-backup").onclick = function () {
    document.getElementById("file-import").click();
  };
  document.getElementById("file-import").onchange = function (e) {
    var f = e.target.files[0];
    if (!f) return;
    f.text()
      .then(function (txt) {
        importBackup(JSON.parse(txt));
      })
      .catch(function () {
        setStatus("Could not read backup.");
      });
    e.target.value = "";
  };
  document.getElementById("look").onclick = function () {
    var c = document.documentElement.getAttribute("data-look") || "auto";
    var n = L[(L.indexOf(c) + 1) % L.length];
    var p = r(HUB) || { schemaVersion: 1 };
    p.look = n;
    w(HUB, p);
    document.documentElement.setAttribute("data-look", n);
  };

  load();
  if (!r(KEY)) save();
  view("decks");
  paint();
})();