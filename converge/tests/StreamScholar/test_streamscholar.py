import sys, os, json, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _common import *

REPO = Path(__file__).resolve().parents[3]
APP_DIR = REPO / 'sources' / 'apps'
APP_FILE = 'APPS-GUID-StreamScholar-v1.1.7.html'
STORAGE_MAP = REPO / 'sources' / 'rebuild' / 'storage-map.json'


def start_local_server():
    class QuietHandler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(APP_DIR), **kw)

        def log_message(self, fmt, *a):
            pass

    srv = ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, 'http://127.0.0.1:%d/%s' % (port, APP_FILE)


cli_has_url = any(x == '--url' or x.startswith('--url=') for x in sys.argv[1:])
server = None
if cli_has_url:
    A = args('http://127.0.0.1:8836/StreamScholar.html')
    URL = A.url
else:
    server, URL = start_local_server()

R = Rep()
H = 'hub.prefs.v1'
LOOK = "document.documentElement.getAttribute('data-look')"

try:
    # Storage-map registration check
    smap = json.loads(STORAGE_MAP.read_text(encoding='utf-8'))
    exact = smap.get('exactKeys', {})
    expected_keys = [
        'ytsubs.look',
        'playlistprof.prefs.v1',
        'playlistprof.library.v1',
        'playlistprof.notes.v1',
        'playlistprof.progress.v1',
        'playlistprof.review.v1',
        'playlistprof.instances.v1',
    ]
    R.check(
        'storage-map registers ytsubs.look and all 6 playlistprof keys',
        all(exact.get(k) == 'playlistprof-youtube-channels' for k in expected_keys),
        {k: exact.get(k) for k in expected_keys},
    )

    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context()
        a = c.new_page()
        errs = []
        ext_reqs = []
        a.on('pageerror', lambda e: errs.append(str(e)))
        a.on('request', lambda req: ext_reqs.append(req.url) if not req.url.startswith('http://127.0.0.1') and not req.url.startswith('data:') and not req.url.startswith('blob:') else None)
        a.goto(URL)

        # Original look tests
        R.check('starts on auto', a.evaluate(LOOK) == 'auto')
        R.check('zero external network requests on cold open', len(ext_reqs) == 0, ext_reqs)
        R.check('ships 64 offline channels', a.evaluate("window.PlaylistProf.getShippedCount()") == 64)
        R.check('result count shows 64 / 64 on cold open', a.locator('#result-count').text_content() == '64 / 64')

        a.click('#look')
        R.check('look cycles to paper', a.evaluate(LOOK) == 'paper' and json.loads(ls(a, H))['look'] == 'paper')
        a.reload()
        R.check('reload keeps look', a.evaluate(LOOK) == 'paper')
        # other prefs kept
        a.evaluate("([k])=>localStorage.setItem(k,JSON.stringify({schemaVersion:1,look:'paper',other:{x:1}}))", [H])
        a.click('#look')
        v = json.loads(ls(a, H))
        R.check('merge keeps other preference keys', v.get('other') == {'x': 1} and v['look'] == 'charcoal', v)
        # corrupt prefs: look still applies, no page error
        a.evaluate("([k])=>localStorage.setItem(k,'{oops')", [H])
        a.click('#look')
        R.check('corrupt prefs: look still changes, no crash', a.evaluate(LOOK) == 'black' and not errs, errs)
        # invalid stored look falls back
        a.evaluate("([k])=>localStorage.setItem(k,JSON.stringify({look:'neon'}))", [H])
        a.evaluate("localStorage.removeItem('ytsubs.look')")
        a.reload()
        R.check('invalid stored look falls back to auto', a.evaluate(LOOK) == 'auto')

        # Task 1: Overlay hide/restore without mutating shipped JSON
        first_hide = a.locator('#channel-list-container .channel button:has-text("Hide")').first
        first_hide.click()
        R.check('hide shipped channel drops visible count to 63', a.locator('#result-count').text_content() == '63 / 63', a.locator('#result-count').text_content())
        R.check('shipped JSON remains 64 channels', a.evaluate("window.PlaylistProf.getShippedCount()") == 64)
        a.click('#hidden-summary')
        a.click('#restore-all-hidden')
        R.check('restore all hidden returns to 64 / 64', a.locator('#result-count').text_content() == '64 / 64')

        # Task 1: Manual overlay add
        a.click('#tab-library')
        a.fill('#add-ch-name', '3Blue1Brown')
        a.fill('#add-ch-url', 'https://www.youtube.com/channel/UCYO_jab_esuFRV4b17AJtAw')
        a.fill('#add-ch-group', 'Science & Ideas')
        a.fill('#add-ch-desc', 'Visual mathematics explainers.')
        a.click('#add-ch-submit')
        R.check('manual channel added to overlay', 'Added "3Blue1Brown"' in a.locator('#add-ch-status').text_content())
        a.reload()
        R.check('overlay survives reload (65 / 65)', a.locator('#result-count').text_content() == '65 / 65', a.locator('#result-count').text_content())

        # Task 1: Additive importers (FreeTube, NewPipe, OPML, Takeout CSV, Takeout JSON)
        ft_payload = json.dumps({
            'subscriptions': [
                {'id': 'UCYO_jab_esuFRV4b17AJtAw', 'name': '3Blue1Brown Dup', 'type': 'channel'},
                {'id': 'UC9-y-6csu5WGm29I7JiwpnA', 'name': 'Computerphile', 'type': 'channel'},
            ]
        })
        ft_res = a.evaluate("t => window.PlaylistProf.importChannelsAdditive(t, 'freetube', 'Imported')", ft_payload)
        R.check('FreeTube import is additive and deduplicates', ft_res['ok'] and ft_res['added'] == 1 and ft_res['skipped'] == 1, ft_res)

        np_payload = json.dumps({
            'app_version': '0.27.0',
            'subscriptions': [
                {'service_id': 0, 'url': 'https://www.youtube.com/channel/UCoxcjq-8xIDTYp3uz647V5A', 'name': 'Numberphile'},
                {'service_id': 1, 'url': 'https://soundcloud.com/example', 'name': 'NonYouTube'},
            ]
        })
        np_res = a.evaluate("t => window.PlaylistProf.importChannelsAdditive(t, 'newpipe', 'Imported')", np_payload)
        R.check('NewPipe import is additive and skips non-YT service', np_res['ok'] and np_res['added'] == 1, np_res)

        opml_payload = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<opml version="1.1"><body><outline text="YouTube" title="YouTube">'
            '<outline text="Ben Eater" title="Ben Eater" type="rss" xmlUrl="https://www.youtube.com/feeds/videos.xml?channel_id=UCS0N5baNlQWJCUrhCEo8WlA" />'
            '</outline></body></opml>'
        )
        opml_res = a.evaluate("t => window.PlaylistProf.importChannelsAdditive(t, 'opml', 'Imported')", opml_payload)
        R.check('OPML import parses feed channel_id', opml_res['ok'] and opml_res['added'] == 1, opml_res)

        csv_payload = 'Channel Id,Channel Url,Channel Title\nUC2C_jShtL725hvbm1arSV9w,http://www.youtube.com/channel/UC2C_jShtL725hvbm1arSV9w,"CGP Grey"\n'
        csv_res = a.evaluate("t => window.PlaylistProf.importChannelsAdditive(t, 'takeout-csv', 'Imported')", csv_payload)
        R.check('Takeout CSV import works additively', csv_res['ok'] and csv_res['added'] == 1, csv_res)

        tj_payload = json.dumps([
            {'snippet': {'title': 'MIT OpenCourseWare', 'resourceId': {'channelId': 'UCEBb1b_L6zDS3xTUrIALZOw'}, 'description': 'MIT lectures'}}
        ])
        tj_res = a.evaluate("t => window.PlaylistProf.importChannelsAdditive(t, 'takeout-json', 'Imported')", tj_payload)
        R.check('Takeout JSON import works additively', tj_res['ok'] and tj_res['added'] == 1, tj_res)

        # Reject prototype pollution & unsafe URLs
        bad_proto = a.evaluate("t => window.PlaylistProf.importChannelsAdditive(t, 'freetube', 'Imported')", '{"__proto__":{"polluted":true},"subscriptions":[]}')
        R.check('rejects __proto__ in import JSON', not bad_proto['ok'], bad_proto)
        bad_url = a.evaluate("u => window.PlaylistProf.safeHttpUrl(u)", 'javascript:alert(1)')
        R.check('rejects javascript: URL', bad_url == '')

        # Backup export & restore round-trip
        snap = a.evaluate("() => JSON.stringify(window.PlaylistProf.exportBackupObject())")
        a.evaluate("() => localStorage.removeItem('playlistprof.library.v1')")
        a.reload()
        R.check('clearing library returns to 64 / 64', a.locator('#result-count').text_content() == '64 / 64')
        rest = a.evaluate("t => window.PlaylistProf.restoreBackupText(t)", snap)
        a.reload()
        R.check('backup restore recovers overlay (70 / 70)', rest['ok'] and a.locator('#result-count').text_content() == '70 / 70', (rest, a.locator('#result-count').text_content()))

        # Task 2: Instance manager allowlist, non-allowlisted host rejection, and strict textContent rendering
        R.check(
            'allowlist accepts reviewed public Invidious/Piped origins',
            a.evaluate("() => window.PlaylistProf.isAllowedBackend('https://inv.nadeko.net') && window.PlaylistProf.isAllowedBackend('https://pipedapi.kavin.rocks')") is True,
        )
        R.check(
            'allowlist refuses non-allowlisted and non-HTTPS hosts',
            a.evaluate("() => !window.PlaylistProf.isAllowedBackend('https://evil.example.com') && !window.PlaylistProf.isAllowedBackend('http://inv.nadeko.net') && !window.PlaylistProf.isAllowedBackend('javascript:alert(1)')") is True,
        )
        a.click('#tab-player')
        R.check('opening Player tab still triggers zero external requests', len(ext_reqs) == 0, ext_reqs)

        # Custom host rejection offers new-tab fallback instead of fetching
        a.fill('#custom-host-input', 'https://evil.example.com')
        a.click('#custom-host-check-btn')
        R.check('custom host rejected with explanation', 'not on the reviewed CSP allowlist' in a.locator('#custom-host-status').text_content())
        R.check('custom host rejection offers new-tab link with noopener', a.locator('#custom-host-newtab').is_visible() and 'noopener' in (a.locator('#custom-host-newtab').get_attribute('rel') or ''))
        R.check('custom host rejection sends zero external requests', len(ext_reqs) == 0, ext_reqs)

        # Video ID extraction & fallback links
        vid_ok = a.evaluate("""() => (
            window.PlaylistProf.extractVideoId('dQw4w9WgXcQ') === 'dQw4w9WgXcQ' &&
            window.PlaylistProf.extractVideoId('https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10') === 'dQw4w9WgXcQ' &&
            window.PlaylistProf.extractVideoId('https://youtu.be/dQw4w9WgXcQ') === 'dQw4w9WgXcQ' &&
            window.PlaylistProf.extractVideoId('https://www.youtube.com/shorts/dQw4w9WgXcQ') === 'dQw4w9WgXcQ' &&
            window.PlaylistProf.extractVideoId('not-a-valid-video-id') === ''
        )""")
        R.check('extractVideoId parses YouTube URL forms and rejects invalid input', vid_ok is True)
        a.fill('#player-video-input', 'https://youtu.be/dQw4w9WgXcQ')
        R.check(
            'fallback links update with video ID',
            'watch?v=dQw4w9WgXcQ' in (a.locator('#open-on-instance').get_attribute('href') or '')
            and 'watch?v=dQw4w9WgXcQ' in (a.locator('#open-on-youtube').get_attribute('href') or ''),
        )

        # Strict textContent rendering & proxy preference (never googlevideo.com, never descriptionHtml)
        xss_check = a.evaluate("""() => {
            window.__xss = false;
            const backend = window.PlaylistProf.ALLOWLIST[0];
            const parsed = window.PlaylistProf.parseBackendVideoPayload(backend, 'dQw4w9WgXcQ', {
                title: '<img src=x onerror="window.__xss=true">Linear Algebra',
                author: '<script>window.__xss=true<\\/script>3Blue1Brown',
                lengthSeconds: 600,
                description: 'Plain <b>escaped</b> text',
                descriptionHtml: '<img src=x onerror="window.__xss=true">HACKED',
                formatStreams: [{ itag: '22', qualityLabel: '720p', container: 'mp4', url: 'https://rr1.googlevideo.com/videoplayback' }]
            });
            window.PlaylistProf.renderVideoMeta(parsed);
            const descEl = document.getElementById('player-meta-desc');
            const titleEl = document.getElementById('player-meta-title');
            return {
                xss: window.__xss,
                descChildEls: descEl.querySelectorAll('*').length,
                titleChildEls: titleEl.querySelectorAll('*').length,
                descText: descEl.textContent,
                streamUrl: parsed.streams[0] ? parsed.streams[0].url : ''
            };
        }""")
        R.check(
            'API text rendered strictly via textContent (no XSS, ignores descriptionHtml)',
            xss_check['xss'] is False and xss_check['descChildEls'] == 0 and xss_check['titleChildEls'] == 0 and 'HACKED' not in xss_check['descText'],
            xss_check,
        )
        R.check(
            'Invidious stream prefers allowlisted instance proxy over direct googlevideo.com',
            xss_check['streamUrl'].startswith('https://inv.nadeko.net/latest_version?') and 'local=true' in xss_check['streamUrl'],
            xss_check['streamUrl'],
        )

        # failed write: no throw, look still applies
        f = b.new_context().new_page()
        fe = []
        f.on('pageerror', lambda e: fe.append(str(e)))
        f.goto(URL)
        f.evaluate(QUOTA)
        f.click('#look')
        R.check('failed write: no error, look still applies', f.evaluate(LOOK) == 'paper' and not fe, fe)
        b.close()
finally:
    if server:
        server.shutdown()
sys.exit(R.done())
