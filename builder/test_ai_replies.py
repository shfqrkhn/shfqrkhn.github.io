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


class AgendaAnchorHasNoOnlineAI(unittest.TestCase):
    def test_the_removed_helper_stays_removed(self):
        source = next((ROOT / "sources/apps").glob("APPS-WORK-AgendaAnchor-v*.html")).read_text(encoding="utf-8")
        for gone in ("api.openai.com", "generativelanguage.googleapis.com", "byoai-toggle", "function callAI("):
            self.assertNotIn(gone, source)


if __name__ == "__main__":
    unittest.main()
