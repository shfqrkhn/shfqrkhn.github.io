"""IntelInsight demo must not touch real localStorage prefs key or intelinsight vault namespace."""
import json
import os
import re
import subprocess
import sys

OM = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(OM, "..")
SRC = os.path.join(ROOT, "sources", "intelinsight")
NODE = os.path.join(SRC, "selftest-demo-vault.js")


def read(name):
    return open(os.path.join(SRC, name), encoding="utf-8").read()


def main():
    fail = []
    demo_ui = read("demo-ui.js")
    app_main = read("app-main.js")
    demo_mode = read("demo-mode.js")
    pb = read("page-body.html")

    if re.search(r'OmnevumVault\.set\s*\(\s*["\']intelinsight["\']', demo_ui):
        fail.append("demo-ui must not write vault namespace intelinsight")
    if "vaultNamespace" not in demo_mode:
        fail.append("demo-mode missing vaultNamespace")
    if "reloadFromStore" not in app_main:
        fail.append("app-main missing reloadFromStore")
    if "DEFEND_KEY" not in app_main:
        fail.append("app-main missing DEFEND_KEY")
    if "IntelInsightDefendCatalog" not in read("defend-catalog.js"):
        fail.append("defend-catalog missing static directory")
    if 'id=mode-defend' not in pb:
        fail.append("page-body missing Defend mode nav")
    if "location.reload" in demo_ui:
        fail.append("demo-ui must not reload on demo enter/exit")
    if ".catch(function" not in app_main and ".catch(function(){})" not in app_main:
        fail.append("app-main serviceWorker.register must use .catch")
    if "updateViaCache" not in app_main:
        fail.append("app-main serviceWorker.register must set updateViaCache none")
    if re.search(r'upd-go[^\\n]*location\\.reload', app_main):
        fail.append("upd-go must not call location.reload (cold launch)")

    if 'id=file-import' in pb and 'aria-label="Import case package"' not in pb:
        fail.append("file-import missing accessible label")

    if not os.path.isfile(NODE):
        fail.append("missing selftest-demo-vault.js")
    else:
        r = subprocess.run(["node", NODE], cwd=SRC, capture_output=True, text=True)
        if r.returncode != 0:
            fail.append("selftest-demo-vault.js failed:\n" + (r.stdout + r.stderr)[-800:])

    if fail:
        for line in fail:
            print("FAIL " + line)
        sys.exit(1)
    print("test_intelinsight_demo_vault: OK")


if __name__ == "__main__":
    main()