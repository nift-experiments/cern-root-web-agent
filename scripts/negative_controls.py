#!/usr/bin/env python3
"""Disposable negative controls for the ROOT website verifier."""
from __future__ import annotations
import argparse, json, os, re, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify import verify


def run_case(base: Path, source: Path, sitemap: Path | None, name, mutate):
    work = ROOT / 'state' / ('neg-' + name)
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(base, work)
    for root, dirs, files in os.walk(work):
        for fn in files:
            try:
                os.chmod(os.path.join(root, fn), 0o644)
            except OSError:
                pass
    try:
        mutate(work)
        res = verify(work, source, sitemap)
        return {'name': name, 'detected': not res['passed'], 'issue_count': res['issue_count'],
                'issue_types': sorted({i['type'] for i in res['issues']})}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', default=str(ROOT / 'public'))
    ap.add_argument('--source-dir', required=True)
    ap.add_argument('--sitemap-snapshot', default='')
    ap.add_argument('--out', default=str(ROOT / 'verification' / 'negative-controls.json'))
    a = ap.parse_args()
    base = Path(a.site); source = Path(a.source_dir)
    sitemap = Path(a.sitemap_snapshot) if a.sitemap_snapshot else None

    def missing_page(w): (w / 'manual/root_files/index.html').unlink()
    def alter_heading(w):
        p = w / 'primer/index.html'; s = p.read_text(encoding='utf-8')
        p.write_text(s.replace('>Motivation and Introduction</h1>', '>Motivation and Introduction CHANGED</h1>', 1), encoding='utf-8')
    def alter_code(w):
        p = w / 'manual/root_files/index.html'; s = p.read_text(encoding='utf-8')
        p.write_text(s.replace('file.root', 'other.root'), encoding='utf-8')
    def break_link(w):
        p = w / 'manual/root_files/index.html'; s = p.read_text(encoding='utf-8')
        p.write_text(s.replace('/manual/trees/', '/does-not-exist/'), encoding='utf-8')
    def break_anchor(w):
        p = w / 'blog/new-pyroot-622/index.html'; s = p.read_text(encoding='utf-8')
        p.write_text(s.replace('#root-python-and-pyroot', '#missing-anchor'), encoding='utf-8')
    def alter_doi(w):
        p = w / 'publications/2009-04-28-CPC-ROOT/index.html'; s = p.read_text(encoding='utf-8')
        p.write_text(s.replace('10.1016/j.cpc.2009.08.005', '10.9999/INVALID'), encoding='utf-8')
    def alter_release_version(w):
        p = w / 'releases/release-64006/index.html'; s = p.read_text(encoding='utf-8')
        p.write_text(s.replace('6.40.06', '9.99.99'), encoding='utf-8')
    def remove_search_record(w):
        p = w / 'search-index.json'; d = json.loads(p.read_text())
        d['docs'] = [x for x in d['docs'] if x['u'] != '/manual/root_files/']
        p.write_text(json.dumps(d))
    def invalid_search_record(w):
        p = w / 'search-index.json'; d = json.loads(p.read_text())
        d['docs'][0]['x'] = ''
        p.write_text(json.dumps(d))
    def missing_image(w): (w / 'primer/examplefit.png').unlink()
    def remove_sitemap(w): (w / 'sitemap.xml').unlink()
    def missing_title(w):
        p = w / 'manual/root_files/index.html'; s = p.read_text(encoding='utf-8')
        p.write_text(re.sub(r'<title>.*?</title>', '<title></title>', s, count=1, flags=re.S), encoding='utf-8')
    cases = [missing_page, alter_heading, alter_code, break_link, break_anchor, alter_doi,
             alter_release_version, remove_search_record, invalid_search_record,
             missing_image, remove_sitemap, missing_title]
    results = [run_case(base, source, sitemap, fn.__name__, fn) for fn in cases]
    out = {'cases': results, 'total': len(results), 'detected': sum(r['detected'] for r in results),
           'all_detected': all(r['detected'] for r in results)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
    if not out['all_detected']:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
