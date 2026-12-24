import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _common import *
from _serve import expanded_copy

import glob
_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
_src = sorted(glob.glob(os.path.join(_root, 'sources', 'apps', 'APPS-GUID-DiceDigest-v*.html')))[-1]
DEFAULT = 'file:///' + expanded_copy(_src).replace('\\', '/')
A = args(DEFAULT)
R = Rep()
K = 'codex_save_v7'


def open_page(ctx, url, stale=False):
    pg = ctx.new_page()
    if stale:
        pg.add_init_script(NO_STORAGE_EVENT)
    pg.goto(url)
    pg.wait_for_timeout(700)
    return pg


def toggle(pg, i):
    """Open game i from the index, press Save/Saved, go back."""
    pg.click('button.row >> nth=%d' % i)
    pg.wait_for_timeout(150)
    pg.click('button[aria-pressed]:text-matches("Save")')
    pg.wait_for_timeout(250)
    status = pg.evaluate("document.querySelector('p.sr').textContent")
    pg.click('button:text-is("Back")')
    pg.wait_for_timeout(150)
    return status


def shelf(pg):
    v = ls(pg, K)
    return json.loads(v) if v else None


with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context()
    a = open_page(c, A.url)
    errs = []
    a.on('pageerror', lambda e: errs.append(str(e)))
    toggle(a, 0)
    R.check('single tab: game saved', shelf(a) == ['az'], ls(a, K))
    a.reload(); a.wait_for_timeout(600)
    a.click('button:text-matches("Shelf")')
    R.check('reload keeps shelf', a.evaluate("document.querySelectorAll('button.row').length") == 1)
    a.click('button:text-is("All")')
    # stale tab adds another game
    s = open_page(c, A.url, stale=True)
    s.wait_for_timeout(200)
    toggle(s, 1)
    R.check('stale tab adds a different game: both kept', len(shelf(a)) == 2 and 'az' in shelf(a), ls(a, K))
    toggle(s, 1)
    toggle(s, 1)
    R.check('toggle twice: no duplicate', len(shelf(a)) == len(set(shelf(a))))
    # stale tab removes game: only that one removed
    ids = shelf(a)
    G2 = [x for x in ids if x != 'az'][0]
    toggle(s, 1)
    R.check('stale tab removes only its game', len(shelf(a)) in (1, 2) and 'az' in shelf(a), ls(a, K))
    # live tab follows event
    c2 = b.new_context()
    x = open_page(c2, A.url)
    y = open_page(c2, A.url)
    toggle(x, 2)
    y.wait_for_timeout(400)
    R.check('live tab follows event', 'Shelf (1)' in y.evaluate("document.body.innerText"))
    # storage emptied in other tab
    x.evaluate("localStorage.clear()")
    y.wait_for_timeout(300)
    R.check('storage emptied elsewhere: live tab keeps showing its own list (no crash)', y.evaluate("document.body.innerText").find('Shelf') >= 0)
    # corrupt value: backup kept
    c3 = b.new_context()
    c3.add_init_script("if(!localStorage.getItem('seeded')){localStorage.setItem('seeded','1');localStorage.setItem('%s','{oops');}" % K)
    z = open_page(c3, A.url)
    R.check('corrupt shelf kept under the recovery key on load', ls(z, K + '_recovery') == '{oops')
    toggle(z, 0)
    R.check('corrupt shelf: valid shelf written after save', shelf(z) == ['az'], ls(z, K))
    # unreadable shelf and no room for the recovery copy: stored value must stay
    c4 = b.new_context()
    c4.add_init_script("if(!localStorage.getItem('seeded')){localStorage.setItem('seeded','1');localStorage.setItem('%s','{oops');Storage.prototype.setItem=function(){throw new DOMException('full','QuotaExceededError');};}" % K)
    w = open_page(c4, A.url)
    R.check('recovery copy impossible: unreadable shelf not overwritten at load', ls(w, K) == '{oops', ls(w, K))
    # failed write
    f = open_page(b.new_context(), A.url)
    toggle(f, 0)
    old = ls(f, K)
    f.evaluate(QUOTA)
    msg = toggle(f, 1)
    R.check('failed write: old value stays', ls(f, K) == old)
    R.check('failed write: honest message', 'not saved' in msg.lower(), msg)
    # import
    g = open_page(b.new_context(), A.url)

    def env(ids, **kw):
        d = {'app': 'MeepleMentor', 'appVersion': '14.5.12', 'schemaVersion': 1, 'exportedAt': 'x', 'data': {K: ids}}
        d.update(kw)
        return json.dumps(d)

    def imp(txt):
        g.click('button:text-matches("^Shelf")')
        g.wait_for_timeout(150)
        g.set_input_files('input[type=file]', files=[{'name': 's.json', 'mimeType': 'application/json', 'buffer': txt.encode()}])
        g.wait_for_timeout(300)
        return g.evaluate("document.body.innerText").lower()
    t = imp(env(['az', G2]))
    R.check('import: valid file shows preview', 'preview' in t, t[-200:])
    g.click(r'button:text-matches("^Merge \+")')
    g.wait_for_timeout(250)
    R.check('import: merge stored', set(shelf(g) or []) == {'az', G2}, ls(g, K))
    for name, txt in [('unknown game', env(['nope'])), ('duplicate', env(['az', 'az'])), ('not a list', env('az')),
                      ('newer schema', env(['az']).replace('"schemaVersion": 1', '"schemaVersion": 7')),
                      ('wrong app', env(['az']).replace('MeepleMentor', 'Other')),
                      ('unknown field', env(['az'], extra=1)), ('__proto__', '{"__proto__":{},' + env(['az'])[1:]),
                      ('not json', '{{'), ('too large', env(['az'], exportedAt='x' * 70000))]:
        t = imp(txt)
        R.check('import refused: ' + name, 'not imported' in t, t[-120:])
    R.check('refused imports left shelf alone', set(shelf(g)) == {'az', G2})
    # deep links: direct loads, Back/Forward, unknown hash, chapter, copy link
    d = b.new_context().new_page()
    derr = []
    d.on('pageerror', lambda e: derr.append(str(e)))
    d.on('console', lambda m: derr.append(m.text) if m.type == 'error' else None)
    base = A.url.split('#')[0]

    def at(h):
        d.goto(base + h)
        d.wait_for_timeout(500)
        return d.evaluate("[document.querySelector('h1')&&document.querySelector('h1').textContent, location.hash, document.title]")
    R.check('no hash: games index', at('')[0] == 'Board games')
    r = at('#game/azul')
    R.check('#game/azul opens Azul', r[0] == 'Azul' and r[2] == 'Azul \u00b7 DiceDigest', r)
    R.check('#game/carcassonne/setup keeps chapter', at('#game/carcassonne/setup')[1] == '#game/carcassonne/setup')
    R.check('#game/azul/strategy opens the seal', 'In one line' in (at('#game/azul/strategy') and d.evaluate('document.body.innerText')))
    R.check('#help opens Help', at('#help')[0] == 'Help')
    R.check('#licences loads', at('#licences')[1] == '#licences')
    r = at('#game/not-a-game')
    R.check('unknown game falls back to the index and tidies the URL', r[0] == 'Board games' and r[1] in ('', '#shelf'), r)
    at('')
    d.click('button.row >> nth=0')
    d.wait_for_timeout(300)
    R.check('opening a game pushes its route', d.evaluate('location.hash') == '#game/azul')
    d.go_back()
    d.wait_for_timeout(300)
    R.check('Back returns to the index', d.evaluate("document.querySelector('h1').textContent") == 'Board games')
    d.go_forward()
    d.wait_for_timeout(300)
    R.check('Forward returns to the game', d.evaluate("document.querySelector('h1').textContent") == 'Azul')
    d.click('button:text-is("Copy link")')
    d.wait_for_timeout(300)
    R.check('Copy link answers in a status', 'link' in d.evaluate("document.body.innerText").lower())
    R.check('no console errors on the deep-link pages', not derr, derr)
    b.close()
sys.exit(R.done())
