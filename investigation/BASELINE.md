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

Round 2: source-derived verifier 0 issues on both variants; negative controls 12/12; route parity 530/530 exact; Jekyll baseline title 512/530, heading sequence 433/530, 10 code mismatches documented.

## Benchmark evidence (temporary Linode Round 2 raw samples; R1 local in archive)

Round 2 Linode (raw samples, no 95% CI): cold 6.67 s vs Jekyll 10.67-12.59 s wall; settled no-change 0.804 s with 0 rebuilt; doc edit 0.910 s; template edit 0.962 s (530 pages). Public 119.08 MB; generated 7.04 MB; search 1.67 MB.
