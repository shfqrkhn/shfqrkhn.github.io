"""NoodleNudge two-tab and storage harness (Playwright, chromium, headless).

Run from the repo root:
  python converge/tests/NoodleNudge/test_noodlenudge.py                # copies the source page, serves it on --port
  python converge/tests/NoodleNudge/test_noodlenudge.py --url http://127.0.0.1:PORT/page.html   # a page you serve yourself
Options: --src PATH (source file), --port N (default 8833), --out DIR (scratch, default ./_nn_scratch)
The default copy has its CSP meta tag removed (copy only; the source is never changed).
"""
import argparse, os, re, subprocess, sys, time, json
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--url')
ap.add_argument('--src', default='sources/apps/APPS-LIFE-MusingMug-v1.8.1.html')
ap.add_argument('--port', type=int, default=8833)
ap.add_argument('--out', default='_nn_scratch')
a = ap.parse_args()

srv = None
if not a.url:
    os.makedirs(a.out, exist_ok=True)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from _serve import expand_source  # the builder's own vendor-marker expansion
    html = expand_source(a.src)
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

res = []
errors = []


def check(name, ok, info=''):
    res.append((name, bool(ok), info))
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(info)) if info else ''), flush=True)


JS_READY = "window.NoodleNudge && NoodleNudge.Journal && NoodleNudge.Journal.status() !== 'loading' && !!document.getElementById('app-root')"
PASS_ = 'correct horse battery'


def openp(ctx):
    p = ctx.new_page()
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.goto(URL)
    p.wait_for_function(JS_READY)
    p.wait_for_timeout(300)
    return p


def goj(p, **kw):
    p.evaluate("(k)=>NoodleNudge.App.navigate('journal',k)", dict(write=True, **kw))
    p.wait_for_selector('#jt')
    p.wait_for_timeout(200)


def fresh(b):
    ctx = b.new_context(bypass_csp=True)
    p = openp(ctx)
    p.evaluate("async()=>{for(const [k] of await NoodleNudge.DB.getAll('')) await NoodleNudge.DB.batch([],[k]);}")
    p.reload()
    p.wait_for_function(JS_READY)
    p.wait_for_timeout(300)
    return ctx, p


def status_text(p):
    return p.evaluate("()=>{const e=document.getElementById('jst');return e?e.textContent:null}")


def jsave(p, d, t, tags=''):
    return p.evaluate("([d,t,g])=>NoodleNudge.Journal.save({date:d,text:t,tags:g})", [d, t, tags])


def stored(p, key):
    return p.evaluate("(k)=>NoodleNudge.DB.get(k)", key)


def iso(dt):
    return dt.strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


def entry(i, text, updated, date='2026-05-01'):
    return {'id': i, 'date': date, 'text': text, 'tags': [], 'created': '2026-05-01T10:00:00.000Z', 'updated': updated}


def import_json(p, entries):
    txt = json.dumps({'app': 'noodle-nudge-journal', 'appVersion': '1.7.10', 'schemaVersion': 1,
                      'exportedAt': '2026-01-01T00:00:00.000Z', 'data': {'entries': entries}})
    return p.evaluate("async(t)=>{const l=NoodleNudge.Journal.parseImport(t);return await NoodleNudge.Journal.commitImport(l);}", txt)


with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)

    # 1 item 1: no note when nothing was deleted or carried
    ctx, A = fresh(b)
    B = openp(ctx)
    goj(A)
    A.fill('#jt', 'hello draft')
    A.wait_for_timeout(700)
    import_json(B, [entry('imp000001', 'imported', '2026-05-01T10:00:00.000Z')])
    A.wait_for_timeout(1200)
    check('item1 resync with no deletion keeps text', A.input_value('#jt') == 'hello draft', A.input_value('#jt'))
    st = status_text(A) or ''
    check('item1 no "typed text is kept" note when nothing deleted', 'typed text is kept' not in st.lower(), repr(st))
    ctx.close()

    # 2 item 1: note shown when the edited entry was deleted elsewhere
    ctx, A = fresh(b)
    e = jsave(A, '2026-05-02', 'first text')
    B = openp(ctx)
    goj(A, editId=e['id'])
    A.fill('#jt', 'first text plus my edit')
    A.wait_for_timeout(700)
    B.evaluate("(id)=>NoodleNudge.Journal.remove(id,false)", e['id'])
    A.wait_for_timeout(1500)
    st = status_text(A) or ''
    check('item1 gone entry shows the kept note', 'deleted in another tab' in st and 'typed text is kept' in st, repr(st))
    check('item1 gone entry keeps the text in the new-entry box', 'my edit' in A.input_value('#jt'), A.input_value('#jt'))
    ctx.close()

    # 3 item 2: "No passphrase" note refreshes when another tab turns encryption on; typed text survives unlock
    ctx, A = fresh(b)
    B = openp(ctx)
    goj(A)
    A.fill('#jt', 'typed before encryption')
    A.wait_for_timeout(700)
    check('item2 note shown before', A.query_selector('#nn-jlocknote') is not None)
    B.evaluate("(p)=>NoodleNudge.Journal.enable(p)", PASS_)
    A.wait_for_timeout(1500)
    check('item2 note gone and lock form shown without reload', A.query_selector('#nn-jlocknote') is None and A.query_selector('#jpass') is not None)
    A.fill('#jpass', PASS_)
    A.press('#jpass', 'Enter')
    A.wait_for_selector('#jt')
    A.wait_for_timeout(500)
    check('item2 typed text restored after unlock', 'typed before encryption' in A.input_value('#jt'), A.input_value('#jt'))
    B.evaluate("(p)=>NoodleNudge.Journal.disable(p)", PASS_)
    A.wait_for_timeout(1500)
    check('item2 note back after encryption turned off elsewhere', A.query_selector('#nn-jlocknote') is not None and A.query_selector('#jt') is not None)
    check('item2 text still in box after turn-off', 'typed before encryption' in A.input_value('#jt'), A.input_value('#jt'))
    ctx.close()

    # 4 item 3a: two tabs, same draft row
    ctx, A = fresh(b)
    B = openp(ctx)
    goj(A)
    goj(B)
    A.fill('#jt', 'alpha from A')
    A.wait_for_timeout(800)
    B.fill('#jt', 'beta from B')
    B.wait_for_timeout(1200)
    d = stored(A, 'j:d:new')
    bt = B.input_value('#jt')
    check('item3a B box has both texts', 'alpha from A' in bt and 'beta from B' in bt, repr(bt))
    check('item3a stored draft has both texts', d and 'alpha from A' in d['text'] and 'beta from B' in d['text'], repr(d and d['text']))
    A.press('#jt', 'End')
    A.keyboard.type(' more')
    A.wait_for_timeout(1200)
    at = A.input_value('#jt')
    d = stored(A, 'j:d:new')
    check('item3a A continues without duplicating', at.count('alpha from A') == 1 and 'beta from B' in at and at.endswith('more'), repr(at))
    check('item3a stored draft keeps both after A continues', d and 'beta from B' in d['text'] and 'alpha from A' in d['text'], repr(d and d['text']))
    ctx.close()

    # single tab normal use, reload keeps draft
    ctx, A = fresh(b)
    goj(A)
    A.fill('#jt', 'solo text')
    A.wait_for_timeout(700)
    A.keyboard.type(' two')
    A.wait_for_timeout(700)
    check('item3a single tab unchanged', stored(A, 'j:d:new')['text'] == 'solo text two' and A.input_value('#jt') == 'solo text two')
    A.reload()
    A.wait_for_function(JS_READY)
    goj(A)
    check('reload keeps draft', A.input_value('#jt') == 'solo text two', A.input_value('#jt'))
    ctx.close()

    # clearing text in this tab does not delete another tab's different draft
    ctx, A = fresh(b)
    B = openp(ctx)
    goj(A)
    goj(B)
    B.fill('#jt', 'B wrote this')
    B.wait_for_timeout(800)
    A.fill('#jt', 'x')
    A.wait_for_timeout(100)
    A.fill('#jt', '')
    A.wait_for_timeout(1000)
    dd = stored(A, 'j:d:new') or {}
    check('item3a empty box in A does not erase B draft', 'B wrote this' in dd.get('text', '') and 'B wrote this' in A.input_value('#jt'), repr(dd))
    ctx.close()

    # 5 item 3b: stale import must not replace a newer edit made in another tab
    ctx, A = fresh(b)
    e = jsave(A, '2026-05-03', 'original')
    B = openp(ctx)
    B.evaluate("([id])=>NoodleNudge.Journal.save({id,date:'2026-05-03',text:'edited in B',tags:''})", [e['id']])
    a_upd = datetime.strptime(e['updated'], '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=timezone.utc) + timedelta(milliseconds=1)
    r = import_json(A, [entry(e['id'], 'stale import text', iso(a_upd), '2026-05-03')])
    row = stored(A, 'j:e:' + e['id'])
    check('item3b stale import does not overwrite a newer edit', row and row['text'] == 'edited in B' and r['kept'] == 1, (row and row['text'], r))
    r = import_json(A, [entry(e['id'], 'really newer', '2099-01-01T00:00:00.000Z', '2026-05-03'), entry('newid00001', 'brand new', '2026-05-04T00:00:00.000Z', '2026-05-04')])
    check('item3b a genuinely newer import still applies', stored(A, 'j:e:' + e['id'])['text'] == 'really newer' and stored(A, 'j:e:newid00001') and r['updated'] == 1 and r['added'] == 1, r)
    r2 = import_json(A, [entry('newid00001', 'brand new', '2026-05-04T00:00:00.000Z', '2026-05-04')])
    check('import twice is idempotent', r2['kept'] == 1 and r2['added'] == 0 and len(A.evaluate("()=>NoodleNudge.DB.getAll('j:e:')")) == 2, r2)
    ctx.close()

    # 6 regression: delWithCarry / remove(id, own)
    ctx, A = fresh(b)
    e = jsave(A, '2026-05-05', 'to be deleted')
    B = openp(ctx)
    goj(A, editId=e['id'])
    A.fill('#jt', 'unsaved edit in A')
    A.wait_for_timeout(800)
    B.evaluate("(id)=>NoodleNudge.Journal.remove(id,false)", e['id'])
    d = stored(B, 'j:d:new')
    check('regress remove(id,false) carries the other tab draft into new draft', d and 'unsaved edit in A' in d['text'], repr(d and d['text']))
    check('regress deleted entry row and edit draft gone', stored(B, 'j:e:' + e['id']) is None and stored(B, 'j:d:' + e['id']) is None)
    ctx.close()
    ctx, A = fresh(b)
    e = jsave(A, '2026-05-05', 'own delete')
    goj(A, editId=e['id'])
    A.fill('#jt', 'own typed')
    A.wait_for_timeout(800)
    A.evaluate("(id)=>NoodleNudge.Journal.remove(id,true)", e['id'])
    check('regress remove(id,true) discards own draft', stored(A, 'j:d:new') is None and stored(A, 'j:d:' + e['id']) is None)
    ctx.close()

    # 7 encrypted store: draft conflict still merges, nothing written plain
    ctx, A = fresh(b)
    A.evaluate("(p)=>NoodleNudge.Journal.enable(p)", PASS_)
    B = openp(ctx)
    B.evaluate("()=>NoodleNudge.App.navigate('journal',{})")
    B.wait_for_selector('#jpass')
    B.fill('#jpass', PASS_)
    B.press('#jpass', 'Enter')
    B.wait_for_function("()=>NoodleNudge.Journal.status()==='open'")
    goj(A)
    goj(B)
    A.fill('#jt', 'enc alpha')
    A.wait_for_timeout(800)
    B.fill('#jt', 'enc beta')
    B.wait_for_timeout(1200)
    raw = stored(A, 'j:d:new')
    check('encrypted draft conflict merges', 'enc alpha' in B.input_value('#jt') and 'enc beta' in B.input_value('#jt'), repr(B.input_value('#jt')))
    check('encrypted draft stays sealed', raw and raw.get('enc') == 1 and 'text' not in raw)
    ctx.close()

    # 8 failed write keeps old value and shows an honest message
    ctx, A = fresh(b)
    goj(A)
    A.fill('#jt', 'kept text')
    A.wait_for_timeout(800)
    A.evaluate("()=>{window.__orig=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(){throw new DOMException('full','QuotaExceededError')}}")
    A.keyboard.type(' more')
    A.wait_for_timeout(1000)
    st = status_text(A) or ''
    A.evaluate("()=>{IDBObjectStore.prototype.put=window.__orig}")
    d = stored(A, 'j:d:new')
    check('failed write says the draft was not saved', 'could not be saved' in st, repr(st))
    check('failed write keeps old stored draft', d and d['text'] == 'kept text', repr(d and d['text']))
    ctx.close()

    # 9 assessment backup import validation
    ctx, A = fresh(b)
    A.evaluate("()=>{window.__t=[];NoodleNudge.UI.showToast=(m,k)=>window.__t.push(m)}")

    def imp(obj):
        A.evaluate("()=>{window.__t.length=0}")
        A.evaluate("async(txt)=>{const f=new File([txt],'b.json',{type:'application/json'});NoodleNudge.SettingsManager.importData({target:{files:[f],value:'x'}});await new Promise(r=>setTimeout(r,500));}", json.dumps(obj))
        return A.evaluate("()=>window.__t.slice()")

    def env(d):
        return {'app': 'noodle-nudge', 'appVersion': '1.7.10', 'schemaVersion': 1, 'exportedAt': '2026-01-01T00:00:00.000Z', 'data': d}

    good = {'userAnswers': {}, 'userResults': {}, 'appConfig': {'version': '1.7.10', 'lastVisit': ''}}
    bad = [('settings string', dict(good, settings='x')),
           ('answers entry not object', dict(good, userAnswers={'q1': 5})),
           ('history not array', dict(good, userHistory={'q1': 'x'})),
           ('history entry not object', dict(good, userHistory={'q1': [1]})),
           ('unknown key', dict(good, evil=1)),
           ('viewDate wrong type', dict(good, viewDate=5))]
    for nm, d in bad:
        t = imp(env(d))
        check('import rejects ' + nm, any('Import failed' in m for m in t), t)
    t = imp(env(dict(good, userAnswers={'q1': {'answers': {}, 'timestamp': '2026-01-01T00:00:00.000Z'}},
                     userHistory={'q1': [{'timestamp': '2026-01-01T00:00:00.000Z'}]})))
    check('import accepts a valid backup', any('Data imported' in m for m in t), t)
    ctx.close()

    # 10 regression: plain error copy (no raw "boomidb" or DOMException text)
    src_html = open(a.src, newline='', encoding='utf-8').read()
    check('source contains no raw boomidb text', 'boomidb' not in src_html.lower())
    ctx, A = fresh(b)
    goj(A)
    A.fill('#jt', 'entry that fails to store')
    A.evaluate("()=>{window.__orig=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(){throw new Error('boomidb')}}")
    A.click('form.nn-jform button[type="submit"]')
    A.wait_for_timeout(500)
    err_txt = A.text_content('#jerr') or ''
    check('journal submit hides raw boomidb error', 'Not saved:' in err_txt and 'boomidb' not in err_txt.lower(), repr(err_txt))
    A.evaluate("()=>{IDBObjectStore.prototype.put=function(){throw new DOMException('Internal boomidb failure.','UnknownError')}}")
    A.click('form.nn-jform button[type="submit"]')
    A.wait_for_timeout(500)
    err_dom = A.text_content('#jerr') or ''
    check('journal submit hides DOMException sentence text', 'Not saved:' in err_dom and 'boomidb' not in err_dom.lower(), repr(err_dom))
    A.evaluate("()=>{IDBObjectStore.prototype.put=window.__orig}")
    A.evaluate("()=>{window.__t=[];NoodleNudge.UI.showToast=(m,k)=>window.__t.push(m);window.__origRep=NoodleNudge.State.replaceAll;NoodleNudge.State.replaceAll=async()=>{throw new Error('boomidb')}}")
    A.evaluate("async(txt)=>{const f=new File([txt],'b.json',{type:'application/json'});NoodleNudge.SettingsManager.importData({target:{files:[f],value:'x'}});await new Promise(r=>setTimeout(r,500));}", json.dumps(env(good)))
    imp_toasts = A.evaluate("()=>{NoodleNudge.State.replaceAll=window.__origRep;return window.__t.slice()}")
    check('backup import hides raw boomidb error', any('Import failed:' in m for m in imp_toasts) and all('boomidb' not in m.lower() for m in imp_toasts), imp_toasts)
    ctx.close()

    # 11 regression: reject __proto__, constructor, prototype IDs and tags
    ctx, A = fresh(b)
    for bad_id in ('__proto__', 'constructor', 'prototype'):
        txt = json.dumps({'app': 'noodle-nudge-journal', 'appVersion': '1.7.10', 'schemaVersion': 1,
                          'exportedAt': '2026-01-01T00:00:00.000Z',
                          'data': {'entries': [entry(bad_id, 'bad id entry', '2026-05-01T10:00:00.000Z')]}})
        err_m = A.evaluate("(t)=>{try{NoodleNudge.Journal.parseImport(t);return '';}catch(e){return String(e&&e.message||e);}}", txt)
        check('parseImport rejects ' + bad_id + ' id', 'id field is not valid' in err_m, repr(err_m))
        save_err = A.evaluate("async(id)=>{try{await NoodleNudge.Journal.save({id,date:'2026-05-06',text:'proto',tags:''});return '';}catch(e){return String(e&&e.message||e);}}", bad_id)
        check('journal save rejects ' + bad_id + ' id', bool(save_err), repr(save_err))
    clean_tags = A.evaluate("()=>NoodleNudge.Journal.normTags('__proto__, constructor, prototype, safe tag')")
    check('normTags drops reserved prototype keys', clean_tags == ['safe tag'], repr(clean_tags))
    A.evaluate("()=>{window.__t=[];NoodleNudge.UI.showToast=(m,k)=>window.__t.push(m)}")
    bad_res = dict(good, userResults={'q1': {'assessmentId': '__proto__', 'assessmentTitle': 'T', 'scores': [], 'timestamp': '2026-01-01T00:00:00.000Z'}})
    A.evaluate("async(txt)=>{const f=new File([txt],'b.json',{type:'application/json'});NoodleNudge.SettingsManager.importData({target:{files:[f],value:'x'}});await new Promise(r=>setTimeout(r,500));}", json.dumps(env(bad_res)))
    res_toasts = A.evaluate("()=>window.__t.slice()")
    check('backup import rejects __proto__ assessmentId', any('Import failed' in m for m in res_toasts), res_toasts)
    ctx.close()

    # 12 regression: exactly one h1 per page across all views and journal tabs
    ctx, A = fresh(b)
    views = [
        ('dashboard', 'dashboard', {}),
        ('assessments', 'assessments', {}),
        ('assessment', 'assessment', {'id': 'core_profile_v1.0.0'}),
        ('results', 'results', {'id': 'core_profile_v1.0.0'}),
        ('journal-write', 'journal', {'write': True}),
        ('settings', 'settings', {}),
        ('licences', 'licences', {}),
    ]
    for label, route, params in views:
        A.evaluate("([r,p])=>NoodleNudge.App.navigate(r,p)", [route, params])
        A.wait_for_timeout(150)
        h1_n = A.evaluate("""()=>document.querySelectorAll('h1,[role=heading][aria-level="1"]').length""")
        check('exactly one h1 on ' + label, h1_n == 1, h1_n)
    A.evaluate("()=>NoodleNudge.App.navigate('journal',{})")
    A.wait_for_timeout(200)
    for tab_label in ('Entries', 'Calendar', 'Backup and encryption'):
        A.locator('.nn-kinds button', has_text=tab_label).click()
        A.wait_for_timeout(150)
        h1_n = A.evaluate("""()=>document.querySelectorAll('h1,[role=heading][aria-level="1"]').length""")
        check('exactly one h1 on journal ' + tab_label, h1_n == 1, h1_n)
    ctx.close()

    # 13 regression: tags split on commas (not spaces), preserving multi-word tags
    ctx, A = fresh(b)
    parsed_tags = A.evaluate("()=>NoodleNudge.Journal.normTags('morning walk, deep work, self-care')")
    check('normTags preserves multi-word comma-separated tags', parsed_tags == ['morning walk', 'deep work', 'self-care'], repr(parsed_tags))
    goj(A)
    A.fill('#jt', 'multi word tag entry')
    A.fill('#jg', 'morning walk, deep work')
    A.click('form.nn-jform button[type="submit"]')
    A.wait_for_timeout(500)
    st_tags = status_text(A) or ''
    check('UI tag save accepts multi-word tags without warning', 'Entry saved' in st_tags and 'Left out' not in st_tags, repr(st_tags))
    saved_rows = A.evaluate("()=>NoodleNudge.DB.getAll('j:e:')")
    saved_tags = saved_rows[0][1]['tags'] if saved_rows else None
    check('stored entry keeps multi-word tags', saved_tags == ['morning walk', 'deep work'], repr(saved_tags))
    md_roundtrip = A.evaluate("()=>{const f=NoodleNudge.Journal.exportAs('md');return NoodleNudge.Journal.parseText(f.text,'md')[0].tags;}")
    check('markdown export/import preserves multi-word tags', md_roundtrip == ['morning walk', 'deep work'], repr(md_roundtrip))
    json_roundtrip = A.evaluate("()=>{const f=NoodleNudge.Journal.exportAs('json');return NoodleNudge.Journal.parseImport(f.text)[0].tags;}")
    check('json export/import preserves multi-word tags', json_roundtrip == ['morning walk', 'deep work'], repr(json_roundtrip))
    # an export over the old 25 MB cap (300 entries of 100,000 characters) imports back; the limits cover every export kind
    big = A.evaluate("""()=>{const J=NoodleNudge.Journal,t='x'.repeat(100000),es=[];for(let i=0;i<300;i++)es.push({id:'big'+String(i).padStart(6,'0'),date:'2026-05-01',text:t,tags:[],created:'2026-05-01T10:00:00.000Z',updated:'2026-05-01T10:00:00.000Z'});
        const txt=JSON.stringify({app:'noodle-nudge-journal',appVersion:'1.8.1',schemaVersion:1,exportedAt:'2026-01-01T00:00:00.000Z',data:{entries:es}});
        let n=-1;try{n=J.parseImport(txt).length}catch(e){n=String(e.message)}
        return {len:txt.length,n,json:J.importLimit({name:'a.json',text:'{}'}),md:J.importLimit({name:'a.md',text:''}),enc:J.importLimit({name:'a.json',text:'{\"app\":\"noodle-nudge-journal-encrypted\"}'})};}""")
    check('a 30 MB journal export imports back', big['len'] > 25 * 1024 * 1024 and big['n'] == 300, big)
    check('import limits: 64 MB JSON and text, encrypted allows base64 growth', big['json'] == big['md'] == 64 * 1048576 and big['enc'] >= big['json'] * 4 // 3, big)
    # the same 30 MB file through the real file picker reaches the preview (the picker had its own 25 MB check)
    import tempfile as _tf, os as _os
    _d = _tf.mkdtemp(prefix='mm-journal-'); _big = _os.path.join(_d, 'journal-30mb.json')
    with open(_big, 'w', encoding='utf-8') as _fh:
        json.dump({'app': 'noodle-nudge-journal', 'appVersion': '1.8.1', 'schemaVersion': 1, 'exportedAt': '2026-01-01T00:00:00.000Z',
                   'data': {'entries': [entry('pick%06d' % k, 'y' * 100000, '2026-05-01T10:00:00.000Z') for k in range(300)]}}, _fh)
    A.evaluate("()=>NoodleNudge.App.navigate('journal',{tab:'data'})")
    A.wait_for_selector('#jimp', state='attached')
    A.set_input_files('#jimp', _big)
    try:
        A.wait_for_selector('#jprevbox', timeout=30000); _pv = True
    except Exception:
        _pv = False
    check('a 30 MB journal file picked in the UI reaches the preview', _pv and _os.path.getsize(_big) > 25 * 1024 * 1024, A.evaluate("()=>(document.getElementById('jimsg')||{}).textContent"))
    ctx.close()
    b.close()

check('no uncaught page errors', not errors, errors[:3])
if srv:
    srv.terminate()
fails = [r for r in res if not r[1]]
print('\n%d checks, %d failed' % (len(res), len(fails)))
sys.exit(1 if fails else 0)
