from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright

file = Path(__file__).resolve().parents[3] / 'site/references/batterybingo-pc-games/index.html'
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
    q = pg.locator
    pg.wait_for_selector('#store',state='attached',timeout=10000)
    check('choices', set(q('#store option').all_text_contents()) >= {'Steam','GOG','Epic'})
    pg.click('#clear')
    pg.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
    q('#store').select_option('GOG')
    pg.wait_for_timeout(300)
    check('tagged result', q('#results .store-tag').count()>0)
    check('GOG filter', all('GOG' in t for t in q('#results .store-tag').all_text_contents()))
    q('#store').select_option('all')
    check('all', q('#results .store-tag').count()>1)

    block = "id => document.getElementById(id).textContent.trim()"
    check('page ships one copy of the game data', pg.evaluate(block, 'directory-backup') == '' and pg.evaluate(block, 'directory-data') != '')
    check('no damaged-snapshot note', 'recovery snapshot was damaged' not in pg.inner_text('body'))
    with pg.expect_download() as saved:
        pg.evaluate("document.getElementById('save-html').click()")
    text = Path(saved.value.path()).read_text(encoding='utf-8')
    body = text.split('id="directory-backup"', 1)[1].split('>', 1)[1].split('</script>', 1)[0]
    check('saved copy carries a recovery snapshot', len(body.strip()) > 1000)
    check('phone width', pg.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    check('no uncaught errors', not errors)
    if errors: print(errors)
    b.close()
print(f'{sum(checks)}/{len(checks)} PASS')
sys.exit(0 if all(checks) else 1)
