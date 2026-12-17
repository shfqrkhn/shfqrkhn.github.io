"""YapYard 0.8.0 smoke (Playwright, chromium), on the built page.
1. Files: CSV, Markdown and a text PDF go into the message box as fenced text; a scanned (textless) PDF and a binary are skipped and named.
2. Retry-After parsing: header seconds, HTTP date, Gemini retryDelay, OpenAI "try again in".
3. A 429 from a local provider (mocked) gives the wait, other ready providers and the provider's message."""
import functools, http.server, json, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
PAGE = "tools/yapyard-ai-chat/index.html"
LOCAL = "http://localhost:11434/v1"


def pdf(text_ops):
    body = f"BT /F1 12 Tf 72 720 Td {text_ops} ET".encode()
    return (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/Contents 4 0 R>>endobj\n4 0 obj<</Length " + str(len(body)).encode()
            + b">>\nstream\n" + body + b"\nendstream\nendobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:400]))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/{PAGE}"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); ctx = b.new_context(); pg = ctx.new_page()
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            csp = []; pg.on("console", lambda m: csp.append(m.text) if "Content Security Policy" in m.text else None)
            pg.goto(url)
            pg.wait_for_function("()=>typeof sendPrompt==='function' && typeof state==='object'")
            ok("PdfLite inlined", pg.evaluate("()=>!!(window.OmnevumPdfLite && OmnevumPdfLite.extractText)"))
            pg.evaluate("()=>{dom.promptInput.value='Compare these:'}")
            pg.set_input_files("#docInput", [
                {"name": "scores.csv", "mimeType": "text/csv", "buffer": b"name,score\r\nAda,9\r\n"},
                {"name": "notes.md", "mimeType": "text/markdown", "buffer": b"# Notes\n- one\n"},
                {"name": "paper.pdf", "mimeType": "application/pdf", "buffer": pdf("(Hello PDF) Tj")},
                {"name": "scan.pdf", "mimeType": "application/pdf", "buffer": pdf("")},
                {"name": "tool.bin", "mimeType": "application/octet-stream", "buffer": b"\x00\x01"},
            ])
            pg.wait_for_function("()=>dom.promptInput.value.includes('paper.pdf')", timeout=10000)
            v = pg.evaluate("()=>dom.promptInput.value")
            ok("typed text kept first", v.startswith("Compare these:\n\nFile: scores.csv"), v[:80])
            ok("csv fenced, CRLF normalised", "File: scores.csv\n```\nname,score\nAda,9\n```" in v, v)
            ok("markdown added", "File: notes.md\n```\n# Notes\n- one\n```" in v, v)
            ok("pdf text read", "File: paper.pdf\n```\nHello PDF\n```" in v, v)
            ok("textless pdf and binary not added", "scan.pdf" not in v and "tool.bin" not in v)
            st = pg.evaluate("()=>dom.providerStatus.textContent") or ""
            ok("status names added and skipped", "3 files added" in st and "scan.pdf has no text" in st and "tool.bin is not text" in st, st)

            r = pg.evaluate("""()=>[retryAfterSeconds('12',''), retryAfterSeconds(new Date(Date.now()+30000).toUTCString(),'')>=28,
              retryAfterSeconds('', '{"error":{"details":[{"retryDelay":"41s"}]}}'), retryAfterSeconds('', 'Please try again in 20.5s.'),
              retryAfterSeconds('', 'try again in 400ms'), retryAfterSeconds('', 'nothing')]""")
            ok("retry-after parsing", r == [12, True, 41, 21, 1, None], r)

            def handle(route):
                rq = route.request
                cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "POST, OPTIONS",
                        "Access-Control-Expose-Headers": "Retry-After"}
                if rq.method == "OPTIONS":
                    return route.fulfill(status=204, headers=cors)
                route.fulfill(status=429, headers={**cors, "Retry-After": "7", "Content-Type": "application/json"},
                              body=json.dumps({"error": {"message": "Rate limit exceeded for m."}}))
            ctx.route(LOCAL + "/**", handle)
            pg.evaluate("""(base)=>{state.providers.push({id:'t429',name:'Local test',type:'openai',baseUrl:base,model:'m',noAuth:true},
              {id:'t2',name:'Spare local',type:'openai',baseUrl:base,model:'m2',noAuth:true}); state.activeProviderId='t429'; state.settings.stream=false;}""", LOCAL)
            pg.evaluate("()=>{dom.promptInput.value='hi'; sendPrompt()}")
            pg.wait_for_function("()=>{const m=activeConversation().messages.at(-1); return m && m.role==='assistant' && m.error}", timeout=10000)
            msg = pg.evaluate("()=>activeConversation().messages.at(-1).content")
            ok("429 names provider and wait", "Rate limit reached at Local test (HTTP 429). Try again in 7 seconds" in msg, msg)
            ok("429 offers another ready provider", "switch provider" in msg and "Spare local" in msg, msg)
            ok("429 keeps provider text", "Provider said: Rate limit exceeded for m." in msg, msg)
            ok("no page errors", not errs, errs)
            ok("no CSP violations", not csp, csp)
            pg.set_viewport_size({"width": 390, "height": 844})
            pg.locator(".composer").screenshot(path=str(Path(__import__("tempfile").gettempdir()) / "yapyard-composer.png"))
            b.close()
    finally:
        httpd.shutdown()
    print(f"{sum(res)}/{len(res)} PASS")
    return 0 if all(res) else 1


if __name__ == "__main__":
    raise SystemExit(main())
