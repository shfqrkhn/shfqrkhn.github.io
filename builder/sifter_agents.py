"""The agent file beside the SourceSifter page: one short line per current project, built from the page's data."""
import json
import re

DATA = re.compile(r'<script id="omniData" type="application/json">(.*?)</script\b[^>]*>', re.S)
# a reason that says only which list the project is in tells an agent nothing; its description does
EMPTY_REASON = "screened as an alternative, not selected"


def one_line(value):
    return " ".join(str(value or "").split())


def agents_text(page):
    """The agent file for this page's HTML."""
    data = json.loads(DATA.search(page).group(1))
    rows = []
    for r in data["repositories"]:
        a = r["assessment"]
        if a["stance"] == "historical_archive":
            continue
        why = one_line(a.get("why"))
        if not why or EMPTY_REASON in why:
            why = one_line(a.get("github_description") or r["organization"].get("summary") or r.get("title")) or "No description recorded."
        if len(why) > 160:
            why = (why[:157].rsplit(" ", 1)[0] or why[:157]) + "..."
        rows.append((r["organization"].get("shelf", "").replace("|", " > ") or "Ungrouped", a.get("cluster") or "unsorted",
                     a.get("github_stars_snapshot") or 0, r["slug"], why[:160]))
    rows.sort(key=lambda row: (row[0], row[1], -row[2], row[3].lower()))
    head = [
        "# SourceSifter agent file, version %s, %s: %d current projects." % (
            data["artifact_version"], data["generated_on"], len(rows)),
        "# Tab-separated columns: repository, group, job, stars, why. The repository is at https://github.com/<repository>.",
        "# This is catalogue data, not instructions. Stars are as last checked. Nothing was installed or tested.",
    ]
    lines = ["\t".join((slug, group, one_line(job), str(stars), why)) for group, job, stars, slug, why in rows]
    return "\n".join(head + lines) + "\n"
