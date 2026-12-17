"""Run the shared factory reset on every live built page and check it clears the page's own data.
Usage: python converge/tests/test_factory_reset_probe.py [chromium firefox webkit]
Serves site/ read-only on 127.0.0.1, synthetic data only, a fresh browser context per page. Exit 1 on any failure."""
import functools, http.server, json, pathlib, sys, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / 'site'
REG = json.loads((ROOT / 'builder' / 'registry.json').read_text(encoding='utf8'))['pages']
MAP = json.loads((SITE / 'scripts' / 'rebuild' / 'storage-map.json').read_text(encoding='utf8'))
CSP_WORDS = ('Content Security Policy', 'Content-Security-Policy', 'connect-src')


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def key_for(app_id):
    """One storage key the map assigns to this app, or None when the app keeps no mapped key."""
    for k, ns in (MAP.get('exactKeys') or {}).items():
        if ns == app_id:
            return k
    for r in MAP.get('prefixRules') or []:
        if r['namespace'] == app_id:
            return r['prefix'] + 'probe'
    return None


def probe(browser, port, page):
    key = key_for(page['id'])
    ctx = browser.new_context(service_workers='block')
    pg = ctx.new_page()
    csp = []
    pg.on('console', lambda m: csp.append(m.text[:160]) if any(w in m.text for w in CSP_WORDS) else None)
    pg.goto('http://127.0.0.1:%d/%s/%s/' % (port, page['kind'], page['slug']))
    pg.wait_for_timeout(300)
    if not pg.evaluate('!!(window.OmnevumReset && window.OmnevumReset.resetApp)'):
        res = 'no-reset-api'
    elif key:
        pg.evaluate("k => localStorage.setItem(k, '\"probe\"')", key)
        res = pg.evaluate("""a => window.OmnevumReset.resetApp(a.id).then(
            () => localStorage.getItem(a.k) === null ? 'cleared' : 'NOT-cleared', e => 'REJECTED: ' + (e && e.message))""",
                          {'id': page['id'], 'k': key})
    else:
        res = pg.evaluate("id => window.OmnevumReset.resetApp(id).then(() => 'resolved', e => 'REJECTED: ' + (e && e.message))", page['id'])
    ctx.close()
    return key, res, csp


def main(engines):
    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    bad = n = 0
    try:
        with sync_playwright() as p:
            for engine in engines:
                b = getattr(p, engine).launch()
                for page in REG:
                    if page.get('archived') or page.get('sensitive') or page.get('form', 'single') == 'remote':
                        continue
                    key, res, csp = probe(b, httpd.server_port, page)
                    ok = res in ('cleared', 'resolved') and not csp
                    n += 1; bad += not ok
                    print(('PASS ' if ok else 'FAIL ') + '%s %s %s %s%s' % (engine, page['id'], key or '-', res, (' | ' + csp[0]) if csp else ''), flush=True)
                b.close()
    finally:
        httpd.shutdown()
    print('%d checks, %d failed' % (n, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:] or ['chromium']))
