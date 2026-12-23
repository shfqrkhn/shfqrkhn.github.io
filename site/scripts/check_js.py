"""Script syntax gate. Run from anywhere: python site/scripts/check_js.py

Parses, without running, every script the site ships, so a syntax error fails the build instead of a page:
  - every inline classic <script> in every page (compiled with Node's vm.Script, which only parses)
  - every inline <script type="module"> (node --check on a temporary .mjs copy)
  - the same for every whole page embedded as gzip base64 in a <template> (the planner inside PennyPlanner, for example)
  - every inline JSON block (<script type="application/json">) with Python's json parser, gzip blocks (data-encoding="gzip") decoded first
  - every .js file in the site (node --check)
Needs Node.js (free and open source; on the CI runner by default). Without Node the JSON checks still run and the script checks
are reported as skipped, so a machine without Node can still build; CI always has Node.
"""
import base64, gzip, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(ROOT))
from builder.html_tools import parse_html

errors, classic, modules, jsfiles = [], [], [], []
count = {"json": 0, "embeds": 0}


def scan(where0, html, depth=0):
    """Collect the scripts of one page, then those of any whole page embedded in it as gzip base64 in a <template>."""
    _, blocks = parse_html(html)
    scripts = [block for block in blocks if block["tag"] == "script"]
    for n, block in enumerate(scripts):
        attrs, body = block["attrs"], block["text"]
        if "src" in attrs or not body.strip():
            continue
        t = (attrs.get("type") or "").split(";", 1)[0].strip().lower()
        where = "%s script %d (line %d)" % (where0, n + 1, block["line"])
        if t in ("", "text/javascript", "application/javascript"):
            classic.append((where, body))
        elif t == "module":
            modules.append((where, body))
        elif t in ("application/json", "application/ld+json", "importmap"):
            count["json"] += 1
            try:
                if (attrs.get("data-encoding") or "").strip().lower() == "gzip":
                    body = gzip.decompress(base64.b64decode(body.strip())).decode("utf-8")
                json.loads(body.replace("<" + chr(92) + "/", "</"))
            except (ValueError, OSError, EOFError) as e:
                errors.append("%s: JSON does not parse: %s" % (where, e))
    for block in blocks:
        body = block["text"].strip()
        if block["tag"] != "template" or not re.fullmatch(r"H4sI[A-Za-z0-9+/=\s]+", body):
            continue
        where = "%s embedded page %s" % (where0, block["attrs"].get("id") or "(no id)")
        try:
            inner = gzip.decompress(base64.b64decode(re.sub(r"\s+", "", body))).decode("utf-8")
        except (ValueError, OSError, EOFError) as e:
            errors.append("%s: does not decode: %s" % (where, e))
            continue
        if depth < 3 and any(item["tag"] == "script" for item in parse_html(inner)[1]):
            count["embeds"] += 1
            scan(where, inner, depth + 1)


for d, dirs, files in os.walk(ROOT):
    dirs[:] = [x for x in dirs if not x.startswith(".")]
    for f in files:
        p = os.path.join(d, f)
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        if f.endswith(".js"):
            jsfiles.append((rel, p))
        if f.endswith(".html"):
            scan(rel, open(p, encoding="utf-8").read())

node = shutil.which("node")
if node:
    tmp = tempfile.mkdtemp(prefix="checkjs_")
    try:
        lst = os.path.join(tmp, "classic.json")
        with open(lst, "w", encoding="utf-8") as fh:
            json.dump(classic, fh)
        prog = ("const vm=require('vm'),fs=require('fs');let bad=0;for(const [w,s] of JSON.parse(fs.readFileSync(process.argv[1],'utf8'))){"
                "try{new vm.Script(s,{filename:w})}catch(e){bad++;console.log(w+': '+String(e.message).split('\\n')[0])}}process.exit(bad?1:0)")
        r = subprocess.run([node, "-e", prog, lst], capture_output=True, text=True, encoding="utf-8")
        errors += [x for x in r.stdout.splitlines() if x.strip()]
        if r.returncode and not r.stdout.strip():
            errors.append("classic script parse run failed: " + r.stderr.strip()[-400:])
        for i, (where, body) in enumerate(modules):
            mp = os.path.join(tmp, "m%d.mjs" % i)
            with open(mp, "w", encoding="utf-8") as fh:
                fh.write(body)
            r = subprocess.run([node, "--check", mp], capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                errors.append("%s: %s" % (where, (r.stderr.strip().splitlines() or ["syntax error"])[-1]))
        for rel, p in jsfiles:
            r = subprocess.run([node, "--check", p], capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                errors.append("%s: %s" % (rel, (r.stderr.strip().splitlines() or ["syntax error"])[-1]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if errors:
    for e in errors:
        print("FAIL " + e)
    print("check_js: %d problem(s)" % len(errors))
    sys.exit(1)
if node:
    print("check_js OK: %d inline scripts (%d embedded pages), %d modules, %d JSON blocks, %d .js files parse"
          % (len(classic), count["embeds"], len(modules), count["json"], len(jsfiles)))
else:
    print("check_js OK: %d JSON blocks parse; script syntax skipped (Node.js not found)" % count["json"])
