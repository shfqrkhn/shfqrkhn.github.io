"""Add researched repositories to the SourceSifter catalogue, keeping its own integrity check passing.

    python converge/sourcesifter_add.py entries.json VERSION YYYY-MM-DD [--clear]

entries.json: [{"slug", "name", "domain", "topic", "stream": "build"|"explore", "family", "cluster", "shelf", "why", "tradeoff",
"stance" (optional), "stages" (optional)}]. Repository facts come from the GitHub API (needs `gh`), 50 to a query.
"cluster" names the job and result the project shares with its rivals; reuse a listed label where one fits
(--clusters lists them with each one's kept repository and group).
"shelf" is the browse group, "agent|Shelf|Group" or "human|Shelf|Group"; needed only for a new cluster, and a group
holds at most 25 current projects. Only the best of a cluster stays; the rest, newcomer
or old keeper, move to the historical archive (see keep_best).
Every entry is rechecked first: one that is gone, private, archived, already listed, listed twice, in an
unknown topic, without a cluster or worded about why it was looked for is left out and named in entries.rejected.json.
Nothing is written unless the page's Verify button then says PASS. The page file takes the new version's name.
    python converge/sourcesifter_add.py --archived VERSION YYYY-MM-DD owner/name ...
marks listed repositories that GitHub now reports archived, as a new version, and picks each cluster's best again.
    python converge/sourcesifter_add.py --recheck VERSION YYYY-MM-DD owner/name ...
is how an archived repository returns: after reading it again, this refreshes its and its keeper's facts,
drops its "unfit" mark and picks the best again, so it comes back only if it now wins.
--clear removes what was added or already listed from the entries file; rejected entries stay in it.
"""
import base64
import collections
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = re.compile(r'(<script id="omniData" type="application/json">)(.*?)(</script\b[^>]*>)', re.S | re.I)


def source():
    return max((ROOT / "sources" / "method").glob("TECH-AINT-GH-SourceSifter-v*.html"),
               key=lambda p: [int(n) for n in re.findall(r"\d+", p.name)])


def github(slug):
    out = subprocess.run(["gh", "api", "repos/" + slug], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


COPYLEFT = "copyleft, so reusing its code carries that licence"
NEUTRAL = [(r"idea only(?: for MIT (?:apps|browser tools))?", COPYLEFT),
           (r"created [\d-]+, under the 14-day adoption window|under the 14-day adoption window", "very new"),
           (r"by its own and our tests", "by its own tests"),
           (r"[;,] previously queued skip is stale", "")]
# Words about why a project was looked at, which the public page must not carry.
PRIVATE = re.compile(r"(?i)idea only|\bfor MIT\b|adoption window|\bqueued\b|\bour (?:app|apps|tests|own)\b|\bomnevum\b|\bqq\b")
SLUG = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
FIELDS = "nameWithOwner isArchived isPrivate isDisabled licenseInfo{spdxId} description stargazerCount pushedAt createdAt"


def neutral(text):
    for pattern, new in NEUTRAL:
        text = re.sub(pattern, new, text)
    return text


def public_summary(text):
    """A repository's description without any sentence the site's privacy gate refuses (author credits, handles)."""
    sys.path.insert(0, str(ROOT / "site" / "scripts"))
    argv, sys.argv = sys.argv, sys.argv[:1]  # the gate reads the command line when first imported
    try:
        import check_privacy
    finally:
        sys.argv = argv
        sys.path.pop(0)
    return " ".join(part for part in re.split(r"(?<=[.!?])\s+", " ".join(text.split()))
                    if not any(pattern.search(part) for _, pattern in check_privacy.RULES))


def graphql(query):
    out = subprocess.run(["gh", "api", "graphql", "-f", "query=" + query], capture_output=True, text=True, encoding="utf-8")
    reply = json.loads(out.stdout or "{}")
    # A missing repository is an answer; any other error (rate limit, bad login) must stop the run.
    other = [e for e in reply.get("errors", []) if e.get("type") != "NOT_FOUND"]
    if other or not reply.get("data"):
        raise SystemExit("GitHub query failed: " + (json.dumps(other)[:300] if other else out.stderr[:300]))
    return reply["data"]


def facts(slugs, run=graphql, size=50):
    """slug -> the facts `add` reads, or None where GitHub has no such repository."""
    found = dict.fromkeys(slugs)
    asked = [x for x in found if SLUG.match(x)]
    for start in range(0, len(asked), size):
        batch = asked[start:start + size]
        data = run("query{%s}" % " ".join(
            'r%d:repository(owner:"%s",name:"%s"){%s}' % (i, *x.split("/"), FIELDS) for i, x in enumerate(batch)))
        for i, slug in enumerate(batch):
            r = data.get("r%d" % i)
            if r:
                found[slug] = {"full_name": r["nameWithOwner"], "description": r["description"],
                               "license": {"spdx_id": r["licenseInfo"]["spdxId"]} if r["licenseInfo"] else None,
                               "stargazers_count": r["stargazerCount"], "pushed_at": r["pushedAt"] or "",
                               "created_at": r.get("createdAt") or "",
                               "archived": r["isArchived"], "private": r["isPrivate"] or r["isDisabled"]}
    return found


SHELF = re.compile(r"(agent|human)\|[^|]+\|[^|]+")


def screen(entries, data, found):
    """(entries fit to add, {slug: why each other one was left out})."""
    listed = {r["slug"].lower() for r in data["repositories"]}
    topics = {(d["name"], t["name"]) for d in data["taxonomy"]["primary_domains"] for t in d["topics"]}
    ok, rejected, seen = [], {}, set()
    known, sizes = {}, collections.Counter()
    for r in data["repositories"]:
        shelf = (r.get("organization") or {}).get("shelf")
        if shelf:
            known[r["assessment"].get("cluster")] = shelf
            sizes[shelf] += r["assessment"]["stance"] != "historical_archive"
    for e in entries:
        slug, g = e["slug"], found.get(e["slug"])
        name = (g["full_name"] if g else slug).lower()
        e = dict(e, stream="build" if e["stream"] == "build" else "explore",
                 why=neutral(e["why"]), tradeoff=neutral(e["tradeoff"]))
        job = str(e.get("cluster", "")).strip().lower()
        e["shelf"] = e.get("shelf") or known.get(job, "")
        reason = ("listed" if slug.lower() in listed or name in listed else
                  "duplicate" if name in seen or slug.lower() in seen else
                  "unavailable" if not g else "private" if g["private"] else "archived" if g["archived"] else
                  "taxonomy" if (e["domain"], e["topic"]) not in topics else
                  "cluster" if not job else
                  "shelf" if not SHELF.fullmatch(e["shelf"]) or (job not in known and sizes[e["shelf"]] >= 25) else
                  "wording" if any(PRIVATE.search(e[k]) for k in ("name", "why", "tradeoff", "family", "cluster", "shelf")) else None)
        if reason:
            rejected[slug] = reason
        else:
            ok.append(e)
            if job not in known:
                known[job] = e["shelf"]
                sizes[e["shelf"]] += 1
            seen.update((name, slug.lower()))
    return ok, rejected


FLOOR = 1000  # stars; below this a project is not yet proven enough to list, even without a rival


def keep_best(rows, day):
    """Keep the best repository of each cluster and move the rest to the historical archive (reversible).

    A cluster is the set of projects that do the same job with the same result. Best is the most stars, then the
    oldest, but one under a year old on `day` never beats an older one, and one GitHub reports archived wins only
    when its cluster has nothing else. A row marked "unfit" (with the reason) never wins and is archived even
    when alone, and so is one under FLOOR stars. Entries archived before they had a cluster stay as they are.
    """
    young = "%d%s" % (int(day[:4]) - 1, day[4:])
    groups = collections.defaultdict(list)
    for row in rows:
        if row["assessment"].get("cluster"):
            groups[row["assessment"]["cluster"]].append(row)
        elif row["assessment"]["stance"] != "historical_archive":
            raise ValueError("no cluster: " + row["slug"])
    for group in groups.values():
        fit = [r for r in group if not r["assessment"].get("unfit")
               and (r["assessment"]["github_stars_snapshot"] or 0) >= FLOOR]
        best = min(fit, default=None, key=lambda r: (bool(r["assessment"].get("github_archived_snapshot")),
                                         (r["assessment"].get("github_created_at") or "") > young,
                                         -(r["assessment"]["github_stars_snapshot"] or 0),
                                         r["assessment"].get("github_created_at") or "9999", r["slug"].lower()))
        if best and not (best.get("organization") or {}).get("shelf"):
            shelf = next(filter(None, ((r.get("organization") or {}).get("shelf") for r in group)), None)
            if shelf:
                best.setdefault("organization", {})["shelf"] = shelf
        for row in group:
            a = row["assessment"]
            if row is best:
                before = a.pop("stance_before_archive", None)
                a.pop("cluster_best", None)
                if a["stance"] == "historical_archive":
                    a["stance"] = before or "conditional_option"
            else:
                if a["stance"] != "historical_archive":
                    a["stance_before_archive"], a["stance"] = a["stance"], "historical_archive"
                if best:
                    a["cluster_best"] = best["slug"]
                else:
                    a.pop("cluster_best", None)


def recount(data):
    stances = collections.Counter(r["assessment"].get("stance") for r in data["repositories"])
    if "counts" in data["curation"]:
        data["curation"]["counts"] = {k: stances.get(k, 0) for k in data["curation"]["counts"]}


def dump(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def restamp(page, old, version, day):
    """Move every place that names the version in step with the data: the two meta tags, the title,
    the top bar and the footer. The data blocks carry artifact_version themselves."""
    def one(text, pattern, new):
        out, n = re.subn(pattern, new, text, count=1)
        if n != 1:
            raise ValueError("version marker not found: " + pattern)
        return out

    page = one(page, r'(<meta name="catalogue-version" content=")[^"]*(")', r"\g<1>%s\2" % version)
    page = one(page, r'(<meta name="catalogue-parent-version" content=")[^"]*(")', r"\g<1>%s\2" % old)
    page = one(page, r"(<title>SourceSifter GitHub Catalogue v)[^<]*(</title>)", r"\g<1>%s\2" % version)
    page = one(page, r'(<div class="topmeta"><span>v)[^<]*(</span>)', r"\g<1>%s · %s\2" % (version, day))
    return one(page, r"(RESOURCE CATALOGUE v)[\d.]+", r"\g<1>%s" % version)


def mark_archived(page, slugs, version, day, lookup):
    """(page, slugs newly marked): a listed repository GitHub now calls archived gets its snapshot set."""
    data = json.loads(DATA.search(page).group(2))
    rows = {r["slug"].lower(): r for r in data["repositories"]}
    marked = []
    for slug in slugs:
        row, g = rows.get(slug.lower()), lookup(slug)
        if row and g and g["archived"] and not row["assessment"].get("github_archived_snapshot"):
            row["assessment"]["github_archived_snapshot"] = True
            marked.append(row["slug"])
    if not marked:
        return page, []
    change = "Mark %d %s archived on GitHub: %s." % (len(marked), "repository" if len(marked) == 1
                                                     else "repositories", ", ".join(marked))
    return new_version(page, data, version, day, change), marked


def recheck(page, slugs, version, day, lookup):
    """Refresh the named repositories and the keepers of their clusters, drop the named ones' unfit mark, and
    pick each cluster's best again: the way an archived repository returns once it is the better one."""
    data = json.loads(DATA.search(page).group(2))
    rows = {r["slug"].lower(): r for r in data["repositories"]}
    named = [rows[x.lower()] for x in slugs]
    for row in named:
        row["assessment"].pop("unfit", None)
    keepers = [rows[r["assessment"]["cluster_best"].lower()] for r in named if r["assessment"].get("cluster_best")]
    for row in named + keepers:
        g, a = lookup(row["slug"]), row["assessment"]
        if g:
            a.update(github_stars_snapshot=g["stargazers_count"], github_last_push=g["pushed_at"][:10],
                     github_archived_snapshot=g["archived"])
            if g.get("created_at"):
                a["github_created_at"] = g["created_at"][:10]
    return new_version(page, data, version, day, "Recheck %s." % ", ".join(r["slug"] for r in named))


def new_version(page, data, version, day, change):
    """The page with `data`, its clusters judged again, under the new version number."""
    keep_best([r for r in data["repositories"] if r["assessment"].get("cluster")], day)
    recount(data)
    old = data["artifact_version"]
    data["curation"].update(version=version, review_date=day)
    data["artifact_version"], data["parent_artifact_version"], data["generated_on"] = version, old, day
    release = data["release_manifest"]
    release.update(version=version, parent_version=old, date=day)
    release["change_log"].insert(0, {"date": day, "version": version, "change": change})
    page = DATA.sub(lambda m: m.group(1) + dump(data) + m.group(3), page)
    page = restamp(page, old, version, day)
    return page.replace("artifact_version!=='%s'" % old, "artifact_version!=='%s'" % version)


def add(page, entries, version, day, lookup=None):
    data = json.loads(DATA.search(page).group(2))
    have = {r["slug"].lower() for r in data["repositories"]}
    fresh = [e for e in entries if e["slug"].lower() not in have]
    skipped = [e["slug"] for e in entries if e["slug"].lower() in have]
    if not fresh:
        return page, [], skipped
    old = {"repos": len(data["repositories"]), "version": data["artifact_version"]}
    for e in fresh:
        g = (lookup or github)(e["slug"])
        slug, licence = g["full_name"], (g.get("license") or {}).get("spdx_id") or "NOASSERTION"
        summary = public_summary(g.get("description") or "")
        data["repositories"].append({
            "id": slug.lower(), "slug": slug, "status": "researched_addition", "category_code": "EXT",
            "category_name": e["topic"], "title": e["name"], "url": "https://github.com/" + slug,
            "organization": {"domain": e["domain"], "topic": e["topic"], "name": e["name"], "summary": summary,
                             "shelf": e["shelf"],
                             "classification_basis": "new-research-foundation-" + day,
                             "summary_basis": "github-api", "summary_verified_live": True,
                             "classification_reference": "public GitHub metadata " + day},
            "assessment": {"stance": e.get("stance", "conditional_option"),
                           "screening_state": "screened_from_metadata_or_historical_evidence",
                           "why": e["why"], "tradeoff": e["tradeoff"], "comparison_family": e["family"],
                           "cluster": e["cluster"].strip().lower(), "github_created_at": g.get("created_at", "")[:10],
                           "stages": e.get("stages", ["01"]), "evidence_basis": "GitHub repository metadata observed " + day,
                           "observed_on": day, "github_description": summary, "github_license_spdx": licence,
                           "github_stars_snapshot": g["stargazers_count"], "github_last_push": g["pushed_at"][:10],
                           "github_archived_snapshot": g["archived"], "installation_verified": False,
                           "hands_on_tests_run": False, "performance_benchmarked": False,
                           "limitations": "Metadata and description only; README not reviewed, nothing cloned, installed or run.",
                           "comparators": []},
            "discovery": {"primary_stream": e["stream"], "also_relevant_to": [],
                          "classification_basis": "functional-topic-triage-" + day,
                          "interpretation": "Workflow applicability is editorial and task-dependent, not proof of deployability.",
                          "curiosity_pick": False,
                          "try_scope": "Read current README; use a disposable test environment; verify license, prerequisites and device compatibility."}})
        domain = next(d for d in data["taxonomy"]["primary_domains"] if d["name"] == e["domain"])
        topic = next(t for t in domain["topics"] if t["name"] == e["topic"])
        domain["count"] += 1
        topic["count"] += 1
    n, total = len(fresh), len(data["repositories"])
    data["counts"]["unique_repositories"] = total
    data["counts"]["researched_additions"] += n
    keep_best(data["repositories"], day)
    recount(data)
    data["curation"].update(version=version, review_date=day)
    data["artifact_version"], data["parent_artifact_version"], data["generated_on"] = version, old["version"], day
    release = data["release_manifest"]
    release.update(version=version, parent_version=old["version"], date=day)
    release["change_log"].insert(0, {"date": day, "version": version,
                                     "change": "Add %d researched repositories from public GitHub metadata and notes; "
                                               "nothing installed, most not run." % n})
    page = DATA.sub(lambda m: m.group(1) + dump(data) + m.group(3), page)
    page = restamp(page, old["version"], version, day)

    # Totals in the page text and in its built-in checks. Hashes and pins are left alone.
    first = data["counts"]["reference_repositories"]
    parts = re.split(r'(<script[^>]*type="application/json"[^>]*>.*?</script\b[^>]*>)', page, flags=re.S | re.I)
    for i in range(0, len(parts), 2):
        for a, b in ((old["repos"], total), (old["repos"] - first, total - first)):
            parts[i] = re.sub(r"(?<![\w.#-])%d(?= (?:GitHub projects|records|added since))|(?<=length!==)%d\b|(?<=size!==)%d\b"
                              r"|(?<=id=\"statAll\">)%d\b|(?<=id=\"statURL\">)%d\b|(?<=agent index \()%d\b" % ((a,) * 6), str(b), parts[i])
        parts[i] = parts[i].replace("artifact_version!=='%s'" % old["version"], "artifact_version!=='%s'" % version)
    return "".join(parts), [e["slug"] for e in fresh], skipped


DIGESTS = """async()=>{const data=JSON.parse(document.getElementById('omniData').textContent);
 const sha=async t=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(t)))].map(b=>b.toString(16).padStart(2,'0')).join('');
 return {all_repo_sha256:await sha(data.repositories.map(x=>x.id).sort().join('\\n')),
  core_data_sha256:await sha(JSON.stringify(Object.fromEntries(Object.entries(data).filter(([k])=>k!=='release_manifest'))))}}"""


def open_page(browser, text, folder):
    file = Path(folder) / "catalogue.html"
    file.write_text(text, encoding="utf-8", newline="\n")
    page = browser.new_context(bypass_csp=True).new_page()
    page.goto(file.as_uri())
    return page


def repin(text):
    """The page's policy pins its one program by hash; editing that program's built-in counts moves the hash."""
    code = [m for m in re.finditer(r"<script(?![^>]*application/json)[^>]*>(.*?)</script\b[^>]*>", text, re.S | re.I)]
    assert len(code) == 1, "expected one inline program, found %d" % len(code)
    pin = base64.b64encode(hashlib.sha256(code[0].group(1).replace("\r\n", "\n").encode("utf-8")).digest()).decode()
    text, n = re.subn(r"(script-src 'self' 'sha256-)[A-Za-z0-9+/=]+'", lambda m: m.group(1) + pin + "'", text, count=1)
    assert n == 1, "script-src pin not found"
    return text


def seal(text):
    """Write the digests the page itself computes, then ask its Verify button."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as play, tempfile.TemporaryDirectory() as folder:
        browser = play.chromium.launch()
        digests = open_page(browser, text, folder).evaluate(DIGESTS)
        data = json.loads(DATA.search(text).group(2))
        data["release_manifest"].update(digests)
        text = DATA.sub(lambda m: m.group(1) + dump(data) + m.group(3), text)
        page = open_page(browser, text, folder)
        page.eval_on_selector("#verify", "b=>b.click()")
        verdict = page.inner_text("#verifyStatus") or page.text_content("#verifyStatus")
        browser.close()
    return text, verdict


def publish(path, text, version):
    """Seal the page, and only if its Verify button passes write it under the new version's name."""
    text, verdict = seal(repin(text))
    print(verdict)
    if not verdict.startswith("PASS"):
        raise SystemExit("not written")
    target = path.with_name(re.sub(r"-v[\d.]+\.html$", "-v%s.html" % version, path.name))
    path.write_bytes(text.encode("utf-8"))
    path.replace(target)
    return target


def archived(version, day, *slugs):
    path = source()
    text, marked = mark_archived(path.read_bytes().decode("utf-8"), list(slugs), version, day, facts(list(slugs)).get)
    print("marked:", marked or "none")
    if marked:
        print(publish(path, text, version).name)


def rechecked(version, day, *slugs):
    path = source()
    page = path.read_bytes().decode("utf-8")
    rows = json.loads(DATA.search(page).group(2))["repositories"]
    keeper = {r["slug"].lower(): r["assessment"].get("cluster_best") for r in rows}
    asked = list(slugs) + [keeper[x.lower()] for x in slugs if keeper.get(x.lower())]
    found = facts(asked)
    print(publish(path, recheck(page, list(slugs), version, day, found.get), version).name)


def clusters():
    """Print each cluster label and its kept repository, so a new entry can reuse a label."""
    rows = json.loads(DATA.search(source().read_bytes().decode("utf-8")).group(2))["repositories"]
    shelves = {r["assessment"].get("cluster"): r["organization"]["shelf"]
               for r in rows if r.get("organization", {}).get("shelf")}
    for line in sorted({"%s\t%s\t%s" % (r["assessment"]["cluster"], r["assessment"].get("cluster_best", r["slug"]),
                                         shelves.get(r["assessment"]["cluster"], ""))
                        for r in rows if r["assessment"].get("cluster")}):
        print(line)


def main(entries_file, version, day, clear=None):
    path = source()
    entries_file = Path(entries_file)
    entries = json.loads(entries_file.read_text(encoding="utf-8"))
    page = path.read_bytes().decode("utf-8")
    found = facts([e["slug"] for e in entries])
    ok, rejected = screen(entries, json.loads(DATA.search(page).group(2)), found)
    entries_file.with_suffix(".rejected.json").write_text(json.dumps(rejected, indent=1), encoding="utf-8")
    print("left out:", dict(collections.Counter(rejected.values())) or "none")
    if not ok:
        return
    text, added, _ = add(page, ok, version, day, lookup=found.get)
    target = publish(path, text, version)
    print("added %d to %s" % (len(added), target.name))
    if clear == "--clear":
        done = {x.lower() for x in added} | {k.lower() for k, v in rejected.items() if v == "listed"}
        left = [e for e in entries if e["slug"].lower() not in done]
        entries_file.write_text(json.dumps(left, ensure_ascii=False, indent=1), encoding="utf-8")
        print("left in the entries file:", len(left))


if __name__ == "__main__":
    if sys.argv[1] == "--clusters":
        clusters()
    elif sys.argv[1] == "--recheck":
        rechecked(*sys.argv[2:])
    elif sys.argv[1] == "--archived":
        archived(*sys.argv[2:])
    else:
        main(*sys.argv[1:5])
