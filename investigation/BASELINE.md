# Baseline — ROOT main website — agent-optimised (agent)

- Upstream repository: https://github.com/root-project/web
- Pinned commit: `9483c2b9478aa9c6a9c1cadc8398cfe54d3dab5f`
- Upstream technology: Jekyll 4.2 + Minimal Mistakes + Liquid
- Licence/rights: ROOT software LGPL-2.1+; website content/third-party notices preserved; upstream source is fetched pinned.
- Source model: Compact single page template with data-driven release/blog indexes, llms.txt, structured route contexts and minimal chrome.
- Corpus counts: 530 routes; exact archived sitemap route parity.
- Nift version: v4.24.0 (certified release; binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`)

## Reproduction boundary

Generation/verification commands are listed in the repository README. Upstream source is acquired at the pinned commit and never modified. Outputs, generated contexts and local toolchains are gitignored. Where upstream generators are retained (Doxygen XML for C++, MkDocs baseline for CMS comparison), their role and measured cost are documented in the campaign report.

## Verification evidence

0 issues on 528 compared pages, 557 code checks, exact sitemap parity, 12/12 negative controls detected.

## Benchmark evidence (local workstation; not Linode-certified)

Local workstation medians: cold full 3.314 s, settled no-change 0.450 s (0 pages on settled runs), single doc edit 0.373 s (1 page), template edit 0.518 s; public payload 26.93 MB vs faithful 27.18 MB.
