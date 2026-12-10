import argparse, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _serve import served, R
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ap = argparse.ArgumentParser(); ap.add_argument('--url'); ap.add_argument('--src', default=os.path.join(ROOT, 'sources/apps/APPS-GAME-WorldCupWizard-v1.5.4.html')); ap.add_argument('--port', type=int, default=8838)
a = ap.parse_args()


def apply(pg, obj):
    pg.evaluate("t=>{document.getElementById('dataEditor').value=t; document.getElementById('applyData').click();}", obj if isinstance(obj, str) else json.dumps(obj))
    pg.wait_for_timeout(150)
    return pg.text_content('#dataResult'), pg.text_content('#saveState')


def stored(pg):
    return pg.evaluate("localStorage.getItem('wc26_data')")


def team(pg, name, field):
    return pg.evaluate("([n,f])=>{const t=DATA.teams.find(x=>x.name===n); return t?t[f]:null}", [name, field])


def adj(pg):
    return {t['name']: t['manualPowerAdj'] for t in json.loads(stored(pg))['teams']}


def run(url):
    r = R()
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(); errs = []
        A = ctx.new_page(); A.on('pageerror', lambda e: errs.append(str(e))); A.goto(url); A.wait_for_timeout(300)
        names = A.evaluate("DATA.teams.map(t=>t.name)"); n1, n2, n3 = names[0], names[1], names[2]
        # single tab
        res, st = apply(A, {'teams': [{'name': n1, 'manualPowerAdj': 3}]})
        r.ok(team(A, n1, 'manualPowerAdj') == 3 and 'Saved' in st, 'single tab: patch applied and saved', (res, st))
        r.ok(adj(A)[n1] == 3, 'single tab: stored value has patch')
        A.reload(); A.wait_for_timeout(300)
        r.ok(team(A, n1, 'manualPowerAdj') == 3, 'reload keeps data')
        # two tabs, different records
        B = ctx.new_page(); B.goto(url); B.wait_for_timeout(300)
        base = {t['name']: t['manualPowerAdj'] for t in A.evaluate('BASE_DATA.teams')}
        apply(A, {'teams': [{'name': n2, 'manualPowerAdj': 4}]})
        apply(B, {'teams': [{'name': n3, 'manualPowerAdj': 5}]})
        g = adj(B)
        r.ok(g[n1] == 3 and g[n2] == 4 and g[n3] == 5, 'two tabs, different records: all kept', (g[n1], g[n2], g[n3]))
        A.wait_for_timeout(200)
        r.ok(team(A, n3, 'manualPowerAdj') == 5, 'other tab sees the change through the storage event')
        # same record: writing tab wins
        apply(A, {'teams': [{'name': n2, 'manualPowerAdj': 6}]}); apply(B, {'teams': [{'name': n2, 'manualPowerAdj': 7}]})
        g = adj(B)
        r.ok(g[n2] == 7 and g[n1] == 3 and g[n3] == 5, 'same record: the writing tab wins, others kept')
        apply(B, {'teams': [{'name': n2, 'manualPowerAdj': 7}]}); apply(B, {'teams': [{'name': n2, 'manualPowerAdj': 7}]})
        s = json.loads(stored(B))
        r.ok(len(s['teams']) == 48 and len(s['matches']) == 72, 'idempotent: no duplicate rows', len(s['teams']))
        # reset in A, stale edit in B
        A.evaluate("window.confirm=()=>true"); A.evaluate("document.getElementById('resetData').click()"); A.wait_for_timeout(200)
        r.ok(stored(A) is None, 'reset removes stored data')
        B.wait_for_timeout(200)
        r.ok(team(B, n1, 'manualPowerAdj') == base[n1], 'reset shows in other tab', team(B, n1, 'manualPowerAdj'))
        apply(B, {'teams': [{'name': n3, 'manualPowerAdj': 9}]})
        g = adj(B)
        r.ok(g[n3] == 9 and g[n1] == base[n1] and g[n2] == base[n2], 'edit after reset: only the new edit, nothing resurrected', (g[n1], g[n2], g[n3]))
        # corrupt storage
        A.evaluate("localStorage.setItem('wc26_data','{not json')")
        res, st = apply(B, {'teams': [{'name': n1, 'manualPowerAdj': 2}]})
        keys = A.evaluate("Object.keys(localStorage)")
        r.ok(any(k.startswith('wc26_data_backup_') for k in keys) and 'copy was kept' in (res + st), 'corrupt storage: backup copy kept and said so', (keys, st))
        # newer schema in storage
        A.evaluate("localStorage.setItem('wc26_data',JSON.stringify({schema:99,teams:'x'}))")
        res, st = apply(B, {'teams': [{'name': n1, 'manualPowerAdj': 2}]})
        r.ok('Saved' in st or 'Not saved' in st, 'newer-schema storage handled without crash', st)
        # failed write
        good = stored(B)
        B.evaluate("window.__s=Storage.prototype.setItem; Object.defineProperty(Storage.prototype,'setItem',{configurable:true,writable:true,value:function(){throw new DOMException('q','QuotaExceededError')}})")
        res, st = apply(B, {'teams': [{'name': n1, 'manualPowerAdj': 1}]})
        B.evaluate("Object.defineProperty(Storage.prototype,'setItem',{configurable:true,writable:true,value:window.__s})")
        r.ok('Not saved' in st and 'Saved in this browser' not in st and 'Saved in this browser' not in res, 'quota failure: honest Not saved, no success text', (res, st))
        r.ok(stored(B) == good, 'quota failure: old stored value kept')
        # import validation
        bad = [('rank 1e999', {'teams': [{'name': n1, 'rank': 'X1e999'}]}), ('rank huge', {'teams': [{'name': n1, 'rank': 1e300}]}),
               ('manualPowerAdj 1e999', {'teams': [{'name': n1, 'manualPowerAdj': 'X1e999'}]}),
               ('injury huge', {'teams': [{'name': n1, 'injuryPenalty': 1e300}]}),
               ('score huge', {'matches': [{'no': 1, 'scoreA': 1e9, 'scoreB': 0}]}),
               ('score negative', {'matches': [{'no': 1, 'scoreA': -3, 'scoreB': 0}]}),
               ('score fraction', {'matches': [{'no': 1, 'scoreA': 1.5, 'scoreB': 0}]}),
               ('config huge', {'config': {'rankSlope': 1e300, 'chaos': 'X1e999'}}),
               ('knockout score huge', {'knockout': [{'no': 73, 'scoreA': 1e9, 'scoreB': 0}]}),
               ('venue heat huge', {'venues': {'Estadio Azteca': {'heat': 1e300, 'lat': 'X1e999'}}}),
               ('config text', {'config': {'rankSlope': 'abc'}})]
        for label, o in bad:
            txt = json.dumps(o).replace('"X1e999"', '1e999')
            A.evaluate("resetAppState()")
            res, st = apply(A, txt)
            out = A.evaluate("""()=>{try{const run=simulate('t'); const s=JSON.stringify(run); return {nan:/NaN|Infinity/.test(s), nulls:(s.match(/null/g)||[]).length, rank:DATA.teams[0].rank, adj:DATA.teams[0].manualPowerAdj, inj:DATA.teams[0].injuryPenalty, sa:DATA.matches[0].scoreA, slope:DATA.config.rankSlope, chaos:DATA.config.chaos, ks:DATA.knockout[0].scoreA, heat:DATA.venues['Estadio Azteca'].heat, lat:DATA.venues['Estadio Azteca'].lat}}catch(e){return {err:String(e)}}}""")
            nums = [out.get(k) for k in ('rank', 'adj', 'inj', 'sa', 'slope', 'chaos', 'ks', 'heat', 'lat')]
            ok = ('err' not in out) and not out.get('nan') and all(isinstance(v, (int, float)) and abs(v) < 1e6 for v in nums if v is not None)
            r.ok(ok, 'import ' + label + ': sanitised or refused, simulation sane', (res[:90], out))
        # an invalid score never drops a real result: the whole patch is refused
        A.evaluate("resetAppState()")
        res, st = apply(A, {'matches': [{'no': 1, 'scoreA': 2, 'scoreB': 1}]})
        keep = stored(A)
        r.ok(A.evaluate("DATA.matches[0].scoreA===2&&DATA.matches[0].played") and 'Saved' in st, 'valid result 2-1 applied', (res, st))
        for label, o in [('text score', {'matches': [{'no': 1, 'scoreA': 'x', 'scoreB': 1}]}),
                         ('string number score', {'matches': [{'no': 1, 'scoreA': '2', 'scoreB': 1}]}),
                         ('huge score with other edit', {'teams': [{'name': n1, 'manualPowerAdj': 8}], 'matches': [{'no': 1, 'scoreA': 1e9, 'scoreB': 1}]}),
                         ('knockout text score', {'knockout': [{'no': 73, 'scoreA': True, 'scoreB': 0}]}),
                         ('envelope bad score', {'app': 'fifa-wc-sim', 'schemaVersion': 1, 'data': {'matches': [{'no': 1, 'scoreA': -1, 'scoreB': 0}]}})]:
            res, st = apply(A, o)
            r.ok('invalid score' in res and 'Nothing was changed' in res and stored(A) == keep and A.evaluate("DATA.matches[0].scoreA===2&&DATA.matches[0].scoreB===1"),
                 'refused, result kept: ' + label, (res[:120], st))
        r.ok(team(A, n1, 'manualPowerAdj') != 8, 'refused patch applied no part')
        res, st = apply(A, {'matches': [{'no': 2, 'scoreA': None, 'scoreB': None}, {'no': 3, 'scoreA': 0, 'scoreB': 99}]})
        r.ok('Saved' in st and A.evaluate("DATA.matches[2].scoreB===99&&DATA.matches[0].scoreA===2"), 'null and 0-99 scores accepted', (res[:120], st))
        fp = os.path.join(os.environ.get('TEMP', '.'), 'wcw_badscore.json')
        with open(fp, 'w', encoding='utf-8') as fh:
            json.dump({'matches': [{'no': 1, 'scoreA': 'oops', 'scoreB': 1}]}, fh)
        keep = stored(A)
        A.set_input_files('#importDataFile', fp); A.wait_for_timeout(300)
        res = A.text_content('#dataResult')
        r.ok('invalid score' in res and stored(A) == keep and A.evaluate("DATA.matches[0].scoreA===2"), 'file import with invalid score refused', res[:120])
        os.remove(fp)
        hostile = '<img src=x onerror="window.__worldCupXss=1">'
        rendered = A.evaluate("""hostile=>{const run=simulate('xss-render');run.champion=hostile;run.final.teamA=hostile;renderResult(run);
          return {text:document.querySelector('#path').textContent,images:document.querySelectorAll('#path img').length,ran:!!window.__worldCupXss}}""", hostile)
        r.ok(hostile in rendered['text'] and rendered['images'] == 0 and not rendered['ran'], 'hostile champion stays text', rendered)
        r.ok(not errs, 'no page errors', errs)
        b.close()
    r.done()


if a.url:
    run(a.url)
else:
    with served(a.src, a.port, 'WorldCupWizard.html') as u:
        run(u)
