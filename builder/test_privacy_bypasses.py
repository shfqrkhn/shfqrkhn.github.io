"""Each line was a bypass of the old privacy gate. All must FAIL now; the control lines must stay OK."""
import gzip, os, shutil, subprocess, sys, tempfile
import importlib.util

GATE = os.environ.get(
    "GATE",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site", "scripts", "check_privacy.py"),
)
ALLOW = os.path.join(os.path.dirname(GATE), "privacy-allow.json")
BAD = {
    "trailing period": "Thanks to @janedoe2.",
    "quoted handle": 'Ping "@janedoe3" for the file.',
    "github.com within 50 chars": "Reach out to @janedoe4 on github.com for it",
    "code tag": "<code>@janedoe5</code> knows",
    "mastodon url": "Follow https://mastodon.social/@janedoe6 today",
    "bluesky url": "See https://bsky.app/profile/janedoe7.bsky.social now",
    "tiktok url": "See https://www.tiktok.com/@janedoe8 now",
    "copyright with a person's name": "Copyright 2026 Jane Doe. All rights reserved.",
    "coordinates in a note": "home location 43.6532, -79.3832",
    "phone in prose": "Call me at 416-555-0134 tomorrow",
    "coordinate-shaped digits without a geo key": "reference 152.4940033 logged",
    "personal email in prose": "Write to jane.dev@sample.dev anytime",
    # built at run time, so this file holds no key-shaped literal for the secrets gate
    "standalone key": "the key is " + "AIza" + "Q" * 35 + " today",
}
APP = ("sources/apps/x/index.html", "<p>Built for @janedoe9 at home</p>")
_BLOB = ("aB3+xY9/qR7=" * 20)[:100] + "AIza" + "Q" * 35 + ("aB3+xY9/qR7=" * 20)[100:]
OK = {
    "key-shaped substring in a long base64 blob": "data: " + _BLOB + " end",
    "json-ld": '{"@context": "https://schema.org", "@type": "Thing"}',
    "npm scope": "import x from '@mantine/core'",
    "css": "@media (max-width: 4px) {}",
    "licence credit": "Copyright (c) 2021 The Example Project Authors",
    "airport coordinates": '{"iata":"PADQ","lat":57.75,"lng":-152.4940033}',
    "svg viewBox numbers": '<svg viewBox="0 85.333 512 341.333"><path d="M0 85.334h512v341.337H0z"/></svg>',
    "shader keywords": "@binding @group @location @property @vertex @fragment @compute @workgroup_size",
    "licence email": "Copyright (c) 2020 Jane Dev <jane.dev@sample.dev> Permission is hereby granted.",
    "gpl credit": '"gpl":"Modified and developed by Jane Dev <jane.dev@sample.dev>"',
    "fsf street": "Free Software Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110",
}


def run(rel, text, allow=None):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, os.path.dirname(rel)), exist_ok=True)
    open(os.path.join(d, rel), "wb" if isinstance(text, bytes) else "w").write(text)
    g = os.path.join(d, "scripts")
    os.makedirs(g)
    shutil.copy(GATE, os.path.join(g, "check_privacy.py"))
    open(os.path.join(g, "privacy-allow.json"), "w").write(allow if allow is not None else open(ALLOW).read())
    env = {k: v for k, v in os.environ.items() if k != "PRIVACY_NAMES"}
    env["CI"] = "true"
    r = subprocess.run(
        [sys.executable, "-B", os.path.join(g, "check_privacy.py"), "--root", d],
        capture_output=True,
        text=True,
        env=env,
    )
    shutil.rmtree(d)
    return r.returncode


def main():
    bad = 0
    for k, v in BAD.items():
        c = run("guides/a.md", v)
        bad += c == 0
        print(("PASS" if c else "MISS") + " blocks " + k)
    c = run(*APP)
    bad += c == 0
    print(("PASS" if c else "MISS") + " blocks handle inside a built app page")
    c = run("guides/a.md", "Contact jane.doe@gmail.com", '{"contains": ["com"]}')
    bad += c == 0
    print(("PASS" if c else "MISS") + " short allow-list entry no longer allows every hit")
    for k, v in OK.items():
        c = run("guides/a.md", v)
        bad += c != 0
        print(("PASS" if c == 0 else "FALSE-POSITIVE") + " allows " + k)
    head = "// ==UserScript==\n// @name Demo\n// @match *://*/*\n// @grant none\n"
    c = run("guides/a.user.js", head + "// ==/UserScript==\n")
    bad += c != 0
    print(("PASS" if c == 0 else "FALSE-POSITIVE") + " allows userscript header keys")
    for label, text in (("after the header", head + "// ==/UserScript==\n// @demo_person\n"),
                        ("in a header value", head + "// @author @demo_person\n// ==/UserScript==\n"),
                        ("in a comment with no header", "// @demo_person\n")):
        c = run("guides/a.user.js", text)
        bad += c == 0
        print(("PASS" if c else "MISS") + " blocks a handle " + label)
    # a compressed file is scanned as what it holds, not as its packed bytes
    c = run("library/tables/x/x.json.gz", gzip.compress(b'{"note": "ping @janedoe10 today"}'))
    bad += c == 0
    print(("PASS" if c else "MISS") + " blocks a handle inside a gzip file")
    c = run("library/tables/x/x.json.gz", gzip.compress(('{"rows": "%s"}' % ("ordinary words " * 20000)).encode()))
    bad += c != 0
    print(("PASS" if c == 0 else "FALSE-POSITIVE") + " allows an ordinary gzip file")
    # the secret gate reads inside a gzip file too
    d = tempfile.mkdtemp()
    uri = "postgres://admin:" + "hunter2secret@db.internal/prod"
    open(os.path.join(d, "x.json.gz"), "wb").write(gzip.compress(uri.encode()))
    secrets = os.path.join(os.path.dirname(GATE), "check_secrets.py")
    c = subprocess.run([sys.executable, "-B", secrets, "--root", d], capture_output=True).returncode
    shutil.rmtree(d)
    bad += c == 0
    print(("PASS" if c else "MISS") + " secret gate blocks a connection URI inside a gzip file")
    # a gzip file that cannot be unpacked cannot be checked, so both gates fail it
    broken = gzip.compress(b'{"note": "ordinary words"}') + b"trailing junk"
    c = run("library/tables/x/x.json.gz", broken)
    bad += c == 0
    print(("PASS" if c else "MISS") + " privacy gate blocks a damaged gzip file")
    d = tempfile.mkdtemp()
    open(os.path.join(d, "x.json.gz"), "wb").write(broken)
    c = subprocess.run([sys.executable, "-B", secrets, "--root", d], capture_output=True).returncode
    shutil.rmtree(d)
    bad += c == 0
    print(("PASS" if c else "MISS") + " secret gate blocks a damaged gzip file")
    old_argv = sys.argv
    try:
        sys.argv = [GATE]
        spec = importlib.util.spec_from_file_location("privacy_gate_for_test", GATE)
        privacy_gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(privacy_gate)
    finally:
        sys.argv = old_argv
    bad += not privacy_gate._has_github_noreply_email("12345+handle@users.noreply.github.com")
    bad += privacy_gate._has_github_noreply_email("https://evil.test/users.noreply.github.com")
    bad += privacy_gate._has_github_noreply_email("user@users.noreply.github.com.evil.test")
    print(("PASS" if not bad else "MISS") + " matches complete GitHub noreply email addresses")
    print("%d problem(s)" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
