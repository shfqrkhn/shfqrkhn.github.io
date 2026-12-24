from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright

file = Path(__file__).resolve().parents[3] / 'site/apps/mellowmuffle-radio/index.html'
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
    pg.add_init_script("HTMLMediaElement.prototype.play=async function(){this.dispatchEvent(new Event('playing'))}")
    def station(route):
        data = []
        if 'byuuid' in route.request.url:
            data=[dict(stationuuid='12345678-1234-1234-1234-123456789abc',name='New',url_resolved='https://new.example/play')]
        route.fulfill(json=data,headers={'access-control-allow-origin':'*'})
    pg.route('https://**/*', station)
    pg.goto(file.as_uri()+'#library')
    def wait(expr):
        for _ in range(80):
            if pg.evaluate(expr): return
            pg.wait_for_timeout(50)
        raise AssertionError(expr)
    q = pg.locator
    wait('window.MellowMuffle && !!document.querySelector("#history-enable")')
    pg.evaluate("location.hash='library'")
    pg.wait_for_selector('#history-enable')
    check('no prior station',q('#resume-last').is_disabled())
    pg.evaluate('''async () => {
        const api=window.MellowMuffle, st=api.state(), uuid="12345678-1234-1234-1234-123456789abc";
        const item={id:'rb:'+uuid,uuid,name:'Test Jazz',url:'https://old.example/test',source:'Radio Browser'};
        st.favorites=[item]; st.rev++;
        await api.writeStore('state',st);
        await api.writeStore('recent',{items:[{...item,title:item.name,kind:'station'}]});
    }''')
    pg.reload()
    pg.click('#fav-list .repair')
    pg.wait_for_selector('#confirm-ok')
    check('preview', 'new.example' in q('#confirm-text').inner_text())
    pg.click('#confirm-ok')
    wait("MellowMuffle.state().favorites[0].url.includes('new.example')")
    check('name retained',pg.evaluate("MellowMuffle.state().favorites[0].name")=='Test Jazz')
    pg.click('#resume-last')
    wait("MellowMuffle.audio().src.includes('new.example')")
    check('resume updated address',True)
    pg.click('#history-clear')
    pg.click('#confirm-ok')
    wait('MellowMuffle.recent().items.length===0')
    pg.uncheck('#history-enable')
    pg.evaluate("document.querySelector('#audio').dispatchEvent(new Event('playing'))")
    check('disabled recording', pg.evaluate('MellowMuffle.recent().items.length===0'))
    pg.reload()
    wait("window.MellowMuffle && !document.querySelector('#history-enable').checked")
    check('setting persisted',q('#resume-last').is_disabled())
    pg.evaluate("location.hash='search'")
    pg.fill('#q-name','empty')
    pg.press('#q-name','Enter')
    wait("document.querySelector('#radio-state').textContent.includes('No stations match')")
    check('empty state',True)

    check('phone width', pg.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    pg.evaluate("async n => new Promise((res, rej) => { const r = indexedDB.open(n, 2); r.onsuccess = () => { r.result.close(); res(); }; r.onerror = () => rej(r.error); })", 'mellowmuffle'); pg.wait_for_timeout(300)
    check("another tab's upgrade asks for a reload", 'Reload this page' in q('#toast-text').text_content())
    check('no uncaught errors', not errors)
    if errors: print(errors)
    b.close()
print(f'{sum(checks)}/{len(checks)} PASS')
sys.exit(0 if all(checks) else 1)
