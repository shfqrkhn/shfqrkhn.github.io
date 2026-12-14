import sys, os, glob, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from _common import *

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ap = argparse.ArgumentParser()
ap.add_argument('--url')
ap.add_argument('--port', type=int, default=8836)
ap.add_argument('--src')
cl = ap.parse_args()
srv = None
if cl.url:
    URL = cl.url
else:
    sys.path.insert(0, os.path.join(HERE, '..', 'FlexxFiles'))
    from serve_page import prepare
    src = cl.src or sorted(glob.glob(os.path.join(ROOT, 'sources', 'apps', 'APPS-GUID-BatteryBingo-v*.html')))[-1]
    srv, URL = prepare(src, cl.port)
R = Rep()
SL = 'rog.shortlist.v1'
VK = None  # views key is read from the page below
SAVE = "(i)=>{document.querySelectorAll('[data-action=save]')[i].click();}"
NAME = "(t)=>{var n=document.getElementById('view-name');n.value=t;document.getElementById('view-save').click();}"
VST = "document.getElementById('views-status').textContent"
SLN = "document.getElementById('shortlist-note').textContent"


def load(ctx, url, stale=False):
    pg = ctx.new_page()
    if stale:
        pg.add_init_script(NO_STORAGE_EVENT)
    pg.goto(url)
    pg.wait_for_function("() => document.querySelectorAll('[data-action=save]').length > 3", timeout=20000)
    pg.wait_for_timeout(300)
    return pg


def sl(pg):
    v = ls(pg, SL)
    return json.loads(v) if v else None


def vkey(pg):
    ks = [k for k in keys(pg) if 'view' in k.lower() and 'backup' not in k]
    return ks[0] if ks else None


def views(pg):
    k = vkey(pg)
    return [v['name'] for v in json.loads(ls(pg, k))['views']] if k else []


with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context()
    a = load(c, URL)
    errs = []
    a.on('pageerror', lambda e: errs.append(str(e)))
    a.evaluate(SAVE, 0)
    R.check('single tab: game saved', sl(a) and len(sl(a)) == 1, ls(a, SL))
    a.reload()
    a.wait_for_function("() => document.querySelectorAll('[data-action=save]').length > 3", timeout=20000)
    a.wait_for_timeout(300)
    R.check('reload keeps shortlist', sl(a) and len(sl(a)) == 1)
    # stale tab saves another game
    s = load(c, URL, stale=True)
    s.evaluate(SAVE, 2)
    R.check('stale tab adds a game: both kept', len(sl(a)) == 2, ls(a, SL))
    s.evaluate(SAVE, 2)
    s.evaluate(SAVE, 2)
    R.check('toggle twice: no duplicate', len(sl(a)) == len(set(sl(a))))
    # live tab follows event
    c2 = b.new_context()
    x = load(c2, URL)
    y = load(c2, URL)
    x.evaluate(SAVE, 1)
    y.wait_for_timeout(500)
    R.check('live tab follows event', 'Saved games: 1' in y.evaluate("document.getElementById('saved-only').textContent"))
    # corrupt shortlist: backup kept
    c3 = b.new_context()
    c3.add_init_script("if(!localStorage.getItem('seeded')){localStorage.setItem('seeded','1');localStorage.setItem('%s','{oops');}" % SL)
    z = load(c3, URL)
    z.evaluate(SAVE, 0)
    R.check('corrupt shortlist copied to backup', any(k.startswith(SL + '_backup_') for k in keys(z)))
    R.check('corrupt shortlist replaced by a valid list', sl(z) is not None and len(sl(z)) == 1)
    # failed write
    f = load(b.new_context(), URL)
    f.evaluate(SAVE, 0)
    old = ls(f, SL)
    f.evaluate(QUOTA)
    f.evaluate(SAVE, 1)
    f.wait_for_timeout(200)
    R.check('failed write: old value stays', ls(f, SL) == old)
    R.check('failed write: honest message', 'Not saved' in f.evaluate(SLN), f.evaluate(SLN))
    # saved views
    v = load(b.new_context(), URL)
    v.evaluate(NAME, 'One')
    R.check('view saved', views(v) == ['One'] and 'Saved view One' in v.evaluate(VST), v.evaluate(VST))
    vs = load(v.context, URL, stale=True)
    vs.evaluate(NAME, 'Two')
    R.check('stale tab saves another view: both kept', sorted(views(v)) == ['One', 'Two'], views(v))
    vs.evaluate(NAME, 'Two')
    R.check('same view twice: no duplicate', sorted(views(v)) == ['One', 'Two'])
    vs.evaluate("document.querySelector('[data-view-delete=\"One\"]').click()")
    R.check('stale tab deletes a view: other kept', views(v) == ['Two'], views(v))
    k = vkey(v)
    v.evaluate("([k])=>localStorage.setItem(k,'{oops')", [k])
    vs.evaluate(NAME, 'Three')
    R.check('corrupt views copied to backup', any(x.startswith(k + '_backup_') for x in keys(v)))
    v.evaluate("([k])=>localStorage.setItem(k,JSON.stringify({schema:9,views:[]}))", [k])
    vs.evaluate(NAME, 'Four')
    R.check('newer-schema views copied to backup before overwrite', len([x for x in keys(v) if x.startswith(k + '_backup_')]) >= 1)
    old = ls(v, k)
    v.evaluate(QUOTA)
    v.evaluate(NAME, 'Five')
    R.check('failed views write: old value stays and message honest', ls(v, k) == old and 'not allow saving' in v.evaluate(VST), v.evaluate(VST))
    # views import validation
    w = load(b.new_context(), URL)

    def env(vs_, **kw):
        d = {'app': 'rog-game-finder', 'appVersion': '16.11.0', 'schemaVersion': 1, 'format': 'rog-saved-views', 'schema': 1, 'data': {'views': vs_}}
        d.update(kw)
        return json.dumps(d)

    def imp(txt):
        w.set_input_files('#views-import', files=[{'name': 'v.json', 'mimeType': 'application/json', 'buffer': txt.encode()}])
        w.wait_for_timeout(400)
        return w.evaluate(VST)
    R.check('views import: valid file', imp(env([{'name': 'Imp', 'filters': {}}])).startswith('Imported 1 new'), w.evaluate(VST))
    R.check('views import: stored', views(w) == ['Imp'])
    for name, txt in [('newer schema', env([], schemaVersion=5)), ('wrong format', env([], format='x')), ('__proto__', '{"__proto__":{},' + env([])[1:]),
                      ('duplicate names', env([{'name': 'A', 'filters': {}}, {'name': 'a', 'filters': {}}])), ('not json', '{{'),
                      ('view not object', env([5])), ('too many views', env([{'name': 'v%d' % i, 'filters': {}} for i in range(200)]))]:
        R.check('views import refused: ' + name, imp(txt).startswith('Import rejected'), w.evaluate(VST))
    R.check('refused imports left views alone', views(w) == ['Imp'])
    b.close()
if srv:
    srv.shutdown()
sys.exit(R.done())
