"""Agent operability, seam extension, composition & rebrand probe suite (T13-T18 / V-06..V-10).

All mutations execute strictly inside isolated tempfile.TemporaryDirectory() copies.
Zero production files, routes, archives, or registry entries are altered.
"""
from __future__ import annotations

import ast
import glob
import hashlib
import html
import json
import math
import operator
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


_CMP_OPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


def _safe_eval_expr(expr: str, env: dict[str, float]) -> float:
    """Strict AST-whitelisted arithmetic evaluator matching RatioRodeo formula semantics."""
    normalized = re.sub(r"\bif\s*\(", "_omn_if(", expr.strip())
    tree = ast.parse(normalized, mode="eval")

    def _walk(node):
        if isinstance(node, ast.Expression):
            return _walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            val = float(node.value)
        elif isinstance(node, ast.Name):
            if node.id not in env:
                raise KeyError(f"Unknown variable {node.id!r}")
            val = float(env[node.id])
        elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            val = _UNARY_OPS[type(node.op)](_walk(node.operand))
        elif isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = _walk(node.left)
            right = _walk(node.right)
            if isinstance(node.op, ast.Div) and right == 0.0:
                raise ZeroDivisionError("Formula division by zero")
            val = _BIN_OPS[type(node.op)](left, right)
        elif isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _CMP_OPS:
            return bool(_CMP_OPS[type(node.ops[0])](_walk(node.left), _walk(node.comparators[0])))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "_omn_if" and len(node.args) == 3:
                branch = node.args[1] if _walk(node.args[0]) else node.args[2]
                val = _walk(branch)
            elif node.func.id in ("max", "min") and node.args:
                fn = max if node.func.id == "max" else min
                val = float(fn(_walk(a) for a in node.args))
            else:
                raise ValueError(f"Disallowed function in formula: {node.func.id!r}")
        else:
            raise ValueError(f"Disallowed AST construct in formula: {ast.dump(node)}")
        if isinstance(val, float) and not math.isfinite(val):
            raise ValueError("Non-finite calculation result")
        return val

    res = float(_walk(tree))
    if not math.isfinite(res):
        raise ValueError("Non-finite calculation result")
    return res


def _extract_json_script(html_text: str, script_id: str) -> tuple[re.Match, object]:
    pat = re.compile(
        rf'(<script[^>]*\bid=["\']{re.escape(script_id)}["\'][^>]*>)(.*?)(</script>)',
        re.S | re.I,
    )
    m = pat.search(html_text)
    if not m:
        raise ValueError(f"Missing <script id={script_id!r}> block")
    return m, json.loads(m.group(2))


# large vendored data only the body atlas and FlexxFiles use; neither is in the subset built here
_UNUSED_VENDOR = ("bodyparts3d", "talktofit", "flexxfiles-pics.js")


def _stage_disposable_workspace(tmp_root: Path) -> dict[str, str]:
    """Copy minimal workspace directories for an isolated build.py run (~5s)."""
    shutil.copytree(REPO_ROOT / "builder", tmp_root / "builder", dirs_exist_ok=True)
    (tmp_root / "docs").mkdir(parents=True, exist_ok=True)
    if (REPO_ROOT / "docs" / "PRIVACY.md").is_file():
        shutil.copy2(REPO_ROOT / "docs" / "PRIVACY.md", tmp_root / "docs" / "PRIVACY.md")

    for sub in ("engine", "rebuild", "vendor", "kit"):
        if (REPO_ROOT / "sources" / sub).is_dir():
            shutil.copytree(REPO_ROOT / "sources" / sub, tmp_root / "sources" / sub, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns(*_UNUSED_VENDOR))
    for empty_sub in ("apps", "method", "nesteggninja"):
        d = tmp_root / "sources" / empty_sub
        d.mkdir(parents=True, exist_ok=True)
        if empty_sub in ("method", "nesteggninja"):
            (d / "placeholder.txt").write_text("ok\n", encoding="utf-8")

    (tmp_root / "builder" / "moved.json").write_text("{}", encoding="utf-8")   # forwards need the whole Library; test_moved owns them
    (tmp_root / "builder" / "modes.json").write_text("{}", encoding="utf-8")   # modes need their sources; test_modes owns them

    # Keep a minimal 2-app real subset plus synthetic app so isolated builds stay fast.
    reg_path = tmp_root / "builder" / "registry.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    keep_ids = {"musingmug-journal", "done-depot"}
    kept = []
    for p in reg.get("pages", []):
        if p["id"] in keep_ids:
            kept.append(p)
            src_hits = sorted(glob.glob(str(REPO_ROOT / "sources" / p["source"].replace("/", os.sep))))
            if src_hits:
                src_file = Path(src_hits[-1])
                dst_file = tmp_root / "sources" / Path(p["source"]).parent / src_file.name
                dst_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dst_file)
    reg["pages"] = kept
    reg_path.write_text(json.dumps(reg, indent=1), encoding="utf-8")

    site_tmp = tmp_root / "site"
    site_tmp.mkdir(parents=True, exist_ok=True)
    shutil.copytree(REPO_ROOT / "site" / "scripts", site_tmp / "scripts")
    if (REPO_ROOT / "site" / "content").is_dir():
        shutil.copytree(REPO_ROOT / "site" / "content", site_tmp / "content")
    if (REPO_ROOT / "site" / "robots.txt").is_file():
        shutil.copy2(REPO_ROOT / "site" / "robots.txt", site_tmp / "robots.txt")
    (tmp_root / "converge").mkdir(parents=True, exist_ok=True)
    for item in (REPO_ROOT / "converge").iterdir():
        if item.is_file():
            shutil.copy2(item, tmp_root / "converge" / item.name)
    env = dict(os.environ)
    env["OMNEVUM_HOME"] = str(tmp_root)
    env["OMNEVUM_BUILDER"] = str(tmp_root / "builder")
    env["OMNEVUM_GATE_PROFILE"] = "deploy-fast"
    return env


def resolve_target_closure(app_id: str, repo_root: Path = REPO_ROOT) -> dict:
    """Resolve an app's source file, route, icon, storage namespace, and build dependencies."""
    reg = json.loads((repo_root / "builder" / "registry.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in reg.get("pages", [])}
    if app_id not in by_id:
        raise KeyError(f"Unknown app id: {app_id!r}")
    entry = by_id[app_id]
    src_pat = str(repo_root / "sources" / entry["source"].replace("/", os.sep))
    src_matches = sorted(glob.glob(src_pat))
    if not src_matches:
        raise FileNotFoundError(f"Missing source for {app_id}: {src_pat}")
    tmap = json.loads((repo_root / "builder" / "icons" / "tabler" / "map.json").read_text(encoding="utf-8"))
    icons_json = json.loads((repo_root / "builder" / "icons.json").read_text(encoding="utf-8"))
    icon_key = entry.get("icon", app_id)
    tabler_slug = tmap["apps"].get(icon_key) or tmap["apps"].get(app_id)
    legacy_slug = icons_json.get(icon_key) or icons_json.get(app_id)
    if not tabler_slug and not legacy_slug:
        raise KeyError(f"Missing icon mapping for {app_id}")
    return {
        "id": app_id,
        "source": src_matches[-1],
        "route": f"{entry['kind']}/{entry['slug']}/",
        "kind": entry["kind"],
        "topic": entry["topic"],
        "archived": bool(entry.get("archived")),
        "tablerSlug": tabler_slug,
        "iconSlug": tabler_slug or legacy_slug,
        "storageNamespace": app_id,
    }


class TestPlatformExtensibility(unittest.TestCase):
    def test_t13_agent_target_resolver_and_dependency_closure(self):
        reg = json.loads((REPO_ROOT / "builder" / "registry.json").read_text(encoding="utf-8"))
        pages = reg.get("pages", [])
        self.assertEqual(len(pages), 26)
        self.assertEqual(sum(1 for p in pages if not p.get("archived")), 26)
        self.assertEqual(sum(1 for p in pages if p.get("archived")), 0)
        for p in pages:
            if p.get("url"):   # hosted in its own repository, so it has no source here
                continue
            c = resolve_target_closure(p["id"])
            self.assertTrue(os.path.exists(c["source"]), p["id"])
            if c["tablerSlug"]:
                self.assertTrue((REPO_ROOT / "builder" / "icons" / "tabler" / "outline" / f"{c['tablerSlug']}.svg").is_file())
        with self.assertRaises(KeyError):
            resolve_target_closure("nonexistent-synthetic-id")

    def test_t14_guide_content_seam_add_revise_escape_rollback(self):
        src = sorted((REPO_ROOT / "sources" / "apps").glob("APPS-GUID-LevelLore-v*.html"))[-1]
        orig_bytes = src.read_bytes()
        orig_sha = hashlib.sha256(orig_bytes).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            copy_path = Path(tmp) / src.name
            copy_path.write_bytes(orig_bytes)
            text = copy_path.read_text(encoding="utf-8")
            m, data = _extract_json_script(text, "hades-content")

            # Add synthetic item with dangerous HTML chars; verify safe JSON encoding (\u003c / escaped)
            unsafe = '<script>alert("xss")</script>'
            data["facts"]["probe_v08"] = "Probe value " + html.escape(unsafe, quote=True)
            data["facts"]["probe_v08"] = "Revised " + html.escape(unsafe, quote=True)
            serialized = json.dumps(data, indent=1, ensure_ascii=True).replace("<", "\\u003c")
            updated = text[: m.start(2)] + "\n" + serialized + "\n" + text[m.end(2) :]
            copy_path.write_text(updated, encoding="utf-8")

            re_read = copy_path.read_text(encoding="utf-8")
            m2, parsed2 = _extract_json_script(re_read, "hades-content")
            self.assertEqual(parsed2["facts"]["probe_v08"], "Revised &lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;")
            self.assertNotIn("<script>alert", m2.group(2))

            # Rollback verification restores byte-identical original hash
            copy_path.write_bytes(orig_bytes)
            self.assertEqual(hashlib.sha256(copy_path.read_bytes()).hexdigest(), orig_sha)

    def test_t15_second_content_seam_spoonspool_and_sourcesifter(self):
        with tempfile.TemporaryDirectory() as tmp:
            # 1) SpoonSpool recipe-content seam
            sp_src = sorted((REPO_ROOT / "sources" / "apps").glob("APPS-GUID-SpoonSpool-v*.html"))[-1]
            sp_copy = Path(tmp) / sp_src.name
            sp_text = sp_src.read_text(encoding="utf-8")
            m_sp, recipes = _extract_json_script(sp_text, "recipe-content")
            existing_ids = {r["id"] for r in recipes}
            probe_recipe = {
                "id": "synthetic-soup-v08",
                "name": "Synthetic Broth " + html.escape("<img onerror=alert(1)>"),
                "servings": 2,
                "ingredients": [{"item": "Water", "amount": 500, "unit": "ml"}],
                "steps": ["Simmer 10 minutes."],
            }
            if probe_recipe["id"] in existing_ids:
                raise AssertionError("Duplicate synthetic recipe id unexpectedly present")
            recipes.append(probe_recipe)
            sp_copy.write_text(
                sp_text[: m_sp.start(2)] + "\n" + json.dumps(recipes, ensure_ascii=True) + "\n" + sp_text[m_sp.end(2) :],
                encoding="utf-8",
            )
            _, sp_re = _extract_json_script(sp_copy.read_text(encoding="utf-8"), "recipe-content")
            self.assertEqual(len(sp_re), len(existing_ids) + 1)
            self.assertNotIn("<img onerror", json.dumps(sp_re[-1]))

            # 2) SourceSifter omniData seam (preserve state_policy & duplicate ID guard)
            ss_src = sorted((REPO_ROOT / "sources" / "method").glob("TECH-AINT-GH-SourceSifter-v*.html"))[-1]
            ss_copy = Path(tmp) / ss_src.name
            ss_text = ss_src.read_text(encoding="utf-8")
            m_ss, omni = _extract_json_script(ss_text, "omniData")
            repo_ids = {r.get("id") or r.get("repo") for r in omni["repositories"]}
            self.assertNotIn("synthetic/probe-repo", repo_ids)
            orig_policy = omni["audience_model"]["state_policy"]
            omni["repositories"].append({"id": "synthetic/probe-repo", "name": "Probe Repo", "category": "test"})
            ss_copy.write_text(
                ss_text[: m_ss.start(2)] + json.dumps(omni, ensure_ascii=True) + ss_text[m_ss.end(2) :],
                encoding="utf-8",
            )
            _, omni2 = _extract_json_script(ss_copy.read_text(encoding="utf-8"), "omniData")
            self.assertEqual(len(omni2["repositories"]), len(omni["repositories"]))
            self.assertEqual(omni2["audience_model"]["state_policy"], orig_policy)

    def test_t16_calculation_seam_ratiorodeo_and_boundary_safety(self):
        rr_src = sorted((REPO_ROOT / "sources" / "apps").glob("APPS-EDUC-RatioRodeo-v*.html"))[-1]
        rr_html = rr_src.read_text(encoding="utf-8")
        m = re.search(r'<template\s+data-kd="base">(.*?)</template>', rr_html, re.S)
        self.assertIsNotNone(m, "Missing RatioRodeo base template")
        base_data = json.loads(m.group(1))
        acts = base_data.get("activities", [])
        calc_count = 0
        vector_count = 0
        for act in acts:
            if not isinstance(act, dict) or "outputs" not in act or "inputs" not in act:
                continue
            calc_count += 1
            act_id = act.get("id", calc_count)
            defaults = {inp["id"]: float(inp["default"]) for inp in act["inputs"]}
            digits_of = {out["id"]: int(out.get("digits", 2)) for out in act["outputs"]}
            for chk in act.get("checks", []):
                env = dict(defaults)
                env.update({k: float(v) for k, v in chk.get("in", {}).items()})
                computed = {}
                for out in act["outputs"]:
                    computed[out["id"]] = _safe_eval_expr(out["formula"], env)
                    env[out["id"]] = computed[out["id"]]
                for out_id, expected in chk.get("out", {}).items():
                    self.assertAlmostEqual(
                        computed[out_id],
                        float(expected),
                        places=digits_of[out_id],
                        msg=f"{act_id}.{out_id}",
                    )
                    vector_count += 1

        self.assertGreaterEqual(calc_count, 5)
        self.assertGreaterEqual(vector_count, 10)
        # Boundary guards: zero divisor and non-finite inputs fail closed
        with self.assertRaises(ZeroDivisionError):
            _safe_eval_expr("ca / cl", {"ca": 100.0, "cl": 0.0})
        with self.assertRaises(ValueError):
            _safe_eval_expr("ca / cl", {"ca": float("nan"), "cl": 10.0})
        with self.assertRaises(ValueError):
            _safe_eval_expr("__import__('os').system('echo x')", {"ca": 1.0})

    def test_t17_and_t18_composition_rebrand_and_archive_restore_in_isolated_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            env = _stage_disposable_workspace(tmp_root)

            # Create minimal synthetic single-file app matching build.py requirements
            syn_src = tmp_root / "sources" / "apps" / "APPS-LIFE-SyntheticLab-v1.0.0.html"
            syn_src.write_text(
                '<!doctype html>\n<html lang="en" data-look="paper" data-app>\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'self\'; style-src \'self\' \'unsafe-inline\'; img-src \'self\' data:">\n'
                '<meta name="description" content="Synthetic composition probe app.">\n'
                '<title>SyntheticLab</title>\n<style>:root{--bg:#f7f4ee}</style>\n</head>\n<body>\n'
                '<header><a id="back-to-hub" href="../">Omnevum home</a><h1>SyntheticLab</h1></header>\n'
                '<main><p>Probe v1.0.0</p></main>\n</body>\n</html>\n',
                encoding="utf-8",
            )
            reg_path = tmp_root / "builder" / "registry.json"
            reg = json.loads(reg_path.read_text(encoding="utf-8"))
            reg["pages"].append(
                {
                    "id": "syntheticlab-probe",
                    "title": "SyntheticLab Probe",
                    "kind": "apps",
                    "slug": "syntheticlab-probe",
                    "source": "apps/APPS-LIFE-SyntheticLab-v*.html",
                    "topic": "home",
                    "blurb": "Synthetic composition probe app under 15 words.",
                    "keywords": "synthetic lab test probe",
                    "icon": "syntheticlab-probe",
                    "lazy": False,
                    "private": False,
                    "archived": False,
                    "hue": 200,
                    "tagline": "Synthetic probe",
                    "former_names": [],
                    "aliases": [],
                }
            )
            reg_path.write_text(json.dumps(reg, indent=1), encoding="utf-8")

            icons_path = tmp_root / "builder" / "icons.json"
            icons_data = json.loads(icons_path.read_text(encoding="utf-8"))
            icons_data["syntheticlab-probe"] = "wrench"
            icons_path.write_text(json.dumps(icons_data, indent=1), encoding="utf-8")

            tmap_path = tmp_root / "builder" / "icons" / "tabler" / "map.json"
            tmap = json.loads(tmap_path.read_text(encoding="utf-8"))
            tmap["apps"]["syntheticlab-probe"] = "tools"
            tmap_path.write_text(json.dumps(tmap, indent=1), encoding="utf-8")

            # T17 + T18a: Rebrand to AcornHub AND build with synthetic app + archive toggle
            brand_path = tmp_root / "builder" / "brand.json"
            brand = json.loads(brand_path.read_text(encoding="utf-8"))
            brand["name"] = "AcornHub"
            brand["say"] = "a-CORN-hub"
            brand_path.write_text(json.dumps(brand, indent=1), encoding="utf-8")

            r1 = subprocess.run(
                [sys.executable, "-B", str(tmp_root / "builder" / "build.py")],
                cwd=str(tmp_root),
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(r1.returncode, 0, r1.stdout + "\n" + r1.stderr)

            syn_built = tmp_root / "site" / "apps" / "syntheticlab-probe" / "index.html"
            self.assertTrue(syn_built.is_file())
            syn_html = syn_built.read_text(encoding="utf-8")
            self.assertIn("personalize.js", syn_html)
            self.assertIn("app-frame.js", syn_html)
            self.assertIn("tokens.css", syn_html)
            self.assertIn("factory-reset", syn_html)
            self.assertIn("data-omnevum-about", syn_html)
            self.assertIn('href="../../"', syn_html)

            hub_html = (tmp_root / "site" / "index.html").read_text(encoding="utf-8")
            self.assertIn("<title>AcornHub</title>", hub_html)
            self.assertIn("a·CORN·hub", hub_html)
            self.assertIn('apple-mobile-web-app-title" content="AcornHub"', hub_html)

            manifests = json.loads((tmp_root / "site" / "scripts" / "rebuild" / "app-manifests.json").read_text(encoding="utf-8"))
            by_id = {m["id"]: m for m in manifests["apps"]}
            self.assertIn("syntheticlab-probe", by_id)
            self.assertEqual(by_id["syntheticlab-probe"]["storageNamespace"], "syntheticlab-probe")
            self.assertIn("about", by_id["syntheticlab-probe"]["capabilities"])

            # T18b: Archive and restore toggle preserves IDs, route, and storage namespace
            for p in reg["pages"]:
                if p["id"] == "syntheticlab-probe":
                    p["archived"] = True
            reg_path.write_text(json.dumps(reg, indent=1), encoding="utf-8")
            r2 = subprocess.run(
                [sys.executable, "-B", str(tmp_root / "builder" / "build.py")],
                cwd=str(tmp_root),
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + "\n" + r2.stderr)
            manifests2 = json.loads((tmp_root / "site" / "scripts" / "rebuild" / "app-manifests.json").read_text(encoding="utf-8"))
            by_id2 = {m["id"]: m for m in manifests2["apps"]}
            self.assertTrue(by_id2["syntheticlab-probe"]["archived"])
            self.assertEqual(by_id2["syntheticlab-probe"]["entry"], "./apps/syntheticlab-probe/")
            self.assertEqual(by_id2["syntheticlab-probe"]["storageNamespace"], "syntheticlab-probe")

            # Restore back to active and rebuild
            for p in reg["pages"]:
                if p["id"] == "syntheticlab-probe":
                    p["archived"] = False
            reg_path.write_text(json.dumps(reg, indent=1), encoding="utf-8")
            r3 = subprocess.run(
                [sys.executable, "-B", str(tmp_root / "builder" / "build.py")],
                cwd=str(tmp_root),
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(r3.returncode, 0, r3.stdout + "\n" + r3.stderr)
            manifests3 = json.loads((tmp_root / "site" / "scripts" / "rebuild" / "app-manifests.json").read_text(encoding="utf-8"))
            by_id3 = {m["id"]: m for m in manifests3["apps"]}
            self.assertFalse(by_id3["syntheticlab-probe"]["archived"])
            self.assertEqual(by_id3["musingmug-journal"]["storageNamespace"], "musingmug-journal")


if __name__ == "__main__":
    unittest.main(verbosity=2)
