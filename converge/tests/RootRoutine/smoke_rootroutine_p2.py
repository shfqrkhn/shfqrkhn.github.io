from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright

file = Path(__file__).resolve().parents[3] / 'site/guides/rootroutine-planting-calendar/index.html'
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
    pg.evaluate("document.querySelectorAll('details').forEach(e=>e.open=true)")
    check('no place',q('#cal-file').is_disabled())
    pg.select_option('#citySelector',index=1)
    pg.fill('#cal-year','2028')
    with pg.expect_download() as dl: pg.click('#cal-file')
    raw=dl.value.path().read_bytes()
    import datetime
    lines=raw.decode().split('\r\n')
    check('calendar envelope',lines[0]=='BEGIN:VCALENDAR' and lines[-2]=='END:VCALENDAR')
    dates=[datetime.date.fromisoformat(l.split(':')[1]) for l in lines if l.startswith('DTSTART;VALUE=DATE:')]
    check('one sowing per crop',len(dates)==q('#caltab-body tr').count() and all(d.year==2028 for d in dates))
    check('unique ids',len(set(l for l in lines if l.startswith('UID:')))==len(dates))
    check('line lengths',max(len(l.encode()) for l in lines)<=75)
    q('#sqCrop').select_option('bean')
    check('crop hint','deep' in q('#crop-hint').inner_text())

    check('phone width', pg.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    check('no uncaught errors', not errors)
    if errors: print(errors)
    b.close()
print(f'{sum(checks)}/{len(checks)} PASS')
sys.exit(0 if all(checks) else 1)
