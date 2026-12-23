# Ontology Anything sidecar (owner runbook)

[Ontology Anything](https://github.com/gogoymh/ontology-anything) (Apache-2.0) is a **local Rust CLI** (plus optional HTTP/gRPC) for extracting structured entities and relations from files you already own. It is **not** embedded in Omnevum single-file apps (native binary, CSP, and size). Use it beside the catalogue tools when you want schema-grounded graphs from exports.

## Install (offline-capable after first build)

```bash
cargo install --git https://github.com/gogoymh/ontology-anything ontology-anything
```

Or clone the repo and `cargo install --path .` on a machine you control. No Omnevum build step vendors this binary.

## Typical inputs from Omnevum exports

| Source | Export to use | Notes |
| --- | --- | --- |
| SourceSifter | **Export all repositories (CSV)** or **JSON** from Evidence | Repo slugs, licences, stance fields; good for catalogue hygiene graphs |
| IntelInsight | Case CSV / places GeoJSON from Tools | Indicators, places, hashes (no live network) |
| StashSensei | Budget CSV export | Categories and accounts for import-cleaning review |

Work on **copies** of exports; keep originals read-only.

## Example command (no LLM)

Ontology Anything can run **without any LLM** for deterministic extraction paths (see upstream docs for `extract` / schema flags). A minimal smoke run against the repo fixture:

```bash
ontology-anything extract \
  --input converge/fixtures/ontology/sample-export.csv \
  --format csv \
  --output /tmp/ontology-sample-out.json
```

Exact subcommands and flags follow the version you install; pin a release tag when reproducibility matters.

## Optional LLM

Some pipelines can call a local or remote model for enrichment. That path needs API keys, policy, and network outside Omnevum. Pages apps do not ship keys or enable LLM calls.

## Catalogue note

SourceSifter does **not** list `gogoymh/ontology-anything`. Adding it would require updating embedded Verify digests in `TECH-AINT-GH-SourceSifter-*.html`; that work is out of scope.

## Fixture and test

- Synthetic CSV: `converge/fixtures/ontology/sample-export.csv`
- Documented command check: `converge/tests/ontology/test_sidecar_fixture.py` (skips if the binary is not installed)