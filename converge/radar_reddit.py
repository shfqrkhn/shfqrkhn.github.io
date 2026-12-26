"""Reddit community feeds for RepoRadar: extract GitHub repos only. Post text is untrusted input.

Standard library only. Never returns post titles, bodies or usernames, only owner/repo ids."""
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

REDDIT_UA = "repository-research/1.0 (read-only feed metadata)"
MAX_REDDIT_BYTES = 1_500_000
ALLOWED_GH_HOSTS = frozenset({"github.com", "www.github.com"})
SKIP_GH_OWNERS = frozenset({"settings", "marketplace", "features", "collections", "sponsors", "login", "join", "apps", "gist", "gists"})
SEGMENT_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9_.-]*[A-Za-z0-9])?$")
URL_RE = re.compile(r"https?://[^\s\]<>\")'\]]+", re.I)


def subreddit_slug(source):
    """Subreddit name from config (name field or /r/name/ in url)."""
    name = str(source.get("name") or "").strip()
    if name:
        return name.lstrip("r/").split("/")[0]
    url = str(source.get("url") or "")
    m = re.search(r"/r/([A-Za-z0-9_]+)", url, re.I)
    return m.group(1) if m else ""


def extract_github_repo_ids(text):
    """Return unique lowercased owner/repo strings found in text; strict host and path rules."""
    if not text or not isinstance(text, str):
        return []
    seen = set()
    out = []
    for m in URL_RE.finditer(text):
        raw = m.group(0).rstrip(".,);]")
        try:
            p = urllib.parse.urlparse(raw)
        except ValueError:
            continue
        host = (p.hostname or "").lower().rstrip(".")
        if host not in ALLOWED_GH_HOSTS or p.scheme not in ("http", "https"):
            continue
        if p.username or p.password:
            continue
        parts = [x for x in (p.path or "").split("/") if x]
        if len(parts) < 2:
            continue
        owner, repo = parts[0], parts[1]
        if repo.endswith(".git"):
            repo = repo[:-4]
        if owner.lower() in SKIP_GH_OWNERS:
            continue
        if not SEGMENT_RE.match(owner) or not SEGMENT_RE.match(repo):
            continue
        if len(owner) + len(repo) > 100:
            continue
        key = ("%s/%s" % (owner, repo)).lower()
        if key not in seen:
            seen.add(key)
            out.append(key)
    return out


def _http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": REDDIT_UA})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            data = b""
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                data += chunk
                if len(data) > MAX_REDDIT_BYTES:
                    return None, "response too large"
            return data, None
    except Exception as exc:
        return None, str(type(exc).__name__)


def reddit_post_urls_from_json(payload):
    """Scan Reddit listing JSON for post url/selftext fields only."""
    urls = []
    try:
        children = payload.get("data", {}).get("children") or []
    except AttributeError:
        return []
    for ch in children:
        if not isinstance(ch, dict):
            continue
        d = ch.get("data")
        if not isinstance(d, dict):
            continue
        for key in ("url", "selftext"):
            val = d.get(key)
            if isinstance(val, str) and val:
                urls.append(val)
    return urls


def reddit_post_urls_from_rss(xml_bytes):
    """Scan Reddit RSS for link and description fields only."""
    texts = []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []
    for el in root.iter():
        tag = el.tag.split("}")[-1] if "}" in el.tag else el.tag
        if tag in ("link", "description", "content"):
            if el.text:
                texts.append(el.text)
            if el.get("href"):
                texts.append(el.get("href"))
    return texts


def fetch_show_hn_repo_ids():
    """Repositories linked from recent Show HN posts, by the public HN Search API. Returns (repo_ids, warning_or_none)."""
    data, err = _http_get("https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&numericFilters=points%3E20&hitsPerPage=100")
    if not data or err:
        return [], err or "fetch failed"
    try:
        hits = json.loads(data.decode("utf-8", errors="replace"))["hits"]
        text = " ".join(str(h.get(k) or "") for h in hits for k in ("url", "story_text"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return [], "invalid JSON"
    return extract_github_repo_ids(text), None


def fetch_reddit_repo_ids(subreddit, limit=50):
    """Fetch /new.json, fall back to /new.rss. Returns (repo_ids, warning_or_none)."""
    slug = re.sub(r"[^A-Za-z0-9_]", "", subreddit or "")
    if not slug:
        return [], "invalid subreddit name"
    json_url = "https://www.reddit.com/r/%s/new.json?limit=%d" % (slug, min(limit, 50))
    data, err = _http_get(json_url)
    if data and not err:
        try:
            payload = json.loads(data.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            payload = None
        if payload:
            texts = reddit_post_urls_from_json(payload)
            ids = []
            seen = set()
            for t in texts:
                for rid in extract_github_repo_ids(t):
                    if rid not in seen:
                        seen.add(rid)
                        ids.append(rid)
            return ids, None
        err = "invalid JSON"
    rss_url = "https://www.reddit.com/r/%s/new.rss?limit=%d" % (slug, min(limit, 50))
    data2, err2 = _http_get(rss_url)
    if data2 and not err2:
        texts = reddit_post_urls_from_rss(data2)
        ids = []
        seen = set()
        for t in texts:
            for rid in extract_github_repo_ids(t):
                if rid not in seen:
                    seen.add(rid)
                    ids.append(rid)
        return ids, None if ids else (err or "empty feed")
    return [], err or err2 or "fetch failed"