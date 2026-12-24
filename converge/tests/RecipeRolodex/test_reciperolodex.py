import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _common import *
from _serve import expanded_copy

import glob
_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
_src = sorted(glob.glob(os.path.join(_root, 'sources', 'apps', 'APPS-GUID-SpoonSpool-v*.html')))[-1]
BASE = 'file:///' + expanded_copy(_src).replace('\\', '/')
DEFAULT = BASE + '#recipe/eggspress-egg-salad'
A = args(DEFAULT)
R = Rep()
SET = "(i)=>{var b=document.querySelectorAll('.step .done input')[i];b.checked=!b.checked;b.dispatchEvent(new Event('change',{bubbles:true}));}"
ING = "(i)=>{var b=document.querySelectorAll('#ing input[type=checkbox]')[i];b.checked=!b.checked;b.dispatchEvent(new Event('change',{bubbles:true}));}"
NOTE = "(t)=>{var n=document.querySelector('#user-notes');n.value=t;n.dispatchEvent(new Event('input',{bubbles:true}));}"
STEPS = "()=>[...document.querySelectorAll('.step .done input')].map(b=>b.checked)"
LIVE = "document.querySelector('#live').textContent"
with sync_playwright() as p:
    b = p.chromium.launch()
    # 1 single tab + reload
    c = b.new_context()
    a = c.new_page()
    errs = []
    a.on('pageerror', lambda e: errs.append(str(e)))
    a.goto(A.url)
    a.evaluate(SET, 2)
    a.evaluate(ING, 0)
    R.check('single tab: step saved', json.loads(ls(a, 'egg-salad-steps-done')) == [2])
    a.reload()
    R.check('reload keeps step and ingredient', a.evaluate(STEPS)[2] and ls(a, 'ingredient-0-checked') == 'true')
    R.check('no page errors', not errs, errs)
    # 2 two tabs, stale B ticks another step: union kept
    s = stale_page(c, A.url)
    s.evaluate(SET, 4)
    R.check('stale tab adds a different step: both kept', json.loads(ls(a, 'egg-salad-steps-done')) == [2, 4], ls(a, 'egg-salad-steps-done'))
    R.check('stale tab adopts merged ticks on screen', s.evaluate(STEPS)[2] is True)
    # 3 same step toggled twice: idempotent
    s.evaluate(SET, 4)
    s.evaluate(SET, 4)
    R.check('toggle twice, no duplicate', json.loads(ls(a, 'egg-salad-steps-done')) == [2, 4], ls(a, 'egg-salad-steps-done'))
    # 4 live tab follows storage event (written from the other page)
    s.evaluate("localStorage.setItem('egg-salad-steps-done','[0,1]')")
    a.wait_for_timeout(300)
    R.check('live tab follows storage event', a.evaluate(STEPS)[:2] == [True, True])
    # 5 storage emptied in the other tab
    s.evaluate("localStorage.clear()")
    a.wait_for_timeout(300)
    R.check('storage emptied elsewhere: ticks cleared on screen', not any(a.evaluate(STEPS)))
    # 6 corrupt value: backup kept, then valid write
    a.evaluate("localStorage.setItem('egg-salad-steps-done','{oops')")
    a.evaluate(SET, 1)
    R.check('corrupt steps copied to a backup key', any(k.startswith('egg-salad-steps-done_backup_') for k in keys(a)))
    R.check('corrupt steps replaced by valid list', json.loads(ls(a, 'egg-salad-steps-done')) == [1])
    # 7 notes: stale tab typing wins, other copy kept as backup
    c7 = b.new_context()
    n0 = c7.new_page()
    n0.goto(A.url)
    sB = stale_page(c7, A.url)
    n0.evaluate("localStorage.setItem('egg-salad-user-notes','from other tab')")
    sB.evaluate(NOTE, 'from B')
    R.check('stale note write wins', ls(n0, 'egg-salad-user-notes') == 'from B')
    R.check('other notes kept as backup', ls(n0, 'egg-salad-user-notes_backup') == 'from other tab', ls(n0, 'egg-salad-user-notes_backup'))
    # 8 failed write: honest message, old value stays
    c8 = b.new_context()
    f = c8.new_page()
    f.goto(A.url)
    f.evaluate(SET, 0)
    old = ls(f, 'egg-salad-steps-done')
    f.evaluate(QUOTA)
    f.evaluate(SET, 3)
    f.wait_for_timeout(200)
    R.check('failed write: old value stays', ls(f, 'egg-salad-steps-done') == old, ls(f, 'egg-salad-steps-done'))
    R.check('failed write: honest message', 'blocked' in f.evaluate(LIVE).lower() or 'not saved' in f.evaluate(LIVE).lower(), f.evaluate(LIVE))
    # 9 reset with failing storage must not say plain Cleared
    f.evaluate("()=>{Storage.prototype.removeItem=function(){throw new DOMException('x','SecurityError');};}")
    f.evaluate("document.querySelector('#reset-open').click()")
    f.evaluate("document.querySelector('#reset-yes').click()")
    f.wait_for_timeout(250)
    t = f.evaluate(LIVE)
    R.check('reset with failed writes shows Not saved', 'Not saved' in t, t)
    # 10 reset normal
    c3 = b.new_context()
    g = c3.new_page()
    g.goto(A.url)
    g.evaluate(SET, 0)
    g.evaluate("document.querySelector('#reset-open').click()")
    g.evaluate("document.querySelector('#reset-yes').click()")
    g.wait_for_timeout(250)
    R.check('reset normal says Cleared and clears', g.evaluate(LIVE) == 'Cleared.' and ls(g, 'egg-salad-steps-done') == '[]', g.evaluate(LIVE))
    # 11 import valid / invalid
    n_ing = g.evaluate("document.querySelectorAll('#ing input[type=checkbox]').length")

    def env(**kw):
        d = {'batchHalves': 3, 'ingredientsChecked': [False] * n_ing, 'stepsDone': [True] + [False] * 5, 'notes': 'hi'}
        d.update(kw)
        return json.dumps({'app': 'apex-egg-salad', 'appVersion': '1.4.2', 'schemaVersion': 1, 'exportedAt': 'x', 'data': d})

    def imp(txt):
        g.set_input_files('#imp-file', files=[{'name': 'b.json', 'mimeType': 'application/json', 'buffer': txt.encode()}])
        g.wait_for_timeout(300)
        return g.evaluate("document.querySelector('#help-status').textContent")

    R.check('import: valid file previews', imp(env()) == 'Confirm or cancel.')
    g.evaluate("document.querySelector('#imp-yes').click()")
    g.wait_for_timeout(200)
    R.check('import: committed and stored', ls(g, 'egg-salad-batch') == '3' and json.loads(ls(g, 'egg-salad-steps-done')) == [0] and ls(g, 'egg-salad-user-notes') == 'hi')
    bad = [
        ('batch Infinity', env().replace('"batchHalves": 3', '"batchHalves": 1e999')),
        ('batch 0', env(batchHalves=0)),
        ('batch 2.5', env(batchHalves=2.5)),
        ('short steps', env(stepsDone=[True])),
        ('notes too long', env(notes='x' * 100001)),
        ('__proto__ key', '{"__proto__":{},' + env()[1:]),
        ('wrong app', env().replace('apex-egg-salad', 'other')),
        ('newer schema', env().replace('"schemaVersion": 1', '"schemaVersion": 9')),
        ('not json', '{{'),
        ('ticks wrong type', env(ingredientsChecked=['yes'] * n_ing)),
    ]
    for name, txt in bad:
        R.check('import refused: ' + name, imp(txt).startswith('Refused'))
    R.check('refused imports left stored data alone', ls(g, 'egg-salad-batch') == '3')
    # 11b a storage failure partway through a restore leaves the stored data and the page as they were (all or nothing)
    g.evaluate("()=>{const o=Storage.prototype.setItem;window.__setItem=o;Storage.prototype.setItem=function(k,v){if(k==='egg-salad-user-notes')throw new DOMException('full','QuotaExceededError');return o.call(this,k,v);};}")
    imp(env(batchHalves=5, stepsDone=[False, True] + [False] * 4, notes='new', ingredientsChecked=[True] * n_ing))
    g.evaluate("document.querySelector('#imp-yes').click()")
    g.wait_for_timeout(200)
    g.evaluate("()=>{Storage.prototype.setItem=window.__setItem;}")
    R.check('failed restore keeps stored data', ls(g, 'egg-salad-batch') == '3' and json.loads(ls(g, 'egg-salad-steps-done')) == [0]
            and ls(g, 'egg-salad-user-notes') == 'hi' and ls(g, 'ingredient-0-checked') in (None, 'false'),
            [ls(g, k) for k in ('egg-salad-batch', 'egg-salad-steps-done', 'egg-salad-user-notes', 'ingredient-0-checked')])
    R.check('failed restore keeps the page', g.evaluate(STEPS)[:2] == [True, False] and g.evaluate("document.querySelector('#user-notes').value") == 'hi')
    R.check('failed restore says nothing changed', g.evaluate("document.querySelector('#help-status').textContent").startswith('Not restored'),
            g.evaluate("document.querySelector('#help-status').textContent"))
    # 11c if the browser also refuses putting an earlier value back, the page says so instead of "nothing changed"
    g.evaluate("()=>{const o=Storage.prototype.setItem;window.__setItem=o;let n=0;Storage.prototype.setItem=function(k,v){if(k==='egg-salad-user-notes')throw new DOMException('full','QuotaExceededError');if(k==='egg-salad-steps-done'&&++n===2)throw new DOMException('full','QuotaExceededError');return o.call(this,k,v);};}")
    imp(env(batchHalves=5, stepsDone=[False, True] + [False] * 4, notes='new', ingredientsChecked=[True] * n_ing))
    g.evaluate("document.querySelector('#imp-yes').click()")
    g.wait_for_timeout(200)
    g.evaluate("()=>{Storage.prototype.setItem=window.__setItem;}")
    msg = g.evaluate("document.querySelector('#help-status').textContent")
    R.check('a failed rollback is reported, not hidden', 'Nothing was changed' not in msg and 'partly' in msg, msg)
    g.evaluate("()=>{localStorage.setItem('egg-salad-steps-done','[0]');}")
    # 12 delete
    g.evaluate("document.querySelector('#del-open').click()")
    g.evaluate("document.querySelector('#del-yes').click()")
    g.wait_for_timeout(200)
    R.check('delete removes saved notes', ls(g, 'egg-salad-user-notes') is None, ls(g, 'egg-salad-user-notes'))
    # 13 deep links: direct loads, Back/Forward, unknown hash, metric
    d = b.new_context().new_page()
    derr = []
    d.on('pageerror', lambda e: derr.append(str(e)))
    d.on('console', lambda m: derr.append(m.text) if m.type == 'error' else None)
    base = A.url.split('#')[0]
    for h, vis in [('', '#index-view'), ('#recipe/eggspress-egg-salad', '#recipe-view'), ('#recipe/eggspress-egg-salad/method', '#recipe-view'),
                   ('#eggspress-egg-salad', '#recipe-view'), ('#nope/x', '#index-view')]:
        d.goto(base + h)
        d.wait_for_timeout(200)
        R.check('route %r shows %s' % (h, vis), d.evaluate("s=>!document.querySelector(s).hidden", vis))
    R.check('unknown hash is tidied', d.evaluate('location.hash') == '')
    R.check('legacy hash rewritten to canonical', (d.goto(base + '#eggspress-egg-salad'), d.wait_for_timeout(150), d.evaluate('location.hash'))[2] == '#recipe/eggspress-egg-salad')
    d.goto(base)
    d.wait_for_timeout(150)
    d.click('.rr-card')
    d.wait_for_timeout(250)
    R.check('card click pushes recipe route', d.evaluate('location.hash') == '#recipe/eggspress-egg-salad')
    R.check('title follows route', d.title().startswith('Instant Pot Egg Salad'), d.title())
    d.go_back()
    d.wait_for_timeout(250)
    R.check('Back returns to the index', d.evaluate("!document.querySelector('#index-view').hidden"))
    d.go_forward()
    d.wait_for_timeout(250)
    R.check('Forward returns to the recipe', d.evaluate("!document.querySelector('#recipe-view').hidden"))
    R.check('one visible h1', d.evaluate("[...document.querySelectorAll('h1')].filter(h=>h.offsetParent!==null).length") == 1)
    first = d.evaluate("document.querySelector('#ing .q').textContent")
    d.click('#units')
    d.wait_for_timeout(150)
    R.check('metric toggle shows ml', 'ml' in d.evaluate("[...document.querySelectorAll('#ing .q')].map(e=>e.textContent).join()"))
    R.check('metric choice stored', ls(d, 'egg-salad-units') == 'metric')
    R.check('no console errors on the deep-link page', not derr, derr)
    b.close()
sys.exit(R.done())
