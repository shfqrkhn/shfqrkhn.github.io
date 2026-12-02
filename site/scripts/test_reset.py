"""Unit checks for storage-map coverage used by factory reset. Run from site/."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(ROOT, "rebuild", "storage-map.json")
REQUIRED_LS = [
    "strength_tracker_v1", "strength_tracker_v1_delete_undo", "strength_tracker_v1_diag",
    "strength_tracker_v1_lkg", "strength_tracker_v1_preimport", "strength_tracker_v2_fallback",
    "strength_tracker_rescue_v1", "byok-chat-key-vault-v1", "byok-chat-state-v1", "modeltab-key-vault-v1",
    "modeltab-state-v1", "modeltab-state-premigration-v1", "modeltab-state-recovery-v1",
    "omn.apps.promptpantry-library.v1", "cg.notice.postReload", "byoai_config", "byoai_draft",
    "codex_save_v7", "codex_save_v7_recovery", "rog.shortlist.v1", "rog.views", "garden.zone",
    "pmquiz.reviewlog", "stepsleuth.look", "sealearning.look", "__st_probe", "hades-eris-protocol.probe",
    "wc26_probe", "omnevum.vault.migrated.v1",
]
REQUIRED_SESSION = ["nn.flash", "tsdash.range", "tsdash.sel", "aa.embed.query"]
REQUIRED_IDB = ["ledger-suite"]
REQUIRED_PATTERN = r"^wc26_data_backup_"
REQUIRED_SECRETS = ["byok-chat-key-vault-v1", "modeltab-key-vault-v1"]
DONE_DEPOT = [
    "Done-Depot_drawers_v1", "Done-Depot_focusMin_v1", "Done-Depot_focusTone_v1", "Done-Depot_focus_v1",
    "Done-Depot_sortOrder_v1", "Done-Depot_v1_base", "Done-Depot_v1_base_pre_v2", "Done-Depot_v1_safety_copy",
    "Done-Depot_view_v1",
]
FRUGAL_FERRET_LS = ["pennyplanner.tz", "frugalferret.look"]
FRUGAL_FERRET_IDB = ["FrugalFerretDB", "nFireDB"]
FRUGAL_FERRET_PATTERN = r"^nfire_"

def ns_for_key(m, key):
    if key in m.get("exactKeys", {}):
        return m["exactKeys"][key]
    for p in m.get("prefixRules", []):
        if key.startswith(p["prefix"]):
            return p["namespace"]
    for p in m.get("patternKeys", []):
        if re.match(p["pattern"], key):
            return p["namespace"]
    return None

def main():
    m = json.load(open(MAP, encoding="utf-8"))
    bad = [k for k in REQUIRED_LS if ns_for_key(m, k) is None]
    bad += [k for k in DONE_DEPOT if ns_for_key(m, k) is None]
    bad += [k for k in FRUGAL_FERRET_LS if ns_for_key(m, k) != "frugal-ferret"]
    sess = m.get("sessionKeys") or {}
    bad += ["session:" + k for k in REQUIRED_SESSION if k not in sess]
    idb = {r["dbName"] for r in m.get("indexedDB", [])}
    bad += ["idb:" + k for k in FRUGAL_FERRET_IDB if k not in idb]
    if not any(p.get("pattern") == FRUGAL_FERRET_PATTERN for p in m.get("patternKeys", [])):
        bad.append("pattern:nfire_")
    bad += ["idb:" + k for k in REQUIRED_IDB if k not in idb]
    if not any(p.get("pattern") == REQUIRED_PATTERN for p in m.get("patternKeys", [])):
        bad.append("pattern:wc26_data_backup_")
    secrets = set(m.get("secretKeys") or [])
    bad += ["secret:" + k for k in REQUIRED_SECRETS if k not in secrets]
    if bad:
        print("FAIL test_reset: missing map entries:")
        for x in bad:
            print("  " + x)
        sys.exit(1)
    print("test_reset: OK")

if __name__ == "__main__":
    main()
