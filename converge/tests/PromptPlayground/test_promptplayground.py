"""Storage-layer harness for Prompt Playground (localStorage, two tabs in one browser context).

Usage: python test_promptplayground.py [--url http://127.0.0.1:8833/PromptPlayground.html]

Serve the page over http. When it is a source file, strip its CSP meta tag in the served copy.
No network provider is used: a send with no key adds the user turn and an error turn, which is enough
to test saving. Also covers the 100-price limit, price merge across tabs, import notes and link rendering.
Uses synthetic data only.
"""
import argparse
import json
import os
import socket
import sys
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SOURCE_HTML = ROOT / "sources" / "apps" / "APPS-TOOL-YapYard-v0.8.0.html"
DEFAULT_URL = "http://127.0.0.1:8833/PromptPlayground.html"
results = []


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (("  " + str(detail)) if detail and not ok else ""))


def status(p):
    return p.evaluate("dom.providerStatus.textContent")


def stored(p):
    return json.loads(p.evaluate("localStorage.getItem(STORAGE_KEY)"))


def user_texts(obj_chat):
    return [m["content"] for m in obj_chat["messages"] if m["role"] == "user"]


def chats_user_texts(p):
    st = stored(p)
    out = []
    for c in st["conversations"]:
        out += user_texts(c)
    return out


def send(p, text):
    p.evaluate("(t) => { dom.promptInput.value = t; }", text)
    p.evaluate("sendPrompt()")
    p.wait_for_timeout(400)


QUOTA_ON = """() => { window.__setItem = Storage.prototype.setItem;
  Storage.prototype.setItem = function (k, v) { if (k === STORAGE_KEY) throw new DOMException('full', 'QuotaExceededError'); return window.__setItem.call(this, k, v); }; }"""
QUOTA_OFF = "() => { Storage.prototype.setItem = window.__setItem; }"


def prices_stored(p):
    return stored(p)["settings"]["prices"]


def save_price(p, model, value="1"):
    p.evaluate("""([m, v]) => { dom.priceModelInput.value = m; dom.priceInInput.value = v; dom.priceOutInput.value = v; savePrice(); }""", [model, value])
    return status(p)


def remove_price(p, model):
    p.evaluate("""(m) => { const b = [...dom.priceList.querySelectorAll('[data-remove-price]')].find((x) => x.dataset.removePrice === m);
      if (!b) throw new Error('no remove button for ' + m); b.click(); }""", model)
    return status(p)


def fill_prices(p, n, prefix="model-"):
    p.evaluate("""([n, pre]) => { for (let i = 0; i < n; i += 1) { dom.priceModelInput.value = pre + String(i).padStart(3, '0');
      dom.priceInInput.value = '1'; dom.priceOutInput.value = '1'; savePrice(); } }""", [n, prefix])


def price_cases(browser, url):
    """Price limit (100), honest remove, two-tab price merge, import notes, links safe from emphasis."""
    ctx = browser.new_context()
    a = ctx.new_page()
    errors = []
    a.on("pageerror", lambda e: errors.append(str(e)))
    a.goto(url)
    a.wait_for_function("typeof savePrice === 'function'")

    fill_prices(a, 99)
    check("price: 99 stored", len(prices_stored(a)) == 99, len(prices_stored(a)))
    msg = save_price(a, "model-099")
    check("price: 100th saved", msg == "Price saved for model-099." and len(prices_stored(a)) == 100, (msg, len(prices_stored(a))))
    msg = save_price(a, "model-050", "2")
    pr = prices_stored(a)
    check("price: edit at 100 works", msg == "Price saved for model-050." and pr["model-050"]["input"] == "2" and len(pr) == 100, msg)
    msg = save_price(a, "model-100")
    pr = prices_stored(a)
    check("price: 101st refused plainly", "You can keep up to 100 prices. Remove one to add this model." in msg and "saved for" not in msg, msg)
    check("price: 101st not stored, 100 kept", "model-100" not in pr and len(pr) == 100 and "model-099" in pr)
    check("price: 101st not in the list", "model-100" not in a.evaluate("dom.priceList.textContent"))
    msg = remove_price(a, "model-000")
    check("price: remove reports", msg == "Price removed for model-000." and "model-000" not in prices_stored(a), msg)
    msg = save_price(a, "model-100")
    pr = prices_stored(a)
    check("price: add after remove", msg == "Price saved for model-100." and "model-100" in pr and len(pr) == 100, msg)
    a.reload()
    a.wait_for_function("typeof savePrice === 'function'")
    shown = a.evaluate("dom.priceList.textContent")
    check("price: reload keeps all 100", a.evaluate("Object.keys(state.settings.prices).length") == 100 and "model-100" in shown and "model-000" not in shown)

    before = a.evaluate("localStorage.getItem(STORAGE_KEY)")
    a.evaluate(QUOTA_ON)
    msg = remove_price(a, "model-001")
    a.evaluate(QUOTA_OFF)
    check("failed write remove: honest message", msg.startswith("Not saved"), msg)
    check("failed write remove: stored value kept", a.evaluate("localStorage.getItem(STORAGE_KEY)") == before)
    a.evaluate(QUOTA_ON)
    msg = save_price(a, "model-002", "7")
    a.evaluate(QUOTA_OFF)
    check("failed write save: honest message", msg.startswith("Not saved"), msg)
    check("failed write save: stored value kept", a.evaluate("localStorage.getItem(STORAGE_KEY)") == before)
    ctx.close()

    # Two tabs: b never hears storage events, so it writes from a stale copy.
    ctx = browser.new_context()
    a = ctx.new_page()
    a.on("pageerror", lambda e: errors.append(str(e)))
    a.goto(url)
    a.wait_for_function("typeof savePrice === 'function'")
    save_price(a, "shared", "1")
    save_price(a, "gone", "1")
    b = ctx.new_page()
    b.add_init_script("const o = window.addEventListener; window.addEventListener = function (t, ...r) { if (t === 'storage') return; return o.call(this, t, ...r); };")
    b.on("pageerror", lambda e: errors.append(str(e)))
    b.goto(url)
    b.wait_for_function("typeof savePrice === 'function'")
    c = ctx.new_page()
    c.on("pageerror", lambda e: errors.append(str(e)))
    c.goto(url)
    c.wait_for_function("typeof savePrice === 'function'")
    save_price(a, "from-a", "1")
    msg = save_price(b, "from-b", "1")
    pr = prices_stored(b)
    check("two tabs: different prices both kept", "from-a" in pr and "from-b" in pr and "shared" in pr, (msg, list(pr)))
    check("two tabs: stale tab adopts the other price", "from-a" in b.evaluate("Object.keys(state.settings.prices)"))
    c.wait_for_timeout(300)
    check("live tab follows prices", "from-b" in c.evaluate("dom.priceList.textContent"))
    save_price(a, "shared", "3")
    save_price(b, "from-a", "9")
    pr = prices_stored(b)
    check("two tabs: same price edited, this tab wins, others kept", pr["from-a"]["input"] == "9" and pr["shared"]["input"] == "3", pr)
    remove_price(a, "gone")
    save_price(b, "another", "1")
    pr = prices_stored(b)
    check("two tabs: delete in one tab is not resurrected by a stale write", "gone" not in pr and "another" in pr, list(pr))
    remove_price(a, "another")
    save_price(b, "another", "5")
    pr = prices_stored(b)
    check("two tabs: stale save of a deleted price re-adds it (user saved it)", pr.get("another", {}).get("input") == "5", pr)
    save_price(b, "another", "5")
    pr = prices_stored(b)
    check("idempotent: same save twice, no duplicates", len(pr) == len(set(pr)) and list(pr).count("another") == 1)

    # Limit across tabs: both at 99, each adds a different model. The second must not claim success.
    # Empty storage in the other tab (wiped): a stale price save keeps only this tab's change, no crash.
    a.evaluate("localStorage.removeItem(STORAGE_KEY)")
    msg = save_price(b, "after-wipe", "1")
    raw = b.evaluate("localStorage.getItem(STORAGE_KEY)")
    check("storage emptied elsewhere: save works", raw and "after-wipe" in json.loads(raw)["settings"]["prices"], msg)
    ctx.close()

    ctx = browser.new_context()
    a = ctx.new_page()
    a.on("pageerror", lambda e: errors.append(str(e)))
    a.goto(url)
    a.wait_for_function("typeof savePrice === 'function'")
    fill_prices(a, 99, "cap-")
    b = ctx.new_page()
    b.add_init_script("const o = window.addEventListener; window.addEventListener = function (t, ...r) { if (t === 'storage') return; return o.call(this, t, ...r); };")
    b.on("pageerror", lambda e: errors.append(str(e)))
    b.goto(url)
    b.wait_for_function("typeof savePrice === 'function'")
    check("cap two tabs: both see 99", b.evaluate("Object.keys(state.settings.prices).length") == 99)
    save_price(a, "cap-a", "1")
    msg = save_price(b, "cap-b", "1")
    pr = prices_stored(b)
    check("cap two tabs: over-limit save says Not saved", msg.startswith("Not saved") and "100 prices" in msg, msg)
    check("cap two tabs: other tab's price kept, 100 stored", "cap-a" in pr and "cap-b" not in pr and len(pr) == 100, len(pr))
    check("cap two tabs: memory matches storage", sorted(b.evaluate("Object.keys(state.settings.prices)")) == sorted(pr))

    ctx.close()

    # Import: prices over the limit and other roles are named
    ctx = browser.new_context()
    a = ctx.new_page()
    a.on("pageerror", lambda e: errors.append(str(e)))
    a.goto(url)
    a.wait_for_function("typeof applyDataImport === 'function'")
    imp = a.evaluate("""() => { const s = structuredClone(DEFAULT_STATE); s.settings.prices = {};
      for (let i = 0; i < 120; i += 1) s.settings.prices['imp-' + i] = { input: '1', output: '2', unit: '' };
      s.settings.prices['bad'] = { input: 'x', output: '1' };
      const now = new Date().toISOString();
      s.conversations = [{ id: 'c1', title: 'T', createdAt: now, updatedAt: now, messages: [
        { id: 'm1', role: 'system', content: 'sys', createdAt: now }, { id: 'm2', role: 'user', content: 'hi', createdAt: now, parentId: 'm1' } ], off: [] }];
      return s; }""")
    a.evaluate("(imp) => showDataImportPreview({ payload: { kind: 'data-export' }, imported: imp, keyVault: null })", imp)
    preview = a.evaluate("dom.dataImportCounts.textContent")
    check("import preview names dropped prices", "20 prices were dropped" in preview, preview)
    check("import preview names other roles", "1 message with another role" in preview, preview)
    a.evaluate("applyDataImport()")
    msg = status(a)
    check("import: truncation is reported", "20 prices were dropped" in msg and "100 prices" in msg, msg)
    check("import: role note shown", "comes in as Model reply" in msg, msg)
    pr = prices_stored(a)
    check("import: first 100 valid prices kept", len(pr) == 100 and "imp-0" in pr and "imp-99" in pr and "imp-100" not in pr and "bad" not in pr)
    imp2 = a.evaluate("() => { const s = structuredClone(DEFAULT_STATE); s.settings.prices = { one: { input: '1', output: '1' } }; return s; }")
    a.evaluate("(imp) => { pendingDataImport = { imported: imp, keyVault: null }; applyDataImport(); }", imp2)
    msg = status(a)
    check("import under the limit: no drop note", "dropped" not in msg and "another role" not in msg and len(prices_stored(a)) == 1, msg)

    # Markdown links are safe from emphasis
    r = a.evaluate("renderInline('[x](https://example.com/a*b*c)')")
    check("link with asterisks keeps its address", 'href="https://example.com/a*b*c"' in r and "<em>" not in r, r)
    r = a.evaluate("renderInline('[**b**](https://example.com) and *it*')")
    check("emphasis still works in and around links", '<a href="https://example.com"' in r and "<strong>b</strong></a>" in r and "<em>it</em>" in r, r)
    r = a.evaluate("renderInline('*see [x](https://e.com/a*b) now*')")
    check("emphasis around a link", r.startswith("<em>see <a") and 'href="https://e.com/a*b"' in r, r)
    r = a.evaluate("renderInline('[x](https://e.com/\"onmouseover=alert(1)) <img src=x> [j](javascript:alert(1))')")
    check("escaping unchanged", "&quot;onmouseover" in r and "<img" not in r and 'href="javascript' not in r, r)
    r = a.evaluate("renderInline('a \\u00010\\u0001 b `c*d*e`')")
    check("control markers in text do not make links", "<a" not in r and "<code>c*d*e</code>" in r, r)
    check("price cases: no uncaught page errors", not errors, errors)
    ctx.close()


def run(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context()
        a = ctx.new_page()
        errors = []
        a.on("pageerror", lambda e: errors.append(str(e)))
        a.goto(url)
        a.wait_for_function("typeof sendPrompt === 'function' && typeof state === 'object'")

        send(a, "first from A")
        check("single tab: send is stored", "first from A" in chats_user_texts(a), chats_user_texts(a))
        a.reload()
        a.wait_for_function("typeof sendPrompt === 'function'")
        check("reload keeps the chat", "first from A" in chats_user_texts(a))

        # Tab B misses storage events (a frozen or throttled background tab), so it is truly stale.
        b = ctx.new_page()
        b.add_init_script("const o = window.addEventListener; window.addEventListener = function (t, ...r) { if (t === 'storage') return; return o.call(this, t, ...r); };")
        b.on("pageerror", lambda e: errors.append(str(e)))
        b.goto(url)
        b.wait_for_function("typeof sendPrompt === 'function'")
        cid_a = a.evaluate("activeConversation().id")
        cid_b = b.evaluate("activeConversation().id")
        check("both tabs open the same chat", cid_a == cid_b)

        # A adds a turn; B is stale. B tries to send.
        send(a, "second from A")
        b.evaluate("dom.promptInput.value = 'typed in B'")
        b.evaluate("sendPrompt()")
        b.wait_for_timeout(400)
        st = status(b)
        texts = chats_user_texts(b)
        check("stale send: warned plainly", "changed in another tab" in st, st)
        check("stale send: other tab's turn kept in storage", "second from A" in texts)
        check("stale send: nothing appended silently", "typed in B" not in texts, texts)
        check("stale send: typed text kept in the box", b.evaluate("dom.promptInput.value") == "typed in B")
        check("stale send: this tab now shows the other tab's turn",
              "second from A" in b.evaluate("activeConversation().messages.map(m => m.content)"))
        b.evaluate("sendPrompt()")
        b.wait_for_timeout(400)
        texts = chats_user_texts(b)
        check("send after the update: both turns kept", "second from A" in texts and "typed in B" in texts and "first from A" in texts, texts)

        # Stale edit
        send(a, "third from A")
        b.evaluate("editFrom(0)")
        b.wait_for_timeout(300)
        check("stale edit: warned and no edit started", "changed in another tab" in status(b) and not b.evaluate("editTarget"), status(b))
        b.evaluate("editFrom(0)")
        check("edit after the update: starts", b.evaluate("!!editTarget"))
        b.evaluate("cancelEdit()")

        # Stale regenerate
        send(a, "fourth from A")
        before = chats_user_texts(a)
        b.evaluate("regenerateFrom(1)")
        b.wait_for_timeout(300)
        check("stale regenerate: warned and nothing moved off", "changed in another tab" in status(b) and chats_user_texts(a) == before, status(b))

        # Unchanged storage: no warning, normal send
        c0 = len(chats_user_texts(b))
        b.evaluate("setStatus('')")
        send(b, "fifth from B")
        check("not stale: send goes through with no warning", "fifth from B" in chats_user_texts(b) and "changed in another tab" not in status(b), (chats_user_texts(b), status(b)))

        # Failed write: setItem throws, honest message, old value kept
        old = a.evaluate("localStorage.getItem(STORAGE_KEY)")
        a.evaluate("""() => { window.__setItem = Storage.prototype.setItem;
          Storage.prototype.setItem = function (k, v) { if (k === STORAGE_KEY) throw new DOMException('full', 'QuotaExceededError'); return window.__setItem.call(this, k, v); }; }""")
        send(a, "will not save")
        msg = status(a)
        check("failed write: honest message", "Not saved" in msg or "refused" in msg or "failed" in msg.lower(), msg)
        check("failed write: stored value kept", a.evaluate("localStorage.getItem(STORAGE_KEY)") == old)
        a.evaluate("() => { Storage.prototype.setItem = window.__setItem; }")

        # Import: unknown keys and wild numbers are cleaned
        norm = a.evaluate("""() => { const s = normalizeState({ ...structuredClone(DEFAULT_STATE), bogusKey: 1, settings: { maxTokens: 1e30, maxInputTokens: -5, recentTurns: 1e9, temperature: Infinity, unknownSetting: 'x' } }); return { keys: Object.keys(s), settings: s.settings }; }""")
        check("import drops unknown top-level keys", "bogusKey" not in norm["keys"], norm["keys"])
        check("import drops unknown settings", "unknownSetting" not in norm["settings"])
        s = norm["settings"]
        check("import clamps numbers", s["maxTokens"] <= 1e7 and s["maxInputTokens"] >= 512 and s["recentTurns"] <= 1e4 and 0 <= s["temperature"] <= 2, s)

        # Import ordering: vault is left alone when the state write fails
        a.evaluate("localStorage.setItem(VAULT_KEY, JSON.stringify({marker: 'old-vault'}))")
        vault_before = a.evaluate("localStorage.getItem(VAULT_KEY)")
        a.evaluate("""() => { window.__setItem = Storage.prototype.setItem;
          Storage.prototype.setItem = function (k, v) { if (k === STORAGE_KEY) throw new DOMException('full', 'QuotaExceededError'); return window.__setItem.call(this, k, v); };
          pendingDataImport = { imported: structuredClone(DEFAULT_STATE), keyVault: { marker: 'new-vault' } }; applyDataImport(); }""")
        a.evaluate("() => { Storage.prototype.setItem = window.__setItem; }")
        check("failed import write: old vault kept", a.evaluate("localStorage.getItem(VAULT_KEY)") == vault_before)
        check("failed import write: honest message", "local storage failed" in status(a) or "Not saved" in status(a), status(a))

        # Prompts library keeps working with a hostile timestamp in storage
        a.evaluate("""() => localStorage.setItem('omn.apps.promptpantry-library.v1', '{"v":1,"prompts":[{"id":"p-h","title":"T","kind":"free","body":"b","created":1e999,"updated":-1e999}]}')""")
        a.reload()
        a.wait_for_function("typeof sendPrompt === 'function'")
        check("hostile library timestamps do not break boot", not errors, errors)

        # A tab that does receive storage events follows the other tab live
        c = ctx.new_page()
        c.goto(url)
        c.wait_for_function("typeof sendPrompt === 'function'")
        send(a, "live from A")
        c.wait_for_timeout(600)
        check("live tab follows the other tab", "live from A" in c.evaluate("activeConversation().messages.map(m => m.content)"))

        # Wipe in one tab while the other is open: other tab adopts the empty state, no resurrect
        b.evaluate("wipeLocalData && 0")
        check("no uncaught page errors", not errors, errors)
        price_cases(browser, url)
        import_and_restore_cases(browser, url)
        deep_link_cases(browser, url)
        browser.close()
    fails = [n for n, ok in results if not ok]
    print("\n%d passed, %d failed" % (len(results) - len(fails), len(fails)))
    return 1 if fails else 0


def _check_import_preview_duplicates(page):
    """Verify import preview excludes exact duplicate messages and counts notes accurately."""
    page.wait_for_function("typeof showDataImportPreview === 'function' && typeof applyDataImport === 'function'")

    # 1. Exact duplicate message (same id, role, content, createdAt) excluded from count
    imp = page.evaluate("""() => {
      const s = structuredClone(DEFAULT_STATE);
      const ts = '2026-06-01T10:00:00.000Z';
      s.conversations = [{
        id: 'c-dup', title: 'Dup Chat', createdAt: ts, updatedAt: ts,
        messages: [
          { id: 'm1', role: 'user', content: 'hello', createdAt: ts },
          { id: 'm1', role: 'user', content: 'hello', createdAt: ts },
          { id: 'm2', role: 'assistant', content: 'world', createdAt: ts, parentId: 'm1' }
        ],
        off: []
      }];
      return s;
    }""")
    page.evaluate("(imp) => showDataImportPreview({ payload: { kind: 'data-export' }, imported: imp, keyVault: null })", imp)
    preview = page.evaluate("dom.dataImportCounts.textContent")
    assert "1 chat with 2 messages; 1 exact duplicate message left out" in preview, preview
    page.evaluate("applyDataImport()")
    stored_msgs = stored(page)["conversations"][0]["messages"]
    assert len(stored_msgs) == 2, stored_msgs

    # 2. Exact duplicate missing createdAt and differing only in parentId/seq is still deduplicated
    imp_no_ts = page.evaluate("""() => {
      const s = structuredClone(DEFAULT_STATE);
      s.conversations = [{
        id: 'c-nots', title: 'No TS',
        messages: [
          { id: 'm1', role: 'user', content: 'same', parentId: '', seq: 1 },
          { id: 'm1', role: 'user', content: 'same', parentId: 'm0', seq: 2 }
        ],
        off: []
      }];
      return s;
    }""")
    page.evaluate("(imp) => showDataImportPreview({ payload: { kind: 'data-export' }, imported: imp, keyVault: null })", imp_no_ts)
    preview_no_ts = page.evaluate("dom.dataImportCounts.textContent")
    assert "1 chat with 1 message; 1 exact duplicate message left out" in preview_no_ts, preview_no_ts

    # 3. Exact duplicate with another role is not double-counted in role notes
    imp_role = page.evaluate("""() => {
      const s = structuredClone(DEFAULT_STATE);
      const ts = '2026-06-01T10:00:00.000Z';
      s.conversations = [{
        id: 'c-role', title: 'Sys Dup', createdAt: ts, updatedAt: ts,
        messages: [
          { id: 'm1', role: 'system', content: 'sys', createdAt: ts },
          { id: 'm1', role: 'system', content: 'sys', createdAt: ts },
          null
        ],
        off: []
      }];
      return s;
    }""")
    page.evaluate("(imp) => showDataImportPreview({ payload: { kind: 'data-export' }, imported: imp, keyVault: null })", imp_role)
    preview_role = page.evaluate("dom.dataImportCounts.textContent")
    assert "1 chat with 1 message; 1 exact duplicate message and 1 unreadable entry left out" in preview_role, preview_role
    assert "1 message with another role" in preview_role, preview_role

    # 4. Same id with different content is NOT dropped (hand-merged chats keep both)
    imp_diff = page.evaluate("""() => {
      const s = structuredClone(DEFAULT_STATE);
      const ts = '2026-06-01T10:00:00.000Z';
      s.conversations = [{
        id: 'c-diff', title: 'Hand Merged', createdAt: ts, updatedAt: ts,
        messages: [
          { id: 'm1', role: 'user', content: 'first', createdAt: ts },
          { id: 'm1', role: 'user', content: 'second', createdAt: ts }
        ],
        off: []
      }];
      return s;
    }""")
    page.evaluate("(imp) => showDataImportPreview({ payload: { kind: 'data-export' }, imported: imp, keyVault: null })", imp_diff)
    preview_diff = page.evaluate("dom.dataImportCounts.textContent")
    assert "1 chat with 2 messages" in preview_diff and "left out" not in preview_diff, preview_diff
    page.evaluate("dom.dataImportDialog.close ? dom.dataImportDialog.close() : dom.dataImportDialog.removeAttribute('open')")


def _check_restore_prompts_warnings(page):
    """Verify restoring hand-edited prompts reports trimmed extra sections, >20 tags, and invalid variable names."""
    page.locator("#tab-prompts").click()
    page.wait_for_selector("#pp-restore", state="visible")

    hand_edited = {
        "app": "promptpantry",
        "schemaVersion": 1,
        "prompts": [
            {
                "id": "p-hand-1",
                "title": "Hand-edited prompt",
                "kind": "text-task",
                "sections": {
                    "Role": "Helpful teacher",
                    "ExtraNotes": "Should be trimmed and reported"
                },
                "tags": [f"tag{i:02d}" for i in range(25)],
                "vars": {
                    "topic": {"label": "Topic", "required": True},
                    "bad-var!": {"label": "Bad var", "required": False}
                }
            }
        ]
    }
    page.locator("#pp-file").set_input_files({
        "name": "hand-edited.json",
        "mimeType": "application/json",
        "buffer": json.dumps(hand_edited).encode("utf-8"),
    })
    page.wait_for_selector("#pp-v-restore:not([hidden])")
    preview_text = page.locator("#pp-r-list").inner_text()
    assert "1 extra section" in preview_text, preview_text
    assert "5 tags beyond 20" in preview_text, preview_text
    assert "1 invalid variable name" in preview_text and "bad-var!" in preview_text, preview_text
    assert page.locator("#pp-r-list li.warn").count() == 1

    # Confirm restore and verify post-restore status also surfaces the warning
    page.locator("#pp-r-go").click()
    page.wait_for_selector("#pp-v-list:not([hidden])")
    status_text = page.locator("#pp-msg").inner_text()
    assert "Restored 1 prompt." in status_text, status_text
    assert "1 extra section" in status_text, status_text
    assert "5 tags beyond 20" in status_text, status_text
    assert "bad-var!" in status_text, status_text

    # Verify stored prompt actually trimmed the unsupported fields safely
    lib = json.loads(page.evaluate("localStorage.getItem('omn.apps.promptpantry-library.v1')"))
    assert len(lib["prompts"]) == 1
    p0 = lib["prompts"][0]
    assert len(p0["tags"]) == 20, len(p0["tags"])
    assert "ExtraNotes" not in p0["sections"], p0["sections"]
    assert "bad-var!" not in p0["vars"] and "topic" in p0["vars"], p0["vars"]

    # Single-category trim (only extra section on freeform) only reports extra sections
    extra_only = {
        "app": "promptpantry",
        "schemaVersion": 1,
        "prompts": [
            {
                "id": "p-free-extra",
                "title": "Freeform with extra section",
                "kind": "freeform",
                "body": "Just text",
                "sections": {"Role": "Unexpected section"},
                "tags": ["clean"],
                "vars": {}
            }
        ]
    }
    page.locator("#pp-file").set_input_files({
        "name": "extra-only.json",
        "mimeType": "application/json",
        "buffer": json.dumps(extra_only).encode("utf-8"),
    })
    page.wait_for_selector("#pp-v-restore:not([hidden])")
    extra_preview = page.locator("#pp-r-list").inner_text()
    assert "1 extra section" in extra_preview, extra_preview
    assert "tags beyond 20" not in extra_preview, extra_preview
    assert "invalid variable" not in extra_preview, extra_preview
    page.locator("#pp-r-cancel").click()
    page.wait_for_selector("#pp-v-list:not([hidden])")

    # Clean file produces no trim warnings
    clean_file = {
        "app": "promptpantry",
        "schemaVersion": 1,
        "prompts": [
            {
                "id": "p-clean-1",
                "title": "Clean prompt",
                "kind": "freeform",
                "body": "Hello {{topic}}",
                "tags": ["clean"],
                "vars": {"topic": {"label": "Topic", "required": True}}
            }
        ]
    }
    page.locator("#pp-file").set_input_files({
        "name": "clean.json",
        "mimeType": "application/json",
        "buffer": json.dumps(clean_file).encode("utf-8"),
    })
    page.wait_for_selector("#pp-v-restore:not([hidden])")
    assert page.locator("#pp-r-list li.warn").count() == 0
    page.locator("#pp-r-go").click()
    page.wait_for_selector("#pp-v-list:not([hidden])")
    clean_status = page.locator("#pp-msg").inner_text()
    assert clean_status == "Restored 1 prompt.", clean_status

    # prompts.chat CSV (act,prompt,for_devs): adds to the library, skips one already there and an empty row.
    csv_text = ('\ufeffact,prompt,for_devs\n'
                '"Linux Terminal","I want you to act as a linux terminal, ""quoted"" text\nsecond line",TRUE\n'
                'Clean prompt,Hello {{topic}},FALSE\n'
                ',no act,FALSE\n'
                'Travel Guide,Suggest places to visit.,FALSE\n')
    assert page.locator("#pp-csv").is_visible()
    page.locator("#pp-file").set_input_files({"name": "prompts.csv", "mimeType": "text/csv", "buffer": csv_text.encode("utf-8")})
    page.wait_for_selector("#pp-v-restore:not([hidden])")
    info = page.locator("#pp-r-info").inner_text()
    assert "Adds 2 prompts to your current 1" in info and "1 already in your library" in info and "1 rows without" in info, info
    assert page.locator("#pp-r-go").inner_text() == "Add to my library"
    page.locator("#pp-r-go").click()
    page.wait_for_selector("#pp-v-list:not([hidden])")
    assert page.locator("#pp-msg").inner_text() == "Added 2 prompts.", page.locator("#pp-msg").inner_text()
    lib = json.loads(page.evaluate("localStorage.getItem('omn.apps.promptpantry-library.v1')"))
    titles = {q["title"]: q for q in lib["prompts"]}
    assert set(titles) == {"Clean prompt", "Linux Terminal", "Travel Guide"}, list(titles)
    lt = titles["Linux Terminal"]
    assert lt["body"] == 'I want you to act as a linux terminal, "quoted" text\nsecond line', lt["body"]
    assert lt["tags"] == ["prompts.chat", "dev"] and titles["Travel Guide"]["tags"] == ["prompts.chat"]
    # A CSV without the act and prompt columns is refused and nothing changes.
    page.locator("#pp-file").set_input_files({"name": "x.csv", "mimeType": "text/csv", "buffer": b"name,text\na,b\n"})
    page.wait_for_timeout(300)
    assert "needs act and prompt columns" in page.locator("#pp-msg").inner_text()
    # A JSON restore afterwards still shows the restore wording.
    page.locator("#pp-file").set_input_files({"name": "clean.json", "mimeType": "application/json", "buffer": json.dumps(clean_file).encode("utf-8")})
    page.wait_for_selector("#pp-v-restore:not([hidden])")
    assert page.locator("#pp-r-go").inner_text() == "Replace my library"
    page.locator("#pp-r-cancel").click()


def deep_link_cases(browser, url):
    """Deep links: hash routes, old URLs, stale ids, Back/Forward. Synthetic data only."""
    ctx = browser.new_context()
    p = ctx.new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    base = url.split("#")[0]
    p.goto(base)
    p.wait_for_function("typeof state === 'object' && window.__ypView")
    p.wait_for_timeout(300)
    check("deep: first load leaves the URL alone", p.evaluate("location.hash") == "")
    for h, view, title in [("#prompts", "prompts", "Prompt library"), ("#transcripts", "transcripts", "Transcripts"), ("#chat", "chat", "Chat")]:
        p.goto(base + h)
        p.wait_for_timeout(250)
        check("deep: old URL " + h + " still works", p.evaluate("window.__ypView.get()") == view and p.evaluate("document.title").startswith(title))
    p.goto(base + "#settings/vault")
    p.wait_for_timeout(300)
    check("deep: #settings/vault opens the section", p.evaluate("document.getElementById('vaultSettingsDetails').open"))
    p.goto(base + "#help")
    p.wait_for_timeout(300)
    check("deep: #help opens the help dialog", p.evaluate("document.getElementById('helpDialog').open"))
    p.go_back()
    p.wait_for_timeout(300)
    check("deep: Back closes the dialog", not p.evaluate("document.getElementById('helpDialog').open"))
    cid = p.evaluate("state.activeConversationId")
    p.goto(base + "#chat/" + cid)
    p.wait_for_timeout(250)
    check("deep: own chat id keeps the chat", p.evaluate("state.activeConversationId") == cid)
    p.goto(base + "#chat/gone-0")
    p.wait_for_timeout(300)
    check("deep: stale chat id falls back with a note", p.evaluate("state.activeConversationId") == cid and "not on this device" in p.evaluate("document.getElementById('toastRegion').textContent"))
    p.goto(base + "#prompts/zzz")
    p.wait_for_timeout(300)
    check("deep: unknown prompt id falls back to the library", p.evaluate("location.hash") == "#prompts")
    p.goto(base + "#nonsense")
    p.wait_for_timeout(300)
    check("deep: unknown hash preserves the open prompt library and explains why",
          p.evaluate("location.hash") == "#prompts" and p.evaluate("window.__ypView.get()") == "prompts"
          and "Link not recognised" in p.locator("#toastRegion").text_content())
    check("deep: no URL carries chat text", "synthetic" not in p.evaluate("location.href"))
    check("deep: no page errors", not errs, errs)
    ctx.close()

def import_and_restore_cases(browser, url):
    ctx = browser.new_context()
    a = ctx.new_page()
    errors = []
    a.on("pageerror", lambda e: errors.append(str(e)))
    a.goto(url)
    try:
        _check_import_preview_duplicates(a)
        check("import preview excludes exact duplicates", True)
    except AssertionError as exc:
        check("import preview excludes exact duplicates", False, exc)
    try:
        _check_restore_prompts_warnings(a)
        check("restore prompts reports trimmed fields", True)
    except AssertionError as exc:
        check("restore prompts reports trimmed fields", False, exc)
    check("import & restore cases: no uncaught page errors", not errors, errors)
    ctx.close()


class PromptPlaygroundValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tests_dir = str(Path(__file__).resolve().parents[1])
        if tests_dir not in sys.path:
            sys.path.insert(0, tests_dir)
        from _serve import served
        cls._server_cm = served(str(SOURCE_HTML), port=_free_port(), name="PromptPlayground.html")
        cls._url = cls._server_cm.__enter__()
        cls._pw = sync_playwright().start()
        cls._browser = cls._pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls._browser.close()
        cls._pw.stop()
        cls._server_cm.__exit__(None, None, None)

    def test_import_preview_excludes_exact_duplicates(self):
        ctx = self._browser.new_context()
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        try:
            page.goto(self._url)
            _check_import_preview_duplicates(page)
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_restore_prompts_reports_trimmed_fields(self):
        ctx = self._browser.new_context()
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        try:
            page.goto(self._url)
            _check_restore_prompts_warnings(page)
            self.assertEqual(errors, [])
        finally:
            ctx.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=DEFAULT_URL)
    sys.exit(run(ap.parse_args().url))
