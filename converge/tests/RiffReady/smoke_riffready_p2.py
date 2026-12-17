"""RiffReady Phase 9. Exercise the bundled synth, score rendering and local data."""
import functools
import http.server
import io
import socketserver
import threading
import json
import wave
from playwright.sync_api import sync_playwright
from smoke_practice_controls import PAGE, SITE

KEY = 'omn.apps.riffready-music-practice.v1'


def main():
    results, errors = [], []

    def check(name, cond):
        results.append(bool(cond))
        print(('PASS ' if cond else 'FAIL ') + name)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    with socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(SITE))) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            pg = browser.new_page(viewport={'width': 390, 'height': 820})
            pg.on('pageerror', lambda error: errors.append(str(error)))
            pg.set_default_timeout(10000)
            def wait(expr, timeout=10000):
                for _ in range(timeout // 50):
                    if pg.evaluate(expr):
                        return
                    pg.wait_for_timeout(50)
                raise AssertionError((expr, errors, pg.inner_text('#status'), pg.inner_text('#save-note'), pg.inner_text('#playing'), pg.inner_text('#back-note'), pg.inner_text('#speed-value')))

            pg.goto(f'http://127.0.0.1:{server.server_address[1]}/{PAGE}')
            pg.evaluate('key => localStorage.setItem(key, JSON.stringify({schemaVersion:1, scores:[null], log:[{}], cards:[false]}))', KEY)
            pg.reload()
            wait('window.RiffReady && RiffReady.practiceState().bars === 3')
            for control in ['trainer','transpose','notation','backing','neck','scale','tuning','meter','library','reviews']:
                check(control, pg.locator('#' + control).count() == 1)

            def change(selector, value):
                pg.fill(selector, value)
                pg.dispatch_event(selector, 'change')

            def fits():
                return pg.evaluate('document.documentElement.scrollWidth <= innerWidth')

            check('score in first phone viewport', pg.locator('#score').bounding_box()['y'] < 820)
            pg.click('#view-options summary')
            renders = set()
            for mode in ['standard','tab','slash','numbered','both']:
                pg.select_option('#notation', mode)
                pg.locator('#score').scroll_into_view_if_needed()
                pg.locator('#score svg').first.wait_for()
                svg = pg.locator('#score svg').first.inner_html()
                check(mode + ' rendered', svg and svg not in renders)
                renders.add(svg)
            pg.select_option('#layout', 'page')
            change('#transpose', '2')
            change('.mix-shift', '-1')
            check('pitch changes combine', ' +1' in pg.inner_text('.mix-total'))
            pg.click('#reference summary')
            pg.select_option('#scale', 'minor')
            pg.select_option('#neck-tuning', 'drop')
            change('#capo', '2')
            pg.check('#left')
            check('left hand and capo', pg.inner_text('#neck thead th:last-child') == '2')
            check('C minor chord', pg.inner_text('#tones') == 'C D# G')
            pg.click('#backing-panel summary')
            buf = io.BytesIO()
            with wave.open(buf, 'wb') as wav:
                wav.setparams((1, 2, 8000, 0, 'NONE', 'NONE'))
                wav.writeframes(bytes(160000))
            pg.set_input_files('#backing-file', dict(name='test.wav', mimeType='audio/wav', buffer=buf.getvalue()))
            change('#offset','1')
            change('#loop-to', '1')
            pg.check('#loop-on')
            pg.check('#trainer')
            change('#goal', '105')
            pg.click('#btn-play')
            pg.click('#retry')
            wait("document.querySelector('#neck .playing')")
            check('playhead lights notes', pg.inner_text('#playing') != '')
            wait("document.querySelector('#backing').currentTime > 1.1")
            wait("!document.querySelector('#trainer-note').textContent.includes('Holding')")
            check('retry holds one pass', pg.input_value('#speed') == '100')
            wait("document.querySelector('#speed').value === '105'", timeout=20000)
            wait("document.querySelector('#backing').playbackRate === 1.05")
            check('loop steps speed and resets backing', pg.eval_on_selector('#backing','v => v.currentTime < 2.5'))
            pg.click('#btn-pause')
            wait("document.querySelector('#backing').paused")
            pg.click('#journal summary')
            pg.click('#rate-good')
            check('review due', 'bars 1' in pg.inner_text('#reviews'))
            check('streak', '1 day' in pg.inner_text('#streak'))
            check('practice fits', fits())
            pg.click('[data-panel=tools]')
            pg.select_option('#meter', '6/8')
            pg.select_option('#subdivision','2')
            pg.click('#metro-start')
            wait("document.querySelector('#metro-beat').textContent.includes('2 / 6')")
            pg.click('#metro-stop')
            pg.select_option('#tuning','dadgad')
            change('#pitch','432')
            check('DADGAD tuned to A432', 'D2' in pg.inner_text('#strings') and '72.1' in pg.inner_text('#strings'))
            pg.evaluate('''() => {
                navigator.mediaDevices.getUserMedia = async () => {
                    const context = new AudioContext(), tone = context.createOscillator();
                    tone.frequency.value = 72.08;
                    const recording = context.createMediaStreamDestination();
                    tone.connect(recording);
                    tone.start();
                    await context.resume();
                    return recording.stream;
                };
            }''')
            pg.click('#tuner-mic')
            wait("document.querySelector('#tuner-note').textContent === 'D2'")
            check('simulated low D on pitch', abs(int(pg.inner_text('#tuner-cents'))) <= 5)
            pg.click('#tuner-stop')
            check('tools fit', fits())
            pg.click('[data-panel=practice]')
            pg.set_input_files('#import-file', dict(name='my tune.tex',mimeType='text/plain',buffer=b'\\title "Test"\n.\n:4 0.6 2.6 3.6 5.6'))
            wait('RiffReady.practiceState().bars === 1')
            pg.reload()
            pg.click('#library-panel summary')
            pg.click('#library button:first-child')
            wait('RiffReady.practiceState().bars === 1')
            check('recent score restored', 'my tune.tex' in pg.inner_text('#library'))
            with pg.expect_download() as download:
                pg.click('#export-tex')
            tex = download.value.path().read_text(encoding='utf8')
            check('alphaTex parses', pg.evaluate("""s => {const a = new alphaTab.importer.AlphaTexImporter();
                a.initFromString(s,new alphaTab.Settings()); return a.readScore().masterBars.length === 1}""",tex))
            with pg.expect_download() as download:
                pg.click('#backup')
            data = download.value.path().read_bytes()
            state = json.loads(data)
            check('practice backup', len(state['scores']) == len(state['cards']) == len(state['log']) == 1)
            pg.set_input_files('#restore', dict(name='broken.json',mimeType='application/json',buffer=b'{"schemaVersion":1,"scores":[null]}'))
            wait("document.querySelector('#save-note').textContent.includes('Invalid')")
            check('bad restore leaves library', 'my tune.tex' in pg.inner_text('#library'))
            pg.evaluate('key => localStorage.removeItem(key)', KEY)
            pg.reload()
            pg.click('#library-panel summary')
            pg.once('dialog', lambda dialog: dialog.accept())
            pg.set_input_files('#restore', dict(name='backup.json',mimeType='application/json',buffer=data))
            wait("document.querySelector('#library button')")
            check('valid backup restored', pg.evaluate('key=>JSON.parse(localStorage.getItem(key)).cards.length',KEY)==1)
            pg.click('#journal summary')
            pg.click('#reviews button:first-of-type')
            wait('RiffReady.practiceState().isLooping')
            check('scheduled passage reopens', pg.input_value('#loop-to') == '1')
            pg.evaluate('key => {let a=JSON.parse(localStorage.getItem(key));a.log.push(null);localStorage.setItem(key, JSON.stringify(a))}', KEY)
            pg.reload()
            pg.click('#library-panel summary')
            check('valid score survives malformed log row', 'my tune.tex' in pg.inner_text('#library'))
            check('no page errors', not errors)
            print(errors)
            browser.close()
        server.shutdown()
    print(f'{sum(results)}/{len(results)} PASS')
    return int(not all(results))


if __name__ == '__main__':
    raise SystemExit(main())
