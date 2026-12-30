# ROOT main website — agent-optimised — Nift migration (agent)

**Operation Hadron Banana · unofficial Nift Labs experiment · certified Nift v4.24.0**  
_Nift binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`; no Nift core changes._  
Not affiliated with, authorised by, sponsored by or endorsed by CERN or the upstream project.

## Pinned inputs and licences

- Upstream: https://github.com/root-project/web @ `9483c2b9478aa9c6a9c1cadc8398cfe54d3dab5f`
- Stack: Jekyll 4.2 + Minimal Mistakes + Liquid
- Rights: ROOT software LGPL-2.1+; website content/third-party notices preserved; upstream source is fetched pinned.
- See `ATTRIBUTION.md`, `source/upstream.json`, `investigation/BASELINE.md` and `LICENSE`.

## Architecture

Compact single page template with data-driven release/blog indexes, llms.txt, structured route contexts and minimal chrome.

- Routes/corpus: 530 routes; exact archived sitemap route parity.
- Verification: 0 issues on 528 compared pages, 557 code checks, exact sitemap parity, 12/12 negative controls detected.
- Performance (agent, local workstation, **not Linode-certified**): Local workstation medians: cold full 3.314 s, settled no-change 0.450 s (0 pages on settled runs), single doc edit 0.373 s (1 page), template edit 0.518 s; public payload 26.93 MB vs faithful 27.18 MB.

## Reproduce

```sh
pip install -r requirements.txt   # Python-Markdown/pymdownx/PyYAML/bs4/lxml as needed
Same scripts with mode.json=agent; verify against source and archived sitemap snapshot.
```

Generated contexts and output trees are gitignored. Upstream source is fetched at the pinned revision; see `investigation/BASELINE.md`.

## Known limitations

- Benchmarks were measured on a local Linux workstation, not a dedicated Linode; they are exploratory comparisons, not statistically certified Linode publication results. See campaign `evidence/provenance.json` and `HANDOVER.md`.
- This is an experimental migration of the stated scope, not a claim of complete upstream replacement (see `investigation/KNOWN-DIVERGENCES.md`).
- No official CERN endorsement or production deployment is implied.

## Licence

Experiment tooling/templates Apache-2.0. Upstream content and scientific data remain under upstream terms/notices.
