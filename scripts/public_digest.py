#!/usr/bin/env python3
"""Fast deterministic tree/file digest for Nift task cache invalidation."""
import hashlib, os, subprocess, sys
from pathlib import Path
def main():
    files=[]
    for arg in sys.argv[1:]:
        p=Path(arg)
        if p.is_file(): files.append(arg)
        elif p.is_dir():
            for dp,dirs,fs in os.walk(p):
                dirs.sort()
                for fn in sorted(fs):
                    files.append((Path(dp)/fn).as_posix())
        else:
            print('missing digest input: '+arg,file=sys.stderr); return 2
    files=sorted(set(files))
    if not files:
        print(hashlib.sha256(b'').hexdigest()); return 0
    p=subprocess.run(['xargs','-0','-P4','-n','2000','sha256sum'],input=('\0'.join(files)+'\0').encode(),capture_output=True)
    if p.returncode!=0:
        sys.stderr.write(p.stderr.decode('utf-8','replace')[:2000]); return p.returncode
    print(hashlib.sha256(p.stdout).hexdigest()); return 0
if __name__=='__main__': raise SystemExit(main())
