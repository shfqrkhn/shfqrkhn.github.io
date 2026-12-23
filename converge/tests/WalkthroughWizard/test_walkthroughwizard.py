import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _common import *

DEFAULT = 'http://127.0.0.1:8836/WalkthroughWizard.html'
A = args(DEFAULT)
R = Rep()
KT = 'hades-eris-protocol.ticks'
KV = 'hades-eris-protocol.schema'
TOGGLE = "(i)=>{var b=document.querySelectorAll('#build-checklist-container input')[i];b.checked=!b.checked;b.dispatchEvent(new Event('change',{bubbles:true}));return b.id;}"
IDS = "()=>[...document.querySelectorAll('#build-checklist-container input')].map(b=>b.id)"
CHK = "()=>[...document.querySelectorAll('#build-checklist-container input')].map(b=>b.checked)"
CL = "document.getElementById('checklist-status').textContent"
HELP = "document.getElementById('help-status').textContent"


def ticks(pg):
    # each item has a partner on the route (id without the tool- prefix); compare by base id
    v = ls(pg, KT)
    return {k[5:] if k.startswith('tool-') else k: 1 for k in json.loads(v)} if v else None


with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context()
    a = c.new_page()
    errs = []
    a.on('pageerror', lambda e: errs.append(str(e)))
    a.goto(A.url)
    ids = [i[5:] if i.startswith('tool-') else i for i in a.evaluate(IDS)]
    R.check('page has checklist items', len(ids) >= 5, len(ids))
    a.evaluate(TOGGLE, 0)
    R.check('single tab: tick saved', list(ticks(a)) == [ids[0]] and a.evaluate(CL) == 'Saved.', ls(a, KT))
    a.reload()
    R.check('reload keeps tick', a.evaluate(CHK)[0] is True)
    R.check('no page errors', not errs, errs)
    # stale tab ticks a different item
    s = stale_page(c, A.url)
    s.evaluate(TOGGLE, 3)
    R.check('stale tab adds different tick: both kept', set(ticks(a)) == {ids[0], ids[3]}, ls(a, KT))
    R.check('stale tab adopts merged ticks on screen', s.evaluate(CHK)[0] is True)
    s.evaluate(TOGGLE, 3)
    s.evaluate(TOGGLE, 3)
    R.check('toggle off then on: no duplicate', set(ticks(a)) == {ids[0], ids[3]})
    # untick in stale tab removes only its item
    s.evaluate(TOGGLE, 3)
    R.check('stale untick removes only that tick', set(ticks(a)) == {ids[0]}, ls(a, KT))
    # live tab follows storage event
    s.evaluate("(k)=>localStorage.setItem(k,JSON.stringify({}))", KT)
    a.wait_for_timeout(300)
    R.check('live tab follows storage event', not any(a.evaluate(CHK)))
    # storage emptied elsewhere
    a.evaluate(TOGGLE, 1)
    s.evaluate("localStorage.clear()")
    a.wait_for_timeout(300)
    R.check('storage emptied elsewhere: ticks cleared on screen', not any(a.evaluate(CHK)))
    # corrupt value: backup kept
    a.evaluate("(k)=>localStorage.setItem(k,'{oops')", KT)
    a.evaluate(TOGGLE, 2)
    R.check('corrupt ticks copied to backup key', any(k.startswith(KT + '_backup_') for k in keys(a)))
    R.check('corrupt ticks replaced by valid ticks', ticks(a) is not None and ids[2] in ticks(a))
    # failed write: honest message, old value stays
    f = b.new_context().new_page()
    f.goto(A.url)
    f.evaluate(TOGGLE, 0)
    old = ls(f, KT)
    f.evaluate(QUOTA)
    f.evaluate(TOGGLE, 1)
    R.check('failed write: old value stays', ls(f, KT) == old)
    R.check('failed write: honest message', 'Not saved' in f.evaluate(CL), f.evaluate(CL))
    # clear + undo with failed write: undo shows the ticks again and says not saved
    f.evaluate("document.getElementById('reset-checklist').click()")
    f.evaluate("document.getElementById('undo-clear').click()")
    R.check('undo with failed write: ticks shown again on screen', any(f.evaluate(CHK)), f.evaluate(CHK))
    R.check('undo with failed write: message says Not saved', 'Not saved' in f.evaluate(CL), f.evaluate(CL))
    # clear, undo, normal
    g = b.new_context().new_page()
    g.goto(A.url)
    g.evaluate(TOGGLE, 0)
    g.evaluate(TOGGLE, 4)
    g.evaluate("document.getElementById('reset-checklist').click()")
    R.check('clear: stored ticks empty', ticks(g) == {})
    g.evaluate("document.getElementById('undo-clear').click()")
    R.check('undo: ticks back, stored', set(ticks(g)) == {ids[0], ids[4]} and g.evaluate(CL) == 'Restored.')
    # delete and undo
    g.evaluate("document.getElementById('delete-saved').click()")
    R.check('delete: ticks removed', ls(g, KT) is None and g.evaluate(HELP) == 'Deleted.', g.evaluate(HELP))
    g.evaluate("document.getElementById('undo-delete').click()")
    R.check('undo delete: ticks back', set(ticks(g)) == {ids[0], ids[4]}, ls(g, KT))
    # newer schema: not overwritten, copy kept before delete
    c5 = b.new_context()
    c5.add_init_script("if(!localStorage.getItem('seeded')){localStorage.setItem('seeded','1');localStorage.setItem('%s','9');localStorage.setItem('%s','{\"zzz\":1}');}" % (KV, KT))
    n = c5.new_page()
    n.goto(A.url)
    n.evaluate(TOGGLE, 0)
    R.check('newer schema: tick refused and stored value untouched', ls(n, KT) == '{"zzz":1}' and 'Not saved' in n.evaluate(CL), n.evaluate(CL))
    n.evaluate("document.getElementById('delete-saved').click()")
    bk = [k for k in keys(n) if k.startswith(KT + '_backup_')]
    R.check('newer schema: delete keeps a copy first', bool(bk) and ls(n, bk[0]) == '{"zzz":1}', keys(n))
    # delete refused when the copy cannot be kept
    c6 = b.new_context()
    c6.add_init_script("if(!localStorage.getItem('seeded')){localStorage.setItem('seeded','1');localStorage.setItem('%s','9');localStorage.setItem('%s','{\"zzz\":1}');}" % (KV, KT))
    q = c6.new_page()
    q.goto(A.url)
    q.evaluate(QUOTA)
    q.evaluate("document.getElementById('delete-saved').click()")
    R.check('newer schema: no copy, no delete', ls(q, KT) == '{"zzz":1}' and 'Not deleted' in q.evaluate(HELP), q.evaluate(HELP))
    b.close()
sys.exit(R.done())
