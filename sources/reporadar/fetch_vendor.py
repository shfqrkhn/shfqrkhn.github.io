"""Download pinned RepoRadar vendor files and refresh vendor-lock.json. Run from repo root."""
from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import tarfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VENDOR = os.path.join(os.path.dirname(__file__), "vendor")
LOCK = os.path.join(os.path.dirname(__file__), "vendor-lock.json")

PIN = [
    {
        "id": "qrcodejs",
        "version": "1.0.0",
        "spdx": "MIT",
        "source": "https://github.com/davidshimjs/qrcodejs",
        "artifacts": [
            {
                "url": "https://raw.githubusercontent.com/davidshimjs/qrcodejs/04f46c6a0708418cb7b96fc563eacae0fbf77674/qrcode.min.js",
                "path": "vendor/qrcode.min.js",
            },
            {
                "url": "https://raw.githubusercontent.com/davidshimjs/qrcodejs/04f46c6a0708418cb7b96fc563eacae0fbf77674/LICENSE",
                "path": "vendor/qrcodejs-LICENSE",
            },
        ],
    },
    {
        "id": "pdfjs",
        "version": "5.7.284",
        "spdx": "Apache-2.0",
        "source": "https://github.com/mozilla/pdf.js",
        "artifacts": [
            {
                "url": "https://cdn.jsdelivr.net/npm/pdfjs-dist@5.7.284/legacy/build/pdf.min.mjs",
                "path": "vendor/pdf.min.mjs",
            },
            {
                "url": "https://cdn.jsdelivr.net/npm/pdfjs-dist@5.7.284/legacy/build/pdf.worker.min.mjs",
                "path": "vendor/pdf.worker.min.mjs",
            },
            {
                "url": "https://cdn.jsdelivr.net/npm/pdfjs-dist@5.7.284/LICENSE",
                "path": "vendor/pdfjs-LICENSE",
            },
        ],
    },
    {
        "id": "dictionary-en",
        "version": "4.0.0",
        "spdx": "MIT",
        "license_note": "npm package MIT; en_US Hunspell data SCOWL-derived (vendor/en/license)",
        "source": "https://github.com/wooorm/dictionaries/tree/main/dictionaries/en",
        "npm_tgz": "https://registry.npmjs.org/dictionary-en/-/dictionary-en-4.0.0.tgz",
        "artifacts": [
            {"path": "vendor/en/index.aff"},
            {"path": "vendor/en/index.dic"},
            {"path": "vendor/en/license"},
        ],
    },
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def unpack_dictionary_en(url: str, dest_dir: str) -> None:
    os.makedirs(dest_dir, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "omnevum-vendor-fetch"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for name in ("package/index.aff", "package/index.dic", "package/license"):
            member = tar.getmember(name)
            out = os.path.join(dest_dir, os.path.basename(name))
            with tar.extractfile(member) as src, open(out, "wb") as dst:
                dst.write(src.read())


def fetch(url: str, dest: str) -> None:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "omnevum-vendor-fetch"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    with open(dest, "wb") as f:
        f.write(data)


def build_lock() -> dict:
    packages = []
    for spec in PIN:
        files = []
        for art in spec["artifacts"]:
            rel = art["path"]
            path = os.path.join(os.path.dirname(__file__), rel)
            if not os.path.isfile(path):
                raise FileNotFoundError("missing %s (run without --verify first)" % rel)
            files.append(
                {
                    "path": rel.replace("\\", "/"),
                    "bytes": os.path.getsize(path),
                    "sha256": sha256_file(path),
                }
            )
        row = {
            "id": spec["id"],
            "version": spec["version"],
            "spdx": spec["spdx"],
            "source": spec["source"],
            "files": files,
        }
        if spec.get("license_note"):
            row["license_note"] = spec["license_note"]
        packages.append(row)
    total = sum(f["bytes"] for p in packages for f in p["files"])
    return {
        "schema": "omnevum-vendor-lock/v1",
        "scope": "RepoRadar planned libraries (not yet imported by catalogue HTML)",
        "total_bytes": total,
        "packages": packages,
    }


def load_lock() -> dict | None:
    if not os.path.isfile(LOCK):
        return None
    return json.load(open(LOCK, encoding="utf-8"))


def verify_lock(lock: dict) -> tuple[bool, str]:
    for pkg in lock.get("packages", []):
        for ent in pkg.get("files", []):
            path = os.path.join(os.path.dirname(__file__), ent["path"])
            if not os.path.isfile(path):
                return False, "missing file %s" % ent["path"]
            got = sha256_file(path)
            if got != ent.get("sha256"):
                return False, "sha256 mismatch on %s" % ent["path"]
    total = sum(f["bytes"] for p in lock.get("packages", []) for f in p.get("files", []))
    return True, "%d files, %d bytes" % (
        sum(len(p.get("files", [])) for p in lock.get("packages", [])),
        total,
    )


def main() -> int:
    verify_only = "--verify" in sys.argv
    force = "--force" in sys.argv
    existing = load_lock()

    if verify_only:
        if existing is None:
            print("verify: SKIP (no vendor-lock.json; run fetch first)")
            return 0
        ok, detail = verify_lock(existing)
        if ok:
            print("verify: OK (%s)" % detail)
            return 0
        print("verify: FAIL (%s)" % detail)
        return 1

    if existing and not force:
        ok, detail = verify_lock(existing)
        if ok:
            print("fetch: SKIP (vendor lock current, %s)" % detail)
            return 0

    for spec in PIN:
        if spec.get("npm_tgz"):
            dest_dir = os.path.join(VENDOR, "en")
            print("fetch %s" % spec["npm_tgz"])
            unpack_dictionary_en(spec["npm_tgz"], dest_dir)
            continue
        for art in spec["artifacts"]:
            dest = os.path.join(os.path.dirname(__file__), art["path"])
            print("fetch %s" % art["url"])
            fetch(art["url"], dest)

    lock = build_lock()
    with open(LOCK, "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=1)
        f.write("\n")
    print("wrote %s (%d packages, %d bytes)" % (LOCK, len(lock["packages"]), lock["total_bytes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())