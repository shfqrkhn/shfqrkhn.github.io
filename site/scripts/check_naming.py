"""Naming gate: alliterative CamelCase pun on the roster (mechanical rules only).

Clash checks against products, repos, packages, stores and trademarks are manual (owner shortlist).
When builder/sprawl-baseline.json and check_sprawl.py land (scout PR), keep these rules here or fold them into the sprawl gate."""
import json
import os
import re
import sys

HOME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REG = os.path.join(HOME, "builder", "registry.json")
PART = re.compile(r"[A-Z][a-z0-9]+")
errors = []


def pun_parts(pun):
    return PART.findall(pun or "")


def load_pages():
    data = json.load(open(REG, encoding="utf-8"))
    return data.get("pages", data) if isinstance(data, dict) else data


def main():
    stems = {}
    for p in load_pages():
        if p.get("archived"):
            continue
        who = p.get("id", "?")
        title = (p.get("title") or "").strip()
        if not title:
            errors.append("%s: missing title" % who)
            continue
        pun = title.split(None, 1)[0]
        parts = pun_parts(pun)
        if len(parts) < 2:
            errors.append("%s: title pun '%s' must be two CamelCase words (NoodleNudge style)" % (who, pun))
            continue
        if parts[0][0].lower() != parts[1][0].lower():
            errors.append(
                "%s: title pun '%s' must be alliterative (both words start with the same letter; got %s and %s)"
                % (who, pun, parts[0][0], parts[1][0])
            )
        stem = parts[0]
        if stem in stems:
            errors.append(
                "%s: first pun word '%s' already used on %s (each pun stem must be unique on the roster)"
                % (who, stem, stems[stem])
            )
        else:
            stems[stem] = who

    if errors:
        print("naming gate failed:\n" + "\n".join("  - " + e for e in errors))
        return 1
    print("naming gate: %d live titles, %d pun stems" % (len(stems), len(stems)))
    return 0


if __name__ == "__main__":
    sys.exit(main())