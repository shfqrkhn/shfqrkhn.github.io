"""R19: an AI reply with no text says why (blocked, refused, cut at the limit), never a blank or "(no response)".
Real app code, mocked provider. Needs a built site/."""
import json
import re
import unittest

from builder.browser_harness import ORIGIN, SITE, OfflineFiles

ROOT = SITE.parent

LOCAL = "http://localhost:11434/v1"
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "POST, OPTIONS"}
CASES = [
    ("openai", {"choices": [{"message": {"content": None, "refusal": "I can't help with that."}, "finish_reason": "stop"}]}, "I can't help with that."),
    ("openai", {"choices": [{"message": {"content": ""}, "finish_reason": "content_filter"}]}, "content_filter"),
    ("openai", {"choices": [{"message": {"content": ""}, "finish_reason": "length"}]}, "reply limit"),
    ("gemini", {"promptFeedback": {"blockReason": "SAFETY"}}, "blocked this prompt (SAFETY)"),
    ("gemini", {"candidates": [{"finishReason": "RECITATION", "content": {"parts": []}}]}, "RECITATION"),
]


class YapYardReplies(OfflineFiles):
    def reply(self, kind, body, stream):
        p = self.tab()

        def mock(route):
            if route.request.method == "OPTIONS":
                return route.fulfill(status=204, headers=CORS)
            if not stream:
                return route.fulfill(headers={**CORS, "Content-Type": "application/json"}, body=json.dumps(body))
            data = json.loads(json.dumps(body).replace('"message"', '"delta"'))
            route.fulfill(headers={**CORS, "Content-Type": "text/event-stream"}, body="data: %s\n\n" % json.dumps(data))

        p.route(LOCAL + "/**", mock)
        p.goto(ORIGIN + "/tools/yapyard-ai-chat/#chat")
        self.wait(p, "typeof sendPrompt === 'function' && typeof state === 'object'")
        p.evaluate("""async ([base, kind, stream]) => {
            state.providers = [{id:"t", name:"t", type:kind, baseUrl:base, model:"m", noAuth:true}];
            state.activeProviderId = "t";
            dom.streamInput.value = String(stream);
            state.settings.stream = stream;
            dom.promptInput.value = "hi";
            await sendPrompt();
        }""", [LOCAL, "openai" if kind == "openai" else "gemini", stream])
        return p.evaluate("activeConversation().messages.at(-1).content")

    def test_empty_replies_say_what_happened(self):
        for stream in (False, True):
            for kind, body, expected in CASES:
                with self.subTest(stream=stream, kind=kind, expected=expected):
                    self.assertIn(expected, self.reply(kind, body, stream))


class AgendaAnchorReplies(OfflineFiles):
    def test_empty_replies_throw_the_reason(self):
        source = next((ROOT / "sources/apps").glob("APPS-WORK-AgendaAnchor-v*.html")).read_text(encoding="utf-8")
        code = source[source.index("  function noReplyReason("):source.index("  async function callAI(")]
        p = self.tab()
        p.goto(ORIGIN + "/")
        for kind, body, expected in CASES:
            with self.subTest(kind=kind, expected=expected):
                got = p.evaluate("""async ([code, kind, body]) => {
                    window.fetch = async () => new Response(JSON.stringify(body), {status: 200});
                    const call = new Function("runtimeApiKey", code + "return " + (kind === "gemini" ? "callGemini" : "callOpenAI"))("k");
                    try { return "text:" + await call({model: "m"}, [{role: "user", content: "hi"}]); }
                    catch (e) { return "error:" + e.message; }
                }""", [code, kind, body])
                self.assertIn(expected, got)
                self.assertNotIn("(no response)", got)


if __name__ == "__main__":
    unittest.main()
