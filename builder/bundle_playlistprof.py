#!/usr/bin/env python3
"""Inject vendored hls.js into PlaylistProf page; emit APPS-GUID-PlaylistProf-v*.html."""
import os
import re
import sys

sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
SRC = os.path.join(ROOT, "sources", "playlistprof")
HLS = os.path.join(SRC, "hls.light.min.js")
LEGACY = os.path.join(ROOT, "sources", "apps", "APPS-GUID-StreamScholar-v1.2.0.html")
DEST = os.path.join(ROOT, "sources", "apps", "APPS-GUID-PlaylistProf-v1.2.0.html")


def main():
    hls = open(HLS, encoding="utf-8").read().strip()
    html = open(LEGACY, encoding="utf-8").read()
    marker = '<script>\n(function studyPlayer()'
    if marker not in html:
        raise SystemExit("studyPlayer block not found")
    hls_block = (
        '<script>\n/* vendored hls.js light (Apache-2.0) */\n' + hls + "\n</script>\n"
    )
    if "/* vendored hls.js light" not in html:
        html = html.replace(marker, hls_block + marker, 1)
    # HLS playback wiring
    old = """            if (payload.stream.kind === 'hls') {
                setStatus('This video is HLS only here. Open on YouTube or try another backend.', 'err');
                return;
            }
            videoEl.src = payload.stream.url;"""
    new = """            if (payload.stream.kind === 'hls') {
                if (window.Hls && window.Hls.isSupported()) {
                    if (!videoEl._ppHls) {
                        videoEl._ppHls = new window.Hls();
                        videoEl._ppHls.attachMedia(videoEl);
                    }
                    videoEl._ppHls.loadSource(payload.stream.url);
                } else if (videoEl.canPlayType('application/vnd.apple.mpegurl')) {
                    videoEl.src = payload.stream.url;
                } else {
                    setStatus('HLS not supported here. Open on YouTube.', 'err');
                    return;
                }
            } else {
            videoEl.src = payload.stream.url;
            }"""
    if old in html:
        html = html.replace(old, new, 1)
    # Legacy storage migration (youtube-subscriptions namespace)
    mig_hook = "    function wire() {"
    mig_fn = """    function migrateLegacyStorage() {
        try {
            if (localStorage.getItem('playlistprof.migrated.v1')) return;
            const map = {
                'youtube-subscriptions.prefs.v1': KEYS.prefs,
                'youtube-subscriptions.library.v1': KEYS.library,
                'youtube-subscriptions.notes.v1': KEYS.notes,
                'youtube-subscriptions.progress.v1': KEYS.progress
            };
            let moved = 0;
            Object.keys(map).forEach(function (from) {
                if (localStorage.getItem(from) && !localStorage.getItem(storageKey(map[from]))) {
                    localStorage.setItem(storageKey(map[from]), localStorage.getItem(from));
                    moved++;
                }
            });
            localStorage.setItem('playlistprof.migrated.v1', JSON.stringify({ at: Date.now(), moved: moved }));
        } catch (e) {}
    }
    function wire() {
        migrateLegacyStorage();"""
    if "migrateLegacyStorage" not in html:
        html = html.replace(mig_hook, mig_fn, 1)
    open(DEST, "w", encoding="utf-8", newline="\n").write(html)
    print("wrote", DEST)


if __name__ == "__main__":
    main()