from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright

file = Path(__file__).resolve().parents[3] / 'site/guides/levellore-game-guides/index.html'
checks = []
def check(name, result):
    checks.append(bool(result))
    print('PASS' if result else 'FAIL', name)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width':390,'height':844})
    pg.set_default_timeout(4000)
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(file.as_uri())
    def wait(expr):
        for _ in range(80):
            if pg.evaluate(expr): return
            pg.wait_for_timeout(50)
        raise AssertionError(expr)
    q = pg.locator
    pg.click('#index-list a')
    pg.fill('#ll-query','heat')
    pg.click('#ll-next')
    check('find text', q('#ll-found').inner_text().startswith('1 of'))
    pg.click('#ll-prev')
    check('back wraps', ' of ' in q('#ll-found').inner_text())
    pg.fill('#ll-query','nonesuchxyz')
    pg.click('#ll-next')
    check('empty result', 'No match' in q('#ll-found').inner_text())
    pg.click('#ll-log summary')
    pg.fill('#ll-heat','7')
    pg.fill('#ll-note','<b>test</b>')
    pg.click('#ll-save')
    pg.reload()
    check('literal note', '<b>test</b>' in q('#ll-list').text_content())
    with pg.expect_download() as dl:
        q('#export-ticks').evaluate('e=>e.click()')
    data = json.loads(dl.value.path().read_bytes())
    check('backup', data['runs'][0]['heat']==7 and 'ticks' in data)
    pg.click('#ll-log summary')
    pg.click('#ll-remove')
    check('removed', 'No runs' in q('#ll-list').text_content())
    q('#import-file').set_input_files(dl.value.path())
    wait("document.querySelector('#ll-list').textContent.includes('test')")
    check('restore', q('#ll-list li').count()==1)

    def import_case(obj, status):
        q('#checklist-status').evaluate("e=>e.textContent=''")
        q('#import-file').set_input_files({'name':'ticks.json','mimeType':'application/json','buffer':json.dumps(obj).encode()})
        pg.wait_for_function("s=>document.querySelector('#checklist-status').textContent.startsWith(s)",arg=status)
    import_case({k:v for k,v in data.items() if k!='runs'}, 'Loaded ')
    check('older ticks file retains runs', q('#ll-list li').count()==1)
    import_case(dict(data,runs=[None]), 'Invalid run log')
    pg.reload()
    check('invalid runs leave saved log intact', '<b>test</b>' in q('#ll-list').text_content())

    check('phone width', pg.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    check('no uncaught errors', not errors)
    if errors: print(errors)
    b.close()
print(f'{sum(checks)}/{len(checks)} PASS')
sys.exit(0 if all(checks) else 1)
