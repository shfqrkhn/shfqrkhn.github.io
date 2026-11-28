import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _common import *

A = args('http://127.0.0.1:8836/StreamScholar.html')
R = Rep()
H = 'hub.prefs.v1'
LOOK = "document.documentElement.getAttribute('data-look')"

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context()
    a = c.new_page()
    errs = []
    a.on('pageerror', lambda e: errs.append(str(e)))
    a.goto(A.url)
    R.check('starts on auto', a.evaluate(LOOK) == 'auto')
    a.click('#look')
    R.check('look cycles to paper', a.evaluate(LOOK) == 'paper' and json.loads(ls(a, H))['look'] == 'paper')
    a.reload()
    R.check('reload keeps look', a.evaluate(LOOK) == 'paper')
    # other prefs kept
    a.evaluate("([k])=>localStorage.setItem(k,JSON.stringify({schemaVersion:1,look:'paper',other:{x:1}}))", [H])
    a.click('#look')
    v = json.loads(ls(a, H))
    R.check('merge keeps other preference keys', v.get('other') == {'x': 1} and v['look'] == 'charcoal', v)
    # corrupt prefs: look still applies, no page error
    a.evaluate("([k])=>localStorage.setItem(k,'{oops')", [H])
    a.click('#look')
    R.check('corrupt prefs: look still changes, no crash', a.evaluate(LOOK) == 'black' and not errs, errs)
    # invalid stored look falls back
    a.evaluate("([k])=>localStorage.setItem(k,JSON.stringify({look:'neon'}))", [H])
    a.evaluate("localStorage.removeItem('ytsubs.look')")
    a.reload()
    R.check('invalid stored look falls back to auto', a.evaluate(LOOK) == 'auto')
    # failed write: no throw, look still applies
    f = b.new_context().new_page()
    fe = []
    f.on('pageerror', lambda e: fe.append(str(e)))
    f.goto(A.url)
    f.evaluate(QUOTA)
    f.click('#look')
    R.check('failed write: no error, look still applies', f.evaluate(LOOK) == 'paper' and not fe, fe)
    b.close()
sys.exit(R.done())
