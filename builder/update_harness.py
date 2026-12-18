"""Update harness for autonomous agents: list cadences, read embedded meta, checklists, cheap validation.

Usage (repository root):
  python builder/update_harness.py list
  python builder/update_harness.py status
  python builder/update_harness.py checklist <id|all>
  python builder/update_harness.py validate <id|all>
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import CONVERGE, HOME, V  # noqa: E402

MANIFEST = os.path.join(CONVERGE, "update-manifest.json")
REGISTRY = os.path.join(OM, "registry.json")

CADENCE_ORDER = ("monthly", "quarterly", "as-needed", "rare", "never")


def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8"))


def load_registry_by_id():
    reg = json.load(open(REGISTRY, encoding="utf-8"))
    return {p["id"]: p for p in reg.get("pages", [])}


def resolve_glob(path_pattern: str) -> str | None:
    """Resolve a path under HOME; * in the name picks all matches, then highest -vX.Y.Z.html wins."""
    pat = os.path.join(HOME, path_pattern.replace("/", os.sep))
    if "*" not in path_pattern:
        return pat if os.path.isfile(pat) else None
    found = glob.glob(pat)
    if not found:
        return None

    def vkey(p):
        m = re.search(r"-v(\d+)\.(\d+)\.(\d+)\.html$", p)
        return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)

    return sorted(found, key=vkey)[-1]


def resolve_surface_paths(surface: dict) -> list[str]:
    out = []
    for p in surface.get("paths", []):
        r = resolve_glob(p)
        if r:
            out.append(r)
    return out


def _first_json_block(text: str, script_id: str | None = None, hint: str | None = None) -> dict | None:
    if script_id:
        m = re.search(
            r'<script[^>]*\bid="' + re.escape(script_id) + r'"[^>]*>(.*?)</script>',
            text,
            re.S | re.I,
        )
        if m:
            try:
                return json.loads(m.group(1).strip())
            except json.JSONDecodeError:
                return None
    for m in re.finditer(
        r'<script[^>]*type=["\']application/json["\'][^>]*>(.*?)</script>',
        text,
        re.S | re.I,
    ):
        blob = m.group(1).strip()
        if hint and hint.lower() not in blob[:500].lower() and hint.lower() not in m.group(0).lower():
            continue
        try:
            return json.loads(blob)
        except json.JSONDecodeError:
            continue
    return None


def _nested_get(obj: dict, dotted: str):
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def extract_meta(surface: dict, paths: list[str]) -> dict:
    """Best-effort last-updated markers from files on disk."""
    probe = surface.get("meta_probe") or {}
    meta: dict[str, str] = {"source_file": paths[0] if paths else ""}

    if not paths:
        return meta

    primary = paths[0]
    rel = os.path.relpath(primary, HOME).replace("\\", "/")

    if probe.get("file") == "json" or primary.endswith(".json"):
        try:
            doc = json.load(open(primary, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return meta
        for f in probe.get("fields", ["dataVersion", "date", "generated"]):
            if f in doc and doc[f] is not None:
                meta[f] = str(doc[f])
        if "dataVersion" not in meta and "generated" in doc:
            meta["dataVersion"] = str(doc["generated"])
        meta["path"] = rel
        return meta

    if not primary.endswith(".html"):
        meta["path"] = rel
        return meta

    text = open(primary, encoding="utf-8", errors="replace").read()
    meta["path"] = rel

    if probe.get("file") == "html_meta":
        for name in probe.get("names", ["catalogue-version"]):
            m = re.search(
                r'<meta\s+name="' + re.escape(name) + r'"\s+content="([^"]*)"',
                text,
                re.I,
            )
            if m:
                meta[name.replace("-", "_")] = m.group(1)
        return meta

    if probe.get("file") == "app_version" or probe.get("selector"):
        m = re.search(
            r'<meta\s+name="application-version"\s+content="([^"]*)"',
            text,
            re.I,
        )
        if m:
            meta["application_version"] = m.group(1)
        return meta

    if probe.get("file") == "html_attr" and probe.get("hint"):
        hint = probe["hint"]
        if hint in text:
            meta["marker"] = f"contains {hint}"
            m = re.search(r'"asOf"\s*:\s*"([^"]+)"', text)
            if m:
                meta["asOf"] = m.group(1)
        return meta

    if probe.get("file") == "kd_course":
        if "@@KD-STYLE" in text or "ENGN-KD-App" in text:
            meta["kind"] = "kd_course"
        m = re.search(r'APPS-EDUC-\w+-v(\d+\.\d+\.\d+)\.html', rel)
        if m:
            meta["source_version"] = m.group(1)
        return meta

    if probe.get("file") == "app_meta":
        meta["note"] = probe.get("note", "no embedded dataVersion")
        return meta

    block = _first_json_block(
        text,
        script_id=probe.get("id"),
        hint=probe.get("hint"),
    )
    if block:
        for f in probe.get("fields", ["dataVersion", "date"]):
            val = _nested_get(block, f) if "." in f else block.get(f)
            if val is not None:
                meta[f.replace(".", "_")] = str(val)
        if "_meta" in block and isinstance(block["_meta"], dict):
            for k, v in block["_meta"].items():
                meta[f"meta_{k}"] = str(v)

    if "dataVersion" not in meta and "meta_dataVersion" not in meta:
        m = re.search(r'"dataVersion"\s*:\s*(?:"([^"]+)"|(\d+))', text)
        if m:
            meta["dataVersion"] = m.group(1) if m.group(1) is not None else m.group(2)
        m2 = re.search(r'"date"\s*:\s*"([^"]+)"', text[:200000])
        if m2 and "date" not in meta:
            meta["date"] = m2.group(1)

    return meta


def surfaces_for_arg(manifest: dict, arg: str) -> list[dict]:
    all_s = manifest["surfaces"]
    if arg == "all":
        return all_s
    arg_l = arg.lower()
    for s in all_s:
        if s["id"] == arg or (s.get("registry_id") or "").lower() == arg_l:
            return [s]
    # allow registry id alias
    by_reg = load_registry_by_id()
    if arg in by_reg:
        rid = arg
        for s in all_s:
            if s.get("registry_id") == rid:
                return [s]
    print(f"Unknown surface id: {arg}", file=sys.stderr)
    sys.exit(2)


def cmd_list(manifest: dict):
    reg = load_registry_by_id()
    rows = []
    for s in manifest["surfaces"]:
        paths = resolve_surface_paths(s)
        rel_paths = [os.path.relpath(p, HOME).replace("\\", "/") for p in paths]
        title = ""
        if s.get("registry_id") and s["registry_id"] in reg:
            title = reg[s["registry_id"]].get("title", "")
        arch = "yes" if s.get("archived") else "no"
        steps = len(s.get("checklist") or []) + len(manifest.get("standard_ship", []))
        rows.append(
            (
                CADENCE_ORDER.index(s["cadence"]) if s["cadence"] in CADENCE_ORDER else 99,
                s["cadence"],
                s["id"],
                title,
                arch,
                ", ".join(rel_paths[:2]) + (" …" if len(rel_paths) > 2 else ""),
                steps,
                len(s.get("tests") or []),
            )
        )
    rows.sort(key=lambda r: (r[0], r[2]))
    print(f"{'cadence':<12} {'id':<40} {'arch':<5} {'data paths'}")
    print("-" * 100)
    for _, cad, sid, title, arch, pths, steps, ntests in rows:
        label = f"{sid}" + (f" ({title})" if title else "")
        print(f"{cad:<12} {label:<40} {arch:<5} {pths}")
        print(f"{'':12} {'':40} {'':5} agent steps: {steps}; tests: {ntests}")


def cmd_status(manifest: dict):
    print(f"{'id':<40} {'cadence':<12} {'last markers'}")
    print("-" * 90)
    for s in sorted(manifest["surfaces"], key=lambda x: x["id"]):
        paths = resolve_surface_paths(s)
        meta = extract_meta(s, paths)
        bits = []
        for key in (
            "dataVersion",
            "date",
            "meta_dataVersion",
            "meta_date",
            "generated",
            "catalogue_version",
            "application_version",
            "source_version",
            "marker",
            "asOf",
            "note",
        ):
            if key in meta and meta[key]:
                bits.append(f"{key}={meta[key]}")
        if not bits:
            bits.append("(no embedded meta)")
        print(f"{s['id']:<40} {s['cadence']:<12} {'; '.join(bits)}")


def cmd_checklist(manifest: dict, arg: str):
    for s in surfaces_for_arg(manifest, arg):
        paths = resolve_surface_paths(s)
        print(f"# Update checklist: {s['id']}")
        if s.get("archived"):
            print("\n**Archived** — skip routine updates unless reviving the app.\n")
        if s.get("notes"):
            print(f"\n{s['notes']}\n")
        print("## Data paths")
        if paths:
            for p in paths:
                print(f"- `{os.path.relpath(p, HOME).replace(chr(92), '/')}`")
        else:
            print("- (no resolved paths — fix manifest globs)")
        print("\n## Surface steps")
        for i, step in enumerate(s.get("checklist") or [], 1):
            print(f"{i}. {step}")
        print("\n## Standard ship steps")
        for i, step in enumerate(manifest.get("standard_ship", []), 1):
            print(f"{i}. {step}")
        if s.get("tests"):
            print("\n## Tests to run")
            for t in s["tests"]:
                print(f"- `python {t}`")
        print("\n---\n")


def validate_surface(surface: dict, manifest: dict) -> list[str]:
    errors = []
    paths = resolve_surface_paths(surface)
    if not surface.get("paths"):
        errors.append("no paths listed")
    elif not paths:
        errors.append("no paths resolved on disk: " + ", ".join(surface["paths"]))
    else:
        for p in paths:
            if not os.path.isfile(p):
                errors.append(f"missing file: {p}")

    probe = surface.get("meta_probe") or {}
    cadence = surface.get("cadence", "never")
    if cadence in ("never",) and surface.get("archived"):
        return errors

    if not probe and cadence == "never":
        return errors

    meta = extract_meta(surface, paths)
    if probe.get("file") == "json":
        for f in probe.get("fields", []):
            if f not in meta:
                errors.append(f"JSON field missing: {f}")
    elif probe.get("file") == "html_meta":
        for name in probe.get("names", []):
            key = name.replace("-", "_")
            if key not in meta:
                errors.append(f"HTML meta missing: {name}")
    elif probe.get("file") == "html_attr":
        if paths and probe.get("hint"):
            text = open(paths[0], encoding="utf-8", errors="replace").read()
            if probe["hint"] not in text:
                errors.append(f"expected content hint not found: {probe['hint']}")
        elif paths and probe.get("hint"):
            errors.append("no path to check html_attr")
    elif probe.get("file") == "kd_course":
        if paths and "@@KD-STYLE" not in open(paths[0], encoding="utf-8", errors="replace").read():
            errors.append("KD style marker missing (@@KD-STYLE)")
    elif probe.get("file") not in ("app_meta", "app_version", "html_attr") and cadence not in ("never",):
        if "dataVersion" not in meta and "meta_dataVersion" not in meta and "catalogue_version" not in meta:
            if paths and paths[0].endswith(".html"):
                errors.append("schema/data version marker not found (dataVersion or catalogue-version)")

    for t in surface.get("tests") or []:
        tp = os.path.join(HOME, t.replace("/", os.sep))
        if not os.path.isfile(tp):
            errors.append(f"test file missing: {t}")

    return errors


def cmd_validate(manifest: dict, arg: str):
    failed = 0
    for s in surfaces_for_arg(manifest, arg):
        errs = validate_surface(s, manifest)
        if errs:
            failed += 1
            print(f"FAIL {s['id']}:")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"OK   {s['id']}")
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(description="Omnevum content update harness")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="apps/surfaces with cadence and paths")
    sub.add_parser("status", help="embedded meta / last-updated markers")
    cp = sub.add_parser("checklist", help="markdown steps for an agent")
    cp.add_argument("target", help="surface id or 'all'")
    vp = sub.add_parser("validate", help="cheap file and meta checks")
    vp.add_argument("target", help="surface id or 'all'")
    args = ap.parse_args()

    if not os.path.isfile(MANIFEST):
        print(f"Missing {MANIFEST}", file=sys.stderr)
        sys.exit(2)
    manifest = load_manifest()

    if args.cmd == "list":
        cmd_list(manifest)
        return 0
    if args.cmd == "status":
        cmd_status(manifest)
        return 0
    if args.cmd == "checklist":
        cmd_checklist(manifest, args.target)
        return 0
    if args.cmd == "validate":
        return cmd_validate(manifest, args.target)
    return 0


if __name__ == "__main__":
    sys.exit(main())