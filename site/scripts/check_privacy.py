"""Privacy gate for Omnevum. Standard library only.
Run from anywhere: python site/scripts/check_privacy.py   (optional: --root <folder>)

Catches emails, phones, addresses, government ids, keys, local paths, credit lines, handles,
workplace leaks, handover references, and related shapes. Allowed: quotes, licence credits,
public org and product names (privacy-allow.json).

Private names: set PRIVACY_NAMES (newline-separated) in CI from the repository secret of the same name.
Local runs may use builder/privacy_names.txt (git-ignored) when not in CI. The list is read in memory only;
never log a matched name (file, line, and 'private name match' only). When no list is available, the check
is skipped with a warning (fork pull requests without secrets; runs on main use the secret).
"""
import gzip
import zlib
import functools, hashlib, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _has_github_noreply_email(text):
    """Recognize GitHub's noreply email domain only as a complete email address."""
    return re.search(r"(?<![\w.+-])[\w.+-]+@users\.noreply\.github\.com(?![\w.-])", text, re.I) is not None


if "--root" in sys.argv:
    i = sys.argv.index("--root") + 1
    if i >= len(sys.argv) or sys.argv[i].startswith("--"):
        print("usage: check_privacy.py [--root <folder>]"); sys.exit(2)
    ROOT = os.path.abspath(sys.argv[i])
elif "--names" in sys.argv:
    print("usage: check_privacy.py [--root <folder>]  (--names is removed; use PRIVACY_NAMES or privacy_names.txt)"); sys.exit(2)
JOBS = min(os.cpu_count() or 1, 8)
if "--jobs" in sys.argv:
    i = sys.argv.index("--jobs") + 1
    if i >= len(sys.argv) or not sys.argv[i].isdigit():
        print("usage: check_privacy.py [--jobs <count>]"); sys.exit(2)
    JOBS = min(max(int(sys.argv[i]), 1), 60)
for _a in sys.argv[1:]:
    if _a.startswith("--") and _a not in ("--root", "--jobs"):
        print("usage: check_privacy.py [--root <folder>]  (unknown option %s)" % _a); sys.exit(2)
SKIP_DIRS = {".git"}
SKIP_EXT = {".pyc", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".woff", ".woff2", ".ico"}
# Packed numbers, not text (3D shapes written by builder/make_talktofit.py): random bytes there look like handles and
# email addresses, so the pattern rules skip the content of these exact files. The file name and the private-name list
# are still checked, and a changed file has another hash and is read as text again.
BINARY_DATA = {
    "0ce7a2a3fb58d7761cc90121185db8f28f53f0021d1e680f524fa02201a01d58",  # talktofit/clips/barbell-hip-thrust-male.bin.gz
    "7ca7a6a0aaa20447a752425c931eaf80e3955484e8b7398dbb668a9363b8f4d7",  # talktofit/clips/dumbbell-seated-overhead-press-female.bin.gz
    "70ab111a6506f2a256bc0d5711a844ee9eb06f2d363b02f84b9e594293c05a87",  # talktofit/clips/dumbbell-seated-overhead-press-male.bin.gz
    "aba6d3427a84a7a953b3a82a7a585e18d3aa7e670f6de48cfc885550fdc255a1",  # talktofit/clips/front-plank-on-elbows-male.bin.gz
    "326a97a0eb1c3ce5f5af6037ce49c003211a7ac7803e177ee3c4ff48a21fdfdd",  # talktofit/clips/lat-pulldown-female.bin.gz
    "96415f766cb6eeb97e88d9dda50cb1f47ae1a31c157606cce2facd2cf2a96451",  # talktofit/clips/lat-pulldown-male.bin.gz
    "0a17c23fb0e899bffadafbcf98e2f41ce499c96f635abd304367ddcb859bf95f",  # talktofit/equipment/bar-heavy.bin.gz
    "cbefad2facb18a46055b3edc093d085e9fca13db3e6326fbbed4f5b88ec60e64",  # talktofit/equipment/gym-cable-column.bin.gz
    "3f0cabe5528d8b742bc7b2c6c285c41bbb68ad57d0afcf11de5c15fa9f4313cc",  # talktofit/equipment/gym-lat-pulldown.bin.gz
    "34fc1e4bc9fb9a0f7d6d36714f6ac9870cb2db1612a14fb3239fd8ef17c72998",  # talktofit/equipment/gym-seated-leg-curl.bin.gz
    "736249b8d557f7f5e0b7cb0112d51a1d14d02049e8137b5eace434d08f05d59b",  # talktofit/equipment/set-b1de100f4718.bin.gz
    "1e8fbd0724408c8fa2c2f86ac4b8267cf7f44250fa367c51927aa8dd00925062",  # talktofit/equipment/set-ba75372099a1.bin.gz
    "8ae2d35cf2c8b999cb2555e6d2b46a8c87b7d5bdf11dd832742f0e60c1c5b1e0",  # talktofit/rigs/body-grip-female.bin.gz
    "a3e909ac7bc10207217a78d47773486e7657004e5dbcb0b988e68d86ef9b0491",  # talktofit/rigs/body-grip-male.bin.gz
    "176296140c7e7680f607d6932b7840f9fba6a698d036b749dceda5b60d5c33af",  # talktofit/rigs/body-overhead-female.bin.gz
    "cc4674e6d649f5056ae1b74f5ac7b14b09d34d6e7f1da038c969dad4380b6400",  # talktofit/rigs/body-overhead-male.bin.gz
    "26344528ecd3b3b121a30c468555d5b6717d42e91a3957071fb07c04ffaf7a29",  # talktofit/rigs/body-palm-female.bin.gz
    "4af2a95f8736692881603632a026c28ebc8931796d26c23f8cbf9dcdbfca7850",  # talktofit/rigs/body-palm-male.bin.gz
}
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
        r"([A-Za-z][A-Za-z0-9_]{2,30})(?![\w@]|\.\w)"
    )),
    ("social-url", re.compile(r"https?://(?:www\.)?(?:twitter|x|instagram|facebook|linkedin)\.com/(?:in/)?[A-Za-z0-9._%-]+|https?://(?:www\.)?(?:tiktok\.com|threads\.net)/@[A-Za-z0-9._-]+|https?://bsky\.app/profile/[A-Za-z0-9._:-]+|https?://(?:www\.|old\.)?reddit\.com/u(?:ser)?/[A-Za-z0-9_-]+|https?://(?!(?:www\.|m\.)?(?:youtube\.com|medium\.com|registry\.npmjs\.org|npmjs\.com|unpkg\.com|cdn\.jsdelivr\.net|esm\.sh)/)[a-z0-9.-]+\.[a-z]{2,}/@[A-Za-z0-9_]{2,30}(?![\w/.-])", re.I)),
    ("name-mark", re.compile(r"(?:\u00a9|\([cC]\)|\b[Cc]opyright\b|\bCOPYRIGHT\b)\s*(?:\([cC]\)\s*)?(?:\d{4}(?:\s*[-\u2013]\s*\d{4})?\s*,?\s*)?(?:(?:[A-Z]\.\s*){1,3}[A-Z][a-z]+|[A-Z][a-z]+\s+(?:[A-Z]\.\s*){0,2}[A-Z][a-z]+)\b")),
    ("geo", re.compile(r"(?<![\d.])-?(?:[1-8]?\d)\.\d{4,}\s*,\s*-?(?:1[0-7]\d|\d{1,2})\.\d{4,}(?![\d.])")),
    ("workplace", re.compile(r"(?i)\b(?:my employer|performance review|employee number|payroll stub|payslip|hr portal|workday login)\b")),
    ("handover", re.compile(r"(?i)\b(?:private handover|implementation handover|handover pdf|handover document|scopescribe handover)\b")),
    ("backup-leak", re.compile(r"(?i)\b(?:personal backup|private backup)\b")),
]

import html as _html, unicodedata
from urllib.parse import unquote as _unquote
_ZW = re.compile("[\u200b-\u200f\u2060\ufeff\u00ad]")
_HOMO = str.maketrans({"\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i", "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K", "\u041c": "M", "\u041d": "H", "\u041e": "O", "\u0420": "P", "\u0421": "C", "\u0422": "T", "\u0425": "X", "\u0406": "I", "\u2018": "'", "\u2019": "'", "\u02bc": "'", "\u201b": "'", "\u2032": "'", "\u00b4": "'", "`": "'", "\u02b9": "'", "\u02c8": "'", "\u0455": "s", "\u0458": "j", "\u03bf": "o", "\u03b1": "a"})
_ESC = re.compile(r"\\x([0-9a-fA-F]{2})|\\u([0-9a-fA-F]{4})|\\u\{([0-9a-fA-F]{1,6})\}|\\([0-9a-fA-F]{1,6}) ?")
_WB = r"(?<![A-Za-z0-9_])"
_WB_END = r"(?![A-Za-z0-9_])"


def load_allow():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "privacy-allow.json")
    d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"contains": []}
    d["contains"] = [x for x in d.get("contains", []) if isinstance(x, str) and len(x.strip()) >= 3 and re.search("[A-Za-z]", x)]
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


def parse_private_names(raw):
    out = []
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if len(line) >= 2:
            out.append(line)
    return out


def load_private_names():
    """Read the private name list in memory only (env or local git-ignored file)."""
    if "PRIVACY_NAMES" in os.environ:
        raw = os.environ.get("PRIVACY_NAMES") or ""
        if not raw.strip():
            return [], "empty"
        return parse_private_names(raw), "env"
    if os.environ.get("CI") == "true" or os.environ.get("GITHUB_ACTIONS") == "true":
        return None, "missing"
    local = os.path.join(ROOT, "builder", "privacy_names.txt")
    if os.path.isfile(local):
        return parse_private_names(open(local, encoding="utf-8").read()), "local"
    return None, "missing"


def warn_private_names_unconfigured(name_src):
    """CI warn-only: pattern gates still run; name list pass is off (never a hard fail)."""
    if name_src not in ("missing", "empty"):
        return
    msg = (
        "PRIVACY_NAMES is not configured in this run. Pattern privacy gates still run; "
        "private-name list matching is not performed."
    )
    print("WARN " + msg)
    if not (os.environ.get("CI") == "true" or os.environ.get("GITHUB_ACTIONS") == "true"):
        return
    flag = os.path.join(os.environ.get("RUNNER_TEMP") or "/tmp", "privacy_names_notice.done")
    if os.path.isfile(flag):
        return
    try:
        open(flag, "w", encoding="utf-8").close()
    except OSError:
        return
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as out:
        out.write("\n## Private name list (warn)\n\n")
        out.write("- %s\n" % msg)
        out.write("- Optional: enable the private name-list pass with `PRIVACY_NAMES` in Actions or `builder/privacy_names.txt` locally (V-03).\n")


def _name_patterns(name):
    """Word-boundary patterns plus common initial forms (bare initials: case-sensitive, dots required)."""
    folded = _fold(name)
    parts = [p for p in re.split(r"\s+", folded.strip()) if len(p) >= 2]
    if not parts:
        return []
    pats = []
    if len(parts) == 1:
        pats.append(re.compile(_WB + re.escape(parts[0]) + _WB_END, re.I))
        return pats
    full = _WB + r"\s+".join(re.escape(p) for p in parts) + _WB_END
    pats.append(re.compile(full, re.I))
    first, last = parts[0], parts[-1]
    fi, li = re.escape(first[0]), re.escape(last[0])
    pats.append(re.compile(_WB + fi + r"\.?\s+" + re.escape(last) + _WB_END, re.I))
    pats.append(re.compile(_WB + re.escape(first) + r"\s+" + li + r"\.?" + _WB_END, re.I))
    if len(parts) == 2:
        # bare initials: case-sensitive, both dots required ("Z.Q." matches; "zq" and "ZQ" do not)
        pats.append(re.compile(_WB + re.escape(first[0].upper()) + r"\.\s*" + re.escape(last[0].upper()) + r"\." + _WB_END))
    elif len(parts) > 2:
        mids = "".join(r"(?:\s+" + re.escape(mid[0]) + r"\.?)?" for mid in parts[1:-1])
        pats.append(re.compile(_WB + fi + r"\.?" + mids + r"\s+" + re.escape(last) + _WB_END, re.I))
    return pats


def _compile_names(names):
    compiled = []
    for n in names:
        compiled.extend(_name_patterns(n))
    return compiled


def name_hits(compiled, p):
    rel = os.path.relpath(p, ROOT).replace("\\", "/")
    skip_tail = ("check_privacy.py", "privacy_names.txt", "test_privacy_names.py", "test_privacy_bypasses.py")
    if rel.endswith(skip_tail) or rel == "builder/privacy_names.txt":
        return []
    try:
        text = read_text(p)
    except (OSError, ValueError):   # pattern_hits reports the damaged file
        return []
    problems = []
    for i, line in enumerate(norm(text).splitlines(), 1):
        for pat in compiled:
            if pat.search(line):
                problems.append("%s:%d: private name match" % (rel, i))
                break
    return problems


def scan_private_names(names, problems, each=map):
    compiled = _compile_names(names)
    if not compiled:
        return
    for hits in each(functools.partial(name_hits, compiled), list(files())):
        problems.extend(hits)


def files():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith(".pyc"):
                continue
            yield os.path.join(dp, f)


def read_text(p):
    b = open(p, "rb").read()
    if b[:2] == bytes([31, 139]):  # gzip: scan what it holds
        try:
            b = gzip.decompress(b)
        except (OSError, EOFError, zlib.error):
            raise ValueError("damaged gzip")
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
    "PRIVACY.md", "STAGE0-BASELINE.md", "STAGE0-OWNER.md", "STAGE0-ROLLBACK.md",
    "BACKLOG.md", "README.md", "SECURITY.md", "CONTRIBUTING.md",
})


def _userscript_key(text, mstart):
    """True for the key of a userscript header line ("// @match ..."), which is syntax, not a handle."""
    line = text[text.rfind("\n", 0, mstart) + 1:mstart]
    # an item page shows the script inside markup, so the header's first line may follow a tag
    return bool(re.search(r"(?:^|>)[ \t]*//[ \t]*$", line)) and \
        text.rfind("==UserScript==", 0, mstart) > text.rfind("==/UserScript==", 0, mstart)


def skip_hit(kind, hit, text, mstart, rel):
    low = hit.lower()
    window = text[max(0, mstart - 50):mstart + len(hit) + 50].lower()
    r = rel.replace("\\", "/")
    if r.endswith("check_privacy.py") or r.endswith("builder/selftest.py"):
        return True
    if kind in ("handover", "backup-leak") and (
        r in _POLICY
        or r.endswith(("check_privacy.py", "PRIVACY.md"))
        or r.startswith(("docs/", "site/scripts/", "builder/", ".github/", "site/docs/"))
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
    if kind == "email" and _cr.startswith("scripts/visual-baselines/"):
        return True
    _rel = rel.replace("\\", "/")
    _HANDLE_VENDOR = (
        "@license", "@preserve", "@param", "@returns", "@throws", "@type", "@typedef", "@unknown",
        "@annually", "@daily", "@hourly", "@monthly", "@reboot", "@weekly", "@yearly",
    )
    if kind == "handle" and (
        hit.lower() in ("@context", "@type", "@id", "@graph", "@value", "@language", "@list", "@set", "@vocab", "@base", "@reverse", "@index", "@container", "@nest", "@version", "@protected", "@direction", "@included", "@json", "@none", "@prefix", "@propagate", "@import", "@binding", "@group", "@location", "@property", "@builtin", "@vertex", "@fragment", "@compute", "@workgroup_size", "@interpolate", "@must_use", "@children")
        or hit.lower() == "@shfqrkhn"
        or r.endswith("CODEOWNERS")
        or r.startswith("builder/") and r.endswith(".py")
        or r.startswith("site/scripts/")
        or rel.replace("\\", "/").endswith((".toml", ".css"))
        or re.match(r"(?:sources/nesteggninja/src/bundle/|sources/engine/)", _rel)
        or hit.lower() in _HANDLE_VENDOR
        or re.search(r"github\.com/[\w.-]*$", text[max(0, mstart - 40):mstart], re.I)
        or _has_github_noreply_email(window)
        or hit.startswith(("@@", "@media", "@keyframes", "@container"))
        or (mstart + len(hit) + 1 < len(text) and text[mstart + len(hit)] in "/.-" and text[mstart + len(hit) + 1].isalnum())
    ):
        return True
    if kind == "handle" and _userscript_key(text, mstart):
        return True
    if kind == "handle" and re.search(r"copyright|licen[cs]e", window):
        return True
    if kind == "name-mark" and (ROLE.search(hit) or "omnevum" in low or re.search(r"\d{4}\s*,?\s*the\s|\bthe\s+[a-z]+$|platforms|licen[cs]e|\bmit\b|\bofl\b|apache|\bsil\b|\(c\)", low + " " + window)
                               or re.search(r"\bcontributors\b", window)
                               or r.endswith(("LICENSE", "LICENSES.md", "THIRD-PARTY-NOTICES.md", "LICENSE.txt")) or "/bundle/" in r):
        return True
    if kind == "geo" and (r.endswith((".html", ".js", ".css", ".svg")) or not re.search(r"\b(?:lat|lng|lon|gps|coord|location|geo|home|address)", window)):
        return True
    if kind == "social-url" and re.match(r"https?://(?:www\.)?github\.com/", hit, re.I):
        return True
    # Public airport coordinates in bundled data: the digits right after a lat/lng/lon key are a place, not a phone.
    if kind == "phone" and re.search(r"\b(?:lat|lng|lon|latitude|longitude)[\"']?\s*:\s*-?\s*$", text[max(0, mstart - 24):mstart].lower()):
        return True
    # Number runs inside SVG geometry attributes (viewBox / path data) are drawing coordinates, not government ids.
    if kind == "gov-id" and re.search(r'\b(?:viewBox|d)\s*=\s*"[^"]*$', text[max(0, mstart - 200):mstart]):
        return True
    # Attribution addresses in bundled licence texts are public credits, not private correspondence.
    if kind == "email" and re.search(r"copyright|licen[cs]e|permission is hereby|developed by", window):
        return True
    if kind == "street" and "free software foundation" in window:
        return True
    if kind == "credit-line" and re.search(r"licen[cs]e|\bgpl\b|permission|signature", window):
        return True
    # A backslash run right after '[' is a regex character class, not a local path.
    if kind == "local-path" and "[" in text[max(0, mstart - 4):mstart] and "]" not in text[max(0, mstart - 4):mstart]:
        return True
    return False


_TEST_FIXTURES = frozenset({
    "builder/test_privacy_bypasses.py",
    "builder/test_privacy_names.py",
})


def pattern_hits(allow, p):
    problems = []
    rel = os.path.relpath(p, ROOT)
    if rel.replace("\\", "/") in _TEST_FIXTURES:
        return problems
    try:
        text = read_text(p)
    except OSError:
        return problems
    except ValueError:
        return ["%s: a gzip file that cannot be unpacked cannot be checked" % rel.replace("\\", "/")]
    raw = norm(text)
    text = COLOR.sub(" ", BLOB.sub(lambda k: " " if len(set(k.group(0))) >= 12 else k.group(0), raw))
    shown = rel.replace("\\", "/")
    binary = os.path.splitext(p)[1].lower() in SKIP_EXT
    numbers = False
    if p.endswith(".bin.gz"):
        with open(p, "rb") as fh:
            numbers = hashlib.sha256(fh.read()).hexdigest() in BINARY_DATA
    for kind, rx in RULES:
        if kind in ("email", "phone", "phone-run", "key", "local-path") and any(
            rx.search(norm(_RETINA.sub("", _part) if kind == "email" else _part))
            for _part in rel.replace(chr(92), "/").split("/")
        ):
            problems.append("%s: %s: the file name carries personal data" % (shown, kind))
        if numbers or binary and kind not in ("email", "key", "local-path"):
            continue
        if kind == "key":
            # Scan the blob-masked text, as the other rules do: a key-shaped substring
            # inside a long base64 run (packed app data) is not a key. Standalone keys
            # still match, and the secrets gate scans the raw files separately.
            scan_text = EMBED.sub(r"\1", text)
        else:
            scan_text = text
        for m in rx.finditer(scan_text):
            hit = m.group(0)
            if skip_hit(kind, hit, scan_text, m.start(), rel):
                continue
            low = hit.lower()
            if low.strip() in allow or any(
                a in low for a in allow if " " in a
            ):
                continue
            ctx = scan_text[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")
            if os.environ.get("CI"):
                hit, ctx = "[hidden in CI]", "[context hidden in CI]"
            problems.append("%s: %s: %r ... %s" % (shown, kind, hit[:60], ctx[:100]))
    return problems


def _set_root(root):
    global ROOT
    ROOT = root


class _mapper:
    """An ordered map over files: in this process, or spread over jobs processes."""

    def __init__(self, jobs):
        self.pool = ProcessPoolExecutor(jobs, initializer=_set_root, initargs=(ROOT,)) if jobs > 1 else None

    def __enter__(self):
        return self.pool.map if self.pool else map

    def __exit__(self, *exc):
        if self.pool:
            self.pool.shutdown()


def main(jobs=1):
    allow = [a.lower() for a in load_allow().get("contains", [])]
    problems = []
    names, name_src = load_private_names()
    if names is None or (not names and name_src in ("missing", "empty")):
        warn_private_names_unconfigured(name_src)
    if not os.path.isdir(ROOT):
        print("FAIL the folder to scan does not exist: " + ROOT)
        return 1
    found = list(files())
    scanned = len(found)
    with _mapper(jobs) as each:
        for hits in each(functools.partial(pattern_hits, allow), found):
            problems.extend(hits)
        if names:
            scan_private_names(names, problems, each)
    if scanned == 0:
        print("FAIL no file was scanned in " + ROOT + ": a moved or renamed folder must not shrink the gate")
        return 1
    if problems:
        print("\n".join("FAIL " + x for x in problems[:60]))
        print("privacy gate: %d problem(s)" % len(problems))
        return 1
    tail = "privacy gate: OK (pattern rules"
    if names:
        tail += " and private name list)"
    elif names is None or (not names and name_src in ("missing", "empty")):
        tail += "; private name list not configured)"
    else:
        tail += ")"
    print(tail)
    return 0


if __name__ == "__main__":
    sys.exit(main(JOBS))
