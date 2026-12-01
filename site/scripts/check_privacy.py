"""Privacy gate for Omnevum. Standard library only. No private name list: pattern rules only.
Run from anywhere: python site/scripts/check_privacy.py   (optional: --root <folder>)

Catches emails, phones, addresses, government ids, keys, local paths, credit lines, handles,
workplace leaks, handover references, and related shapes. Allowed: quotes, licence credits,
public org and product names (privacy-allow.json).
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if "--root" in sys.argv:
    i = sys.argv.index("--root") + 1
    if i >= len(sys.argv) or sys.argv[i].startswith("--"):
        print("usage: check_privacy.py [--root <folder>]"); sys.exit(2)
    ROOT = os.path.abspath(sys.argv[i])
elif "--names" in sys.argv:
    print("usage: check_privacy.py [--root <folder>]  (--names is removed; use pattern rules only)"); sys.exit(2)
for _a in sys.argv[1:]:
    if _a.startswith("--") and _a != "--root":
        print("usage: check_privacy.py [--root <folder>]  (unknown option %s)" % _a); sys.exit(2)
SKIP_DIRS = {".git"}
SKIP_EXT = {".pyc", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".woff", ".woff2", ".ico"}
B64_RUN = re.compile(r"[A-Za-z0-9+/=]{200,}")
DATA_URI = re.compile(r"(?<=;base64,)[A-Za-z0-9+/=]+")
EMBED = re.compile(r'(<template data-kd="embed"[^>]*>)[A-Za-z0-9+/=]+(?=</template>)')
BLOB = re.compile(r"[A-Za-z0-9+/=_-]{120,}")
COLOR = re.compile(r"(?:rgba?|hsla?)\([^)]*\)")
ROLE = re.compile(r"\b(?:Owners?|Managers?|Teams?|Users?|Leads?|Engineers?|Studios?|Games|Software|Inc|Ltd|Corporation|Contributors|Authors|Developers)\b")
RULES = [
    ("email", re.compile(r"(?<![\w.%+-])[\w.%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")),
    ("phone", re.compile(r"(?<![\d.])(?:\+?\d{1,2}(?:[ .-]|(?=\())|\d{1,2}[ .-])?(?:\(\d{3}\)[ .-]?|\d{3}[ .-])\d{3}[ .-]?\d{4}(?!\d|\.\d)")),
    ("phone-run", re.compile(r"(?:tel:\+?|(?<![\w+])\+)\d{10,14}(?!\d|\.\d)", re.I)),
    ("email-spelled", re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}\s*(?:\[at\]|\(at\)|\{at\})\s*[A-Za-z0-9-]{1,63}(?:\s*(?:\[dot\]|\(dot\)|\.)\s*[A-Za-z0-9-]{1,63}){1,4}", re.I)),
    ("gov-id", re.compile(r"(?<!\d)\d{3}[- ]\d{3}[- ]\d{3}(?!\d)|(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")),
    ("postal-ca", re.compile(r"(?<![#\w])[ABCEGHJ-NPRSTVXY]\d[A-Z][ -]\d[A-Z]\d(?!\w)")),
    ("street", re.compile(r"\b\d{1,5}\s+[A-Z][a-z]+(?:\s[A-Z][a-z]+)?\s(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd|Crescent|Court|Ct)\b")),
    ("private-ip", re.compile(r"(?<![\d.])(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?!\d|\.\d|/\d{1,2}(?!\d))")),
    ("key", re.compile(r"(?<![A-Za-z0-9])(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{16,}|(?<![A-Za-z0-9])npm_[A-Za-z0-9]{36}|eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}|xapp-\d-[A-Za-z0-9-]{10,}|(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|hooks\.slack\.com/services/T[A-Za-z0-9]+/B[A-Za-z0-9]+/[A-Za-z0-9]{16,}|(?<![A-Za-z0-9])SK[0-9a-f]{32}(?![A-Za-z0-9])|(?<![A-Za-z0-9])SG\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{40,}|(?<![A-Za-z0-9])ya29\.[A-Za-z0-9_-]{20,}|(?i:Bearer)\s+[A-Za-z0-9._-]{20,}")),
    ("local-path", re.compile(r"(?i:[A-Za-z]:(?:\\{1,2}|/)(?:Users|Documents and Settings|VSCode)(?:\\{1,2}|/))[^\s\"'<>]{2,}|(?<![A-Za-z0-9])[A-Za-z]:\\{1,2}(?!Windows\\|Program Files)[A-Za-z0-9._ -]+\\{1,2}[A-Za-z0-9._ -]+|(?<![A-Za-z0-9\\])\\\\[A-Za-z0-9._-]+\\[A-Za-z0-9._$-]+|(?<![A-Za-z0-9])[A-Za-z]:/(?!Windows/|Program Files)[A-Za-z0-9._ -]+/[A-Za-z0-9._ -]+|/Users/[A-Za-z0-9._-]+(?![A-Za-z0-9._-])|/root/\.|/home/(?!user(?![A-Za-z0-9._-]))[A-Za-z0-9._-]+(?![A-Za-z0-9._-])")),
    ("credit-line", re.compile(r"\b(?:[Dd]esigned|[Cc]reated|[Ww]ritten|[Bb]uilt|[Mm]ade|[Ee]dited|[Cc]ompiled|[Pp]hotographed|[Dd]eveloped|[Pp]hotos?|[Ii]mage|[Cc]redit) by\s+[A-Z][a-z]+\s+(?:[A-Z]\.\s+)?[A-Z][a-z]+\b|\b(?:[Aa]uthor|[Bb]yline|[Dd]esigner|[Cc]redits?)\s*[:\u2013\u2014-]\s*[A-Z][a-z]+\s+[A-Z][a-z]+\b")),
    ("handle", re.compile(
        r"(?<![\w./@])@(?!(?:media|keyframes|import|supports|charset|layer|font-face|page|container"
        r"|case|pytest|parametrize|click|fixture|app|route|staticmethod|classmethod)\b)"
        r"([A-Za-z][A-Za-z0-9_]{2,30})(?![\w.@])"
    )),
    ("social-url", re.compile(r"https?://(?:www\.)?(?:twitter|x|instagram|facebook|linkedin)\.com/(?:in/)?[A-Za-z0-9._%-]+", re.I)),
    ("workplace", re.compile(r"(?i)\b(?:my employer|performance review|employee number|payroll stub|payslip|hr portal|workday login)\b")),
    ("handover", re.compile(r"(?i)\b(?:private handover|implementation handover|handover pdf|handover document|scopescribe handover)\b")),
    ("backup-leak", re.compile(r"(?i)\b(?:personal backup|private backup)\b")),
]

import html as _html, unicodedata
from urllib.parse import unquote as _unquote
_ZW = re.compile("[\u200b-\u200f\u2060\ufeff\u00ad]")
_HOMO = str.maketrans({"\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i", "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K", "\u041c": "M", "\u041d": "H", "\u041e": "O", "\u0420": "P", "\u0421": "C", "\u0422": "T", "\u0425": "X", "\u0406": "I", "\u2018": "'", "\u2019": "'", "\u02bc": "'", "\u201b": "'", "\u2032": "'", "\u00b4": "'", "`": "'", "\u02b9": "'", "\u02c8": "'", "\u0455": "s", "\u0458": "j", "\u03bf": "o", "\u03b1": "a"})
_ESC = re.compile(r"\\x([0-9a-fA-F]{2})|\\u([0-9a-fA-F]{4})|\\u\{([0-9a-fA-F]{1,6})\}|\\([0-9a-fA-F]{1,6}) ?")


def load_allow():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "privacy-allow.json")
    d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"contains": []}
    d["contains"] = [x for x in d.get("contains", []) if isinstance(x, str) and len(x.strip()) >= 3]
    return d


def _strip_comments(t):
    out, i = [], 0
    while True:
        a = t.find("<!--", i)
        b = t.find("-->", a + 4) if a >= 0 else -1
        if b < 0:
            out.append(t[i:])
            return "".join(out)
        out.append(t[i:a])
        i = b + 3


def _chr(h):
    n = int(h, 16)
    return chr(n) if n < 0x110000 else ""


def _fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.replace("\u2019", "'").replace("\u2018", "'").replace("\u02bc", "'").replace("\u201b", "'").replace("\u2032", "'").replace("\u00b4", "'").replace("`", "'").replace("\u02b9", "'").replace("\u02c8", "'").replace("\u00df", "ss").replace("\u1e9e", "SS")) if not unicodedata.combining(c))


def norm(t):
    _d = _ESC.sub(lambda m: _chr(m.group(1) or m.group(2) or m.group(3) or m.group(4)), t)
    if _d != t:
        t = t + chr(10) + _d
    t = t + (chr(10) + _strip_comments(t) if "<!--" in t else "")
    return _fold(re.sub("[\u2010-\u2015\u2212]", "-", re.sub("[\u3002\uff61]", ".", _ZW.sub("", unicodedata.normalize("NFKC", _unquote(_html.unescape(t)).translate(_HOMO))).translate(_HOMO))))


def files():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith(".pyc"):
                continue
            yield os.path.join(dp, f)


def read_text(p):
    b = open(p, "rb").read()
    if b[:4] in (bytes([255, 254, 0, 0]), bytes([0, 0, 254, 255])):
        return b.decode("utf-32", errors="replace")
    if b[:2] in (bytes([255, 254]), bytes([254, 255])) or (len(b) > 8 and b[1::2].count(0) > len(b) // 4):
        return b.decode("utf-16", errors="replace")
    if len(b) > 8 and b[0::2].count(0) > len(b) // 4:
        return b.decode("utf-16-be", errors="replace")
    if os.path.splitext(p)[1].lower() in SKIP_EXT:
        return b.decode("latin-1")
    return b.decode("utf-8", errors="replace")


_RETINA = re.compile(r"@\d(?:\.\d+)?x(?=\.)")


_POLICY = frozenset({
    "PRIVACY.md", "FRAMEWORK.md", "STAGE0-BASELINE.md", "STAGE0-OWNER.md", "STAGE0-ROLLBACK.md",
    "BACKLOG.md", "AGENTS.md", "README.md", "SECURITY.md", "CONTRIBUTING.md",
})


def skip_hit(kind, hit, text, mstart, rel):
    low = hit.lower()
    window = text[max(0, mstart - 50):mstart + len(hit) + 50].lower()
    r = rel.replace("\\", "/")
    if r.endswith("check_privacy.py"):
        return True
    if kind in ("handover", "backup-leak") and (
        r in _POLICY
        or r.endswith("check_privacy.py")
        or r.startswith(("docs/", "site/scripts/", "builder/", ".github/"))
    ):
        return True
    if kind == "email" and re.search(r"@example\.(com|org|net)$|^noreply@anthropic\.com$|^(\d+\+)?shfqrkhn@users\.noreply\.github\.com$", hit, re.I):
        return True
    if kind == "email" and re.search(r"@[\d.]+x?\.(png|svg|jpg|css|js|woff2?)$", hit, re.I):
        return True
    if kind == "private-ip" and rel.split(os.sep)[0] == "docs":
        return True
    if kind == "credit-line" and ROLE.search(hit):
        return True
    _cr = r
    if kind == "email" and (
        _cr.startswith("docs/design/concepts/")
        or _cr.startswith("design/concepts/")
        or _cr.startswith("scripts/visual-baselines/")
    ):
        return True
    _rel = rel.replace("\\", "/")
    _HANDLE_VENDOR = (
        "@license", "@preserve", "@param", "@returns", "@throws", "@type", "@typedef", "@unknown",
        "@annually", "@daily", "@hourly", "@monthly", "@reboot", "@weekly", "@yearly",
    )
    if kind == "handle" and (
        mstart > 0 and text[mstart - 1] == '"' and re.fullmatch(r"@[a-z0-9_]+", hit)
        or text[max(0, mstart - 7):mstart].endswith(("code>", "<code>"))
        or r.startswith("builder/") and r.endswith(".py")
        or r.startswith("site/scripts/")
        or rel.replace("\\", "/").endswith((".toml", ".css"))
        or _rel.endswith(".html") and _rel.split("/", 1)[0] in ("apps", "games", "tools", "courses")
        or hit.lower() in _HANDLE_VENDOR
        or "github.com" in window
        or "users.noreply" in window
        or "noreply.github.com" in window
        or hit.startswith(("@@", "@media", "@keyframes", "@container"))
        or (mstart + len(hit) < len(text) and text[mstart + len(hit)] in "/.-")
    ):
        return True
    if kind == "social-url" and "github.com" in window:
        return True
    return False


def main():
    allow = [a.lower() for a in load_allow().get("contains", [])]
    problems = []
    if not os.path.isdir(ROOT):
        print("FAIL the folder to scan does not exist: " + ROOT)
        return 1
    scanned = 0
    for p in files():
        scanned += 1
        rel = os.path.relpath(p, ROOT)
        try:
            text = read_text(p)
        except OSError:
            continue
        raw = norm(text)
        text = COLOR.sub(" ", BLOB.sub(lambda k: " " if len(set(k.group(0))) >= 12 else k.group(0), raw))
        shown = rel.replace("\\", "/")
        binary = os.path.splitext(p)[1].lower() in SKIP_EXT
        for kind, rx in RULES:
            if kind in ("email", "phone", "phone-run", "key", "local-path") and any(
                rx.search(norm(_RETINA.sub("", _part) if kind == "email" else _part))
                for _part in rel.replace(chr(92), "/").split("/")
            ):
                problems.append("%s: %s: the file name carries personal data" % (shown, kind))
            if binary and kind not in ("email", "key", "local-path"):
                continue
            body = text
            if kind == "key":
                scan_text = EMBED.sub(r"\1", raw)
            else:
                scan_text = text
            for m in rx.finditer(scan_text):
                hit = m.group(0)
                if binary and kind == "owner-name" and len(hit) < 5:
                    continue
                if skip_hit(kind, hit, scan_text, m.start(), rel):
                    continue
                low = hit.lower()
                if any(a in low for a in allow):
                    continue
                ctx = scan_text[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")
                if os.environ.get("CI"):
                    hit, ctx = "[hidden in CI]", "[context hidden in CI]"
                problems.append("%s: %s: %r ... %s" % (shown, kind, hit[:60], ctx[:100]))
    if scanned == 0:
        print("FAIL no file was scanned in " + ROOT + ": a moved or renamed folder must not shrink the gate")
        return 1
    if problems:
        print("\n".join("FAIL " + x for x in problems[:60]))
        print("privacy gate: %d problem(s)" % len(problems))
        return 1
    print("privacy gate: OK (pattern rules)")
    return 0


if __name__ == "__main__":
    sys.exit(main())