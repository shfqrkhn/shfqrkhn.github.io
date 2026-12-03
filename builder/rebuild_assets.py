"""Generate rebuild artefacts: app manifests and copy static rebuild scripts into site/."""
import json
import os
import re
import shutil

from paths import OM, OUT, APPS_DIR
import os

GROUPS = [
    ("health-habits", "Health and Habits", ("health", "food")),
    ("home-gear", "Home and Gear", ("home", "money", "games")),
    ("ai-tools", "AI and Tools", ("ai",)),
    ("learning", "Learning", ("learning",)),
]
GROUP_OF = {t: g[0] for g in GROUPS for t in g[2]}
SRC = os.path.join(OM, "..", "sources", "rebuild")
ENGINE = os.path.join(OM, "..", "sources", "engine")
REBUILD_SCRIPTS = os.path.join(OUT, "scripts", "rebuild")


def _has_shipped_data(slug):
    root = os.path.join(APPS_DIR, "data", slug or "")
    return os.path.isdir(root) and any(os.scandir(root))


def _perm(a):
    p = []
    if a.get("form") == "remote" or a.get("sensitive"):
        p.append("network")
    blurb = (a.get("blurb") or "") + " " + (a.get("keywords") or "")
    if re.search(r"\b(AI|model|chat|OpenAI|API)\b", blurb, re.I):
        p.append("connect")
    if "media" in blurb.lower() or a["id"] == "humhaven-radio":
        p.append("media")
    if not p:
        p.append("storage")
    return sorted(set(p))


def build_manifests(apps, version):
    manifest = dict(schemaVersion=1, hubVersion=version, generatedFrom="registry", apps=[])
    for a in sorted(apps, key=lambda x: x["id"]):
        if a.get("sensitive"):
            continue
        manifest["apps"].append(
            dict(
                id=a["id"],
                slug=a.get("folder"),
                route=a.get("dir"),
                title=a["title"],
                group=GROUP_OF.get(a.get("topic"), "learning"),
                topic=a.get("topic"),
                kind=a.get("kind"),
                version=a.get("version"),
                sizeBytes=a.get("size", 0),
                archived=bool(a.get("archived")),
                permissions=_perm(a),
                storageNamespace=a["id"],
                entry="./%s/" % a["dir"] if a.get("dir") else None,
                lazy=bool(a.get("lazy")),
                hue=a.get("hue"),
                retainOfflineShell=_has_shipped_data(a.get("folder")),
            )
        )
    return manifest


def emit(apps, version):
    """Write generated JSON beside authored rebuild scripts in site/scripts/rebuild/."""
    os.makedirs(REBUILD_SCRIPTS, exist_ok=True)
    man = build_manifests(apps, version)
    open(os.path.join(REBUILD_SCRIPTS, "app-manifests.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(man, indent=1, ensure_ascii=False) + "\n"
    )
    smap = os.path.join(SRC, "storage-map.json")
    if os.path.isfile(smap):
        shutil.copyfile(smap, os.path.join(REBUILD_SCRIPTS, "storage-map.json"))
    demo = os.path.join(ENGINE, "demo-mode.js")
    if os.path.isfile(demo):
        shutil.copyfile(demo, os.path.join(REBUILD_SCRIPTS, "demo-mode.js"))