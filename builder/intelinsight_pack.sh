#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
II="$ROOT/sources/intelinsight"
VEN="$II/vendor"
mkdir -p "$VEN"
if [ ! -f "$VEN/minisearch.min.js" ]; then
  T=/tmp/ii-vendor-$$
  mkdir -p "$T" && cd "$T"
  for v in minisearch@7.1.2 papaparse@5.5.2 fflate@0.8.2 tldts@6.1.86 ipaddr.js@2.2.0 diff@7.0.0 exifr@7.1.3; do
    npm pack "$v" >/dev/null
  done
  tar -xzf minisearch-7.1.2.tgz && cp package/dist/umd/index.js "$VEN/minisearch.js"
  tar -xzf papaparse-5.5.2.tgz && cp package/papaparse.min.js "$VEN/"
  tar -xzf fflate-0.8.2.tgz && cp package/lib/browser.cjs "$VEN/fflate.js"
  tar -xzf tldts-6.1.86.tgz && cp package/dist/index.cjs.min.js "$VEN/tldts.min.js"
  tar -xzf ipaddr.js-2.2.0.tgz && cp package/ipaddr.min.js "$VEN/"
  tar -xzf diff-7.0.0.tgz && cp package/dist/diff.js "$VEN/diff.js"
  tar -xzf exifr-7.1.3.tgz && cp package/dist/lite.umd.js "$VEN/exifr-lite.umd.js"
  cd "$VEN"
  npx --yes terser@5.44.0 minisearch.js -c -m --comments false -o minisearch.min.js
  npx --yes terser@5.44.0 diff.js -c -m --comments false -o diff.min.js
  npx --yes terser@5.44.0 fflate.js -c -m --comments false -o fflate.min.js
  python3 -c "p=open('fflate.min.js').read().replace('+4294967296','(1<<32)'); open('fflate.min.js','w').write(p)"
  cd "$ROOT"
fi
python3 "$ROOT/builder/bundle_intelinsight.py"
python3 "$ROOT/builder/rename.py" --repair-csp "$ROOT/sources/apps/APPS-TOOL-IntelInsight-v0.1.0.html"