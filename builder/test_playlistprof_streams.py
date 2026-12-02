"""PlaylistProf: stream pick logic and Piped proxy CSP/terms."""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OM)
FIX = os.path.join(ROOT, "sources", "playlistprof", "fixtures", "piped-streams-empty-format.json")
APP = os.path.join(ROOT, "sources", "apps", "APPS-GUID-PlaylistProf-v1.2.0.html")

PROXY_HOSTS = (
    "pipedproxy.kavin.rocks",
    "pipedproxy.adminforge.de",
    "pipedproxy.syncpundit.io",
)


def piped_stream_list(data):
    fmt = (data or {}).get("formatStreams")
    if isinstance(fmt, list) and fmt:
        return fmt
    vid = (data or {}).get("videoStreams")
    if isinstance(vid, list) and vid:
        return vid
    return []


def pick_stream(data):
    streams = piped_stream_list(data)
    for s in streams:
        if not s:
            continue
        mt = s.get("mimeType") or ""
        tp = s.get("type") or ""
        if (tp == "video/mp4" or "video/mp4" in mt) and s.get("url"):
            return {"url": s["url"], "kind": "mp4"}
    for s in streams:
        if not s or not s.get("url"):
            continue
        tp = s.get("type") or ""
        mt = s.get("mimeType") or ""
        if "mpegurl" in tp or "mpegurl" in mt:
            return {"url": s["url"], "kind": "hls"}
    if data and data.get("hls"):
        return {"url": data["hls"], "kind": "hls"}
    return None


def _source_checks(html):
    fails = []
    if "data.formatStreams || data.videoStreams" in html and "pipedStreamList" not in html:
        fails.append("source still uses formatStreams || videoStreams without pipedStreamList")
    if "function pipedStreamList" not in html:
        fails.append("missing pipedStreamList helper")
    csp = re.search(r"connect-src ([^;]+); media-src ([^;]+)", html)
    if not csp:
        fails.append("CSP connect-src/media-src missing")
    else:
        for host in PROXY_HOSTS:
            if host not in csp.group(1):
                fails.append("connect-src missing " + host)
    terms = html.split("network-terms-h", 1)[-1][:1500] if "network-terms-h" in html else ""
    if "pipedproxy" not in terms.lower():
        fails.append("network terms do not mention pipedproxy")
    return fails


def main():
    html = open(APP, encoding="utf-8", newline="").read()
    fails = _source_checks(html)
    fixture = json.load(open(FIX, encoding="utf-8"))
    if piped_stream_list(fixture)[0]["url"] != fixture["videoStreams"][0]["url"]:
        fails.append("logic: empty formatStreams must use videoStreams")
    muxed = {
        "formatStreams": [
            {"url": "https://pipedproxy.kavin.rocks/muxed.mp4", "mimeType": "video/mp4", "type": "video/mp4"}
        ],
        "videoStreams": [{"url": "https://pipedproxy.kavin.rocks/vonly.mp4", "mimeType": "video/mp4"}],
    }
    chosen = pick_stream(fixture)
    if not chosen or chosen.get("kind") != "mp4":
        fails.append("logic: fixture should pick mp4 from videoStreams")
    chosen_mux = pick_stream(muxed)
    if not chosen_mux or "muxed" not in chosen_mux.get("url", ""):
        fails.append("logic: must prefer muxed formatStreams")
    if fails:
        print("playlistprof streams FAILED:")
        for line in fails:
            print(" ", line)
        return 1
    print("playlistprof streams ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())