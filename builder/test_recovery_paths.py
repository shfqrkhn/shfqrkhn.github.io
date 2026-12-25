"""H2: the hub backup is the exact recovery path for AgendaAnchor and MullMatrix; AgendaAnchor's own import is a copy.
Synthetic data only. Needs a built site/."""
import re
import unittest

from builder.browser_harness import SITE, OfflineFiles
from builder.test_restore_safety import READ, RESTORE, store

OWNERS = {
    "commonground-suite": [  # AgendaAnchor Sessions
        store("matters", [{"id": "m-1", "title": "Synthetic matter", "status": "intake"}]),
        store("participants", [{"id": "p-1", "matterId": "m-1", "name": "Synthetic person"}]),
        store("sessions", [{"id": "s-1", "matterId": "m-1", "notes": "n"}, {"id": "s-2", "matterId": "m-1", "notes": "m"}]),
        store("commitments", [{"id": "c-1", "matterId": "m-1", "owner": "p-1", "due": "2026-12-30"}]),
    ],
    "ledger-suite": [  # MullMatrix Briefs
        store("meta", [{"key": "schema", "schemaVersion": 3}], key="key"),
        store("workspaces", [{"id": "ws-1", "name": "Synthetic workspace"}]),
        store("cases", [{"id": "case-1", "workspaceId": "ws-1", "title": "Synthetic case"}]),
        store("decisionRecords", [{"id": "d-1", "caseId": "case-1", "choice": "a"}]),
    ],
}


def export_of(db, stores, version=1):
    return {"format": "omnevum-export", "localStorage": {}, "databases": [{
        "name": db, "version": version,
        "stores": [{"name": s["name"], "keyPath": s["keyPath"], "autoIncrement": False, "indexes": [],
                    "rows": [[r[s["keyPath"]], r] for r in s["rows"]]} for s in stores]}]}


class HubBackupIsTheRecoveryPath(OfflineFiles):
    def test_each_populated_format_restores_exactly_on_a_fresh_profile(self):
        for db, stores in OWNERS.items():
            with self.subTest(db):
                p = self.tab()
                self.assertEqual("imported", p.evaluate(RESTORE, export_of(db, stores))["result"])
                got = p.evaluate(READ, db)
                self.assertEqual({s["name"]: s["rows"] for s in stores}, got["stores"])
                p.context.close()


class AgendaAnchorSaysSo(unittest.TestCase):
    def help(self):
        html = (SITE / "apps/tickletodo-tasks/agendaanchor/index.html").read_text("utf-8")
        return re.search(r'<dialog id="help-dialog".*?</dialog>', html, re.S).group(0)

    def test_help_names_the_hub_backup_as_the_exact_path(self):
        text = re.sub(r"<[^>]+>", "", self.help())
        self.assertIn("Omnevum home, Settings, Back up", text)
        self.assertIn("Restore backup", text)
        self.assertIn("exactly", text)

    def test_help_still_says_import_adds_a_copy(self):
        self.assertIn("An import adds a copy", self.help())


if __name__ == "__main__":
    unittest.main()
