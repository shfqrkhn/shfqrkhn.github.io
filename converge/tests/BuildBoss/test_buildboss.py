import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _serve import served, R
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ap = argparse.ArgumentParser(); ap.add_argument('--url'); ap.add_argument('--src', default=os.path.join(ROOT, 'sources/apps/APPS-GUID-TowerTinkerer-v1.0.1.html')); ap.add_argument('--port', type=int, default=8838)
a = ap.parse_args()

def run(url):
    r = R()
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url)
        # external links use https
        hrefs = pg.eval_on_selector_all('a[target=_blank]', 'e=>e.map(x=>x.getAttribute("href"))')
        r.ok(not [h for h in hrefs if h.startswith('http://')], 'no http:// external links', hrefs)
        def tdp(v, qty=None):
            pg.evaluate("v=>{const e=document.getElementById('cpu-tdp-input'); e.value=v; e.dispatchEvent(new Event('input'))}", v)
            return pg.text_content('#total-tdp'), pg.evaluate("document.getElementById('cpu-tdp-input').value"), pg.evaluate("document.getElementById('cpu-tdp-input').validationMessage")
        pg.evaluate("document.getElementById('gpu-tdp-input').value='0';document.getElementById('gpu-tdp-input').dispatchEvent(new Event('input'))")
        # cpu qty 2 by default
        cases = [('', '0W'), ('0', '0W'), ('-5', '0W'), ('1e2', '200W'), ('1.5', '2W'), ('  42 ', '0W'), ('1e999', '0W'), ('99999999999999999999', '200000W'), ('120', '240W')]
        for v, want in cases:
            got = tdp(v)
            r.ok(got[0] == want, 'cpu tdp %r -> %s' % (v, want), got)
        # 'abc' and '1,5' cannot be set on a number input: browser sets value '' (badInput)
        pg.click('.navbar-toggle'); pg.fill('#cpu-tdp-input', '120'); pg.focus('#cpu-tdp-input'); pg.keyboard.press('Control+A'); pg.keyboard.type('1,5')
        t = pg.text_content('#total-tdp'); msg = pg.evaluate("document.getElementById('cpu-tdp-input').validationMessage")
        # Chrome drops the comma while typing into a number field (value becomes 15): nothing for the page to see
        r.ok(t in ('0W', '30W'), "typed '1,5' -> no crash, browser-sanitised", (t, msg))
        pg.keyboard.press('Control+A'); pg.keyboard.type('abc')
        t = pg.text_content('#total-tdp'); r.ok(t == '0W', "typed 'abc' -> 0W", t)
        pg.keyboard.press('Control+A'); pg.keyboard.type('1e2')
        r.ok(pg.text_content('#total-tdp') == '200W', "typed '1e2' -> 200W (100 per CPU x 2)", pg.text_content('#total-tdp'))
        # cost estimator qty
        def qty(v):
            pg.evaluate("v=>{const e=document.getElementById('hdd-qty'); e.value=v; e.dispatchEvent(new Event('input'))}", v)
            return pg.evaluate("document.getElementById('hdd-qty').value"), pg.inner_text('#final-total-cost')
        base = int(''.join(c for c in qty('0')[1] if c.isdigit()))
        for v, want in [('1e1', '10'), ('1.5', '1'), ('-5', '0'), ('99999', '18'), ('', ''), ('0', '0')]:
            got = qty(v); r.ok(got[0] == want, 'hdd qty %r -> %r' % (v, want), got)
        pg.evaluate("document.getElementById('hdd-qty').value='6';document.getElementById('hdd-qty').dispatchEvent(new Event('input'))")
        r.ok(not errs, 'no page errors', errs)
        b.close()
    r.done()

if a.url: run(a.url)
else:
    with served(a.src, a.port, 'BuildBoss.html') as u: run(u)
