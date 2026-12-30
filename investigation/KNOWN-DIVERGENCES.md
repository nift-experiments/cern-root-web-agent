# Known divergences and scope limits

- Declared upstream scope is the pinned revision `9483c2b9478aa9c6a9c1cadc8398cfe54d3dab5f`; later upstream changes are out of scope.
- Generated HTML routes are reproduced in Nift output layout; deployment path mapping is documented in the campaign report when it differs from upstream hosting (e.g. reference guide under `/reference/` instead of `/doc/master/`).
- Local verification checks content, symbol, link/anchor, search, sitemap and metadata parity. It is not a comprehensive WCAG certification and does not guarantee pixel-identical upstream theme rendering.
- Upstream content/licence limits: ROOT software LGPL-2.1+; website content/third-party notices preserved; upstream source is fetched pinned.
- Benchmark provenance: Round 2 host is a deleted temporary Linode g6-dedicated-4; timings are raw samples without 95% confidence intervals; see campaign report limitations.
- Any legacy upstream broken links or out-of-scope docs are redirected/handled explicitly in scripts and documented in campaign evidence; see repository verification reports and campaign `evidence/feasibility-matrix.json`.
