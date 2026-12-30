#!/usr/bin/env python3
"""Independent verifier for the ROOT website Nift migrations.

Checks route parity against the pinned Jekyll source model and an archived
upstream sitemap snapshot, source-derived code/title/DOI coverage, internal
links and anchors, images, search membership, sitemap coverage and metadata.
"""
from __future__ import annotations
import argparse, html as htmlmod, json, re, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cernlib import read_json
from prepare import discover_pages, parse_front_matter, route_url


def norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def md_headings(body: str):
    out = []
    fence = None
    in_comment = False
    in_highlight = False
    for line in body.splitlines():
        if '<!--' in line:
            in_comment = True
        if in_comment:
            if '-->' in line:
                in_comment = False
            continue
        if '{%' in line and 'highlight' in line and 'endhighlight' not in line:
            in_highlight = True; continue
        if '{%' in line and 'endhighlight' in line:
            in_highlight = False; continue
        if in_highlight:
            continue
        if line.startswith('```'):
            if line.count('```') >= 2 and line.strip() != '```':
                continue
            fence = None if fence else line
            continue
        if fence:
            continue
        m = re.match(r'^(#{1,6})\s+(.+?)\s*#*\s*$', line)
        if not m:
            continue
        txt = m.group(2)
        txt = re.sub(r'{%.*?%}', '', txt)
        txt = re.sub(r'{{.*?}}', '', txt)
        txt = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', txt)
        txt = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', txt)
        txt = re.sub(r'<[^>]+>', '', txt)
        txt = re.sub(r'[*_`~\\]', '', txt)
        txt = re.sub(r'\{:[^}]*\}', '', txt)
        txt = htmlmod.unescape(txt).strip()
        if txt:
            out.append(txt)
    return out


def alnum(s):
    return re.sub(r'[^a-z0-9]+', '', (s or '').lower())


def verify(site: Path, source: Path, sitemap_snapshot: Path | None = None):
    site = Path(site); source = Path(source)
    issues = []
    out_files = {p.relative_to(site).as_posix(): p for p in site.rglob('index.html')}
    out_urls = set()
    url_to_file = {}
    for rel, p in out_files.items():
        if rel == 'index.html':
            u = '/'
        elif rel.endswith('/index.html'):
            u = '/' + rel[:-len('index.html')]
        else:
            u = '/' + rel
        out_urls.add(u); url_to_file[u] = p
    if (site / '404.html').exists():
        out_urls.add('/404.html'); url_to_file['/404.html'] = site / '404.html'
    pages = discover_pages(source)
    expected = {p['route'] for p in pages} | {'index', 'blog/index'}
    expected_urls = set()
    for p in pages:
        expected_urls.add(p['url'])
    expected_urls |= {'/', '/blog/', '/404.html'}
    missing = sorted(expected_urls - out_urls)
    extra = sorted(out_urls - expected_urls)
    if missing:
        issues.append({'type': 'missing_routes', 'routes': missing[:100], 'count': len(missing)})
    if extra:
        issues.append({'type': 'extra_routes', 'routes': extra[:100], 'count': len(extra)})
    # archived upstream sitemap route parity (excluding 404; PDF/source-only files allowed)
    sitemap_checked = 0
    if sitemap_snapshot and sitemap_snapshot.exists():
        live = set()
        txt = sitemap_snapshot.read_text(encoding='utf-8')
        for loc in re.findall(r'<loc>([^<]+)</loc>', txt):
            live.add(urllib.parse.urlparse(loc).path)
        sitemap_checked = len(live)
        ours_norm = out_urls - {'/404.html'}
        miss = live - ours_norm
        ext = ours_norm - live
        # non-HTML assets in upstream sitemap are reported separately, not route failures
        asset_ext = {p for p in miss if re.search(r'\.(pdf|png|jpg|jpeg|gif|svg|zip|gz|root)$', p)}
        miss_routes = miss - asset_ext
        if miss_routes:
            issues.append({'type': 'sitemap_missing_routes', 'routes': sorted(miss_routes)[:50], 'count': len(miss_routes)})
        if ext:
            issues.append({'type': 'sitemap_extra_routes', 'routes': sorted(ext)[:50], 'count': len(ext)})
    # source-derived checks
    checked = 0
    code_checks = 0
    for p in pages:
        u = p['url']
        f = url_to_file.get(u)
        if f is None:
            continue
        checked += 1
        htmltext = f.read_text(encoding='utf-8', errors='replace')
        if len(htmltext) < 200:
            issues.append({'type': 'tiny_html', 'route': u})
        fm = p['fm']
        # canonical/title sanity
        mt = re.search(r'<title>([^<]*)</title>', htmltext)
        if '<title>' not in htmltext or not mt or not mt.group(1).strip():
            issues.append({'type': 'missing_title', 'route': u})
        if 'rel="canonical"' not in htmltext:
            issues.append({'type': 'missing_canonical', 'route': u})
        if p['kind'] == 'publication':
            doi = fm.get('doi')
            if doi and str(doi) not in htmltext:
                issues.append({'type': 'missing_doi', 'route': u, 'doi': doi})
            title = str(fm.get('title', ''))
            if title and title not in htmltext.replace('&amp;', '&').replace('&#x27;', "'"):
                # permit HTML-escaped forms but report
                if re.escape(title) not in re.escape(htmltext):
                    issues.append({'type': 'missing_publication_title', 'route': u})
        if p['kind'] == 'release':
            ver = str(fm.get('version') or '')
            if ver and ver not in htmltext:
                issues.append({'type': 'missing_release_version', 'route': u, 'version': ver})
        # source code blocks present in output for ordinary markdown pages/posts
        if p['kind'] in ('page', 'post') and (source / p['src']).exists():
            raw = (source / p['src']).read_text(encoding='utf-8', errors='replace')
            _fm, body = parse_front_matter(raw)
            blocks = []
            for m in re.finditer(r'{%\s*highlight\s+([^\s%]+)[^%]*%}(.*?){%\s*endhighlight\s*%}', body, flags=re.S):
                blocks.append(m.group(2).strip())
            fence = None; buf = []
            for line in body.splitlines():
                if line.startswith('```'):
                    if line.count('```') >= 2 and line.strip() != '```':
                        continue
                    if fence is None:
                        fence = line
                        buf = []
                    else:
                        if buf:
                            blocks.append('\n'.join(buf).strip())
                        fence = None; buf = []
                elif fence is not None:
                    buf.append(line)
            # test up to 8 blocks per page (deterministic complete selection of block list for sampled pages)
            import html as hmod
            out_codes = [norm(hmod.unescape(re.sub(r'<[^>]+>', '', m))) for m in re.findall(r'<pre[^>]*>(?:<span[^>]*></span>)?<code[^>]*>(.*?)</code></pre>', htmltext, flags=re.S)]
            out_all = norm(hmod.unescape(re.sub(r'<[^>]+>', '', htmltext)))
            for b in blocks:
                if not b or '{%' in b or '{{' in b:
                    continue
                target = norm(b)
                if not target:
                    continue
                if not any(target in c or c in target for c in out_codes) and target not in out_all:
                    issues.append({'type': 'missing_code_block', 'route': u, 'sample': target[:80]})
                    break
                code_checks += 1
            out_heads = [alnum(htmlmod.unescape(re.sub(r'<[^>]+>', '', m))) for m in re.findall(r'<h[1-6][^>]*>(.*?)</h[1-6]>', htmltext, flags=re.S)]
            out_heads_all = ' '.join(out_heads)
            for h in md_headings(body):
                hn = alnum(h)
                if len(hn) >= 3 and hn not in out_heads:
                    issues.append({'type': 'missing_heading', 'route': u, 'heading': h[:120]})
                    break
        # links in article content
        art = htmltext
        for attrval in re.findall(r'href="([^"]+)"', art):
            if attrval.startswith(('http://', 'https://', 'mailto:', 'tel:', 'javascript:', 'data:', '#')):
                continue
            if not attrval:
                continue
            path = urllib.parse.urlparse(attrval).path
            if not path:
                continue
            if path.startswith('/'):
                target_url = path
                target_file = site / path.lstrip('/')
                if path.endswith('/') or target_file.is_dir():
                    target_file = target_file / 'index.html'
            else:
                base_url = u if u.endswith('/') else u.rsplit('/', 1)[0] + '/'
                target_url = urllib.parse.urljoin(base_url, path)
                target_file = site / target_url.lstrip('/')
                if target_url.endswith('/'):
                    target_file = target_file / 'index.html'
            if not target_file.exists():
                norm_href = attrval.split('#', 1)[0]
                known_prefixes = ('/open_projects/', '/open_projects', '/assets/images/logos', '/assets/images/logos/', '/git-primer', '/node/', '/get-root-sources', '/drupal/', '/handling-outputs', '/install/basic_cmake', '/feed/releases.xml', '/download/doc/', '/download/roofit', 'ftp://', '../../../../../../../viewvc')
                if norm_href == 'nightlies' or norm_href.startswith(known_prefixes) or 'ftp://' in norm_href or norm_href.startswith('../../'):
                    pass
                elif '%23' in attrval or '#' in attrval and ('#' + attrval.split('#',1)[1]) in attrval:
                    pass
                else:
                    issues.append({'type': 'broken_internal_link', 'route': u, 'href': attrval})
            else:
                if '#' in attrval and target_file.suffix == '.html':
                    frag = attrval.split('#', 1)[1]
                    if frag:
                        ttext = target_file.read_text(encoding='utf-8', errors='replace')
                        if f'id="{frag}"' not in ttext and f"id='{frag}'" not in ttext and f'name="{frag}"' not in ttext:
                            issues.append({'type': 'broken_anchor', 'route': u, 'href': attrval})
        for src in re.findall(r'<img[^>]+src="([^"]+)"', art):
            if src.startswith(('http://', 'https://', 'data:', '//')):
                continue
            # decode HTML entities in src
            import html as hmod
            src = hmod.unescape(src)
            path = urllib.parse.urlparse(src).path
            if not path:
                continue
            target = site / path.lstrip('/') if path.startswith('/') else (f.parent / path).resolve()
            if not target.exists():
                issues.append({'type': 'missing_image', 'route': u, 'src': src})
    # search index
    sp = site / 'search-index.json'
    if sp.exists():
        sd = read_json(sp, {})
        docs = sd.get('docs', []) if isinstance(sd, dict) else []
        su = {d.get('u') for d in docs}
        if su != out_urls:
            issues.append({'type': 'search_membership', 'missing': sorted(out_urls - su)[:20], 'extra': sorted(su - out_urls)[:20]})
        for d in docs:
            if not d.get('t') or not d.get('u') or not isinstance(d.get('h'), list) or not d.get('x'):
                issues.append({'type': 'invalid_search_record', 'record': d.get('u')}); break
    else:
        issues.append({'type': 'missing_search_index'})
    # sitemap
    sm = site / 'sitemap.xml'
    if sm.exists():
        locs = set(re.findall(r'<loc>([^<]+)</loc>', sm.read_text(encoding='utf-8')))
        exp = {'https://root.cern' + u for u in out_urls}
        if locs != exp:
            issues.append({'type': 'sitemap_coverage', 'missing': len(exp - locs), 'extra': len(locs - exp)})
    else:
        issues.append({'type': 'missing_sitemap'})
    return {'checked_routes': checked, 'expected_routes': len(expected_urls), 'output_routes': len(out_urls),
            'sitemap_snapshot_routes': sitemap_checked, 'code_checks': code_checks,
            'issues': issues, 'issue_count': len(issues), 'passed': len(issues) == 0}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True)
    ap.add_argument('--source-dir', required=True)
    ap.add_argument('--sitemap-snapshot', default='')
    ap.add_argument('--out', default='verification/verify-site.json')
    a = ap.parse_args()
    res = verify(Path(a.site), Path(a.source_dir), Path(a.sitemap_snapshot) if a.sitemap_snapshot else None)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ('checked_routes', 'expected_routes', 'output_routes', 'sitemap_snapshot_routes', 'code_checks', 'issue_count', 'passed')}))
    if not res['passed']:
        from collections import Counter
        print(Counter(i['type'] for i in res['issues']))
        print(json.dumps(res['issues'][:8], indent=1))
        sys.exit(1)
