# ROUND 3 — cern-root-web-agent

Round 3 “Precision at Scale” focused on correctness, exact reconciliation, search architecture, report repair and measured performance. Certified Nift v4.24.0 remains the primary benchmark binary; v4.25 was evaluated separately and not mixed into v4.24 results.

## Round 3 changes and verification
- Open Data: exact incremental maintenance with persistent reverse-dependency index for records and docs, canonical facet/index regeneration, dependency manifests, relation-title rendering, exact record/DOI lookup maps, hybrid pre-rendered record bodies, and SQLite FTS5 + compiled C search helper.
- ROOT Reference: Doxygen pinned to 1.9.8; leaked TLatex documentation heading/anchor fixed (expanded `#L15` defect resolved), parallel XML extraction, assets helper import bug fixed.
- ROOT web: parallel page conversion, discovery cache, smart typography, indented-fence normalization, Liquid include fixes; every remaining Jekyll difference classified in `verification/round3-jekyll-parity.json`.
- CMS: parallel Markdown conversion, per-process Markdown reuse.
- All repositories: responsive report repair deployed at https://lab.nift.dev/sites/cern/; visual validation at 320–1920 px and zoom 125/150/200%; temporary Linode deleted (≈US$0.18).

## Round 3 results
```json
{
 "linode_cold": "4.47-4.58",
 "linode_noop": "0.496-0.524",
 "linode_edit": "0.635-0.675",
 "linode_template": "0.701-0.717",
 "jekyll_internal": "10.14-10.99",
 "route_parity": "530/530",
 "targets_missed": true
}
```

Verification artifacts for this repository are in `verification/`. Raw evidence is retained in the campaign `evidence/round3/` directory; historical Round 1/Round 2 tags and evidence remain intact.

## Limits
Targets were missed for cold/warm publication performance except exact-lookup latency; expanded Open Data reconciliation is exact for faithful 1–25k changes and agent 1–10k changes, while large batches are slower than clean rebuild. Root web residual typography/formatting differences are classified and accepted; WebKit was unavailable locally due host dependencies. Geant4/INSPIRE/Open Data skeletons remain excluded.
