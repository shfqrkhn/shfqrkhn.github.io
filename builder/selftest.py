"""Omnevum self-test: proves the framework works, and that its guards really fail when they should.
Run:  python builder/selftest.py
Checks: (1) the build is idempotent (two builds, identical output), (2) a broken registry is refused with a plain message,
(3) the privacy gate catches planted personal data, (4) the page generator renders valid pages, (5) every gate passes on the real site,
(6) archive and restore, rename, bundle and remote forms, and the converge scripts' planted defects, (7) the browser tests pass when Playwright is installed. The code numbers its checks 1 to 6 with sub-steps."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True
OM = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(OM)
sys.path.insert(0, OM)
os.environ["OMNEVUM_BUILDER"] = OM
from paths import OUT
PY = [sys.executable, "-B"]
_ap = argparse.ArgumentParser()
_ap.add_argument("--no-playwright", action="store_true", help="skip browser jobs (CI runs them in parallel)")
_ap.add_argument("--shard", type=int, default=None, help="run one CI shard only (0..shards-1)")
_ap.add_argument("--shards", type=int, default=4, help="shard count for parallel CI")
_ap.add_argument(
    "--ci-skip-gate-pass",
    action="store_true",
    help="skip section 5 gate re-pass (build.py already ran gates in CI)",
)
_args = _ap.parse_args()
_t0 = time.time()
_last_t = _t0
results = []
_CI_ARTIFACT = os.environ.get("OMNEVUM_CI_SITE_ARTIFACT") == "1"
_BUDGET = int(os.environ.get("OMNEVUM_SELFTEST_MAX_SEC", "0") or "0")


def shard_on(n):
    return _args.shard is None or _args.shard == n


def ok(name, cond, detail=""):
    global _last_t
    elapsed = time.time() - _last_t
    _last_t = time.time()
    results.append((cond, name))
    suffix = (("  " + detail) if detail and not cond else "") + " (%.1fs)" % elapsed
    print(("PASS " if cond else "FAIL ") + name + suffix)
    _check_budget(name)


def _check_budget(hint=""):
    if _BUDGET and time.time() - _t0 > _BUDGET:
        print(
            "FAIL selftest wall budget exceeded (%ss); last stage: %s"
            % (_BUDGET, hint or "unknown")
        )
        sys.exit(124)


def run(args, cwd=None, timeout=600):
    """Run a checker; default timeout 10 minutes so CI cannot hang forever."""
    try:
        return subprocess.run(PY + args, capture_output=True, text=True, cwd=cwd, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        class _R:
            returncode = 124
            stdout = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            stderr = (e.stderr or b"").decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        _R.stdout += "\nTIMEOUT after %ss: %s" % (timeout, " ".join(args[-1:] if args else []))
        return _R()


def tree_hash(root):
    h = hashlib.sha256()
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in (".git", "__pycache__"))
        for f in sorted(fn):
            p = os.path.join(dp, f)
            if os.path.relpath(p, root).replace(os.sep, "/") == "docs/FRAMEWORK.md":
                continue  # a generated copy of the framework note; it carries a date that moves with the calendar
            h.update(os.path.relpath(p, root).encode()); h.update(open(p, "rb").read())
    return h.hexdigest()


regp = os.path.join(OM, "registry.json")
_notep = os.path.join(os.path.dirname(OM), "docs", "FRAMEWORK.md")
_note_before = open(_notep, "rb").read() if os.path.isfile(_notep) else None

if shard_on(0):
    # 1. idempotent build (CI artifact mode: one extra build must match uploaded site/)
    if _CI_ARTIFACT and os.path.isdir(OUT):
        t1 = tree_hash(OUT)
        r2 = run([os.path.join(OM, "build.py")])
        t2 = tree_hash(OUT)
        ok("build succeeds after CI artifact", r2.returncode == 0, r2.stdout[-300:])
        ok("build is idempotent (identical output)", t1 == t2)
    else:
        r1 = run([os.path.join(OM, "build.py")])
        t1 = tree_hash(OUT)
        r2 = run([os.path.join(OM, "build.py")])
        t2 = tree_hash(OUT)
        ok("build succeeds twice", r1.returncode == 0 and r2.returncode == 0, (r1.stdout + r2.stdout)[-300:])
        ok("build is idempotent (identical output)", t1 == t2)

    # 1c. renaming is safe: the name changes in visible text and safe attributes only, never in scripts, styles or identifiers
    sys.path.insert(0, OM)
    import rename as _rn

    sample = (
        '<!doctype html><html><head><title>Old Name</title><meta name="description" content="Old Name helps you">'
        '<meta name="viewport" content="Old Name"><style>.Old-Name{color:red}</style></head>'
        '<body><h1 aria-label="Old Name home">Old Name</h1><p>Welcome to Old Name.</p>'
        '<script>localStorage.setItem("Old Name_v1","x");var t="Old Name";</script></body></html>'
    )
    out_html, n_changed, n_left = _rn.rename_html(sample, ["Old Name"], "New Name")
    ok(
        "rename: title, headings, text and aria-labels change",
        "<title>New Name</title>" in out_html
        and '<h1 aria-label="New Name home">New Name</h1>' in out_html
        and "Welcome to New Name." in out_html,
    )
    ok(
        "rename: scripts and styles are never touched, and are reported",
        'setItem("Old Name_v1"' in out_html and ".Old-Name{color:red}" in out_html and n_left == 2,
    )
    ok(
        "rename: only safe meta tags change",
        'name="description" content="New Name helps you"' in out_html and 'name="viewport" content="Old Name"' in out_html,
    )
    again, n2, _l = _rn.rename_html(out_html, ["Old Name"], "New Name")
    ok("rename is repeatable (a second run changes nothing)", again == out_html and n2 == 0)

if shard_on(1):
    # 2. a broken registry is refused, before anything is written
    tmp = tempfile.mkdtemp(dir=_REPO)
    try:
        for f in (
            "build.py",
            "paths.py",
            "rebuild_assets.py",
            "icons.json",
            "topics.json",
            "brand.json",
            "today_data.json",
            "privacy_names.txt",
            "sw.template.js",
            "fetch_tabler.py",
            "freshness.json",
            "test_reporadar_hidden.py",
            "test_reporadar_frame_csp.py",
        ):
            if os.path.exists(os.path.join(OM, f)):
                shutil.copy(os.path.join(OM, f), tmp)
        for d in ("icons", "pwa-icons"):
            shutil.copytree(os.path.join(OM, d), os.path.join(tmp, d))
        reg = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))
        reg["pages"][0]["blurb"] = "word " * 30
        reg["pages"][1]["kind"] = "nonsense"
        reg["pages"][2]["slug"] = reg["pages"][3]["slug"]
        reg["pages"][2]["kind"] = reg["pages"][3]["kind"]
        json.dump(reg, open(os.path.join(tmp, "registry.json"), "w", encoding="utf-8"))
        before = tree_hash(OUT)
        r = run([os.path.join(tmp, "build.py")])
        ok(
            "broken registry is refused with plain messages",
            r.returncode != 0
            and "blurb is 30 words" in r.stdout
            and "kind must be one of" in r.stdout
            and "used twice" in r.stdout,
            r.stdout[-300:],
        )
        ok("a refused build changes nothing", tree_hash(OUT) == before)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 2b. bundle with WebAssembly and a remote page
    tmp = tempfile.mkdtemp(dir=_REPO)
    bund = tempfile.mkdtemp(dir=_REPO)
    try:
        os.makedirs(os.path.join(bund, "pkg"))
        open(os.path.join(bund, "index.html"), "w", encoding="utf-8").write(
            '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\' \'wasm-unsafe-eval\'">'
            '<meta name="description" content="A bundle test page."><title>Wasm test</title></head>'
            '<body><a href="../../" aria-label="Omnevum home">home</a><p>test</p></body></html>'
        )
        open(os.path.join(bund, "pkg", "m.wasm"), "wb").write(bytes([0, 97, 115, 109, 1, 0, 0, 0]))
        for f in (
            "build.py",
            "paths.py",
            "rebuild_assets.py",
            "icons.json",
            "topics.json",
            "brand.json",
            "today_data.json",
            "privacy_names.txt",
            "sw.template.js",
            "fetch_tabler.py",
            "freshness.json",
            "test_reporadar_hidden.py",
            "test_reporadar_frame_csp.py",
        ):
            if os.path.exists(os.path.join(OM, f)):
                shutil.copy(os.path.join(OM, f), tmp)
        for d in ("icons", "pwa-icons"):
            shutil.copytree(os.path.join(OM, d), os.path.join(tmp, d))
        reg = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))
        base = dict(topic="ai", blurb="Test page.", tagline="Test page", keywords="test", icon="ts-dash", lazy=True)
        reg["pages"].append(
            dict(
                base,
                id="zz-wasm",
                title="Wasm test",
                kind="tools",
                slug="zzwasm",
                form="bundle",
                source=bund,
                version="1.0.0",
                wasm=True,
                pwa=True,
            )
        )
        reg["pages"].append(
            dict(
                base,
                id="zz-remote",
                title="Remote test",
                kind="apps",
                slug="zzremote",
                form="remote",
                url="https://example.org/app/",
                host="example.org",
                license="AGPL-3.0-only",
            )
        )
        json.dump(reg, open(os.path.join(tmp, "registry.json"), "w", encoding="utf-8"))
        r = run([os.path.join(tmp, "build.py")])
        wasm_ok = os.path.isfile(os.path.join(OUT, "tools", "zzwasm", "pkg", "m.wasm"))
        ok(
            "bundle with WebAssembly builds and verifies",
            r.returncode == 0 and wasm_ok and re.search(r"(?<!\d)1 remote", r.stdout) is not None,
            (r.stdout + r.stderr)[-400:],
        )
        ok(
            "remote page is listed, not copied",
            not os.path.exists(os.path.join(OUT, "apps", "zzremote"))
            and 'href="https://example.org/app/"' in open(os.path.join(OUT, "index.html"), encoding="utf-8").read(),
        )
        ok("own-PWA bundle stays out of the hub worker", "zzwasm" not in open(os.path.join(OUT, "sw.js"), encoding="utf-8").read())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(bund, ignore_errors=True)
        run([os.path.join(OM, "build.py")])
        if _note_before is not None and open(_notep, "rb").read() != _note_before:
            open(_notep, "wb").write(_note_before)

if shard_on(2):
    # 3. the privacy gate catches planted personal data (and lets the allowed things through)
    tmp = tempfile.mkdtemp()
    try:
        open(os.path.join(tmp, "planted-pii.txt"), "w", encoding="utf-8").write(
            "Mail jane.doe@gmail.com or call 212-555-0142 at 12 Maple Street. Designed by Jane Teamsworth. "
            "C:\\Users\\jane\\x Follow @privatehandle"
        )
        r = run([os.path.join(OUT, "scripts", "check_privacy.py"), "--root", tmp])
        kinds = ("email", "phone", "street", "credit-line", "local-path", "handle")
        ok(
            "privacy gate catches planted PII",
            r.returncode != 0 and all(k + ":" in r.stdout for k in kinds),
            r.stdout[-300:],
        )
        os.remove(os.path.join(tmp, "planted-pii.txt"))
        open(os.path.join(tmp, "a.html"), "w", encoding="utf-8").write(
            '<p>"The unexamined life is not worth living." Socrates. name@example.com. shfqrkhn.github.io. '
            "Asia/Khandyga. Epic Games.</p>"
        )
        r = run([os.path.join(OUT, "scripts", "check_privacy.py"), "--root", tmp])
        ok("privacy gate allows quotes, the site address and neutral text", r.returncode == 0, r.stdout[-300:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    r = run([os.path.join(OM, "test_privacy_names.py")])
    ok("private name list tests", r.returncode == 0, r.stdout[-300:])
    r = run([os.path.join(OM, "test_commit_privacy.py")])
    ok("commit privacy gate tests", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_privacy_bypasses.py")])
    ok("privacy bypass regression tests", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_dependabot_automerge.py")])
    ok("dependabot automerge helper", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_publish_no_main.py")])
    ok("publish.py refuses --yes main push (M-01)", r.returncode == 0, (r.stdout + r.stderr)[-300:])
    r = run([os.path.join(OM, "test_ledger_gate.py")])
    ok("ledger gate planted defects", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_policy_skip_exit.py")])
    ok("policy skip exit", r.returncode == 0, r.stdout[-300:])
    r = run([os.path.join(OM, "test_docs_byte_budget.py")])
    ok("docs AGENTS byte budget", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_hidden_display.py")])
    ok("hidden display gate", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_registry_hub.py")])
    ok("registry hub no-base", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_ci_shell_pipefail.py")])
    ok("ci shell pipefail", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_merge_conflict_markers.py")])
    ok("merge conflict markers", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_pr_receipt.py")])
    ok("pr receipt warn gate", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_review_protected_paths.py")])
    ok("protected-path budget justification", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_registry_slug_alias.py")])
    ok("registry slug alias", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_innerhtml_build_gate.py")])
    ok("innerhtml strict exit", r.returncode == 0, (r.stdout + r.stderr)[-400:])
    r = run([os.path.join(OM, "test_access_policy.py")])
    ok("access policy rule 11", r.returncode == 0, (r.stdout + r.stderr)[-400:])

    # 4. the page generator renders a valid page from data
    sys.path.insert(0, os.path.join(OUT, "scripts"))
    import build_pages

    sample = dict(
        title="Sample recipe",
        kind="recipes",
        slug="sample",
        topic="food",
        blurb="A sample page used by the self-test.",
        blocks=[
            dict(type="list", title="Ingredients", check=True, items=["Item A", "Item B"]),
            dict(type="steps", title="Steps", items=["Do one", "Do two"]),
            dict(type="table", title="Notes", head=["Item", "Amount"], rows=[["A", "1"]]),
            dict(type="text", text="Plain note."),
        ],
    )
    page = build_pages.render(build_pages.validate(dict(sample), "selftest"))
    ok(
        "generator renders a page with checks, steps, table",
        b'class="steps"' in page and b'type="checkbox"' in page and b"<table>" in page and b'href="../../"' in page,
    )
    try:
        build_pages.validate(dict(sample, kind="bogus"), "selftest")
        bad = False
    except ValueError:
        bad = True
    ok("generator refuses bad data", bad)

    # 5. every gate on the real site (CI build.py already ran them when --ci-skip-gate-pass)
    if not _args.ci_skip_gate_pass:
        for chk in (
            "check_privacy.py",
            "check_docs.py",
            "check_pages.py",
            "check_pwa.py",
            "check_kit.py",
            "check_js.py",
            "check_site.py",
            "check_icons.py",
            "check_app_copy.py",
            "check_design_slop.py",
            "check_app_frame.py",
            "check_registry_hub.py",
            "check_access_policy.py",
            "check_config_paths.py",
        ):
            r = run([os.path.join(OUT, "scripts", chk)], cwd=OUT)
            ok(chk + " passes on the site", r.returncode == 0, r.stdout[-300:])
    else:
        print("SKIP section 5 gate re-pass (--ci-skip-gate-pass)")

    # 5b. the gates must fail on planted defects (shard 2: heavy copytree; kept off shard 3 archive budget)
    def _planted(chk, plant, docs=False):
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(OUT, os.path.join(t, "site"), ignore=shutil.ignore_patterns("__pycache__"))
            if docs:
                for d in ("README.md", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md", "docs"):
                    src = os.path.join(os.path.dirname(OM), d)
                    if os.path.isdir(src):
                        shutil.copytree(src, os.path.join(t, d))
                    elif os.path.isfile(src):
                        shutil.copy(src, os.path.join(t, d))
            base = run([os.path.join(t, "site", "scripts", chk)], cwd=os.path.join(t, "site")).returncode == 0
            plant(t)
            bad = run([os.path.join(t, "site", "scripts", chk)], cwd=os.path.join(t, "site")).returncode != 0
            return base and bad

    def _first_app(t):
        d = os.path.join(t, "site", "apps")
        return os.path.join(d, sorted(x for x in os.listdir(d) if os.path.isfile(os.path.join(d, x, "index.html")))[0])

    def _evil_script(t):
        f = os.path.join(_first_app(t), "index.html")
        h = open(f, encoding="utf-8", newline="").read()
        open(f, "w", encoding="utf-8", newline="").write(
            h.replace("</head>", '<script src="https://evil.test/x.js"></script></head>', 1)
        )

    def _stray(t):
        open(os.path.join(t, "site", "evil.html"), "w").write("<p>x</p>")

    def _drop_page(t):
        os.remove(os.path.join(_first_app(t), "index.html"))

    def _bad_json(t):
        f = os.path.join(_first_app(t), "index.html")
        h = open(f, encoding="utf-8", newline="").read()
        open(f, "w", encoding="utf-8", newline="").write(
            h.replace("</head>", '<script type="application/json" id="planted">{"a":}</script></head>', 1)
        )

    def _big_readme(t):
        open(os.path.join(t, "README.md"), "a", encoding="utf-8").write("\nWe must delve into seamless integration.\n")

    def _plant_slop(t):
        f = os.path.join(t, "site", "index.html")
        h = open(f, encoding="utf-8", newline="").read()
        open(f, "w", encoding="utf-8", newline="").write(
            h.replace("</head>", '<style>.slop{background:linear-gradient(135deg,#6366f1,#3b82f6)}</style></head>', 1)
        )

    def _phos_chrome(t):
        app = os.path.join(os.path.dirname(OM), "sources", "apps")
        one = sorted(x for x in os.listdir(app) if x.endswith(".html"))[0]
        os.makedirs(os.path.join(t, "sources", "apps"), exist_ok=True)
        shutil.copy(os.path.join(app, one), os.path.join(t, "sources", "apps", one))
        f = os.path.join(t, "sources", "apps", one)
        h = open(f, encoding="utf-8", newline="").read()
        open(f, "w", encoding="utf-8", newline="").write(
            h.replace("</head>", '<svg viewBox="0 0 256 256" aria-hidden="true"><path d="M0 0"/></svg></head>', 1)
        )

    def _planted_icons(plant):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "sources", "apps"), exist_ok=True)
            base = run([os.path.join(OUT, "scripts", "check_icons.py"), "--root", os.path.dirname(OM)]).returncode == 0
            plant(t)
            bad = run([os.path.join(OUT, "scripts", "check_icons.py"), "--root", t]).returncode != 0
            return base and bad

    _pl = {
        "pages": _planted("check_pages.py", _evil_script),
        "site": _planted("check_site.py", _stray),
        "pwa": _planted("check_pwa.py", _drop_page),
        "js": _planted("check_js.py", _bad_json),
        "docs": _planted("check_docs.py", _big_readme, docs=True),
        "design_slop": _planted("check_design_slop.py", _plant_slop),
        "icons": _planted_icons(_phos_chrome),
    }
    ok("gates fail on planted defects", all(_pl.values()), str(_pl))
    _conv = os.path.join(os.path.dirname(OM), "converge")
    if os.path.isdir(_conv):
        _c = [
            run([os.path.join(_conv, "omni_check.py"), "--control"]),
            run([os.path.join(_conv, "scan.py"), "--control"]),
            run([os.path.join(_conv, "apply_edits.py"), "--control"]),
        ]
        ok(
            "converge scripts flag their planted defects",
            all(x.returncode == 0 for x in _c),
            " | ".join(x.stdout[-120:] for x in _c),
        )
        _rt = run(
            ["-m", "unittest", "discover", "-s", os.path.join(_conv, "tests"), "-p", "test_radar_reddit.py"],
            cwd=os.path.dirname(_conv),
        )
        ok("radar Reddit fixture tests", _rt.returncode == 0, (_rt.stdout + _rt.stderr)[-300:])

if shard_on(3):
    # 1b. archive and restore (shard 3: each archive.py run rebuilds site; too heavy for shard 0 CI budget)
    reg_before = open(regp, "rb").read()
    site_before = tree_hash(OUT)
    try:
        r = run([os.path.join(OM, "archive.py"), "archive", "codex-ludus"])
        page = open(os.path.join(OUT, "index.html"), encoding="utf-8").read()
        arch = page[page.index('data-s="archive"'):]
        ok(
            "archive moves a page into the Archive section",
            r.returncode == 0 and 'data-id="codex-ludus"' in arch[: arch.index("</details>")],
            r.stdout[-200:],
        )
        r = run([os.path.join(OM, "archive.py"), "archive", "codex-ludus"])
        ok("archiving twice changes nothing", "nothing to do" in r.stdout)
        r = run([os.path.join(OM, "archive.py"), "restore", "Codex Ludus"])
        ok(
            "restore returns it, output identical to before",
            r.returncode == 0 and tree_hash(OUT) == site_before and open(regp, "rb").read() == reg_before,
            r.stdout[-200:],
        )
        r = run([os.path.join(OM, "archive.py"), "restore", "no-such-page"])
        ok("an unknown name is refused and changes nothing", r.returncode != 0 and open(regp, "rb").read() == reg_before)
    finally:
        if open(regp, "rb").read() != reg_before:
            open(regp, "wb").write(reg_before)
            run([os.path.join(OM, "build.py")])
        if _note_before is not None and open(_notep, "rb").read() != _note_before:
            open(_notep, "wb").write(_note_before)

# 6. browser tests (optional; CI runs them in parallel matrix jobs)
if not _args.no_playwright:
    try:
        import playwright  # noqa: F401
        r = run([os.path.join(OUT, "scripts", "test_browser.py")], cwd=OUT, timeout=1200)
        ok("browser tests pass", r.returncode == 0, r.stdout[-600:])
        r = run([os.path.join(OUT, "scripts", "test_personalize.py")], cwd=OUT, timeout=900)
        ok("personalization tests pass", r.returncode == 0, r.stdout[-600:])
        r = run([os.path.join(OUT, "scripts", "test_rehearsal.py")], cwd=OUT, timeout=600)
        ok("stage 0 rehearsal tests pass", r.returncode == 0, r.stdout[-600:])
        r = run([os.path.join(OUT, "scripts", "test_kd_hidden_reveal.py")], cwd=OUT, timeout=600)
        ok("KD reveal content hidden until action", r.returncode == 0, r.stdout[-600:])
    except ImportError:
        print("SKIP browser tests (Playwright is not installed)")
else:
    print("SKIP playwright block (--no-playwright)")

_demo = os.path.join(os.path.dirname(OM), "sources", "engine", "demo-mode.js")
if os.path.isfile(_demo):
    _demo_src = open(_demo, encoding="utf-8").read()
    ok("demo-mode module present", "OmnevumDemo" in _demo_src)
    ok("demo-mode restores hub.prefs on exit", "restoreHubPrefs" in _demo_src and "snapshotHubPrefs" in _demo_src)
else:
    ok("demo-mode module present", False, "sources/engine/demo-mode.js missing")
try:
    _rr = next(p for p in json.load(open(regp, encoding="utf-8"))["pages"] if p.get("id") == "riffready-music-practice")
    ok("RiffReady hub topic is home", _rr.get("topic") == "home")
except StopIteration:
    ok("RiffReady hub topic is home", False, "registry entry missing")
_rr_src = os.path.join(os.path.dirname(OM), "sources", "apps")
_rr_files = [f for f in os.listdir(_rr_src) if f.startswith("APPS-EDUC-RiffReady-") and f.endswith(".html")]
if _rr_files:
    _rr_html = open(os.path.join(_rr_src, sorted(_rr_files)[-1]), encoding="utf-8").read()
    ok(
        "RiffReady factory reset entry present (AC-4)",
        'id="factory-reset"' in _rr_html and "data-omn-frame-placeholder=\"reset\"" in _rr_html,
    )
    ok(
        "RiffReady score without aria-live",
        bool(re.search(r'id="score"\s+class="score"', _rr_html)) and 'id="score" aria-live' not in _rr_html,
    )
else:
    ok("RiffReady factory reset entry present (AC-4)", False, "no riffready app html")
r = run([os.path.join(OM, "test_kd_hidden_reveal.py")])
ok("KD engine honours [hidden] in source", r.returncode == 0, (r.stdout + r.stderr)[-400:])

bad = [n for c, n in results if not c]
print("\nself-test: %d passed, %d failed" % (len(results) - len(bad), len(bad)))
print("self-test wall time: %.1fs (playwright %s)" % (time.time() - _t0, "off" if _args.no_playwright else "on"))
sys.exit(1 if bad else 0)
