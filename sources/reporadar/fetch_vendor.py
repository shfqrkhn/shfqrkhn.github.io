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
        "version": "4.10.38",
        "spdx": "Apache-2.0",
        "source": "https://github.com/mozilla/pdf.js",
        "artifacts": [
            {
                "url": "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/legacy/build/pdf.min.mjs",
                "path": "vendor/pdf.min.mjs",
            },
            {
                "url": "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/legacy/build/pdf.worker.min.mjs",
                "path": "vendor/pdf.worker.min.mjs",
            },
            {
                "url": "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/LICENSE",
                "path": "vendor/pdfjs-LICENSE",
            },
        ],
    },
    {
        "id": "dictionary-en",
        "version": "4.0.0",
        "spdx": "MIT",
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
        packages.append(
            {
                "id": spec["id"],
                "version": spec["version"],
                "spdx": spec["spdx"],
                "source": spec["source"],
                "files": files,
            }
        )
    return {
        "schema": "omnevum-vendor-lock/v1",
        "scope": "RepoRadar planned libraries (not yet imported by catalogue HTML)",
        "packages": packages,
    }


def main() -> int:
    verify_only = "--verify" in sys.argv
    if not verify_only:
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
    print("wrote %s (%d packages)" % (LOCK, len(lock["packages"])))
    if verify_only:
        print("verify: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())