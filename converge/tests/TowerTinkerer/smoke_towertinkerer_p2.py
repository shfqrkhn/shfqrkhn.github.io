from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright

file = Path(__file__).resolve().parents[3] / 'site/guides/towertinkerer-pc-workstation-guide/index.html'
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
    q('#cpu-qty').evaluate('el=>el.closest("details").open=true')
    before = q('#final-total-cost').inner_text()
    pg.fill('#cpu-qty-price','99.99')
    pg.fill('#quote-date','2026-12-16')
    check('recalculates', before != q('#final-total-cost').inner_text())
    check('dated list', '2026-12-16' in q('#quote-list').text_content())
    pg.emulate_media(media='print')
    check('print', q('#quote-list').is_visible() and '99.99' in q('#quote-list').text_content())
    pg.emulate_media(media='screen')
    pg.click('#quote-reset')
    check('reset', before==q('#final-total-cost').inner_text())

    check('phone width', pg.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    check('no uncaught errors', not errors)
    if errors: print(errors)
    b.close()
print(f'{sum(checks)}/{len(checks)} PASS')
sys.exit(0 if all(checks) else 1)
