"""Public feeds and GitHub README indexes for RepoRadar: GitHub repo ids only. Untrusted text; no titles or author names in outputs."""
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import radar_reddit

RADAR_UA = radar_reddit.REDDIT_UA
MAX_FEED_BYTES = radar_reddit.MAX_REDDIT_BYTES
MAX_README_BYTES = 2_500_000
HN_ALGOLIA = "https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&hitsPerPage=40"


def _http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": RADAR_UA})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            data = b""
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                data += chunk
                if len(data) > MAX_FEED_BYTES:
                    return None, "response too large"
            return data, None
    except Exception as exc:
        return None, str(type(exc).__name__)


def _uniq_repo_ids(texts):
    seen = set()
    out = []
    for text in texts:
        if not text:
            continue
        for rid in radar_reddit.extract_github_repo_ids(str(text)):
            if rid not in seen:
                seen.add(rid)
                out.append(rid)
    return out


def texts_from_rss_or_atom(xml_bytes):
    """Collect link hrefs and body fields from RSS 2.0 or Atom; no titles stored for reporting."""
    texts = []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []
    for el in root.iter():
        tag = el.tag.split("}")[-1] if "}" in el.tag else el.tag
        if tag == "link":
            href = el.get("href")
            if href:
                texts.append(href)
            if el.text:
                texts.append(el.text)
        elif tag in ("description", "content", "summary", "encoded"):
            if el.text:
                texts.append(el.text)
    return texts


def fetch_feed_repo_ids(url):
    """Fetch RSS or Atom and return (repo_ids, warning_or_none)."""
    data, err = _http_get(url)
    if not data or err:
        return [], err or "fetch failed"
    texts = texts_from_rss_or_atom(data)
    ids = _uniq_repo_ids(texts)
    return ids, None if ids else "no GitHub links in feed"


def fetch_hn_show_repo_ids():
    """Hacker News Show HN via the public Algolia API (official index)."""
    data, err = _http_get(HN_ALGOLIA)
    if not data or err:
        return [], err or "fetch failed"
    try:
        payload = json.loads(data.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return [], "invalid JSON"
    texts = []
    for hit in (payload.get("hits") or []):
        if not isinstance(hit, dict):
            continue
        for key in ("url", "story_url"):
            val = hit.get(key)
            if isinstance(val, str) and val:
                texts.append(val)
    ids = _uniq_repo_ids(texts)
    return ids, None if ids else "empty feed"


def _default_branch_raw_url(repo_id, branch):
    owner, repo = repo_id.split("/", 1)
    branch = (branch or "HEAD").strip() or "HEAD"
    path = "%s/%s/%s/README.md" % (owner, repo, branch)
    return "https://raw.githubusercontent.com/" + path


def fetch_github_readme_repo_ids(repo_id, branch=None):
    """Fetch default README from raw.githubusercontent.com; public repos only."""
    repo_id = (repo_id or "").strip().lower()
    if not re.match(r"^[a-z0-9_.-]+/[a-z0-9_.-]+$", repo_id):
        return [], "invalid repo id"
    url = _default_branch_raw_url(repo_id, branch)
    req = urllib.request.Request(url, headers={"User-Agent": RADAR_UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            data = b""
            while True:
                chunk = r.read(131072)
                if not chunk:
                    break
                data += chunk
                if len(data) > MAX_README_BYTES:
                    return [], "readme too large"
    except Exception as exc:
        return [], str(type(exc).__name__)
    text = data.decode("utf-8", errors="replace")
    ids = radar_reddit.extract_github_repo_ids(text)
    seen = set()
    out = []
    for rid in ids:
        if rid not in seen:
            seen.add(rid)
            out.append(rid)
    return out, None if out else "no GitHub links in readme"