// A Library table pack. Reads one gzipped file beside the page; writes nothing. Pack text is only ever set as text.
(function () {
  "use strict";
  var table = document.getElementById("table"), count = document.getElementById("count");
  var filter = document.getElementById("filter"), about = document.getElementById("about");

  function el(tag, text) {
    var node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function link(href, text) {
    var a = el("a", text);
    a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer";
    return a;
  }
  function empty(v) { return v === null || v === "" || Array.isArray(v) && !v.length; }
  function fold(text) { return String(text).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
  function words(v) {
    if (Array.isArray(v)) return v.map(words).join(", ");
    if (typeof v === "boolean") return v ? "yes" : "no";
    return v === null || v === undefined ? "" : String(v);
  }
  // Any value, nested or not, as readable lists. Only https text becomes a link.
  function shown(value) {
    if (Array.isArray(value) && value.some(function (v) { return v && typeof v === "object"; })) {
      var list = el("ul");
      value.forEach(function (v) { var li = el("li"); li.append(shown(v)); list.append(li); });
      return list;
    }
    if (value && typeof value === "object" && !Array.isArray(value)) {
      var dl = el("dl");
      Object.keys(value).forEach(function (k) {
        if (empty(value[k])) return;
        var dd = el("dd"); dd.append(shown(value[k])); dl.append(el("dt", k), dd);
      });
      return dl;
    }
    if (typeof value === "string" && /^https:\/\/\S+$/.test(value)) return link(value, value);
    return document.createTextNode(words(value));
  }

  function start(data) {
    var columns = data.columns, details = data.details || {};
    var listed = columns.filter(function (c) { return c.list; });
    if (!listed.length) listed = columns;
    var key = columns.findIndex(function (c) { return c.key; });
    var at = function (c) { return columns.indexOf(c); };
    var keys = {};
    if (key >= 0) data.rows.forEach(function (r) { keys[r[key]] = true; });
    // A part of `details` keyed by row keys belongs to its row; any other part is about the whole table.
    var perRow = Object.keys(details).filter(function (part) {
      var v = details[part];
      return v && typeof v === "object" && !Array.isArray(v) && Object.keys(v).every(function (k) { return keys[k]; });
    });

    function opened(row) {
      var out = el("div"), plain = {}, groups = {};
      columns.forEach(function (c, i) {
        if (empty(row[i])) return;
        if (c.group) {
          (Array.isArray(row[i]) ? row[i] : [row[i]]).forEach(function (v, n) {
            var list = groups[c.group] = groups[c.group] || [];
            list[n] = list[n] || {};
            if (v !== null) list[n][c.title] = v;
          });
        } else if (c.type === "link") plain[c.title] = row[i];
        else plain[c.title] = words(row[i]);
      });
      out.append(shown(plain));
      Object.keys(groups).forEach(function (g) {
        groups[g].forEach(function (values, n) {
          out.append(el("h3", g + " " + (n + 1)), shown(values));
        });
      });
      if (key >= 0) perRow.forEach(function (part) {
        var v = details[part][row[key]];
        if (v !== undefined && !empty(v)) out.append(el("h3", part), shown(v));
      });
      return out;
    }

    // A column with `sum` makes it and `qty` editable and keeps totals of quantity × price over every row.
    var priced = columns.find(function (c) { return c.sum; }), totals = null, updateTotals = function () {};
    var named = function (row, id) { var i = columns.findIndex(function (c) { return c.id === id; }); return i < 0 ? null : row[i]; };
    var quantity = priced && columns.findIndex(function (c) { return c.id === "qty"; });
    if (priced) {
      totals = el("p");
      totals.id = "totals";
      totals.setAttribute("role", "status");
      count.before(totals);
      var capped = data.rows.some(function (r) { return !empty(named(r, "cap")); });
      updateTotals = function () {
        var starter = 0, total = 0, bad = false, held = {};
        data.rows.forEach(function (r) { if (key >= 0) held[r[key]] = r[quantity]; });
        data.rows.forEach(function (r) {
          var n = r[quantity], price = r[at(priced)], needs = named(r, "needs"), cap = named(r, "cap");
          if (typeof price !== "number" || !(price >= 0 && price <= 1e6)) { bad = true; return; }
          if (needs && !(held[needs] >= named(r, "needsQty"))) return;
          starter += Math.min(n, cap === null ? n : cap) * price;
          total += Math.max(0, n - (named(r, "included") || 0)) * price;
        });
        totals.textContent = bad ? "Check prices" : "";
        if (bad) return;
        (capped ? [["starter", "Starter total", starter], ["final", "Total", total]] : [["final", "Total", total]]).forEach(function (t) {
          var line = el("strong", t[1] + " CAD " + Math.round(t[2]).toLocaleString("en-CA"));
          line.dataset.total = t[0];
          totals.append(line, " ");
        });
      };
    }
    function input(row, c) {
      var box = el("input"), i = at(c), max = named(row, "max");
      box.type = "number"; box.min = 0;
      box.max = c === priced ? 1e6 : max === null ? 1e6 : max;
      box.step = c === priced ? 0.01 : 1;
      box.value = row[i];
      box.dataset.col = c.id;
      box.dataset.row = words(row[key >= 0 ? key : 0]);
      box.setAttribute("aria-label", c.title + ", " + box.dataset.row);
      box.addEventListener("input", function () {
        var v = box.value === "" ? NaN : Number(box.value);
        // A bad price is kept as empty so the totals say so; a bad quantity counts as none.
        if (c === priced) row[i] = v >= 0 && v <= 1e6 ? v : null;
        else row[i] = v > 0 ? Math.min(Math.floor(v), Number(box.max)) : 0;
        updateTotals();
      });
      return box;
    }

    var head = el("tr"), body = el("tbody"), sorted = { column: null, down: false };
    var rows = data.rows.map(function (row, order) {
      var tr = el("tr");
      tr.className = "row";
      listed.forEach(function (c, i) {
        var td = el("td"), v = row[at(c)];
        td.dataset.col = c.id;
        if (i === 0) {
          var button = el("button", words(v));
          button.type = "button";
          button.setAttribute("aria-expanded", "false");
          button.addEventListener("click", function () { toggle(found); });
          td.append(button);
        } else if (priced && (c === priced || at(c) === quantity)) td.append(input(row, c));
        else td.textContent = words(v);
        tr.append(td);
      });
      var found = { row: row, tr: tr, order: order, open: null, text: fold(columns.filter(function (c) { return c.filter; })
        .map(function (c) { return words(row[at(c)]); }).join(" ")) };
      return found;
    });

    function toggle(found, shut) {
      var button = found.tr.querySelector("button");
      if (found.open) { found.open.remove(); found.open = null; }
      else if (!shut) {
        var td = el("td");
        found.open = el("tr"); found.open.className = "open";
        td.colSpan = listed.length;
        td.append(opened(found.row));
        found.open.append(td);
        found.tr.after(found.open);
      }
      button.setAttribute("aria-expanded", String(!!found.open));
    }

    function apply() {
      var want = fold(filter.value).split(/\s+/).filter(Boolean), n = 0;
      rows.forEach(function (r) {
        var hit = want.every(function (w) { return r.text.indexOf(w) >= 0; });
        r.tr.hidden = !hit;
        if (hit) n++;
        else if (r.open) toggle(r, true);
      });
      count.textContent = n + " of " + rows.length;
    }

    function sort(column) {
      sorted.down = sorted.column === column && !sorted.down;
      sorted.column = column;
      var i = at(column), sign = sorted.down ? -1 : 1;
      var value = function (r) {
        var v = r.row[i];
        if (empty(v)) return null;
        if (column.order) return column.order.indexOf(v);
        return column.type === "number" ? v : fold(words(v));
      };
      rows.slice().sort(function (a, b) {
        var x = value(a), y = value(b);
        if (x === y) return a.order - b.order;
        if (x === null || y === null) return x === null ? 1 : -1;  // no value goes last either way
        return (x < y ? -1 : 1) * sign;
      }).forEach(function (r) { toggle(r, true); body.append(r.tr); });
      head.querySelectorAll("th").forEach(function (th) {
        if (th.dataset.col === column.id) th.setAttribute("aria-sort", sorted.down ? "descending" : "ascending");
        else th.removeAttribute("aria-sort");
      });
    }

    listed.forEach(function (c) {
      var th = el("th"), button = el("button", c.title);
      th.dataset.col = button.dataset.col = c.id;
      button.type = "button";
      button.addEventListener("click", function () { sort(c); });
      th.append(button);
      head.append(th);
    });
    var thead = el("thead");
    thead.append(head);
    rows.forEach(function (r) { body.append(r.tr); });
    table.append(thead, body);
    Object.keys(details).filter(function (part) { return perRow.indexOf(part) < 0; }).forEach(function (part) {
      var box = el("details");
      box.append(el("summary", part), shown(details[part]));
      about.append(box);
    });
    filter.addEventListener("input", apply);
    filter.hidden = false;
    apply();
    updateTotals();
  }

  fetch(table.dataset.file).then(function (r) {
    if (!r.ok) throw new Error();
    return r.arrayBuffer();
  }).then(function (buffer) {
    var bytes = new Uint8Array(buffer);
    if (bytes[0] !== 31 || bytes[1] !== 139) return new TextDecoder().decode(bytes);  // the server already unpacked it
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
  }).then(function (text) { start(JSON.parse(text)); }).catch(function () {
    count.textContent = "The table could not load. Check the connection and reload, or download the file below.";
  });
})();
