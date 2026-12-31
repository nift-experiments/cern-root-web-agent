#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]
import os as _os, shutil as _shutil
NIFT = Path(_os.environ.get('NIFT_BIN') or _shutil.which('nift') or '/home/nick/.local/bin/nift')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-dir', default=str(ROOT / 'source' / 'docs'))
    ap.add_argument('--nift', default=str(NIFT))
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--stage', default='all')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--prepare-only', action='store_true')
    a = ap.parse_args()
    t0 = time.perf_counter()
    import prepare
    prep = prepare.prepare(Path(a.source_dir), a.stage, a.force)
    elapsed_prep = round(time.perf_counter() - t0, 3)
    if a.prepare_only:
        print(json.dumps({'ok': True, 'prep': prep, 'prep_seconds': elapsed_prep}, separators=(',', ':')))
        return
    cmd = [a.nift, 'build'] + (['--all'] if a.all else [])
    t1 = time.perf_counter()
    p = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    elapsed_build = round(time.perf_counter() - t1, 3)
    if p.returncode != 0:
        sys.stderr.write(p.stdout + p.stderr)
        raise SystemExit(p.returncode)
    m = re.search(r'(\d+) files? (?:re)?built', p.stdout)
    rebuilt = int(m.group(1)) if m else 0
    print(json.dumps({'ok': True, 'prep': prep, 'prep_seconds': elapsed_prep,
                      'build_seconds': elapsed_build, 'rebuilt': rebuilt,
                      'total_seconds': round(time.perf_counter() - t0, 3)}, separators=(',', ':')))

if __name__ == '__main__':
    main()
