# HANDOVER — ROOT main website — agent-optimised (agent)

## Status: verified migration complete for declared scope

- Pinned upstream: https://github.com/root-project/web @ `9483c2b9478aa9c6a9c1cadc8398cfe54d3dab5f`.
- Nift: certified v4.24.0, binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`, no core modifications.
- Verification: 0 issues on 528 compared pages, 557 code checks, exact sitemap parity, 12/12 negative controls detected.
- Performance (local host, NOT Linode-certified): Local workstation medians: cold full 3.314 s, settled no-change 0.450 s (0 pages on settled runs), single doc edit 0.373 s (1 page), template edit 0.518 s; public payload 26.93 MB vs faithful 27.18 MB.
- Evidence files: `verification/` (committed reports) and campaign `evidence/provenance.json`, `evidence/benchmarks_*.json`, `evidence/incremental_tests.json`.

## Entry points

- Preparation/publication scripts are under `scripts/` (see README reproduce commands).
- `mode.json` distinguishes faithful vs agent-optimised repository.
- `source/upstream.json` records pinned revision and scope.

## Current limitations / handover notes

- All published timings in this campaign are local exploratory measurements. No Linode instance was provisioned; estimated Linode expenditure for this campaign is US$0.00. A future round should repeat the benchmark matrix on a Linode per campaign protocol.
- Generated output and upstream source can be recreated from the pinned revision; large outputs are gitignored.
- See `investigation/KNOWN-DIVERGENCES.md` for explicit scope boundaries and divergences.
- Do not modify Nift core; report any core issue with a minimal reproduction separately.
