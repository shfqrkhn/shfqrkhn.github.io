"""Agent rule 10: hub registry title matches each built page; slug or alias changes need migration."""
import json
import os
import re
import subprocess
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.join(HOME, "site")
REG = os.path.join(HOME, "builder", "registry.json")
ROLLOUT = os.path.join(HOME, "site", "scripts", "demo-rollout.json")
TITLE_RE = re.compile(r"<title[^>]*>([^<]+)</title>", re.I)
OMNI_TITLE = re.compile(r'class="omni-title"[^>]*>([^<]+)<', re.I)
H1_RE = re.compile(r"<h1[^>]*>([^<]+)</h1>", re.I)

# Known legacy title drifts (warn until each app's rebuild lands).
LEGACY_TITLE_DRIFT = frozenset(
    {
        "tickletodo-tasks",
        "noodlenudge-journal",
        "pennyplanner-budget",
        "riffready-music-practice",
        "humhaven-radio",
        "meetingmediator-sessions",
        "promptplayground-ai-chat",
        "trendtracker-charts",
        "reciperolodex-recipes",
    }
)


def visible_title(html):
    m = OMNI_TITLE.search(html)
    if m:
        return m.group(1).strip()
    m = H1_RE.search(html)
    if m:
        return m.group(1).strip()
    m = TITLE_RE.search(html)
    if m:
        return m.group(1).strip().split("|")[0].strip()
    return ""


def hard_fail_ids():
    if not os.path.isfile(ROLLOUT):
        return set()
    data = json.load(open(ROLLOUT, encoding="utf-8"))
    return set(data.get("rebuilt") or []) | set(data.get("injected_reset") or []) | set(data.get("new_apps") or [])


def resolve_base_ref(cli_ref=None):
    if os.environ.get("REGISTRY_SKIP_BASE", "").strip().lower() in ("1", "true", "yes"):
        return None
    ref = (cli_ref or os.environ.get("REGISTRY_BASE_REF") or "").strip()
    if not ref:
        base = (os.environ.get("GITHUB_BASE_REF") or "").strip()
        if base:
            ref = base if base.startswith("origin/") else "origin/%s" % base
    elif not ref.startswith("origin/") and not ref.startswith("refs/") and "/" not in ref:
        ref = "origin/%s" % ref
    if not ref:
        return None
    ok = subprocess.run(
        ["git", "rev-parse", "--verify", "%s^{commit}" % ref],
        cwd=HOME,
        capture_output=True,
    ).returncode == 0
    return ref if ok else None


def load_base_registry(ref):
    if not ref:
        return None
    try:
        raw = subprocess.check_output(["git", "show", "%s:builder/registry.json" % ref], cwd=HOME, text=True)
        return json.loads(raw)
    except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError):
        return None


def old_slug_alias_message(bp, p):
    """When slug changes, the old kind/slug address must appear in aliases (not skipped when aliases exist)."""
    old_slug = bp.get("slug")
    new_slug = p.get("slug")
    if not old_slug or old_slug == new_slug:
        return None
    kind = bp.get("kind") or p.get("kind") or "apps"
    old_addr = "%s/%s" % (kind, old_slug)
    if old_addr in (p.get("aliases") or []):
        return None
    return "%s: slug changed %r -> %r without alias %s (add old address to aliases)" % (
        p.get("id", "?"),
        old_slug,
        new_slug,
        old_addr,
    )


def main():
    cli_ref = None
    argv = sys.argv[1:]
    if "--base-ref" in argv:
        cli_ref = argv[argv.index("--base-ref") + 1]
    base_ref = resolve_base_ref(cli_ref)
    reg = json.load(open(REG, encoding="utf-8"))
    pages = {p["id"]: p for p in (reg["pages"] if isinstance(reg, dict) else reg)}
    base_reg = load_base_registry(base_ref) if base_ref else None
    base_pages = {}
    if base_reg:
        base_pages = {p["id"]: p for p in (base_reg.get("pages") or base_reg)}
    elif base_ref:
        print("WARN registry hub: base ref %r missing builder/registry.json; skipping base compare" % base_ref)
    else:
        print("registry hub gate: base compare skipped (no base ref; OK for shallow CI or push)")
    hard = hard_fail_ids()
    warns, fails = [], []
    hub = open(os.path.join(ROOT, "index.html"), encoding="utf-8", errors="replace").read()
    for pid, p in pages.items():
        if p.get("archived") or p.get("form") == "remote":
            continue
        title = (p.get("title") or "").strip()
        kind = p.get("kind", "apps")
        slug = p.get("slug")
        if not slug or not title:
            continue
        path = os.path.join(ROOT, kind, slug, "index.html")
        if not os.path.isfile(path):
            continue
        html = open(path, encoding="utf-8", errors="replace").read()
        doc_title = TITLE_RE.search(html)
        doc_val = doc_title.group(1).strip().split("|")[0].strip() if doc_title else ""
        vis = visible_title(html)
        strict = pid in hard
        if doc_val and doc_val != title and title not in doc_val and doc_val not in title:
            msg = "%s: registry title %r vs app <title> %r" % (pid, title, doc_val)
            if strict:
                fails.append(msg)
            elif pid not in LEGACY_TITLE_DRIFT:
                warns.append(msg)
            else:
                warns.append(msg)
        elif vis and vis != title and title not in vis and vis not in title:
            msg = "%s: registry title %r vs visible %r" % (pid, title, vis)
            if strict:
                fails.append(msg)
            else:
                warns.append(msg)
        bp = base_pages.get(pid)
        if bp:
            slug_msg = old_slug_alias_message(bp, p)
            if slug_msg:
                if strict:
                    fails.append(slug_msg)
                else:
                    warns.append(slug_msg)
            if (bp.get("title") or "").strip() != title and not p.get("former_names"):
                warns.append("%s: title changed without former_names (add migration)" % pid)
        fn = p.get("former_names") or []
        al = p.get("aliases") or []
        if fn and not al:
            msg = "%s: former_names without aliases (storage-map migration required)" % pid
            if strict:
                fails.append(msg)
            else:
                warns.append(msg)
    for w in warns:
        print("WARN " + w)
    for f in fails:
        print("FAIL " + f)
    if fails:
        print("registry hub gate: %d failure(s)" % len(fails))
        return 1
    print("registry hub gate: OK (%d warns)" % len(warns))
    return 0


if __name__ == "__main__":
    sys.exit(main())