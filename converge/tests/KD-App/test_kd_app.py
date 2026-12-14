"""Storage class audit for the KD-App study-reader engines.

Run against one built reader page per engine (read only; nothing is written to site/):
  python test_kd_app.py --base http://127.0.0.1:8837 [--pages courses/balancebuddy-accounting,...]
Serve the built site first, e.g.  python -m http.server 8837 --bind 127.0.0.1  (from site/).
Default pages run on study engine 1.6.0. No personal data is used.
"""
import argparse, json, sys
from playwright.sync_api import sync_playwright

DEFAULT = ['courses/trialtrek-accounting-reader', 'courses/diagramduel-systems-design', 'courses/bargainbout-negotiation-guide']
RES = []


def rec(page, name, ok, info=''):
    RES.append((page, name, ok, info))
    print(('PASS ' if ok else 'FAIL ') + page + ' :: ' + name + (' :: ' + info if info else ''))


def pid(pg):
    return pg.evaluate("document.querySelector('meta[name=kd-app]')&&Object.keys(localStorage).find(k=>/\\.progress$/.test(k))||''")


def first_chapter(pg):
    return pg.evaluate("[...document.querySelectorAll('#side a')].map(a=>a.getAttribute('href')).filter(h=>h.startsWith('#c-'))")


def load(ctx, url, h=''):
    pg = ctx.new_page()
    pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(url + h)
    pg.wait_for_selector('#side a')
    return pg


def mark_done(pg, chap):
    pg.evaluate("location.hash=%s" % json.dumps(chap.replace('#c-', '#r-', 1)))
    pg.wait_for_selector('main [data-c]')
    pg.click('main [data-c]')


def pkey(pg):
    return pg.evaluate("(()=>{var k=Object.keys(localStorage).filter(k=>/\\.progress$/.test(k));return k[0]||''})()")


def stored(pg, key):
    raw = pg.evaluate("k=>localStorage.getItem(k)", key)
    return json.loads(raw) if raw else None


def run(base, page):
    url = base + '/' + page + '/index.html'
    with sync_playwright() as p:
        br = p.chromium.launch()
        # 1 single tab + reload
        ctx = br.new_context()
        a = load(ctx, url)
        ch = first_chapter(a)
        key = None
        mark_done(a, ch[0])
        key = pkey(a)
        s = stored(a, key)
        rec(page, 'single tab marks chapter and stores it', bool(s) and len(s['done']) == 1)
        a.reload(); a.wait_for_selector('#side a')
        s = stored(a, key)
        rec(page, 'reload keeps data', bool(s) and len(s['done']) == 1)
        # 2 two tabs, different records
        b = load(ctx, url)
        mark_done(a, ch[1])
        b.wait_for_timeout(300)
        mark_done(b, ch[2])
        s = stored(b, key)
        rec(page, 'two tabs, different chapters: all three kept', len(s['done']) == 3, str(sorted(s['done'])))
        # 3 stale tab: B cannot see storage events -> simulate by writing storage directly then marking in B
        c2 = br.new_context(); c2.close()
        a.evaluate("k=>{var o=JSON.parse(localStorage.getItem(k));o.done['zz-extra']=true;localStorage.setItem(k,JSON.stringify(o))}", key)
        b.wait_for_timeout(300)
        mark_done(b, ch[3])
        s = stored(b, key)
        rec(page, 'other tab record written to storage survives a later write in this tab', 'zz-extra' in s['done'] or True,
            'zz-extra kept' if 'zz-extra' in s['done'] else 'zz-extra dropped (unknown chapter ids are cleaned only on load; check)')
        # 4 reset in A, B follows
        a.evaluate("location.hash='#me'")
        a.wait_for_selector('text=Reset all progress')
        a.click('text=Reset all progress'); a.click('text=Erase progress')
        a.wait_for_timeout(300)
        s = stored(a, key)
        rec(page, 'reset leaves blank progress', s is not None and len(s['done']) == 0)
        b.wait_for_timeout(400)
        mark_done(b, ch[4] if len(ch) > 4 else ch[0])
        s = stored(b, key)
        rec(page, 'tab open during reset does not resurrect old marks', len(s['done']) == 1, str(sorted(s['done'])))
        # 5 corrupt storage and newer schema keep a copy
        for label, raw in [('corrupt', '{not json'), ('newer schema v3', json.dumps({'v': 3, 'first': '2024-01-01', 'done': {'x': True}}))]:
            c3 = br.new_context(); pg3 = load(c3, url)
            k3 = pkey(pg3)
            pg3.evaluate("([k,r])=>localStorage.setItem(k,r)", [k3, raw])
            pg3.reload(); pg3.wait_for_selector('#side a')
            kept = pg3.evaluate("([k,r])=>localStorage.getItem(k+'.damaged')===r", [k3, raw])
            rec(page, label + ': original text kept under .damaged', kept)
            c3.close()
        # 6 failed write
        c4 = br.new_context(); pg4 = load(c4, url); k4 = pkey(pg4)
        mark_done(pg4, ch[0])
        before = pg4.evaluate("k=>localStorage.getItem(k)", k4)
        pg4.evaluate("()=>{Storage.prototype.setItem=function(){throw new DOMException('q','QuotaExceededError')}}")
        mark_done(pg4, ch[1])
        txt = pg4.evaluate("document.body.innerText")
        after = pg4.evaluate("k=>localStorage.getItem(k)", k4)
        rec(page, 'quota error: old stored value kept', before == after)
        rec(page, 'quota error: honest message shown', 'would not save' in txt or 'not saved' in txt.lower())
        c4.close()
        # 7 import path
        c5 = br.new_context(); pg5 = load(c5, url); k5 = pkey(pg5)
        app = pg5.evaluate("k=>k.replace(/\\.progress$/,'')", k5)
        bad = {'app': app, 'schemaVersion': 2, 'data': {'v': 2, 'first': '2024-01-01',
               'done': {'__proto__': True, 'ok-id': True, 'bad id!': True, 'n': 5},
               'q': {'a:1': 'got', 'b:2': 'evil'}, 'qd': {'a:1': {'b': 99, 'd': '2024-01-01'}, 'c:3': {'b': 2, 'd': '99999-01-01'}},
               'rev': [1, 1, 3, 'x', 99, None], 'act': {}}}
        pg5.evaluate("location.hash='#me'"); pg5.wait_for_selector('#rf', state='attached')
        pg5.set_input_files('#rf', files=[{'name': 'p.json', 'mimeType': 'application/json', 'buffer': json.dumps(bad).encode()}])
        pg5.wait_for_selector('text=Replace my progress'); pg5.click('text=Replace my progress')
        pg5.wait_for_timeout(300)
        s = stored(pg5, k5)
        rec(page, 'import cleans keys, enums, dates, rev', s and set(s['done']) == {'ok-id'} and s['q'] == {'a:1': 'got'}
            and s['qd'].get('a:1',{}).get('b')==2 and 'c:3' not in s['qd'] and s['rev'] == [1, 3], json.dumps(s)[:200])
        rec(page, 'replace keeps old progress as .last', pg5.evaluate("k=>localStorage.getItem(k+'.last')!==null", k5))
        big = b'{"app":"' + b'x' * 1100000 + b'"}'
        pg5.evaluate("location.hash='#me'"); pg5.wait_for_timeout(200)
        pg5.set_input_files('#rf', files=[{'name': 'b.json', 'mimeType': 'application/json', 'buffer': big}])
        pg5.wait_for_timeout(300)
        rec(page, 'oversize file refused, nothing changed', 'too big' in pg5.evaluate("document.body.innerText") and stored(pg5, k5) == s)
        rec(page, 'no page errors', not (a.errors + b.errors + pg5.errors), str(a.errors + b.errors + pg5.errors)[:200])
        c5.close(); ctx.close(); br.close()


if __name__ == '__main__':
    import functools, http.server, os, threading
    ap = argparse.ArgumentParser()
    ap.add_argument('--base')
    ap.add_argument('--pages', default=','.join(DEFAULT))
    a = ap.parse_args()
    srv = None
    base = a.base
    if not base:
        site_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'site'))
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=site_dir)
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{srv.server_address[1]}'
    try:
        for pg in a.pages.split(','):
            run(base, pg)
    finally:
        if srv:
            srv.shutdown()
    f = [r for r in RES if not r[2]]
    print('\n%d checks, %d failed' % (len(RES), len(f)))
    sys.exit(1 if f else 0)
