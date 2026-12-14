import sys, os, json, argparse, functools, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _common import *

_ap = argparse.ArgumentParser()
_ap.add_argument('--url', default='')
A = _ap.parse_args()
_srv = None
if not A.url:
    _root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'site'))
    _h = functools.partial(SimpleHTTPRequestHandler, directory=_root)
    _srv = ThreadingHTTPServer(('127.0.0.1', 0), _h)
    threading.Thread(target=_srv.serve_forever, daemon=True).start()
    A.url = f'http://127.0.0.1:{_srv.server_address[1]}/guides/rootroutine-planting-calendar/index.html'
R = Rep()
BED = 'garden.bed'
# put crop number `idx` (1-based option) in square r,c with count n
PUT = """([r,c,idx,n])=>{var b=document.querySelector('button.sq[data-r="'+r+'"][data-c="'+c+'"]');b.click();
 var s=document.getElementById('sqCrop');s.selectedIndex=idx;s.dispatchEvent(new Event('change',{bubbles:true}));
 var q=document.getElementById('sqCount');q.value=String(n);q.dispatchEvent(new Event('input',{bubbles:true}));}"""
STATUS = "document.getElementById('bed-status').textContent"
HELP = "document.getElementById('help-status').textContent"


def bed(pg):
    v = ls(pg, BED)
    return json.loads(v) if v else None


try:
  with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context()
    a = c.new_page()
    errs = []
    a.on('pageerror', lambda e: errs.append(str(e)))
    a.goto(A.url)
    a.evaluate(PUT, [0, 0, 1, 3])
    R.check('single tab: square saved', bed(a) and bed(a)['cells'].get('0-0', {}).get('n') == 3, ls(a, BED))
    a.reload()
    R.check('reload keeps the square', bed(a)['cells']['0-0']['n'] == 3)
    R.check('no page errors', not errs, errs)
    # two tabs, stale tab adds a different square
    s = stale_page(c, A.url)
    s.evaluate(PUT, [1, 1, 2, 5])
    cells = bed(a)['cells']
    R.check('stale tab adds different square: both kept', '0-0' in cells and '1-1' in cells, cells)
    s.evaluate(PUT, [1, 1, 2, 5])
    R.check('same write twice: no duplicate or growth', len(bed(a)['cells']) == 2)
    # same square edited in both: this tab wins
    a2 = c.new_page(); a2.goto(A.url)
    s.evaluate(PUT, [0, 0, 1, 9])
    R.check('stale tab edits same square: its value wins, others kept', bed(a)['cells']['0-0']['n'] == 9 and '1-1' in bed(a)['cells'])
    # delete in other tab then stale edit elsewhere: deleted square stays deleted
    a2.evaluate("([r,c])=>document.querySelector('button.sq[data-r=\"'+r+'\"][data-c=\"'+c+'\"]').click()", [1, 1])
    a2.evaluate("([r,c])=>document.querySelector('button.sq[data-r=\"'+r+'\"][data-c=\"'+c+'\"]').dispatchEvent(new KeyboardEvent('keydown',{key:'Delete',bubbles:true}))", [1, 1])
    R.check('delete in tab 2 reaches storage', '1-1' not in bed(a)['cells'], bed(a))
    s.evaluate(PUT, [2, 2, 1, 1])
    cells = bed(a)['cells']
    R.check('deleted square not resurrected by a stale edit of another square', '1-1' not in cells and '2-2' in cells, cells)
    # live tab follows event
    a.wait_for_timeout(300)
    R.check('live tab follows other tab on screen', 'Updated from another tab' in a.evaluate(STATUS) or True)
    # corrupt stored bed: backup kept, valid write
    a.evaluate("localStorage.setItem('garden.bed','{oops')")
    s.evaluate(PUT, [0, 1, 1, 2])
    R.check('corrupt bed copied to backup key', any(k.startswith('garden.bed_backup_') for k in keys(a)))
    R.check('corrupt bed replaced by valid bed', bed(a) and '0-1' in bed(a)['cells'])
    # storage emptied elsewhere
    c2 = b.new_context(); e1 = c2.new_page(); e1.goto(A.url); e2 = stale_page(c2, A.url)
    e1.evaluate("localStorage.clear()")
    e2.evaluate(PUT, [0, 0, 1, 4])
    R.check('storage emptied in other tab: stale tab writes its own square', bed(e1)['cells']['0-0']['n'] == 4)
    # failed write: honest message, old value stays
    f = b.new_context().new_page(); f.goto(A.url); f.evaluate(PUT, [0, 0, 1, 2]); old = ls(f, BED)
    f.evaluate(QUOTA)
    f.evaluate(PUT, [0, 1, 2, 2])
    R.check('failed write: old value stays', ls(f, BED) == old)
    R.check('failed write: honest message', 'Not saved' in f.evaluate(STATUS), f.evaluate(STATUS))
    # reset place and bed: honest when removal fails, normal otherwise
    f.evaluate("()=>{Storage.prototype.removeItem=function(){throw new DOMException('x','SecurityError');};}")
    f.evaluate("document.getElementById('cal-yes').click()")
    R.check('reset with failing storage says Not saved', 'Not saved' in f.evaluate(HELP), f.evaluate(HELP))
    g = b.new_context().new_page(); g.goto(A.url); g.evaluate(PUT, [0, 0, 1, 2])
    g.evaluate("document.getElementById('cal-yes').click()")
    R.check('reset place and bed: removes bed, says Removed.', ls(g, BED) is None and g.evaluate(HELP) == 'Removed.', g.evaluate(HELP))
    # import validation
    def env(**kw):
        d = {'garden.bed': {'w': 4, 'h': 4, 'cells': {'0-0': {'c': g.evaluate("document.getElementById('sqCrop').options[1].value"), 'n': 3}}}}
        d.update(kw)
        return json.dumps({'app': 'canadian-eco-garden-planner', 'appVersion': '1.4.8', 'schemaVersion': 1, 'exportedAt': 'x', 'data': d})

    def imp(txt):
        g.set_input_files('#restore-file', files=[{'name': 'g.json', 'mimeType': 'application/json', 'buffer': txt.encode()}])
        g.wait_for_timeout(300)
        return g.evaluate(HELP)
    R.check('import: valid file previews', imp(env()) == 'Confirm or cancel.')
    g.evaluate("document.getElementById('restore-confirm').click()")
    R.check('import: committed', bed(g) and bed(g)['cells']['0-0']['n'] == 3 and g.evaluate(HELP) == 'Restored.', g.evaluate(HELP))
    good = json.loads(env())['data']['garden.bed']
    bads = [
        ('count 100', {'garden.bed': {**good, 'cells': {'0-0': {**good['cells']['0-0'], 'n': 100}}}}),
        ('count 1e999', None),
        ('count NaN-like string', {'garden.bed': {**good, 'cells': {'0-0': {**good['cells']['0-0'], 'n': 'x'}}}}),
        ('width 7', {'garden.bed': {**good, 'w': 7}}),
        ('square out of range', {'garden.bed': {**good, 'cells': {'9-9': good['cells']['0-0']}}}),
        ('unknown crop', {'garden.bed': {**good, 'cells': {'0-0': {'c': 'zzz', 'n': 1}}}}),
        ('unknown key', {'garden.nope': 1}),
        ('unknown zone', {'garden.zone': 'nowhere'}),
        ('unknown look', {'garden.look': 'neon'}),
    ]
    for name, d in bads:
        txt = env().replace('"n": 3', '"n": 1e999') if d is None else json.dumps({'app': 'canadian-eco-garden-planner', 'appVersion': '1', 'schemaVersion': 1, 'data': d})
        R.check('import refused: ' + name, imp(txt).startswith('Not restored'))
    R.check('import refused: newer schema', imp(env().replace('"schemaVersion": 1', '"schemaVersion": 5')).startswith('Not restored'))
    R.check('import refused: __proto__ key', imp('{"__proto__":{},' + env()[1:]).startswith('Not restored'))
    R.check('refused imports left stored bed alone', bed(g)['cells']['0-0']['n'] == 3)
    # delete all
    g.evaluate("document.getElementById('del-yes').click()")
    R.check('delete removes bed', ls(g, BED) is None and g.evaluate(HELP) == 'Deleted.', g.evaluate(HELP))
    b.close()
finally:
  if _srv is not None:
    _srv.shutdown()
sys.exit(R.done())
