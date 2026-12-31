# Round 5 — Precision, Performance and Final Certification

Official Nift **v4.25.0** is now the primary runtime; v4.24.0 remains as a compatibility configuration (`.nift/config.v424.json`). The declarative task graph is in `.nift/config.v425.json` and active `.nift/config.json` (also `scripts/enable_v425_tasks.sh` / `scripts/enable_v424_config.sh`). Tasks expose clean, incremental, verification, recovery and repository-specific maintenance operations.

All code changes and verification were rerun on the isolated Round 5 Linode g6-dedicated-4 host (4 vCPU/8 GB); raw evidence is in the campaign `evidence/round5/` archive and in `benchmarks/`/`verification/`. The canonical report is generated from `r5-manifest.json`.

## Published results

- 530/530 routes; final verifier **0 issues**; negative controls 12/12 (both variants); Jekyll parity classification refreshed.
- Cold build **3.80 s faithful / 3.81 s agent**; Nift build 0.22/0.23 s; settled no-change 0.34/0.37 s; single document edit 0.48/0.49 s; shared template rebuild 0.56 s for 530 pages.
- Matched upstream Jekyll baseline timing and parity evidence are recorded in campaign evidence; residual differences are classified in `verification/`.

## Honest gaps

Cold &lt;2 s, no-change &lt;150 ms and edit/template targets remain missed on this host.

## Variant

This repository is the agent-optimised variant. Verification and benchmark evidence for both variants is retained in `verification/` and the campaign archive.
