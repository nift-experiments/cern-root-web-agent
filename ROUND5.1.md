# Round 5.1 — cern-root-web-agent

Round 5.1 keeps Nift v4.25.0 as the primary runtime and retains the Round 5 architecture and certified outputs, adding:

- direct route writes and byte-oriented raw stores in Open Data preparation/maintenance;
- cached short-string escaping and file-digest helpers;
- a parallel Open Data verifier (fork workers) with identical full-corpus results;
- deterministic `scripts/public_digest.py` publication digests;
- active `.nift/config.json` v4.25 tasks using explicit prepare/publish/digest/verify/clean/incremental/recover boundaries; large generated artifacts are not task-cached; `digest`/`digest-clean` create `verification/` before writing;
- explicit verification that a source edit changes the publication digest and invalidates verification cache.

Validation commands (from repository root):

```sh
python3 scripts/public_digest.py generated public work/opendata-compact.json.gz work/sources/opendata-docs > verification/publication-digest.txt
nift run clean
nift run incremental
nift run verify
```

See `verification/`, `.nift/config.json`, and campaign evidence `evidence/round5.1/`.

Official upstream data and rights remain with CERN and upstream projects. This is an unofficial Nift Labs engineering campaign and is not endorsed by CERN.
