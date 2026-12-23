"""Shared rollout config for demo and frame gates (one demo-rollout.json, rule 8)."""
import json
import os

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPTS)
HOME = os.path.dirname(ROOT)
OM = os.path.join(HOME, "builder")
ROLLOUT = os.path.join(SCRIPTS, "demo-rollout.json")


def load_rollout():
    if not os.path.isfile(ROLLOUT):
        return {"strict": False, "pilots": [], "rebuilt": [], "injected_reset": []}
    return json.load(open(ROLLOUT, encoding="utf-8"))


def live_apps():
    reg = json.load(open(os.path.join(OM, "registry.json"), encoding="utf-8"))
    pages = reg["pages"] if isinstance(reg, dict) else reg
    out = []
    for p in pages:
        if p.get("archived") or p.get("form", "single") == "remote":
            continue
        if p.get("kind") not in ("apps", "games", "guides", "recipes", "tools", "courses"):
            continue
        slug = p.get("slug")
        kind = p.get("kind", "apps")
        pid = p.get("id", slug)
        if not slug:
            continue
        path = os.path.join(ROOT, kind, slug, "index.html")
        if os.path.isfile(path):
            out.append(
                {
                    "id": pid,
                    "slug": slug,
                    "kind": kind,
                    "path": path,
                    "rel": "%s/%s/index.html" % (kind, slug),
                    "source_glob": p.get("source"),
                }
            )
    return out


def frame_floor_app_ids():
    """Apps on the rebuild stream: hard on platform floor, warn-only on frame layout chrome."""
    cfg = load_rollout()
    return (
        set(cfg.get("rebuilt") or [])
        | set(cfg.get("injected_reset") or [])
        | set(cfg.get("new_apps") or [])
    )


def uses_rebuild_frame(html):
    return "scripts/rebuild/app-frame" in html or "scripts/rebuild/tokens.css" in html


def frame_ids():
    cfg_path = os.path.join(SCRIPTS, "frame_gate.json")
    if not os.path.isfile(cfg_path):
        return "back-to-hub", "factory-reset"
    data = json.load(open(cfg_path, encoding="utf-8"))
    ids = data.get("element_ids") or {}
    return ids.get("back_to_hub", "back-to-hub"), ids.get("factory_reset", "factory-reset")