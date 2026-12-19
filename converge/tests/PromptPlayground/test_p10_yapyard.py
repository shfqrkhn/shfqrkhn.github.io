"""Offline two-provider comparison with independent replies and retries."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[3]
PAGE = Path(os.environ.get("P10_PAGE", ROOT / "site/tools/yapyard-ai-chat/index.html"))
LOCAL = "http://localhost:11434/v1"
ORIGIN = "http://localhost:41753"


def check(page, width):
    requests = []
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def mock(route):
        cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*",
                "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Expose-Headers": "Retry-After"}
        if route.request.method == "OPTIONS":
            route.fulfill(status=204, headers=cors)
            return
        payload = route.request.post_data_json
        requests.append(payload)
        headers = {**cors, "Content-Type": "text/event-stream"}
        if payload["model"] == "slow" and len([r for r in requests if r["model"] == "slow"]) == 1:
            route.fulfill(status=429, headers={**cors, "Retry-After": "1"}, body="retry")
        else:
            data = {"choices": [{"delta": {"content": payload["model"] + " reply"}}]}
            route.fulfill(headers=headers, body="data: " + json.dumps(data) + "\n\ndata: [DONE]\n\n")

    page.route("http**", lambda r: r.abort())
    page.route(ORIGIN + "/", lambda r: r.fulfill(path=PAGE, content_type="text/html"))
    page.route(LOCAL + "/**", mock)
    page.goto(ORIGIN + "#chat")
    page.evaluate("""base => {
        state.providers = ["fast","slow"].map(id => ({id,name:id,type:"openai",baseUrl:base,model:id,noAuth:true}));
        state.settings.stream = true;
        state.settings.systemPrompt = "Exclude earlier instructions";
        dom.promptInput.value = "Only this draft";
    }""", LOCAL)
    page.locator("#compareDraftBtn").click()
    assert page.locator("#compareRepliesDlg").evaluate("dialog => dialog.open"), (errors, page.url)
    page.locator("#compareSend").click()
    expect(page.locator("#compareLeftText")).to_have_text("fast reply")
    page.locator("#compareRightRetry").wait_for()
    assert "Rate limit" in page.locator("#compareRightText").inner_text()
    page.locator("#compareRightRetry").click()
    expect(page.locator("#compareRightText")).to_have_text("slow reply")
    assert page.locator("#compareLeftText").inner_text() == "fast reply"
    assert len(requests) == 3
    assert all(r["messages"] == [{"role":"user","content":"Only this draft"}] for r in requests)
    assert not page.evaluate("JSON.stringify(localStorage)").count("fast reply")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    print(f"PASS {width} two mocked providers, independent retry and draft-only request")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (390,1280):
            page = browser.new_page(viewport={"width":width,"height":844})
            page.set_default_timeout(7000)
            check(page,width)
            page.context.close()
        browser.close()
