"""Add researched repositories to the SourceSifter catalogue, keeping its own integrity check passing.

    python converge/sourcesifter_add.py entries.json VERSION YYYY-MM-DD

entries.json: [{"slug", "name", "domain", "topic", "stream": "build"|"explore", "family", "why", "tradeoff",
"stance" (optional), "stages" (optional)}]. Repository facts come from the GitHub API (needs `gh`).
A repository already listed is skipped. Nothing is written unless the page's Verify button then says PASS.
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


def add(page, entries, version, day):
    data = json.loads(DATA.search(page).group(2))
    have = {r["slug"].lower() for r in data["repositories"]}
    fresh = [e for e in entries if e["slug"].lower() not in have]
    skipped = [e["slug"] for e in entries if e["slug"].lower() in have]
    if not fresh:
        return page, [], skipped
    old = {"repos": len(data["repositories"]), "version": data["artifact_version"]}
    for e in fresh:
        g = github(e["slug"])
        slug, licence = g["full_name"], (g.get("license") or {}).get("spdx_id") or "NOASSERTION"
        summary = " ".join((g.get("description") or "").split())
        data["repositories"].append({
            "id": slug.lower(), "slug": slug, "status": "researched_addition", "category_code": "EXT",
            "category_name": e["topic"], "title": e["name"], "url": "https://github.com/" + slug,
            "organization": {"domain": e["domain"], "topic": e["topic"], "name": e["name"], "summary": summary,
                             "classification_basis": "new-research-foundation-" + day,
                             "summary_basis": "github-api", "summary_verified_live": True,
                             "classification_reference": "public GitHub metadata " + day},
            "assessment": {"stance": e.get("stance", "conditional_option"),
                           "screening_state": "screened_from_metadata_or_historical_evidence",
                           "why": e["why"], "tradeoff": e["tradeoff"], "comparison_family": e["family"],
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
    stances = collections.Counter(r["assessment"]["stance"] for r in data["repositories"])
    data["curation"].update(version=version, review_date=day,
                            counts={k: stances.get(k, 0) for k in data["curation"]["counts"]})
    data["artifact_version"], data["parent_artifact_version"], data["generated_on"] = version, old["version"], day
    release = data["release_manifest"]
    release.update(version=version, parent_version=old["version"], date=day)
    release["change_log"].insert(0, {"date": day, "version": version,
                                     "change": "Add %d researched repositories from public GitHub metadata; nothing installed or run." % n})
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


def main(entries_file, version, day):
    path = source()
    entries = json.loads(Path(entries_file).read_text(encoding="utf-8"))
    text, added, skipped = add(path.read_bytes().decode("utf-8"), entries, version, day)
    print("already listed:", ", ".join(skipped) or "none")
    if not added:
        return
    text, verdict = seal(repin(text))
    print(verdict)
    if not verdict.startswith("PASS"):
        raise SystemExit("not written")
    path.write_bytes(text.encode("utf-8"))
    print("added %d to %s" % (len(added), path.name))


if __name__ == "__main__":
    main(*sys.argv[1:4])
