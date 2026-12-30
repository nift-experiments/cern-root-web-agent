<!-- nift:migration:start -->
## Nift migration

This project is being migrated to Nift.

Read MIGRATION.md for the method, investigation/STATUS.md for where the
migration is, and HANDOVER.md for current state.
The initial Nift scaffold is placeholder; the baseline must be frozen before
any content translation.
Preserve the source baseline until parity verification is complete.
Follow migration checkpoints. Framework islands are valid Nift architecture;
Nift generation composes with independently prepared browser-side bundles.
Prove parity, then profile/optimize, revalidate full parity, and benchmark.
Maintain route/content/behaviour parity unless divergence is explicitly approved.
Record and classify known divergences (investigation/KNOWN-DIVERGENCES.md).
Do not modify Nift core to solve source-project compatibility gaps without
stopping and reporting the requirement.
Prefer compatibility adapters/stages over rewriting source semantics solely for
cleanliness.
Run the required parity/build checks before checkpoint commits.
Update HANDOVER.md and investigation/STATUS.md after meaningful checkpoints.
For work spanning machines, CI or agents use incremental-mode hybrid (metadata fingerprints + hash verification; hybrid-exp is an alias).
Keep template-engine legacy unless VM rendering (vm/vm-strict) is verified for the workload; NIFT_VM_TEMPLATES overrides project config.
Do not declare completion without clean-checkout verification.
<!-- nift:migration:end -->

<!-- cern-campaign:start -->
## CERN campaign operating notes

- Certified Nift v4.24.0 only; binary SHA-256 43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92; do not modify Nift core during this campaign.
- Upstream pinned revision: `9483c2b9478aa9c6a9c1cadc8398cfe54d3dab5f`. Do not commit upstream source, generated `public/`/`generated/` trees or restricted media.
- Preserve faithful/agent variant separation via `mode.json`.
- Before changing pipeline or templates, run verification scripts in `scripts/` and compare against pinned baseline; update `verification/` and `HANDOVER.md`.
- Local benchmark figures are documented as local exploratory results, not Linode-certified; do not relabel them.
- See `README.md`, `ATTRIBUTION.md`, `investigation/BASELINE.md`, `investigation/KNOWN-DIVERGENCES.md`, and campaign `cern-campaign/HANDOVER.md`.
<!-- cern-campaign:end -->
