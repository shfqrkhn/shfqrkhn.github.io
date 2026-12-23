"""Export the Omnevum Precision Slab portable contract for constrained targets.

Produces:
  - portable_contract.json   (deterministic JSON contract: Ink tokens, icons, caps, P1 profiles)
  - omn_portable_contract.h  (C99 header for <32 KiB RAM / 1-bit Ink targets)

No hardware flashing or device qualification is performed here; physical device
checks remain explicitly marked NOT_RUN per native/x4-pilot/README.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
UI_CSS = REPO_ROOT / "site" / "scripts" / "ui.css"
REGISTRY_JSON = REPO_ROOT / "builder" / "registry.json"
TABLER_MAP = REPO_ROOT / "builder" / "icons" / "tabler" / "map.json"
TABLER_MANIFEST = REPO_ROOT / "builder" / "icons" / "tabler" / "manifest.json"
TABLER_OUTLINE_DIR = REPO_ROOT / "builder" / "icons" / "tabler" / "outline"

MAX_RAM_BYTES = 32768
DISPLAY_WIDTH_PX = 800
DISPLAY_HEIGHT_PX = 480
MIN_HIT_TARGET_PX = 44

CANONICAL_UI_ACTIONS = (
    ("home", "[H]"),
    ("prev", "<"),
    ("next", ">"),
    ("down", "v"),
    ("play", "|>"),
    ("pause", "||"),
    ("more", "..."),
    ("about", "(i)"),
    ("help", "(?)"),
    ("export", "[EXP]"),
    ("import", "[IMP]"),
    ("print", "[PRT]"),
    ("settings", "[SET]"),
    ("reset", "[RST]"),
    ("lock", "[LCK]"),
    ("fallback", "[*]"),
)

# P1 rollout order matches native/x4-pilot/README.md; hardware_status stays NOT_RUN.
P1_PILOT_APPS = (
    {
        "id": "pmquiz",
        "legacyAlias": "projectpopquiz-exams",
        "exporter": "export_pmquiz",
        "storageFormat": "pmquiz.idx+pmquiz.dat",
        "maxRecordBytes": 4096,
        "textFallback": "[Q]",
    },
    {
        "id": "trialtrek-accounting-reader",
        "legacyAlias": "balance-buddy",
        "exporter": "export_balancebuddy",
        "storageFormat": "balancebuddy.idx+balancebuddy.dat",
        "maxRecordBytes": 4096,
        "textFallback": "[B]",
    },
    {
        "id": "done-depot",
        "legacyAlias": "tickletodo-tasks",
        "exporter": "export_tickletodo",
        "storageFormat": "tickletodo.idx+tickletodo.dat",
        "maxRecordBytes": 2048,
        "textFallback": "[T]",
    },
    {
        "id": "strength-tracker",
        "legacyAlias": "flexxfiles-workout-log",
        "exporter": "export_flexxfiles",
        "storageFormat": "flexxfiles.idx+flexxfiles.dat",
        "maxRecordBytes": 2048,
        "textFallback": "[F]",
    },
    {
        "id": "spoonspool-recipes",
        "legacyAlias": "apex-egg-salad",
        "exporter": "export_reciperolodex",
        "storageFormat": "reciperolodex.idx+reciperolodex.dat",
        "maxRecordBytes": 4096,
        "textFallback": "[R]",
    },
)

KNOWN_CAPABILITIES = (
    "appearance",
    "import",
    "export",
    "print",
    "preferences",
    "help",
    "about",
    "reset",
    "demo",
)

CAPABILITY_BITS = {
    name: (1 << idx) for idx, name in enumerate(KNOWN_CAPABILITIES)
}


def resolve_capabilities(declared, granted=None) -> list[str]:
    """Fail-closed capability intersection in canonical order.

    Unknown or non-string entries are ignored, and unless granted is None
    (meaning all declared known capabilities are enabled for host export),
    only capabilities present in BOTH declared and granted survive.
    """
    if not isinstance(declared, (list, tuple, set)):
        return []
    dec_set = {x for x in declared if isinstance(x, str) and x in CAPABILITY_BITS}
    if granted is not None:
        if not isinstance(granted, (list, tuple, set)):
            return []
        grant_set = {x for x in granted if isinstance(x, str) and x in CAPABILITY_BITS}
        dec_set &= grant_set
    return [c for c in KNOWN_CAPABILITIES if c in dec_set]


def check_record_budget(record_bytes: int, max_record_bytes: int = 4096) -> bool:
    """Reject empty or oversized streaming records for <32 KiB RAM targets."""
    if not isinstance(record_bytes, int) or isinstance(record_bytes, bool):
        return False
    return 0 < record_bytes <= max_record_bytes <= (MAX_RAM_BYTES // 4)


def parse_ink_tokens(ui_css_path: Path = UI_CSS) -> dict:
    """Extract monochrome Ink tokens directly from site/scripts/ui.css."""
    css = ui_css_path.read_text(encoding="utf-8")
    m = re.search(r":root\[data-look=ink\]\{([^}]+)\}", css)
    if not m:
        raise ValueError(f"Missing :root[data-look=ink] block in {ui_css_path}")
    props = {}
    for item in m.group(1).split(";"):
        if ":" not in item:
            continue
        k, v = item.split(":", 1)
        props[k.strip()] = v.strip()
    required = ("--bg", "--fg", "--ink", "--mut", "--card", "--line", "--acc", "--on-acc")
    missing = [k for k in required if k not in props]
    if missing:
        raise ValueError(f"Ink tokens missing required properties: {missing}")
    return {
        "look": "ink",
        "bgHex": props["--bg"],
        "fgHex": props["--fg"],
        "inkHex": props["--ink"],
        "mutedHex": props["--mut"],
        "surfaceHex": props["--card"],
        "borderHex": props["--line"],
        "accentHex": props["--acc"],
        "onAccentHex": props["--on-acc"],
        "bitsPerPixel": 1,
        "zeroShadow": props.get("--shadow") == "none",
        "zeroMotion": True,
        "minHitTargetPx": MIN_HIT_TARGET_PX,
    }


def _load_verified_icons(repo_root: Path = REPO_ROOT) -> list[dict]:
    map_data = json.loads((repo_root / "builder" / "icons" / "tabler" / "map.json").read_text(encoding="utf-8"))
    manifest = json.loads((repo_root / "builder" / "icons" / "tabler" / "manifest.json").read_text(encoding="utf-8"))
    outline_dir = repo_root / "builder" / "icons" / "tabler" / "outline"
    manifest_hashes = manifest.get("files", {})
    ui_map = map_data.get("ui", {})
    app_map = map_data.get("apps", {})

    icons = []
    for role, fallback in CANONICAL_UI_ACTIONS:
        slug = ui_map.get(role)
        if not slug:
            raise ValueError(f"Missing UI icon mapping for role {role!r} in map.json")
        svg_path = outline_dir / f"{slug}.svg"
        if not svg_path.is_file():
            raise FileNotFoundError(f"Missing vendored Tabler SVG for {slug!r}: {svg_path}")
        digest = hashlib.sha256(svg_path.read_bytes()).hexdigest()
        expected = manifest_hashes.get(slug)
        if expected != digest:
            raise ValueError(f"SHA-256 mismatch for Tabler icon {slug!r}: {digest} != {expected}")
        icons.append(
            {
                "key": f"ui.{role}",
                "slug": slug,
                "sha256": digest,
                "textFallback": fallback,
            }
        )

    for entry in P1_PILOT_APPS:
        app_id = entry["id"]
        slug = app_map.get(app_id)
        if not slug:
            raise ValueError(f"Missing app icon mapping for {app_id!r} in map.json")
        svg_path = outline_dir / f"{slug}.svg"
        if not svg_path.is_file():
            raise FileNotFoundError(f"Missing vendored Tabler SVG for {slug!r}: {svg_path}")
        digest = hashlib.sha256(svg_path.read_bytes()).hexdigest()
        if manifest_hashes.get(slug) != digest:
            raise ValueError(f"SHA-256 mismatch for app icon {slug!r}")
        icons.append(
            {
                "key": f"app.{app_id}",
                "slug": slug,
                "sha256": digest,
                "textFallback": entry["textFallback"],
            }
        )
    return icons


def build_portable_contract(repo_root: Path = REPO_ROOT) -> dict:
    """Build deterministic portable contract dictionary from canonical web sources."""
    registry = json.loads((repo_root / "builder" / "registry.json").read_text(encoding="utf-8"))
    pages = registry.get("pages", registry) if isinstance(registry, dict) else registry
    by_id = {a["id"]: a for a in pages}

    builder_dir = str(repo_root / "builder")
    if builder_dir not in sys.path:
        sys.path.insert(0, builder_dir)
    from rebuild_assets import _caps, _perm  # noqa: PLC0415

    apps = []
    for order, pilot in enumerate(P1_PILOT_APPS, start=1):
        reg = by_id.get(pilot["id"])
        if not reg:
            raise KeyError(f"Pilot app {pilot['id']!r} missing from registry.json")
        caps = resolve_capabilities(_caps(reg))
        if not check_record_budget(pilot["maxRecordBytes"]):
            raise ValueError(f"Record budget invalid for {pilot['id']}")
        cap_mask = 0
        for c in caps:
            cap_mask |= CAPABILITY_BITS[c]
        route = reg.get("dir") or f"{reg['kind']}/{reg['slug']}/"
        apps.append(
            {
                "order": order,
                "id": reg["id"],
                "legacyAlias": pilot["legacyAlias"],
                "title": reg["title"],
                "route": route,
                "exporter": pilot["exporter"],
                "storageFormat": pilot["storageFormat"],
                "maxRecordBytes": pilot["maxRecordBytes"],
                "permissions": _perm(reg),
                "capabilities": caps,
                "capabilityMask": cap_mask,
                "hardwareQualification": "NOT_RUN",
            }
        )

    icons = _load_verified_icons(repo_root)
    payload = {
        "schemaVersion": 1,
        "contractId": "omn-portable-v1",
        "theme": "precision-slab",
        "hardwareQualification": "NOT_RUN",
        "inkTokens": parse_ink_tokens(repo_root / "site" / "scripts" / "ui.css"),
        "displayConstraints": {
            "widthPx": DISPLAY_WIDTH_PX,
            "heightPx": DISPLAY_HEIGHT_PX,
            "bitsPerPixel": 1,
            "maxRuntimeRamBytes": MAX_RAM_BYTES,
            "recommendedPageSizeBytes": 4096,
        },
        "capabilityVocabulary": list(KNOWN_CAPABILITIES),
        "capabilityBits": dict(CAPABILITY_BITS),
        "icons": icons,
        "apps": apps,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload["sha256"] = hashlib.sha256(canonical).hexdigest()
    return payload


def _c_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def render_c_header(contract: dict) -> str:
    """Render deterministic C99 header from a built portable contract."""
    ink = contract["inkTokens"]
    disp = contract["displayConstraints"]
    lines = [
        "/* Auto-generated by native/exporter/export_portable_contract.py. Do not edit by hand. */",
        "#ifndef OMN_PORTABLE_CONTRACT_H",
        "#define OMN_PORTABLE_CONTRACT_H",
        "",
        "#include <stdint.h>",
        "",
        f'#define OMN_PORTABLE_CONTRACT_ID "{_c_escape(contract["contractId"])}"',
        f'#define OMN_PORTABLE_CONTRACT_SHA256 "{_c_escape(contract["sha256"])}"',
        f'#define OMN_PORTABLE_THEME "{_c_escape(contract["theme"])}"',
        f'#define OMN_PORTABLE_HW_STATUS "{_c_escape(contract["hardwareQualification"])}"',
        "",
        f"#define OMN_PORTABLE_DISPLAY_W {int(disp['widthPx'])}U",
        f"#define OMN_PORTABLE_DISPLAY_H {int(disp['heightPx'])}U",
        f"#define OMN_PORTABLE_BPP {int(disp['bitsPerPixel'])}U",
        f"#define OMN_PORTABLE_MAX_RAM_BYTES {int(disp['maxRuntimeRamBytes'])}U",
        f"#define OMN_PORTABLE_PAGE_BYTES {int(disp['recommendedPageSizeBytes'])}U",
        f"#define OMN_PORTABLE_MIN_HIT_PX {int(ink['minHitTargetPx'])}U",
        "",
        "/* 1-bit Ink palette constants derived from site/scripts/ui.css [data-look=ink] */",
        "#define OMN_INK_BG_RGB565 0xFFFFU",
        "#define OMN_INK_FG_RGB565 0x0000U",
        "#define OMN_INK_BG_PIXEL 0U",
        "#define OMN_INK_FG_PIXEL 1U",
        "",
    ]
    for name, bit in contract["capabilityBits"].items():
        macro = "OMN_CAP_" + name.upper()
        lines.append(f"#define {macro} 0x{bit:04X}U")
    lines.append("")
    lines.append(f"#define OMN_PORTABLE_ICON_COUNT {len(contract['icons'])}U")
    lines.append("typedef struct {")
    lines.append("    const char *key;")
    lines.append("    const char *tabler_slug;")
    lines.append("    const char *text_fallback;")
    lines.append("} omn_portable_icon_t;")
    lines.append("")
    lines.append("static const omn_portable_icon_t OMN_PORTABLE_ICONS[] = {")
    for ic in contract["icons"]:
        lines.append(
            f'    {{"{_c_escape(ic["key"])}", "{_c_escape(ic["slug"])}", "{_c_escape(ic["textFallback"])}"}},'
        )
    lines.append("};")
    lines.append("")
    lines.append(f"#define OMN_PORTABLE_APP_COUNT {len(contract['apps'])}U")
    lines.append("typedef struct {")
    lines.append("    uint8_t order;")
    lines.append("    const char *id;")
    lines.append("    const char *alias;")
    lines.append("    const char *storage_format;")
    lines.append("    uint16_t max_record_bytes;")
    lines.append("    uint16_t cap_mask;")
    lines.append("} omn_portable_app_t;")
    lines.append("")
    lines.append("static const omn_portable_app_t OMN_PORTABLE_APPS[] = {")
    for app in contract["apps"]:
        lines.append(
            f'    {{{app["order"]}U, "{_c_escape(app["id"])}", "{_c_escape(app["legacyAlias"])}", '
            f'"{_c_escape(app["storageFormat"])}", {int(app["maxRecordBytes"])}U, 0x{int(app["capabilityMask"]):04X}U}},'
        )
    lines.append("};")
    lines.append("")
    lines.append("static inline int omn_cap_allowed(uint16_t declared_mask, uint16_t requested_bit) {")
    lines.append("    if (requested_bit == 0U || (requested_bit & (requested_bit - 1U)) != 0U) { return 0; }")
    lines.append("    return (declared_mask & requested_bit) == requested_bit ? 1 : 0;")
    lines.append("}")
    lines.append("")
    lines.append("#endif /* OMN_PORTABLE_CONTRACT_H */")
    lines.append("")
    return "\n".join(lines)


def export_portable_contract(out_dir: Path, repo_root: Path = REPO_ROOT) -> dict:
    """Write deterministic portable_contract.json and omn_portable_contract.h into out_dir."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    contract = build_portable_contract(repo_root=repo_root)
    header_text = render_c_header(contract)

    json_path = out_dir / "portable_contract.json"
    header_path = out_dir / "omn_portable_contract.h"
    json_path.write_text(json.dumps(contract, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    header_path.write_text(header_text, encoding="utf-8")
    return {
        "contract": contract,
        "json_path": str(json_path),
        "header_path": str(header_path),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True, help="Output directory for portable contract files")
    args = ap.parse_args(argv)
    res = export_portable_contract(Path(args.out_dir))
    print(f"Exported portable contract ({res['contract']['sha256'][:12]}) -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
