"""AuctionAcademy storage harness. The app keeps its saved game in sessionStorage (one tab = one game),
under SEA_INSTRUCTOR_V300 / SEA_STUDENT_V300. There is no IndexedDB and no localStorage game state."""
import argparse, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _serve import served, R
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ap = argparse.ArgumentParser(); ap.add_argument('--url'); ap.add_argument('--src', default=os.path.join(ROOT, 'sources/apps/APPS-GAME-AuctionAcademy-v5.1.3.html')); ap.add_argument('--port', type=int, default=8838)
a = ap.parse_args()
KEY = 'SEA_INSTRUCTOR_V300'
BREAK = "window.__s=Storage.prototype.setItem; Object.defineProperty(Storage.prototype,'setItem',{configurable:true,writable:true,value:function(){throw new DOMException('q','QuotaExceededError')}})"
FIX = "Object.defineProperty(Storage.prototype,'setItem',{configurable:true,writable:true,value:window.__s})"


def ss(pg):
    return pg.evaluate("k=>sessionStorage.getItem(k)", KEY)


def run(url):
    r = R()
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(); errs = []
        A = ctx.new_page(); A.on('pageerror', lambda e: errs.append(str(e)))
        A.goto(url + '?role=instructor'); A.wait_for_timeout(1200)
        r.ok(ss(A) is None, 'fresh tab: nothing stored')
        A.click('#generate'); A.wait_for_timeout(500)
        saved = ss(A)
        r.ok(saved is not None and json.loads(saved).get('sessionCode'), 'generate: state stored in sessionStorage')
        A.reload(); A.wait_for_timeout(1200)
        r.ok(ss(A) == saved and 'SET UP THE SESSION' not in A.inner_text('body'), 'reload keeps the session')
        # second tab: separate game, never touches this tab's storage
        B = ctx.new_page(); B.on('pageerror', lambda e: errs.append(str(e)))
        B.goto(url + '?role=instructor'); B.wait_for_timeout(1200)
        r.ok(ss(B) is None and 'SET UP THE SESSION' in B.inner_text('body'), 'second tab starts empty (sessionStorage is per tab)')
        B.click('#generate'); B.wait_for_timeout(500)
        r.ok(ss(A) == saved and ss(B) != saved, 'second tab generating a session does not change the first tab storage')
        r.ok(A.evaluate("localStorage.length") == 0 or all(not k.startswith('SEA') for k in A.evaluate("Object.keys(localStorage)")), 'no game state in localStorage')
        # failed write: honest notice, old value kept
        A.evaluate(BREAK)
        before = ss(A)
        A.click('#lang-toggle'); A.wait_for_timeout(400)   # language is part of the state, so this triggers a save
        body = A.inner_text('body')
        r.ok(('could not be saved' in body) or ('pas pu' in body), 'quota failure: honest "could not be saved" notice', body[:200])
        r.ok(ss(A) == before, 'quota failure: old stored value kept')
        A.evaluate(FIX)
        # corrupt save: kept for download, not silently dropped
        C = ctx.new_page(); C.goto(url + '?role=instructor'); C.wait_for_timeout(800)
        C.evaluate("k=>sessionStorage.setItem(k,'{broken')", KEY); C.reload(); C.wait_for_timeout(1200)
        body = C.inner_text('body')
        bl = body.lower(); r.ok('could not be read' in bl and 'download unreadable data' in bl, 'corrupt save: notice and download of the unreadable data', body[:200])
        # storage blocked altogether
        D = ctx.new_page()
        D.add_init_script("Object.defineProperty(window,'sessionStorage',{get(){throw new DOMException('blocked','SecurityError')}})")
        D.goto(url + '?role=instructor'); D.wait_for_timeout(1200)
        body = D.inner_text('body')
        r.ok('cannot save automatically' in body, 'storage blocked: honest notice', body[:200])
        r.ok(not errs, 'no page errors', errs)
        b.close()
    r.done()


if a.url:
    run(a.url)
else:
    with served(a.src, a.port, 'AuctionAcademy.html') as u:
        run(u)
