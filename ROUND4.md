# Round 4 — Accelerating the Collider

Official Nift v4.25.0 (binary SHA-256 `61e41cd422d240cf696b937a17a694f4549585d21d7d6395030283f54149b66e`) is evaluated alongside retained v4.24.0. Default `.nift/config.json` remains clean v4.24 for comparability; declarative v4.25 tasks live in `.nift/config.v425.json` and can be enabled with `scripts/enable_v425_tasks.sh`. Tasks: `validate-sources`, `prepare`, `publish` (`nift build --all`), `verify`, `all`.

## Correctness and changes

- Benchmark methodology audit corrected Round 3's nominal 25,000 Open Data batch: generator produced 30,000 operations total while cumulative slices requested 36,111, so the final slice actually executed **18,889** operations. Corrected harness asserts exact slice sizes, records requested/actual/unique counts, requires agent records-index artifacts, and uses even-sample medians.
- Open Data: optional `orjson`, faster state writes, parallel record rendering, dependency-preserving maintenance with batched large-filter rebuilds; local 10,000-op result exact with 0 diffs. Full Linode cold dropped to 34.96–36.22 s; single maintain to 0.95–1.05 s outer. Corrected 25k Linode certification remains open.
- ROOT Reference: `lxml` extraction with stdlib fallback, thin pre-rendered API bodies, compact search entries, cached member counts; base/expanded verify **0 issues**. Cold 4.75–4.77 s base / 6.96 s expanded; Nift build 0.507 / 0.791 s.
- ROOT web/CMS: lazy Markdown import and orjson; ROOT web verify 0, parity 530/530, cold 3.36–3.38 s, no-change 0.34–0.35 s; CMS cold 0.645–0.653 s, no-change 0.117 s.
- Search: atomic SQLite build/integrity check/replace, deterministic tie-break, quoted phrase/prefix semantics in Python and native C, prepared statements. Exact ID/DOI 0.016 ms; title 4.57 ms; common 23.24 ms; native mixed 274.2 QPS @128 clients (<500 target).
- Temporary Linode 115330312 (4 vCPU/8 GB, 0.389 h, ≈US$0.04) deleted and API-verified absent. Evidence in campaign `evidence/round4/`.

## Open gaps

Corrected 25k/independent mutation matrices on Linode; full-corpus v4.25 task-run benchmark (staging omission); search >500 QPS; several aggressive cold/warm targets; WebKit host launch unavailable.
