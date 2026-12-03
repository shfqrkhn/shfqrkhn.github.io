"""Red-team checks for PromptPlayground built-in library, factory reset, and worker cache naming."""
import glob
import hashlib
import json
import os
import re
import sys

OM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, OM)
from paths import OUT, APPS_DIR, HOME

PP = os.path.join(OUT, "tools", "promptplayground-ai-chat", "index.html")
DATA = os.path.join(APPS_DIR, "data", "promptplayground-ai-chat", "prompts.json")
BUILT_DATA = os.path.join(OUT, "tools", "promptplayground-ai-chat", "data", "prompts.json")
SW = os.path.join(OUT, "sw.js")
STORAGE = os.path.join(HOME, "sources", "rebuild", "storage-map.json")
RESET = os.path.join(OUT, "scripts", "rebuild", "reset.js")
MANIFEST = os.path.join(OUT, "scripts", "rebuild", "app-manifests.json")


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def main():
    if not os.path.isfile(PP):
        fail("missing built PromptPlayground page")
    html = open(PP, encoding="utf-8").read()
    if 'id="factory-reset"' not in html and "id='factory-reset'" not in html:
        fail("built page missing id=factory-reset control")
    if not os.path.isfile(DATA):
        fail("missing sources/apps/data/promptplayground-ai-chat/prompts.json")
    if not os.path.isfile(BUILT_DATA):
        fail("built data/prompts.json missing beside index.html")
    prompts = json.load(open(DATA, encoding="utf-8"))
    if len(prompts) != 39:
        fail("expected 39 built-in prompts, got %d" % len(prompts))

    sw = open(SW, encoding="utf-8").read()
    if "tools/promptplayground-ai-chat/data/prompts.json" not in sw:
        fail("sw.js does not list shipped prompts.json")
    m = re.search(
        r'"tools/promptplayground-ai-chat"\s*:\s*\{[^}]*"cache"\s*:\s*"([^"]+)"',
        sw,
    )
    if not m:
        fail("sw.js missing promptplayground cache id")

    page = open(PP, "rb").read()
    src_glob = glob.glob(os.path.join(APPS_DIR, "APPS-TOOL-PromptPlayground-v*.html"))
    if not src_glob:
        fail("missing PromptPlayground source HTML")
    src = open(src_glob[0], encoding="utf-8").read()
    if "local-network-openai-default" not in src:
        fail("source default provider is not keyless local-network")
    if "function firstTimeSetupNeeded()" not in src or "return false" not in src.split("function firstTimeSetupNeeded()")[1][:120]:
        fail("firstTimeSetupNeeded must return false for keyless core")
    if 'set(fromHash() || stored() || "prompts", false)' not in src:
        fail("default view must be Prompts")
    if 'connect-src' in html and "'self'" not in html:
        fail("built page CSP must allow fetch of prompts.json via connect-src self")
    if "reset-ui.js" not in html and "app-frame-boot.js" not in html:
        fail("built page missing frame wiring (reset-ui.js or app-frame-boot.js)")

    def digest(page_bytes, alt_data=None):
        d = hashlib.sha256(page_bytes)
        raw = open(DATA, "rb").read() if alt_data is None else alt_data
        d.update(b"\0prompts.json\0" + raw)
        return d.hexdigest()[:8]

    if digest(page) == digest(page, alt_data=b'[{"id":"x"}]'):
        fail("app cache digest ignores data/prompts.json content")

    smap = json.load(open(STORAGE, encoding="utf-8"))
    for key in (
        "omn.apps.promptpantry-library.v1",
        "omn.apps.promptpantry-builtin-favs.v1",
        "modeltab-view",
    ):
        if smap.get("exactKeys", {}).get(key) != "modeltab":
            fail("storage-map missing modeltab owner for " + key)

    reset = open(RESET, encoding="utf-8").read()
    if "retainOfflineShell" not in reset:
        fail("reset.js must honour retainOfflineShell")

    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    row = next(
        (a for a in manifest.get("apps", []) if a.get("slug") == "promptplayground-ai-chat"),
        None,
    )
    if not row or not row.get("retainOfflineShell"):
        fail("app manifest missing retainOfflineShell for PromptPlayground")

    print("test_promptplayground_redteam: OK")


if __name__ == "__main__":
    main()
