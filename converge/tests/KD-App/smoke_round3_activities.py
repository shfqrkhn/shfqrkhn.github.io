"""Round 3 course additions render on the built site: each new activity opens (an invalid one would be dropped by the
engine), every sim's built-in checks match, the DiagramDuel scaling chapter and its CC BY 4.0 credit show, no sideways
scroll at 320 px and no page errors."""
import functools, http.server, os, socketserver, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[3] / "site"
CASES = [  # course folder, activity id, title, sim?
    ("debtdial-capital", "sim-amortize", "Paying down a fixed-rate loan", True),
    ("outlieroutpost-data-reader", "sim-distribution", "Normal distribution explorer", True),
    ("batchbrigade-operations-reader", "sim-queue", "Queue at one workstation", True),
    ("specspinner-requirements-guide", "order-story-map", "Build a story map", False),
    ("mendmentor-equipment-decisions", "carbon_sim", "Carbon cost of repair or replace", True),
    ("diagramduel-systems-design", "match-scaling", "Match the problem to the building block", False),
]
SHOT = os.path.join(os.environ.get("TEMP", "."), "kd-round3-queue.png")


def main():
    res = []
    def ok(name, cond, info=""):
        res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:400]))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}/courses/"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(viewport={"width": 320, "height": 800})
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            for course, aid, title, is_sim in CASES:
                pg.goto(base + course + "/index.html#a-" + aid); pg.wait_for_timeout(900)
                body = pg.locator("main").inner_text()
                ok(f"{aid}: opens with its title", title in body and "Not found" not in body, body[:200])
                if is_sim:
                    summ = pg.locator("main details summary").filter(has_text="How this simulation was checked").inner_text()
                    n = summ.split("(")[1].split(" of ")
                    ok(f"{aid}: built-in checks all match ({summ})", n[0] == n[1].split(" ")[0] and "did not match" not in body, summ)
                    ok(f"{aid}: results shown", "Results" in body)
                over = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                ok(f"{aid}: no sideways scroll at 320 px", over <= 1, over)
                if aid == "sim-queue":
                    pg.screenshot(path=SHOT, full_page=True)
            dd = base + "diagramduel-systems-design/index.html"
            pg.goto(dd + "#c-scaling"); pg.wait_for_timeout(900)
            body = pg.locator("main").inner_text()
            ok("scaling chapter opens", "Scale a service: building blocks" in body and "Not found" not in body, body[:200])
            pg.goto(dd + "#licences"); pg.wait_for_timeout(900)
            body = pg.locator("main").inner_text()
            ok("licence page credits the primer under CC BY 4.0", "System Design Primer" in body and "CC BY 4.0" in body, body[-600:])
            ok("no page errors", not errs, errs)
            b.close()
    finally:
        httpd.shutdown()
    print("%d/%d PASS" % (sum(res), len(res)))
    return all(res)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
