# Round 6 — Optimisation and final certification

Round 6 retains Nift v4.25.0 and the Round 5.1 architecture, and adds measured engineering improvements:

- Open Data preparation: cached/early-return URL rewriting, shared per-record filter fragments, parallel document conversion, direct atomic writes for fresh outputs, explicit CLI shutdown, and reusable Markdown instances.
- Open Data publication: released Nift VM template engine and 16 build threads, verified for every page with zero legacy fallback; cold disk-backed publication remains dominated by 31,671-output filesystem work and is handed to Nift core engineering.
- Open Data verification: exhaustive independent verification rewritten to avoid whole-page unescaping, redundant link stat calls and quadratic filter membership scans; complete certification fell from ~107 s to ~35 s with identical assertions.
- Adaptive maintenance: planner selects targeted incremental, batched incremental reconstruction or complete clean reconstruction with machine-readable estimates, strategy and rationale; large-batch 25k auto uses batched reconstruction and meets <30 s on the benchmark host.
- Search: corpus-derived hot single/pair/triple/punctuation/phrase/DOI-prefix plans, parallel materialisation, and faster build tokenisation. Semantic parity is preserved for all 168 queries; multi-term plan latency and uncached throughput improve substantially.
- ROOT Reference: negative-control mutation validity fixed, expanded to nine controls including documentation, inheritance, cross-reference, anchors and search entries; search index and entry verification added; verifier reuses XML maps across controls.
- ROOT web/CMS: cached YAML context, navigation-change invalidation, faster smart typography, shared search entries from render workers, and reduced no-change overhead.
- Task graphs retain digest-based verification caching; repeated paired benchmarks and invalidation controls are recorded in campaign `evidence/round6/`.

This is an unofficial Nift Labs engineering campaign; upstream CERN data and rights remain with their owners.
