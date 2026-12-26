"""Common, metadata-only eligibility checks for public repository scouting.

A lead is not a licensed dependency, security approval or adoption decision.
This module performs no I/O. Callers must enforce authorized read-only egress.
"""
import datetime
import re

PUSH_WINDOW_DAYS = 180
RUNTIME = "runtime-candidate"
REFERENCE = "reference-only"
PERMISSIVE = frozenset({
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Unlicense",
    "CC0-1.0", "OFL-1.1", "Zlib",
})
REPO_ID = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+\Z")
LICENSE_ID = re.compile(r"[A-Za-z0-9.+-]{1,40}\Z")


def days_since(iso):
    try:
        t = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (datetime.datetime.now(datetime.timezone.utc) - t).days
    except (ValueError, AttributeError, TypeError):
        return 99999


def license_label(repo):
    license_data = repo.get("license")
    value = license_data.get("spdx_id") if isinstance(license_data, dict) else None
    return value if isinstance(value, str) and LICENSE_ID.fullmatch(value) else "NONE"


def query_policy(cfg, query):
    policy = dict(cfg)
    policy["min_stars"] = query.get("min_stars", cfg.get("min_stars", 0))
    policy["lead_role"] = query.get("lead_role", RUNTIME)
    if type(policy["min_stars"]) is not int or policy["min_stars"] < 0:
        raise ValueError("invalid minimum stars")
    if policy["lead_role"] not in (RUNTIME, REFERENCE):
        raise ValueError("invalid scouting role")
    return policy


def search_query(query, policy):
    date = datetime.date.today() - datetime.timedelta(days=PUSH_WINDOW_DAYS)
    text = "%s pushed:>%s stars:>=%d archived:false is:public" % (
        query["q"], date.isoformat(), policy["min_stars"])
    days = query.get("created_days")
    if days:
        text += " created:>%s" % (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    return text.strip()


def repo_passes_filters(repo, cfg, known, seen):
    if not isinstance(repo, dict):
        return False
    name = repo.get("full_name")
    if not isinstance(name, str) or not REPO_ID.fullmatch(name):
        return False
    fid = name.lower()
    if fid in known or fid in seen:
        return False
    # Authenticated API searches can return non-public repositories. Unknown
    # visibility, malformed metadata and archived repositories fail closed.
    if repo.get("private") is not False or repo.get("archived") is not False:
        return False
    stars = repo.get("stargazers_count")
    minimum = cfg.get("min_stars", 0)
    if type(stars) is not int or type(minimum) is not int or minimum < 0 or stars < minimum:
        return False
    age = days_since(repo.get("pushed_at"))
    if not 0 <= age <= PUSH_WINDOW_DAYS:
        return False
    role = cfg.get("lead_role", RUNTIME)
    if role == REFERENCE:
        # The role forbids copying/vendoring; a missing or restrictive license
        # can be investigated as a reference but is not a runtime candidate.
        return True
    return role == RUNTIME and license_label(repo) in PERMISSIVE
