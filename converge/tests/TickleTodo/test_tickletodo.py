"""TickleTodo two-tab and storage harness (Playwright, chromium, headless).

Run from the repo root:
  python converge/tests/TickleTodo/test_tickletodo.py                       # copies the source page, serves it on --port
  python converge/tests/TickleTodo/test_tickletodo.py --url http://127.0.0.1:PORT/page.html   # a page you serve yourself
Options: --src PATH (source file), --port N (default 8832), --out DIR (scratch, default ./_tt_scratch)
The default copy has its CSP meta tag removed (copy only; the source is never changed).
"""
import argparse, os, re, subprocess, sys, time, json
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--url')
ap.add_argument('--src', default='sources/apps/APPS-LIFE-TickleTodo-v1.5.0.html')
ap.add_argument('--port', type=int, default=8832)
ap.add_argument('--out', default='_tt_scratch')
a = ap.parse_args()

srv = None
if not a.url:
    os.makedirs(a.out, exist_ok=True)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from _serve import expand_source
    html = expand_source(a.src)  # shared kit CSS and engines expanded, as the build does
    html = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', html)
    open(os.path.join(a.out, 'page.html'), 'w', newline='', encoding='utf-8').write(html)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a.port), '--bind', '127.0.0.1'],
                           cwd=a.out, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import atexit
    atexit.register(srv.terminate)  # stop the server even if a check crashes, so no stray server keeps the port
    time.sleep(1.2)
    URL = 'http://127.0.0.1:%d/page.html' % a.port
else:
    URL = a.url

KEY = 'Done-Depot_v1_base'
res, errors = [], []


def check(name, ok, info=''):
    res.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(info)[:160]) if info else ''), flush=True)


def openp(ctx):
    p = ctx.new_page()
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.goto(URL)
    p.wait_for_selector('#quickInput')
    p.wait_for_timeout(300)
    return p


def stored(p):
    raw = p.evaluate("(k)=>localStorage.getItem(k)", KEY)
    return json.loads(raw) if raw else None


def texts(p):
    s = stored(p)
    return [i['text'] for i in (s['items'] if s else [])]


def add(p, text):
    p.fill('#quickInput', text)
    p.press('#quickInput', 'Enter')
    p.wait_for_timeout(250)


def row(p, text):
    return p.locator('.task', has_text=text).first


def edit(p, old, new):
    row(p, old).locator('.edit-btn').click()
    p.fill('#itemText', new)
    p.evaluate("document.getElementById('itemForm').requestSubmit()")
    p.wait_for_timeout(300)


def delete(p, text):
    row(p, text).locator('.delete-btn').click()
    p.wait_for_timeout(300)


def foot(p):
    return p.evaluate("(document.querySelector('.footbar')||{}).textContent||''")


def do_import(p, payload):
    data = payload if isinstance(payload, (str, bytes)) else json.dumps(payload)
    if isinstance(data, str):
        data = data.encode()
    p.set_input_files('#importFile', files=[{'name': 'in.json', 'mimeType': 'application/json', 'buffer': data}])
    p.wait_for_timeout(500)
    if p.locator('#confirmReplaceBtn').is_visible():
        p.click('#confirmReplaceBtn')
    p.wait_for_timeout(500)


def seed(p, obj):
    p.evaluate("([k,v])=>localStorage.setItem(k,v)", [KEY, obj if isinstance(obj, str) else json.dumps(obj)])


def task(i, text, **kw):
    d = {'id': i, 'text': text, 'status': 'pending', 'subItems': []}
    d.update(kw)
    return d


with sync_playwright() as pw:
    br = pw.chromium.launch(headless=True)

    def fresh():
        return br.new_context()

    # 1 single tab normal use + reload keeps data
    ctx = fresh(); A = openp(ctx)
    add(A, 'alpha'); add(A, 'beta')
    check('1 single tab adds two', texts(A) == ['alpha', 'beta'], texts(A))
    edit(A, 'alpha', 'alpha2')
    check('1 single tab edit', sorted(texts(A)) == ['alpha2', 'beta'], texts(A))
    A.reload(); A.wait_for_selector('#quickInput')
    check('1 reload keeps data', sorted(texts(A)) == ['alpha2', 'beta'] and row(A, 'alpha2').count() == 1)
    ids1 = [i['id'] for i in stored(A)['items']]
    add(A, 'gamma'); add(A, 'gamma2')
    ids2 = [i['id'] for i in stored(A)['items']]
    check('1 idempotent: no duplicate ids after repeated saves', len(ids2) == len(set(ids2)) == 4, ids2)
    ctx.close()

    # 2 two tabs adding different tasks
    ctx = fresh(); A = openp(ctx); B = openp(ctx)
    add(A, 'from-A'); add(B, 'from-B')
    check('2 both adds kept in storage', sorted(texts(B)) == ['from-A', 'from-B'], texts(B))
    A.wait_for_timeout(400)
    check('2 tab A shows B task after storage event', row(A, 'from-B').count() == 1)
    add(A, 'A2')
    check('2 third add keeps all', sorted(texts(A)) == ['A2', 'from-A', 'from-B'], texts(A))
    ctx.close()

    # 3 two tabs editing the same task, this tab wins; others kept
    ctx = fresh(); A = openp(ctx)
    add(A, 'shared'); add(A, 'other')
    B = openp(ctx)
    edit(A, 'shared', 'shared-by-A')
    edit(B, 'shared', 'shared-by-B')
    t = texts(B)
    check('3 same record: last saver (this tab) wins, other kept', 'shared-by-B' in t and 'other' in t and len(t) == 2, t)
    ctx.close()

    # 4 delete in A, stale edit in B (chosen: stays deleted, honest note)
    ctx = fresh(); A = openp(ctx)
    add(A, 'victim'); add(A, 'keeper')
    B = openp(ctx)
    delete(A, 'victim')
    A.wait_for_timeout(300)
    # B did not get the storage event processed? force stale state by editing quickly
    try:
        edit(B, 'victim', 'victim-edited')
    except Exception as e:
        pass
    t = texts(B)
    check('4 deleted task is not silently resurrected', 'victim-edited' not in t and 'victim' not in t and 'keeper' in t, t)
    ctx.close()

    # 5 empty storage in the other tab (cleared) then add
    ctx = fresh(); A = openp(ctx)
    add(A, 'one')
    B = openp(ctx)
    B.evaluate("(k)=>localStorage.removeItem(k)", KEY)
    add(A, 'two')
    t = texts(A)
    check('5 empty storage in other tab: this tab data written back', 'one' in t and 'two' in t, t)
    ctx.close()

    # 6 corrupt storage: backed up, not lost
    ctx = fresh(); A = ctx.new_page()
    A.on('pageerror', lambda e: errors.append(str(e)))
    A.goto(URL); A.wait_for_selector('#quickInput')
    seed(A, '{not json at all')
    A.reload(); A.wait_for_selector('#quickInput')
    add(A, 'after-corrupt')
    keys = A.evaluate("Object.keys(localStorage).filter(k=>k.indexOf('" + KEY + "_backup_')===0)")
    bk = A.evaluate("(k)=>localStorage.getItem(k)", keys[0]) if keys else None
    check('6 corrupt value backed up before overwrite', bool(keys) and bk == '{not json at all', keys)
    check('6 new task saved after corrupt', 'after-corrupt' in texts(A))
    ctx.close()

    # 7 newer schema: backed up
    ctx = fresh(); A = ctx.new_page()
    A.on('pageerror', lambda e: errors.append(str(e)))
    A.goto(URL); A.wait_for_selector('#quickInput')
    newer = {'checklistName': 'X', 'items': [task('n1', 'future task')], 'schemaVersion': 999, 'orderMode': 'manual'}
    seed(A, newer)
    A.reload(); A.wait_for_selector('#quickInput')
    add(A, 'after-newer')
    keys = A.evaluate("Object.keys(localStorage).filter(k=>k.indexOf('" + KEY + "_backup_')===0)")
    bk = A.evaluate("(k)=>localStorage.getItem(k)", keys[0]) if keys else ''
    check('7 newer schema backed up', bool(keys) and 'future task' in (bk or ''), keys)
    ctx.close()

    # 8 failed write: honest message, old value stays
    ctx = fresh(); A = openp(ctx)
    add(A, 'safe')
    before = A.evaluate("(k)=>localStorage.getItem(k)", KEY)
    A.evaluate("""()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(){const e=new Error('q');e.name='QuotaExceededError';throw e;};window.__o=o;}""")
    add(A, 'will-fail')
    msg = foot(A)
    after = A.evaluate("(k)=>localStorage.getItem(k)", KEY)
    check('8 failed write shows Not saved', 'Not saved' in msg, msg[:120])
    check('8 failed write keeps old stored value', before == after)
    cls = A.evaluate("document.querySelector('.footbar').className")
    check('8 failed write bar is the danger style and stays (no auto hide)', 'danger' in cls, cls)
    A.evaluate("()=>{Storage.prototype.setItem=window.__o;}")
    ctx.close()

    # 9 import and reset paths
    ctx = fresh(); A = openp(ctx)
    add(A, 'pre')
    good = {'checklistName': 'Imp', 'items': [task('i1', 'imported one'), task('i1', 'dup id'), {'text': 'no id'}]}
    do_import(A, good)
    t = texts(A); ids = [i['id'] for i in stored(A)['items']]
    check('9 import replaces list, dup and missing ids fixed', sorted(t) == ['dup id', 'imported one', 'no id'] and len(set(ids)) == 3, (t, ids))
    check('9 import keeps a safety copy of the old list', A.evaluate("(k)=>!!localStorage.getItem(k)", 'Done-Depot_v1_safety_copy'))
    # import while other tab open
    B = openp(ctx)
    add(B, 'B-new')
    do_import(A, {'checklistName': 'Imp2', 'items': [task('z1', 'only-z')]})
    A.wait_for_timeout(300)
    t = texts(A)
    check('9 import in A while B open: A result is the import (B new task arrives as foreign add or is dropped, never corrupt)', 'only-z' in t, t)
    # reset
    A.click('#clearChecklistBtn'); A.click('#confirmClearBtn'); A.wait_for_timeout(400)
    check('9 clear all empties stored list', texts(A) == [], texts(A))
    ctx.close()

    # 10 import validation (b)
    ctx = fresh(); A = openp(ctx)
    add(A, 'keep-me')

    def refused(name, payload):
        do_import(A, payload)
        m = foot(A)
        check('10 ' + name + ' refused, list unchanged', 'refused' in m.lower() and texts(A) == ['keep-me'], (m[:100], texts(A)))

    refused('not json', '{{{')
    refused('wrong app', {'app': 'Other', 'schemaVersion': 1, 'data': {'items': []}})
    refused('newer schema', {'app': 'Done Depot', 'schemaVersion': 999, 'data': {'items': []}})
    refused('proto key', '{"items":[{"text":"x","__proto__":{"a":1}}]}')
    refused('task not an object', {'items': ['str']})
    refused('too long text', {'items': [task('l1', 'x' * 1000001)]})
    refused('too long notes', {'items': [task('l2', 'ok', notes='n' * 5000001)]})
    refused('orderMode wrong', {'items': [], 'checklistName': 'q', 'orderMode': 'zzz'})

    weird = {'checklistName': 'W', 'items': [task('w1', 'weird', dueDate='275760-09-13', priority='zz', status='bogus',
             completedTimestamp='x', focusSeconds=1e300, repeat='monthly', repeatDay=99, evil={'a': 1}, bigjunk='j' * 1000)]}
    do_import(A, weird)
    s = stored(A); it = s['items'][0] if s and s['items'] else {}
    check('10 odd values normalised (date, priority, status, focus, repeatDay)',
          it.get('dueDate') == '' and it.get('priority') == 'medium' and it.get('status') == 'pending' and
          (it.get('focusSeconds') is None or it['focusSeconds'] <= 3600000) and it.get('repeatDay') in (None,), it)
    check('10 unknown keys are not stored', 'evil' not in it and 'bigjunk' not in it, sorted(it.keys()))
    do_import(A, {'checklistName': 'C', 'items': [task('c1', 'done', status='completed', completedTimestamp='not a date')]})
    it = stored(A)['items'][0]
    check('10 bad completedTimestamp is not kept', it.get('completedTimestamp') in (None,), it.get('completedTimestamp'))
    ctx.close()

    # 11 storage event does not throw away typed text
    ctx = fresh(); A = openp(ctx); B = openp(ctx)
    A.fill('#quickInput', 'half typed')
    add(B, 'from-B2')
    A.wait_for_timeout(500)
    check('11 typed text kept in quick add on other-tab update', A.input_value('#quickInput') == 'half typed')
    ctx.close()

    # 12 restore from safety copy
    ctx = fresh(); A = openp(ctx)
    add(A, 'r1'); add(A, 'r2')
    do_import(A, {'checklistName': 'N', 'items': [task('q1', 'replaced')]})
    A.click('#restoreSafetyBtn') if A.locator('#restoreSafetyBtn').is_visible() else None
    A.wait_for_timeout(400)
    check('12 restore brings back the old list', sorted(texts(A)) == ['r1', 'r2'], texts(A))
    ctx.close()

    # 13 two identical repeating tasks each get their own next copy; re-completing one does not double spawn
    ctx = fresh(); A = openp(ctx)
    today = A.evaluate("(()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')})()")
    seed(A, {'checklistName': 'N', 'items': [task('w1', 'water', repeat='daily', dueDate=today),
                                              task('w2', 'water', repeat='daily', dueDate=today)]})
    A.reload(); A.wait_for_selector('#quickInput'); A.wait_for_timeout(300)
    A.click('[data-id="w1"] .item-checkbox'); A.wait_for_timeout(300)
    A.click('[data-id="w2"] .item-checkbox'); A.wait_for_timeout(300)
    open_w = [i for i in stored(A)['items'] if i['text'] == 'water' and i['status'] != 'completed']
    check('13 two identical repeating tasks spawn two next copies', len(open_w) == 2, [(i['id'], i.get('dueDate')) for i in open_w])
    A.click('[data-id="w1"] .item-checkbox'); A.wait_for_timeout(300)
    A.click('[data-id="w1"] .item-checkbox'); A.wait_for_timeout(300)
    open_w = [i for i in stored(A)['items'] if i['text'] == 'water' and i['status'] != 'completed' and i['id'] not in ('w1', 'w2')]
    check('13 re-completing a task does not spawn a second copy', len(open_w) == 2, [i['id'] for i in open_w])
    ctx.close()

    # 14 Export CSV then Import CSV keeps sub-tasks, status, assignee, critical, notes and the monthly day
    ctx = fresh(); A = openp(ctx)
    src = [task('p1', 'parent', section='Home', assignee='Sam', isCritical=True, notes='- bullet, with "quotes"\nline 2',
                status='not_applicable', subItems=[
                    task('c1', 'child', repeat='monthly', dueDate='2027-02-15', repeatDay=31, subItems=[task('g1', 'grandchild', priority='high')]),
                    task('c2', '=SUM(1)', notes="''=kept as typed")]),
           task('t2', 'top two', tags=['a', 'b'])]
    seed(A, {'checklistName': 'N', 'items': src})
    A.reload(); A.wait_for_selector('#quickInput'); A.wait_for_timeout(300)
    with A.expect_download() as dl:
        A.click('#exportCsvBtn')
    csv_bytes = open(dl.value.path(), 'rb').read()
    ctx.close()
    ctx = fresh(); B = openp(ctx)
    B.set_input_files('#csvFile', files=[{'name': 'out.csv', 'mimeType': 'text/csv', 'buffer': csv_bytes}])
    B.wait_for_timeout(400)
    B.click('#csvConfirmBtn'); B.wait_for_timeout(500)
    got = stored(B)['items']

    def shape(lst):
        return [(i['text'], i['status'], i.get('section', ''), i.get('assignee', ''), i.get('isCritical'), i.get('notes', ''),
                 i.get('repeat', ''), i.get('repeatDay'), i.get('priority'), i.get('tags', []), shape(i.get('subItems', []))) for i in lst]
    want = [('parent', 'not_applicable', 'Home', 'Sam', True, '- bullet, with "quotes"\nline 2', '', None, 'medium', [], [
                ('child', 'pending', '', '', False, '', 'monthly', 31, 'medium', [], [('grandchild', 'pending', '', '', False, '', '', None, 'high', [], [])]),
                ('=SUM(1)', 'pending', '', '', False, "''=kept as typed", '', None, 'medium', [], [])]),
            ('top two', 'pending', '', '', False, '', '', None, 'medium', ['a', 'b'], [])]
    check('14 CSV export then import keeps the tree and every field', shape(got) == want, shape(got))
    ctx.close()

    # 15 a JSON backup over the old 5 MB cap imports (the evidenced file was 5,243,052 bytes)
    ctx = fresh(); A = openp(ctx)
    seed(A, json.dumps({'checklistName': 'N', 'items': [task('b1', 'big one', notes='食' * 1747450)]}, ensure_ascii=False))
    A.reload(); A.wait_for_selector('#quickInput'); A.wait_for_timeout(300)
    with A.expect_download() as dl:
        A.click('#exportBtn')
    big = open(dl.value.path(), 'rb').read()
    ctx.close()
    ctx = fresh(); B = openp(ctx)
    do_import(B, big)
    items = (stored(B) or {}).get('items', [])
    check('15 a backup over 5 MB imports back', len(big) > 5 * 1024 * 1024 and [i['text'] for i in items] == ['big one'], (len(big), [i.get('text') for i in items]))
    ctx.close()

    # 16 Quick Add: each read token is a button that turns it back into title words; Add as typed reads nothing
    ctx = fresh(); A = openp(ctx)
    A.fill('#quickInput', 'Call mum friday #home')
    chips = A.locator('#quickChips .chip-btn')
    check('16a quick add shows a button per read token plus Add as typed', chips.count() == 3, chips.all_inner_texts())
    A.locator('#quickChips .chip-btn', has_text='friday').click()
    A.press('#quickInput', 'Enter'); A.wait_for_timeout(250)
    it = stored(A)['items'][-1]
    check('16b a token turned back stays in the title', (it['text'], it.get('tags'), it.get('dueDate') or '') == ('Call mum friday', ['home'], ''), it)
    A.fill('#quickInput', 'Pay rent every month !high')
    A.locator('#quickChips .chip-btn', has_text='Add as typed').click()
    A.press('#quickInput', 'Enter'); A.wait_for_timeout(250)
    it = stored(A)['items'][-1]
    check('16c Add as typed keeps the whole line', (it['text'], it.get('repeat') or '', it.get('priority')) == ('Pay rent every month !high', '', 'medium'), it)
    check('16d chips clear after adding', A.locator('#quickChips').is_hidden())
    ctx.close()

    # 17 repeating task: next copy date shown, skip once, edit this copy only
    import datetime as _dt
    d0 = _dt.date.today(); iso = lambda d: d.isoformat()
    ctx = fresh(); A = openp(ctx)
    seed(A, {'checklistName': 'N', 'items': [task('r1', 'water plants', repeat='weekly', dueDate=iso(d0))]})
    A.reload(); A.wait_for_selector('#quickInput'); A.wait_for_timeout(300)
    check('17a the row shows the next copy date', 'next copy' in row(A, 'water plants').inner_text(), row(A, 'water plants').inner_text())
    row(A, 'water plants').locator('.skip-btn').click(); A.wait_for_timeout(300)
    it = stored(A)['items'][0]
    check('17b skip once moves to the next date', (it['dueDate'], it['status']) == (iso(d0 + _dt.timedelta(7)), 'pending') and len(stored(A)['items']) == 1, it)
    row(A, 'water plants').locator('.edit-btn').click()
    check('17c the edit dialog offers this copy only', A.locator('#itemScopeWrap').is_visible())
    A.fill('#itemText', 'water plants twice'); A.check('#itemScopeOne')
    A.evaluate("document.getElementById('itemForm').requestSubmit()"); A.wait_for_timeout(300)
    it = stored(A)['items'][0]
    check('17d this copy only keeps the old details for the series', it['text'] == 'water plants twice' and (it.get('seriesTemplate') or {}).get('text') == 'water plants', it.get('seriesTemplate'))
    row(A, 'water plants twice').locator('.item-checkbox').click(); A.wait_for_timeout(400)
    items = stored(A)['items']
    nxt = [x for x in items if x['status'] == 'pending']
    check('17e the next copy takes the series details and schedule', len(nxt) == 1 and nxt[0]['text'] == 'water plants' and nxt[0]['dueDate'] == iso(d0 + _dt.timedelta(14)) and 'seriesTemplate' not in nxt[0], nxt)
    A.reload(); A.wait_for_selector('#quickInput'); A.wait_for_timeout(300)
    check('17f stored template survives a reload check', (stored(A)['items'][0].get('seriesTemplate') or {}).get('text') == 'water plants')
    ctx.close()

    br.close()

check('no uncaught page errors', not errors, errors[:3])
if srv:
    srv.terminate()
    try:
        srv.wait(5)
    except Exception:
        pass
bad = [r for r in res if not r[1]]
print('%d checks, %d failed' % (len(res), len(bad)))
sys.exit(1 if bad else 0)
