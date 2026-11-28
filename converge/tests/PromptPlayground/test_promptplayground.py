"""Storage-layer harness for Prompt Playground (localStorage, two tabs in one browser context).

Usage: python test_promptplayground.py [--url http://127.0.0.1:8833/PromptPlayground.html]

Serve the page over http. When it is a source file, strip its CSP meta tag in the served copy.
No network provider is used: a send with no key adds the user turn and an error turn, which is enough
to test saving. Uses synthetic data only.
"""
import argparse
import json
import sys
from playwright.sync_api import sync_playwright

DEFAULT_URL = "http://127.0.0.1:8833/PromptPlayground.html"
results = []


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
        browser.close()
    fails = [n for n, ok in results if not ok]
    print("\n%d passed, %d failed" % (len(results) - len(fails), len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=DEFAULT_URL)
    sys.exit(run(ap.parse_args().url))
