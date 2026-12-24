import sys, os, json, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from _common import *

REPO = Path(__file__).resolve().parents[3]
APP_DIR = REPO / 'site'  # the built page: the source holds build markers (@@FSRS5@@)
APP_FILE = 'references/playlistprof-youtube-channels/'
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
        'playlistprof.activity.v1',
    ]
    R.check(
        'storage-map registers ytsubs.look and all 7 playlistprof keys',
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
        R.check('starts on system default paper', a.evaluate(LOOK) == 'paper')
        R.check('zero external network requests on cold open', len(ext_reqs) == 0, ext_reqs)
        R.check('ships 64 offline channels', a.evaluate("window.PlaylistProf.getShippedCount()") == 64)
        R.check('result count shows 64 / 64 on cold open', a.locator('#result-count').text_content() == '64 / 64')

        a.click('#look')
        R.check('look toggles to charcoal', a.evaluate(LOOK) == 'charcoal' and json.loads(ls(a, H))['look'] == 'charcoal')
        a.reload()
        R.check('reload keeps look', a.evaluate(LOOK) == 'charcoal')
        # other prefs kept
        a.evaluate("([k])=>localStorage.setItem(k,JSON.stringify({schemaVersion:1,look:'paper',other:{x:1}}))", [H])
        a.reload()
        a.click('#look')
        v = json.loads(ls(a, H))
        R.check('merge keeps other preference keys', v.get('other') == {'x': 1} and v['look'] == 'charcoal', v)
        # corrupt prefs: look still applies, no page error
        a.evaluate("([k])=>localStorage.setItem(k,'{oops')", [H])
        a.click('#look')
        R.check('corrupt prefs: look still changes, no crash', a.evaluate(LOOK) == 'paper' and not errs, errs)
        # invalid stored look falls back to system default
        a.evaluate("([k])=>localStorage.setItem(k,JSON.stringify({look:'neon'}))", [H])
        a.evaluate("localStorage.removeItem('ytsubs.look')")
        a.reload()
        R.check('invalid stored look falls back to system default paper', a.evaluate(LOOK) == 'paper')

        # Task 1: Overlay hide/restore without mutating shipped JSON
        first_hide = a.locator('#channel-list-container li[data-channel-key] button:has-text("Hide")').first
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
            a.evaluate("() => window.PlaylistProf.ALLOWLIST.length > 0 && window.PlaylistProf.ALLOWLIST.every(b => window.PlaylistProf.isAllowedBackend(b.origin))") is True,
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
            const backend = { origin: 'https://inv.nadeko.net', type: 'invidious' };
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
            'Invidious stream prefers the instance proxy over direct googlevideo.com',
            xss_check['streamUrl'].startswith('https://inv.nadeko.net/latest_version?') and 'local=true' in xss_check['streamUrl'],
            xss_check['streamUrl'],
        )

        # Task 3: Local courses (create, add lessons, reorder, persist)
        a.click('#tab-courses')
        a.fill('#course-title-input', 'Linear Algebra')
        a.fill('#course-desc-input', 'Core visual intuition')
        a.click('#course-create-btn')
        R.check('course created', 'Created course "Linear Algebra"' in a.locator('#course-status').text_content())
        a.fill('#course-video-url', 'https://youtu.be/fNk_zzaMoSs')
        a.fill('#course-video-title', 'Vectors')
        a.click('#course-item-add-btn')
        a.fill('#course-video-url', 'https://youtu.be/k7RM-ot2NWY')
        a.fill('#course-video-title', 'Linear combinations')
        a.click('#course-item-add-btn')
        a.locator('#courses-list-container button[aria-label="Move Linear combinations up"]').click()
        course_titles = a.evaluate("() => JSON.parse(localStorage.getItem('playlistprof.library.v1')).courses[0].items.map(x => x.title)")
        R.check('course lessons reorder up/down and persist', course_titles == ['Linear combinations', 'Vectors'], course_titles)

        # Task 3: Watch progress & resume
        prog_ok = a.evaluate("() => window.PlaylistProf.recordVideoProgress('fNk_zzaMoSs', 145, 600, false)")
        a.reload()
        prog_stored = a.evaluate("() => JSON.parse(localStorage.getItem('playlistprof.progress.v1')).videos['fNk_zzaMoSs']")
        R.check('watch progress persists across reload', prog_ok and prog_stored and prog_stored['positionSec'] == 145 and prog_stored['durationSec'] == 600, prog_stored)

        # Task 3: Timestamped notes & WebVTT transcript parser + search
        a.click('#tab-notes')
        a.fill('#note-video-id', 'fNk_zzaMoSs')
        a.fill('#note-timestamp', '02:25')
        a.fill('#note-text', 'Basis vectors span the plane.')
        a.click('#note-add-btn')
        R.check('timestamped note saved', 'Saved note at 02:25' in a.locator('#note-status').text_content())
        a.locator('#notes-list button.ts-btn').first.click()
        R.check('clicking note timestamp jumps to Player tab', a.locator('#tab-player').get_attribute('aria-selected') == 'true')

        a.click('#tab-notes')
        vtt_sample = (
            'WEBVTT\n\n'
            'NOTE comment block ignored\n\n'
            '1\n'
            '00:00:01.000 --> 00:00:04.500\n'
            '<v Speaker>Vectors are arrows <img src=x onerror="window.__vttXss=true">in space.</v>\n\n'
            '01:05.200 --> 01:09.800\n'
            'Eigenvalues scale eigenvectors.\n'
        )
        a.fill('#vtt-paste-input', vtt_sample)
        a.click('#vtt-parse-btn')
        vtt_check = a.evaluate("""() => ({
            xss: Boolean(window.__vttXss),
            count: document.querySelectorAll('#transcript-cue-list .cue-row').length,
            firstText: document.querySelector('#transcript-cue-list .cue-text')?.textContent || '',
            childEls: document.querySelectorAll('#transcript-cue-list .cue-text *').length
        })""")
        R.check(
            'WebVTT parser extracts cues, ignores NOTE, and strips HTML safely via textContent',
            vtt_check['xss'] is False and vtt_check['count'] == 2 and vtt_check['childEls'] == 0 and 'Vectors are arrows' in vtt_check['firstText'],
            vtt_check,
        )
        a.fill('#transcript-search', 'Eigenvalues')
        R.check('transcript search filters cues live', a.locator('#transcript-cue-list .cue-row').count() == 1)

        # Task 3: FSRS-5 spaced review of marked cues/notes
        a.locator('#transcript-cue-list button:has-text("Review cue")').first.click()
        a.click('#tab-review')
        a.click('#review-show-answer')
        a.locator('#review-stage button[data-fsrs-rate="3"]').click()
        fsrs_check = a.evaluate("""() => {
            const deck = JSON.parse(localStorage.getItem('playlistprof.review.v1'));
            const c = deck.cards[0];
            const now = 1765324800000;
            const r1 = window.PlaylistProf.fsrs.scheduleCard(null, 1, now);
            const r3 = window.PlaylistProf.fsrs.scheduleCard(null, 3, now);
            const r4 = window.PlaylistProf.fsrs.scheduleCard(null, 4, now);
            const follow = window.PlaylistProf.fsrs.scheduleCard(r3, 3, r3.due);
            return {
                cardReps: c && c.fsrs ? c.fsrs.reps : 0,
                cardInterval: c && c.fsrs ? c.fsrs.intervalDays : 0,
                wLen: window.PlaylistProf.fsrs.W.length,
                monotonic: r1.s < r3.s && r3.s < r4.s && follow.s > r3.s && r1.lapses === 1 && r3.lapses === 0
            };
        }""")
        R.check(
            'FSRS-5 review schedules cards with ENGN-FSRS-5 math and persists',
            fsrs_check['wLen'] == 19 and fsrs_check['monotonic'] and fsrs_check['cardReps'] == 1 and fsrs_check['cardInterval'] >= 1,
            fsrs_check,
        )

        # Task 3: Opt-in SponsorBlock & DeArrow defaults + attribution + hash prefix
        a.click('#tab-player')
        sb_check = a.evaluate("""async () => {
            const p = window.PlaylistProf.loadPrefs();
            const prefix = await window.PlaylistProf.sha256Prefix4('dQw4w9WgXcQ');
            const boxText = document.getElementById('community-settings-box').textContent;
            return {
                sbOff: p.sponsorBlockEnabled === false,
                daOff: p.deArrowEnabled === false,
                sbDisabled: document.getElementById('fetch-sponsorblock-btn').disabled,
                daDisabled: document.getElementById('fetch-dearrow-btn').disabled,
                hasAttribution: boxText.includes('CC BY-NC-SA 4.0'),
                prefixLen: prefix.length,
                prefixHex: /^[0-9a-f]{4}$/.test(prefix)
            };
        }""")
        R.check(
            'SponsorBlock/DeArrow off by default, disclosed, CC BY-NC-SA 4.0 attributed, 4-char hash prefix',
            all(sb_check.values()),
            sb_check,
        )
        R.check('zero external network requests across all offline Task 1-3 flows', len(ext_reqs) == 0, ext_reqs)

        # Task 3: Factory reset isolation check against storage-map.json
        iso = a.evaluate("""([smap]) => {
            localStorage.setItem('ytsubs.look', 'paper');
            localStorage.setItem('playlistprof.prefs.v1', JSON.stringify({ schemaVersion: 1 }));
            localStorage.setItem('playlistprof.instances.v1', JSON.stringify({ schemaVersion: 1 }));
            localStorage.setItem('playlistprof.activity.v1', JSON.stringify({ schemaVersion: 1 }));
            localStorage.setItem('hub.prefs.v1', JSON.stringify({ schemaVersion: 1, look: 'paper' }));
            localStorage.setItem('pmquiz.save', JSON.stringify({ keep: true }));
            localStorage.setItem('rog.shortlist.v1', JSON.stringify(['keep']));

            function nsForKey(map, key) {
                if (map.exactKeys && map.exactKeys[key]) return map.exactKeys[key];
                if (map.prefixRules) {
                    for (const p of map.prefixRules) {
                        if (key.startsWith(p.prefix)) return p.namespace;
                    }
                }
                if (map.patternKeys) {
                    for (const p of map.patternKeys) {
                        if (new RegExp(p.pattern).test(key)) return p.namespace;
                    }
                }
                if (key.startsWith('hub.') || key.startsWith('omnevum.')) return 'hub';
                return null;
            }
            const toDelete = [];
            for (let i = 0; i < localStorage.length; i++) {
                const k = localStorage.key(i);
                if (nsForKey(smap, k) === 'playlistprof-youtube-channels') toDelete.push(k);
            }
            toDelete.forEach(k => localStorage.removeItem(k));
            return {
                deletedCount: toDelete.length,
                remainingPlaylistProf: Object.keys(localStorage).filter(k => k === 'ytsubs.look' || k.startsWith('playlistprof.')),
                hubKept: localStorage.getItem('hub.prefs.v1') !== null,
                pmquizKept: localStorage.getItem('pmquiz.save') !== null,
                rogKept: localStorage.getItem('rog.shortlist.v1') !== null
            };
        }""", [smap])
        R.check(
            'factory reset deletes all PlaylistProf keys while isolating hub and other apps',
            iso['deletedCount'] == len(expected_keys) and iso['remainingPlaylistProf'] == [] and iso['hubKept'] and iso['pmquizKept'] and iso['rogKept'],
            iso,
        )

        # failed write: no throw, look still applies
        f = b.new_context().new_page()
        fe = []
        f.on('pageerror', lambda e: fe.append(str(e)))
        f.goto(URL)
        f.evaluate(QUOTA)
        f.click('#look')
        R.check('failed write: no error, look still applies', f.evaluate(LOOK) == 'charcoal' and not fe, fe)
        b.close()
finally:
    if server:
        server.shutdown()
sys.exit(R.done())
