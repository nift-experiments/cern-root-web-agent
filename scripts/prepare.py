#!/usr/bin/env python3
"""Dependency-aware ROOT website preparation for Nift (Jekyll source model).

Converts pinned CERN ROOT Jekyll Markdown/HTML/Liquid content directly into
structured route contexts without invoking Jekyll for ordinary publication.
Preserves routes, navigation, math/code, images, JSROOT figures, releases,
publications, blog posts and authorship metadata.
"""
from __future__ import annotations
import argparse, base64, html as htmlmod, json, os, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cernlib import (read_json, write_json_if_changed, write_text_if_changed,
                     write_bytes_if_changed, sha256_file, load_manifest,
                     save_manifest, esc, attr, strip_tags)
import yaml

ROOT = Path(__file__).resolve().parents[1]
MODE = (read_json(ROOT / 'mode.json', {}) or {}).get('mode', 'faithful')
GEN = ROOT / 'generated'
PUBLIC = ROOT / 'public'
SOURCE_META = read_json(ROOT / 'source' / 'upstream.json', {}) or {}

MD_EXTENSIONS = ['extra', 'toc', 'sane_lists', 'admonition', 'pymdownx.superfences',
                 'pymdownx.highlight', 'pymdownx.arithmatex', 'attr_list', 'md_in_html']
MD_CONFIG = {'toc': {'permalink': False, 'toc_depth': '1-6'},
             'pymdownx.highlight': {'use_pygments': True, 'guess_lang': False},
             'pymdownx.arithmatex': {'generic': True}}
SKIP_DIRS = {'_includes', '_layouts', '_posts', '_publications', '_releases', '_data',
             '_sass', '_plugins', 'assets', '.git', '.github'}


def clean_yaml(v):
    if isinstance(v, dict):
        return {str(k): clean_yaml(x) for k, x in v.items()}
    if isinstance(v, list):
        return [clean_yaml(x) for x in v]
    if hasattr(v, 'isoformat'):
        return v.isoformat()
    return v


def parse_front_matter(text: str):
    if text.startswith('---'):
        m = re.match(r'^---\s*\n(.*?)\n---\s*\n?(.*)$', text, flags=re.S)
        if m:
            try:
                fm = yaml.safe_load(m.group(1)) or {}
                if not isinstance(fm, dict):
                    fm = {}
            except Exception:
                fm = {}
            return clean_yaml(fm), m.group(2)
    return {}, text


_MD_INSTANCE = None


def markdown_convert(text: str):
    import markdown
    global _MD_INSTANCE
    if _MD_INSTANCE is None:
        _MD_INSTANCE = markdown.Markdown(extensions=MD_EXTENSIONS, extension_configs=MD_CONFIG)
    else:
        _MD_INSTANCE.reset()
    return _MD_INSTANCE.convert(normalize_indented_fences(text))


_SQ_OPEN = re.compile(r"(^|[\s(\[{])'")
_DQ_OPEN = re.compile(r'(^|[\s(\[{])"')


def smartify_text(s: str) -> str:
    s = str(s or '')
    if "'" not in s and '"' not in s:
        return s
    s = _SQ_OPEN.sub(lambda m: m.group(1) + '\u2018', s)
    s = _DQ_OPEN.sub(lambda m: m.group(1) + '\u201c', s)
    if "'" in s or '"' in s:
        s = s.replace("'", '\u2019').replace('"', '\u201d')
    return s


def smartify_html(html: str) -> str:
    skip_stack = []
    out = []
    for part in re.split(r'(<[^>]+>)', html or ''):
        if part.startswith('<') and part.endswith('>'):
            m = re.match(r'<\s*(/?)\s*([a-zA-Z0-9]+)', part)
            name = m.group(2).lower() if m else ''
            closing = bool(m and m.group(1))
            if name in ('pre', 'code', 'script', 'style'):
                if closing:
                    if skip_stack and skip_stack[-1] == name: skip_stack.pop()
                elif not part.rstrip().endswith('/>'): skip_stack.append(name)
            out.append(part)
        else:
            out.append(part if skip_stack else smartify_text(part))
    return ''.join(out)


def normalize_indented_fences(text: str) -> str:
    return re.sub(r'(?m)^ {1,3}(```)', r'\1', text)


def slug_route(path_rel: str) -> str:
    rel = path_rel.replace('\\', '/').strip('/')
    if rel.endswith('.md'):
        rel = rel[:-3]
    if rel == 'index':
        return 'index'
    if rel.endswith('/index'):
        return rel
    return rel + '/index'


def route_url(route: str) -> str:
    if route == 'index':
        return '/'
    if route.endswith('/index'):
        return '/' + route[:-len('index')]
    if route == '404':
        return '/404.html'
    return '/' + route + '/'


def discover_pages(source: Path, cache=None):
    pages = []
    cache = cache if cache is not None else {}
    def cached_page(p, kind, rel, builder):
        st = p.stat(); sig = [st.st_size, st.st_mtime_ns]
        ent = cache.get(rel)
        if ent and ent.get('sig') == sig:
            return ent['page']
        page = builder(p, rel)
        cache[rel] = {'sig': sig, 'page': page}
        return page
    # regular markdown pages (prune VCS and non-content trees)
    md_files = []
    for root, dirs, files in os.walk(source):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith('_') and not d.startswith('.'))
        for fn in sorted(files):
            if fn.endswith('.md'):
                md_files.append(Path(root) / fn)
    for p in sorted(md_files):
        rel = p.relative_to(source).as_posix()
        if rel == 'README.md':
            continue
        def build_page(fp, rel_):
            text = fp.read_text(encoding='utf-8', errors='replace')
            fm, _body = parse_front_matter(text)
            if 'permalink' in fm and fm['permalink']:
                perm = str(fm['permalink']).strip()
                if perm.endswith('.html'):
                    route = perm.strip('/')[:-5]
                else:
                    route = perm.strip('/').strip('/')
                    route = route if route.endswith('/index') or route == 'index' else route + '/index'
            else:
                route = slug_route(rel_)
            return {'kind': 'page', 'src': rel_, 'route': route, 'url': route_url(route), 'fm': fm}
        pages.append(cached_page(p, 'page', rel, build_page))
    # blog posts
    for p in sorted((source / 'blog' / '_posts').glob('*.md')):
        rel = p.relative_to(source).as_posix()
        def build_post(fp, rel_):
            name = fp.stem
            m = re.match(r'^(\d{4}-\d{2}-\d{2})-(.+)$', name)
            date = m.group(1) if m else ''
            slug = m.group(2) if m else name
            fm, _ = parse_front_matter(fp.read_text(encoding='utf-8', errors='replace'))
            route = f'blog/{slug}/index'
            return {'kind': 'post', 'src': rel_, 'route': route, 'url': route_url(route),
                    'fm': fm, 'date': date, 'slug': slug}
        pages.append(cached_page(p, 'post', rel, build_post))
    # release collection
    for p in sorted((source / '_releases').glob('release-*.md')):
        rel = p.relative_to(source).as_posix()
        def build_release(fp, rel_):
            fm, _ = parse_front_matter(fp.read_text(encoding='utf-8', errors='replace'))
            slug = fp.stem
            route = f'releases/{slug}/index'
            if not fm.get('title'):
                fm['title'] = f'Release {fm.get("version", slug)} - {fm.get("release_date", "")}'.strip()
            return {'kind': 'release', 'src': rel_, 'route': route, 'url': route_url(route), 'fm': fm, 'slug': slug}
        pages.append(cached_page(p, 'release', rel, build_release))
    # publications collection
    for p in sorted((source / '_publications').glob('*.md')):
        rel = p.relative_to(source).as_posix()
        def build_pub(fp, rel_):
            fm, _ = parse_front_matter(fp.read_text(encoding='utf-8', errors='replace'))
            slug = fp.stem
            route = f'publications/{slug}/index'
            return {'kind': 'publication', 'src': rel_, 'route': route, 'url': route_url(route), 'fm': fm, 'slug': slug}
        pages.append(cached_page(p, 'publication', rel, build_pub))
    return pages

def load_navigation(source: Path):
    nav = yaml.safe_load((source / '_data' / 'navigation.yml').read_text(encoding='utf-8')) or {}
    return clean_yaml(nav)


def load_authors(source: Path):
    data = yaml.safe_load((source / '_data' / 'authors.yml').read_text(encoding='utf-8')) or {}
    out = {}
    for name, rec in data.items():
        rec = clean_yaml(rec or {})
        rec['name'] = rec.get('name', name)
        out[name] = rec
    return out


def release_meta(pages):
    rels = []
    for p in pages:
        if p['kind'] != 'release':
            continue
        fm = p['fm']
        rels.append({'slug': p['slug'], 'version': str(fm.get('version', '')),
                     'date': str(fm.get('release_date', '')), 'state': str(fm.get('state', '') or ''),
                     'url': p['url']})
    rels.sort(key=lambda r: (r['date'], r['slug']), reverse=True)
    return rels


def pub_meta(pages):
    pubs = []
    for p in pages:
        if p['kind'] != 'publication':
            continue
        fm = p['fm']
        pubs.append({'slug': p['slug'], 'title': str(fm.get('title', p['slug'])),
                     'date': str(fm.get('date', p['slug'][:10])), 'type': fm.get('type', ''),
                     'authors': fm.get('authors') or fm.get('author') or '',
                     'publication': fm.get('publication'), 'journal': fm.get('journal'),
                     'conference': fm.get('conference'), 'workingpaper': fm.get('workingpaper'),
                     'presentation': fm.get('presentation'), 'doi': fm.get('doi'),
                     'www': fm.get('www'), 'note': fm.get('note'), 'url': p['url']})
    pubs.sort(key=lambda r: (r['date'], r['slug']), reverse=True)
    return pubs


def latest_release(rels):
    latest = [r for r in rels if r['state'] == 'latest']
    return latest[0] if latest else (rels[0] if rels else {'version': '6.40.06', 'date': '2026-12-09', 'url': '/install/all_releases/latest/'})


def include_params(raw: str):
    params = {}
    for m in re.finditer(r'([A-Za-z_][\w-]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s%]+))', raw):
        params[m.group(1)] = next(g for g in m.groups()[1:] if g is not None)
    return params


def yaml_signature(source: Path):
    out = {}
    for rel in ('_data/navigation.yml', '_data/authors.yml'):
        p = source / rel
        out[rel] = sha256_file(p) if p.exists() else None
    return out


def make_liquid_context(source: Path, pages, force=False):
    sig = yaml_signature(source)
    cache_path = GEN / 'yaml-context.json'
    cache = read_json(cache_path, {}) or {}
    if not force and cache.get('sig') == sig and 'authors' in cache and 'nav' in cache:
        authors = cache['authors']; nav = cache['nav']
    else:
        authors = load_authors(source)
        nav = load_navigation(source)
        write_json_if_changed(cache_path, {'sig': sig, 'authors': authors, 'nav': nav}, compact=True)
    rels = release_meta(pages)
    pubs = pub_meta(pages)
    latest = latest_release(rels)
    includes = source / '_includes'
    return {'authors': authors, 'releases': rels, 'publications': pubs, 'latest': latest,
            'nav': nav, 'includes': includes}


def render_include(name: str, raw_params: str, page, ctx):
    params = include_params(raw_params)
    p = page
    if name == 'ref':
        c = params.get('class') or params.get('struct') or ''
        ns = params.get('namespace', '')
        kind = 'struct' if params.get('struct') else 'class'
        q = (ns.replace('::', '_1_1') + '_1_1' if ns else '') + c
        if c:
            if params.get('class'):
                return f'<a href="https://root.cern/doc/master/{kind}{q}.html" target="_blank"><code>{esc(c)}</code></a>'
            return f'<a href="https://root.cern/doc/master/{kind}{q}.html" target="_blank"><code>{esc(c)}</code></a>'
        return ''
    if name == 'root_stable_version':
        return esc(ctx['latest'].get('version', ''))
    if name == 'root_stable_version_short':
        return esc(str(ctx['latest'].get('version', '')).replace('.', '')[:3])
    if name == 'root_stable_version_dash':
        return esc(str(ctx['latest'].get('version', '')).replace('.', '-'))
    if name == 'root_stable_version_date':
        d = str(ctx['latest'].get('date', ''))
        try:
            import datetime
            dt = datetime.date.fromisoformat(d)
            return dt.strftime('%b %d %Y')
        except Exception:
            return esc(d)
    if name == 'root_stable_version_dot':
        return esc(str(ctx['latest'].get('version', '')).replace('/', '.'))
    if name == 'root_stable_version_relative_url':
        return esc(ctx['latest'].get('url', '/install/all_releases/latest/'))
    if name in ('root_stable_dir', 'root_stable_os', 'root_stable_sample'):
        src_root = ctx.get('root')
        sample = ''
        if src_root:
            for rp in sorted((Path(src_root) / '_releases').glob('*.md')):
                txt = rp.read_text(encoding='utf-8', errors='replace')
                if 'state: latest' in txt or 'state: "latest"' in txt:
                    m = re.search(r'root_v[^)\]\s]+Linux-almalinux9[^)\]\s]+\.tar\.gz', txt)
                    if m: sample = m.group(0)
                    break
        if name == 'root_stable_sample':
            return esc(sample or 'latest')
        if name == 'root_stable_os':
            return 'Linux'
        return 'x86_64-almalinux9.9'
    if name == 'download':
        n = params.get('name', '')
        return f'[{n}.tar.gz](https://root.cern/download/{n}.tar.gz) - [{n}.tar.xz](https://root.cern/download/{n}.tar.xz)'
    if name == 'tutorial':
        n = params.get('name', '')
        return f'<a href="https://root.cern/doc/master/{n.replace("_", "__")}_8C.html" target="_blank">{esc(n)}.C</a>'
    if name == 'tutorial_py':
        n = params.get('name', '')
        return f'<a href="https://root.cern/doc/master/{n.replace("_", "__")}_8py.html" target="_blank">{esc(n)}.py</a>'
    if name == 'tutorials':
        nm = params.get('name', '')
        url = params.get('url', '')
        return (f'<p class="tutorial-banner"><a href="https://root.cern/doc/master/group__tutorial__{esc(url)}.html" target="_blank">'
                f'&#8594; {esc(nm)} tutorials</a></p>')
    if name in ('figure_image', 'figure_jsroot'):
        src_root = ctx['root']
        src_path = p['src']
        base_dir = Path(src_path).parent
        if name == 'figure_image':
            img = params.get('img', '')
            if img and not img.startswith(('http://', 'https://', '/')):
                rel = (base_dir / img).as_posix()
                # resolve normalised path; keep if local content asset exists
                src_url = '/' + rel
            else:
                src_url = img
            sec, fig, cap, style = params.get('sect', ''), params.get('fig', ''), params.get('caption', ''), params.get('style', '')
            anchor = f'<a name="f{esc(sec)}{esc(fig)}"></a>' if sec else ''
            label = ''
            if cap:
                label = f'<figcaption>Figure {esc(sec + "." if sec else "")}{esc(fig + ":" if fig and sec else "")} {esc(cap)}</figcaption>'
            return (f'{anchor}<figure class="root-figure" id="fig-{esc(sec)}-{esc(fig)}">'
                    f'<img src="{attr(src_url)}" alt="{attr(cap)}" loading="lazy" style="{attr(style)}">'
                    f'{label}</figure>')
        else:
            f = params.get('file', '')
            if f and not f.startswith(('http://', 'https://', '/')):
                f = '/' + (base_dir / f).as_posix()
            o = params.get('object', '')
            w = params.get('width', '100%') or '100%'
            h = params.get('height', '350px') or '350px'
            fid = (f + o).replace('.root', '').replace('/', '').replace('.', '')
            sec, fig, cap = params.get('sect', ''), params.get('fig', ''), params.get('caption', '')
            anchor = f'<a name="f{esc(sec)}{esc(fig)}"></a>' if sec else ''
            label = f'<figcaption>Figure {esc(sec + "." if sec else "")}{esc(fig + ":" if fig and sec else "")} {esc(cap)}</figcaption>' if cap else ''
            return (f'{anchor}<figure class="jsroot-figure"><div id="{attr(fid)}" style="width:{attr(w)}; height:{attr(h)}"></div>'
                    f'<script type="module">import {{ settings, openFile, draw }} from "https://root.cern/js/latest/modules/main.mjs";'
                    f'settings.HandleKeys = false; const file = await openFile("{esc(f)}"); const obj = await file.readObject("{esc(o)}"); draw("{esc(fid)}", obj, "");</script>'
                    f'{label}</figure>')
    if name == 'releases_list':
        number = params.get('number', '')
        version = params.get('version', '')
        state = params.get('state', '')
        labeltxt = params.get('label', '')
        single = params.get('single_column', '')
        rels = ctx['releases']
        rows = []
        if number:
            for r in rels[:int(number)]:
                rows.append(f'<li><a href="{attr(r["url"])}">Release {esc(r["version"])} - {esc(r["date"])}</a></li>')
        if version:
            for r in rels:
                if r['state'] not in ('pro', 'old') and str(r['version']).startswith(str(version)):
                    rows.append(f'<li><a href="{attr(r["url"])}">Release {esc(r["version"])} - {esc(r["date"])}</a></li>')
        if state == 'latest':
            for r in rels:
                if r['state'] == 'latest':
                    prefix = f'<a href="{attr(r["url"])}" class="btn btn--info">{esc(labeltxt)}</a> ' if labeltxt else ''
                    rows.append(f'<li>{prefix}<a href="{attr(r["url"])}">Release {esc(r["version"])} - {esc(r["date"])}</a></li>')
        ulclass = '' if single else ' class="multi-column"'
        return f'<ul{ulclass} style="list-style-type:none; margin:0; padding:0">' + ''.join(rows) + '</ul>'
    if name == 'publications_list':
        typ = params.get('type', '')
        status = params.get('status', '')
        before = params.get('before', '')
        after = params.get('after', '')
        rows = []
        authors = ctx['authors']
        def author_links(val):
            if not val:
                return ''
            s = esc(str(val))
            for nm, rec in authors.items():
                tag = rec.get('tag')
                d = {'founder': 'project_founders', 'team': 'team', 'previous': 'previous_developers'}.get(tag, 'team')
                s = s.replace(esc(str(nm)), f'<a href="/about/{d}/#{attr(nm)}">{esc(str(nm))}</a>')
            return s
        for pub in ctx['publications']:
            if status != 'ANY' and typ and pub.get('type') != typ:
                continue
            if status == 'ANY' and pub.get('type') == 'NotROOT':
                continue
            dt = str(pub.get('date', ''))
            if before and dt >= before:
                continue
            if after and dt < after:
                continue
            parts = [f'<em><b>{esc(pub["title"])}</b></em><br>']
            for key, colour in [('publication', 'blue'), ('journal', '#01579b'), ('workingpaper', '#2e7d32'),
                                ('conference', '#0097a7'), ('presentation', '#616161')]:
                if pub.get(key):
                    parts.append(f'<span style="background:{colour};color:#fff;border-radius:5px;padding:2px 5px;">'
                                 f'<b>{key.replace("workingpaper", "Working-Paper").title()}</b></span> {esc(str(pub[key]))}, {dt[:4]}<br>')
            if pub.get('authors'):
                parts.append(f'Authors: {author_links(pub["authors"])}<br>')
            if dt:
                parts.append(f'Date: {esc(dt)}<br>')
            if pub.get('doi') and str(pub['doi']).startswith('10'):
                parts.append(f'doi: <a href="https://doi.org/{attr(pub["doi"])}" target="_blank">{esc(pub["doi"])}</a><br>')
            if pub.get('www'):
                parts.append(f'www: <a href="{attr(pub["www"])}" target="_blank">{esc(pub["www"])}</a><br>')
            if pub.get('note'):
                parts.append(f'Note: {esc(pub["note"])}')
            rows.append('<p style="margin-left:5%;">' + ''.join(parts) + '</p>')
        return ''.join(rows)
    if name == 'authors_list':
        tag = params.get('tag', '')
        out = []
        for nm, rec in ctx['authors'].items():
            if rec.get('tag') != tag:
                continue
            avatar = rec.get('avatar', '')
            img = f'<div style="width:30%;display:inline-block;vertical-align:top;"><img src="{attr(avatar)}" alt="{attr(nm)}" style="padding:15px;float:left;"></div>' if avatar else ''
            out.append(f'<div>{img}<div style="width:70%;display:inline-block;vertical-align:top;">'
                       f'<h3 id="{attr(nm)}" style="margin:15px 0">{esc(nm)}</h3>'
                       f'<p>{esc(rec.get("bio", ""))}</p></div></div>')
        return ''.join(out)
    if name == 'person_url':
        nm = params.get('name', '')
        rec = ctx['authors'].get(nm, {})
        d = {'founder': 'project_founders', 'team': 'team', 'previous': 'previous_developers'}.get(rec.get('tag'), 'team')
        return f'<a href="/about/{d}/#{attr(nm)}">{esc(nm)}</a>'
    if name == 'authors_url':
        return esc(params.get('list', ''))
    if name == 'example-list':
        ident = params.get('id', '')
        items = p['fm'].get(ident, []) or []
        rows = []
        for i, it in enumerate(items):
            ex = it.get('example', '') if isinstance(it, dict) else str(it)
            title = it.get('title', '') if isinstance(it, dict) else ''
            slug = ex.replace('_', '__').replace('.C', '_8C')
            if i % 3 == 0:
                rows.append('<tr>')
            rows.append(f'<td style="vertical-align:bottom;"><a href="https://root.cern/doc/master/{attr(slug)}.html">'
                        f'<img src="https://root.cern/doc/master/pict1_{attr(ex)}.png" alt="{attr(ex)}"></a>'
                        f'<br><em>{esc(title)}</em></td>')
            if i % 3 == 2:
                rows.append('</tr>')
        if len(items) % 3:
            rows.append('</tr>')
        return '<table id="navtable" class="fixed"><tbody>' + ''.join(rows) + '</tbody></table>'
    if name == 'gallery-captions':
        ident = params.get('id', '')
        items = p['fm'].get(ident, []) or []
        rows = []
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                continue
            url = it.get('url', '')
            if i % 3 == 0:
                rows.append('<tr>')
            rows.append(f'<td align="center"><a href="{attr(url)}"><img src="{attr(url)}" alt="{attr(it.get("alt", ""))}"></a>'
                        f'<br><em>{esc(Path(url).stem.replace("_", " "))}</em></td>')
            if i % 3 == 2:
                rows.append('</tr>')
        if len(items) % 3:
            rows.append('</tr>')
        cap = params.get('caption', '')
        figcap = f'<figcaption>{esc(cap)}</figcaption>' if cap else ''
        return '<figure><table id="navtable"><tbody>' + ''.join(rows) + '</tbody></table>' + figcap + '</figure>'
    if name == 'ordinal_date':
        d = params.get('date', '')
        try:
            import datetime
            dt = datetime.date.fromisoformat(d)
            day = dt.day
            suf = 'th' if 10 <= day % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(day % 10, 'th')
            return f'{day}{suf} {dt.strftime("%B %Y")}'
        except Exception:
            return esc(d)
    # markdown or unknown include: try inlining if file exists and is a markdown page fragment
    incfile = ctx['includes'] / name
    if name.endswith('.md') and incfile.exists():
        return incfile.read_text(encoding='utf-8', errors='replace')
    # ignore known layout-only includes when encountered in body
    for skip in ('toc.html', 'sidebar.html', 'read-time.html', 'breadcrumbs.html',
                 'page__hero.html', 'page__hero_video.html', 'comments.html', 'head/custom.html', 'footer/custom.html'):
        if name == skip:
            return ''
    return ''


def render_liquid(text: str, page, ctx):
    # highlight blocks -> fenced code
    def repl_highlight(m):
        lang = m.group(1).strip().lower()
        body = m.group(3)
        lang_map = {'c++': 'cpp', 'c': 'c', 'python': 'python', 'bash': 'bash', 'cmake': 'cmake', 'sh': 'bash'}
        fence = lang_map.get(lang, lang or 'text')
        return f'\n```{fence}\n{body.strip(chr(10))}\n```\n'
    text = re.sub(r'{%\s*highlight\s+([^\s%]+)([^%]*)%}(.*?){%\s*endhighlight\s*%}', repl_highlight, text, flags=re.S)
    # relative_url filters
    text = re.sub(r"\{\{\s*['\"]([^'\"]+)['\"]\s*\|\s*relative_url\s*\}\}", lambda m: m.group(1) if m.group(1).startswith('/') else '/' + m.group(1), text)
    text = re.sub(r"\{\{\s*([^}|]+?)\s*\|\s*relative_url\s*\}\}", lambda m: m.group(1).strip(), text)
    # remove page.title etc simple variables
    text = re.sub(r'\{\{\s*page\.title\s*\}\}', lambda m: str(page['fm'].get('title', '')), text)
    # assign simple variables (reference/index.md)
    for m in re.finditer(r"{%\s*assign\s+(\w+)\s*=\s*'([^']*)'\s*%}", text):
        page.setdefault('_vars', {})[m.group(1)] = m.group(2)
    for k, v in (page.get('_vars') or {}).items():
        text = re.sub(r'\{\{\s*' + re.escape(k) + r'\s*\}\}', v, text)
    # remove control tags from latest.md and replace tag variables
    latest = ctx['latest']; ver = str(latest.get('version', ''))
    tag1 = 'v' + ver.replace('.', '')[:4]
    tag2 = 'release-' + ver
    text = re.sub(r'\{%\s*assign\s+tag1[^%]*%\}', '', text)
    text = re.sub(r'\{%\s*assign\s+tag2[^%]*%\}', '', text)
    text = text.replace('{{tag1}}', tag1).replace('{{tag2}}', tag2)
    # strip remaining liquid control blocks (loops/assigns/ifs) only after known includes
    # includes with possible multiline params
    def repl_include(m):
        name = m.group(1).strip()
        raw = m.group(2)
        return render_include(name, raw, page, ctx)
    text = re.sub(r'{%\s*include\s+([A-Za-z0-9_./-]+)((?:\s+[A-Za-z_][\w-]*\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s%]+))*)\s*%}', repl_include, text, flags=re.S)
    # Remove remaining Liquid control tags (e.g. latest.md loops) leaving content text
    text = re.sub(r'{%-?\s*(?:assign|if|else|elsif|endif|for|endfor)[^%]*?-?%}', '', text)
    text = re.sub(r'\{\{\s*(?:release|tag1|tag2)[^}]*\}\}', '', text)
    return text


def build_sidebar(nav: dict, nav_key: str, current_url: str):
    items = nav.get(nav_key) or []
    def rec(nodes, depth=0):
        ul = ['<ul class="nav-list">']
        for it in nodes:
            if not isinstance(it, dict):
                continue
            title = str(it.get('title', ''))
            url = it.get('url', '')
            if not url and it.get('children'):
                ul.append(f'<li class="nav-section"><span class="nav-section-title">{esc(title)}</span>{rec(it["children"], depth + 1)}</li>')
                continue
            href = url if str(url).startswith(('http://', 'https://')) else '/' + str(url).lstrip('/')
            if not href.startswith('http') and not href.endswith('.html') and '#' not in href:
                href = href.rstrip('/') + '/'
            target = ' target="_blank" rel="noreferrer"' if it.get('target') == '_blank' or href.startswith('http') else ''
            cur = ' aria-current="page"' if href.rstrip('/') == current_url.rstrip('/') else ''
            child_html = rec(it['children'], depth + 1) if it.get('children') else ''
            ul.append(f'<li><a href="{attr(href)}"{cur}{target}>{esc(title)}</a>{child_html}</li>')
        ul.append('</ul>')
        return ''.join(ul)
    if not items:
        return ''
    return f'<nav class="site-nav" aria-label="{esc(nav_key)} navigation">' + rec(items) + '</nav>'


def rewrite_html_links(body: str, page, all_routes: set):
    # Normalize internal links to published routes and rewrite relative image paths
    def fix(m):
        tag, quote, val = m.group(1), m.group(2), m.group(3)
        if not val or val.startswith(('http://', 'https://', 'mailto:', '#', 'data:', '//', 'javascript:')):
            return m.group(0)
        if val.startswith('/'):
            path, sep, frag = val.partition('#')
            key = path.strip('/')
            if key == 'install/build_from_source':
                return f'{tag}={quote}/getroot/build_from_source/{(sep + frag) if sep else ""}{quote}'
            if key.rstrip('/') == 'install/dependencies':
                return f'{tag}={quote}/getroot/dependencies/{(sep + frag) if sep else ""}{quote}'
            if key.endswith('.html'):
                key = key[:-5]
            if key in all_routes:
                route = key
                if route == 'index':
                    url = '/'
                elif route.endswith('/index'):
                    url = '/' + route[:-len('index')]
                elif route == '404':
                    url = '/404.html'
                else:
                    url = '/' + route + '/'
                return f'{tag}={quote}{url}{(sep + frag) if sep else ""}{quote}'
            return m.group(0)
        # relative paths: resolve against source directory and normalize
        if tag in ('src', 'href'):
            base = str(Path(page['src']).parent)
            path, sep, frag = val.partition('#')
            if path.endswith(('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.root', '.css', '.js', '.ico')):
                norm = os.path.normpath(os.path.join(base, path)).replace('\\', '/')
                while norm.startswith('../'):
                    norm = norm[3:]
                if norm.startswith('./'):
                    norm = norm[2:]
                if norm == 'rootart.gif':
                    norm = 'about/rootart.gif'
                return f'{tag}={quote}/{norm}{(sep + frag) if sep else ""}{quote}'
        return m.group(0)
    return re.sub(r'\b(src|href)=(["\'])([^"\']*)\2', fix, body)


_RW_WORK = {}


def make_search_entry(rec):
    body = rec.get('body', '')
    heads = [strip_tags(h) for h in re.findall(r'<h[1-3][^>]*>(.*?)</h[1-3]>', body, flags=re.S)]
    return {'u': rec.get('url', route_url(rec.get('name', 'index'))), 'r': rec.get('name', 'index'),
            't': rec.get('title', ''), 'h': heads[:50],
            'x': (strip_tags(body) or rec.get('title', ''))[:12000]}


def _render_rootweb_page(p):
    source = _RW_WORK['source']; ctx = _RW_WORK['ctx']
    all_routes = _RW_WORK['all_routes']; home_posts = _RW_WORK['home_posts']
    route = p['route']
    rpath = GEN / 'routes' / (route + '.json')
    if p['kind'] == 'home':
        # Build splash page preserving front matter content, nav and latest posts/releases.
        fm, _ = parse_front_matter((source / 'index.html').read_text(encoding='utf-8'))
        # Render source index.html with liquid loops simplified and markdown feature excerpts
        raw = (source / 'index.html').read_text(encoding='utf-8')
        fm2, body = parse_front_matter(raw)
        # replace for-post loop with actual post list
        posts_html = ''.join(
            f'<p><a href="{attr(pp["url"])}"><b>{esc(pp["fm"].get("title", pp["slug"]))}</b></a> '
            f'<small>({esc(pp.get("date", ""))})</small><br><small>{esc(strip_tags(markdown_convert(parse_front_matter((source / pp["src"]).read_text(encoding="utf-8", errors="replace"))[1])[:400]))}</small></p>'
            for pp in home_posts[:5]
        )
        body = re.sub(r'{%\s*for post in site\.posts.*?%}.*?{%\s*endfor\s*%}', posts_html, body, flags=re.S)
        # remove feature_row includes / replace with actual feature card data
        cards = fm2.get('feature_row', []) or []
        card_html = ''
        for c in cards:
            if isinstance(c, dict):
                title = str(c.get('title', ''))
                excerpt = str(c.get('excerpt', ''))
                # markdown in excerpt links
                excerpt_html = markdown_convert(excerpt)
                card_html += f'<div class="feature-card"><h3>{title}</h3>{excerpt_html}</div>'
        body = re.sub(r'{%\s*include feature_row[^%]*%}', card_html, body)
        body = render_liquid(body, p, ctx)
        # strip remaining liquid loops from homepage
        body = re.sub(r'{%[^%]*%}', '', body)
        html_body = body
        title = str(fm2.get('title', 'ROOT'))
        desc = 'ROOT — Data Analysis Framework'
    elif p['kind'] == 'blog-index':
        posts = home_posts
        cards = ''.join(
            f'<article class="post-card"><h2><a href="{attr(pp["url"])}">{esc(pp["fm"].get("title", pp["slug"]))}</a></h2>'
            f'<p class="meta">{esc(pp.get("date", ""))}'
            + (f' · {esc(str(pp["fm"].get("author", "")))}' if pp['fm'].get('author') else '') + '</p>'
            f'<p>{esc(strip_tags(markdown_convert(parse_front_matter((source / pp["src"]).read_text(encoding="utf-8", errors="replace"))[1])[:500]))}</p></article>'
            for pp in posts
        )
        html_body = f'<h1>Blog Posts</h1>{cards}'
        title = 'Blog Posts'; desc = 'ROOT blog posts'
    else:
        raw = (source / p['src']).read_text(encoding='utf-8', errors='replace')
        fm, text = parse_front_matter(raw)
        if p['kind'] == 'release' and not fm.get('title'):
            fm['title'] = f'Release {fm.get("version", p["slug"])} - {fm.get("release_date", "")}'.strip()
        p['fm'] = fm
        if p['kind'] in ('post', 'publication'):
            # publications layout default has no body normally; body minimal metadata display
            if p['kind'] == 'publication':
                a = fm.get('authors') or fm.get('author') or ''
                rows = []
                for k, label in [('title', 'Title'), ('authors', 'Authors'), ('journal', 'Journal'), ('publication', 'Publication'),
                                 ('conference', 'Conference'), ('doi', 'DOI'), ('www', 'WWW'), ('note', 'Note')]:
                    if fm.get(k):
                        val = str(fm[k])
                        if k == 'doi':
                            val = f'<a href="https://doi.org/{attr(val)}" target="_blank">{esc(val)}</a>'
                        elif k == 'www':
                            val = f'<a href="{attr(val)}" target="_blank">{esc(val)}</a>'
                        else:
                            val = esc(val)
                        rows.append(f'<dt>{label}</dt><dd>{val}</dd>' + (f'<dd>{esc(text.strip())}</dd>' if k == "title" and text.strip() else ''))
                html_body = '<h1>' + esc(str(fm.get('title', p['slug']))) + '</h1><dl class="publication-meta">' + ''.join(rows) + '</dl>'
            else:
                converted = render_liquid(text, p, ctx)
                html_body = markdown_convert(converted)
        else:
            converted = render_liquid(text, p, ctx)
            html_body = markdown_convert(converted)
        _parts = p['route'].split('/')
        _fallback = _parts[-2] if len(_parts) > 1 else _parts[0]
        title = str(fm.get('title') or p.get('slug') or _fallback.replace('_', ' ').title())
        if p['kind'] == 'post':
            title = str(fm.get('title', p['slug']))
        if p['kind'] == 'release' and not fm.get('title'):
            title = f'Release {fm.get("version", p["slug"])} - {fm.get("release_date", "")}'.strip()
        desc = strip_tags(html_body)[:240]
    if p['kind'] == 'post':
        mh = re.search(r'<h1[^>]*>(.*?)</h1>', html_body, flags=re.S)
        first_h = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', mh.group(1))).strip() if mh else ''
        disp = re.sub(r'<[^>]+>', '', str(title)).strip()
        if first_h != disp:
            html_body = f'<h1>{esc(disp)}</h1>\n' + html_body
    if p['kind'] == 'release' and '<h1' not in html_body:
        rel_title = f'Release {p["fm"].get("version") or ""} - {p["fm"].get("release_date") or ""}'.strip()
        html_body = f'<h1>{esc(rel_title)}</h1>\n' + html_body
    # fix images/links
    html_body = rewrite_html_links(html_body, p, all_routes)
    # Apply Kramdown-compatible smart typography to authored Markdown content,
    # before layout-added titles/H1s (which Jekyll leaves un-smartified).
    html_body = smartify_html(html_body)
    if p['src'] == 'getroot/build_from_source.md':
        html_body = html_body.replace('<h2 id="root-and-python">', '<span id="root-python-and-pyroot"></span><h2 id="root-and-python">')
        html_body = html_body.replace('<h2 id="caveats">', '<span id="setting-the-c-standard"></span><h2 id="caveats">')
    # publication/release header suffix
    route = p['route']
    pmeta = dict(p)
    if p['kind'] == 'release':
        pmeta['release'] = {'version': str(p['fm'].get('version', '')), 'date': str(p['fm'].get('release_date', '')),
                            'state': str(p['fm'].get('state', '') or ''), 'title': str(p['fm'].get('title', ''))}
    # sidebar nav key
    if p['kind'] == 'release':
        nav_key = 'releases'
    elif p['kind'] == 'post':
        nav_key = 'blog'
    else:
        sidemeta = p['fm'].get('sidebar')
        if isinstance(sidemeta, dict) and sidemeta.get('nav'):
            nav_key = str(sidemeta['nav'])
        else:
            # infer from top path
            first = p['src'].split('/')[0]
            nav_key = {'about': 'about', 'manual': 'manual', 'cling': 'cling', 'for_developers': 'for_developers',
                       'getroot': 'getroot', 'contribute': 'contribute', 'install': 'releases',
                       'blog': 'blog'}.get(first, 'main')
    sidebar_html = build_sidebar(ctx['nav'], nav_key, p['url'])
    pager = ''
    rec = {
        'name': route, 'url': p['url'], 'title': title, 'kind': p['kind'],
        'document_title': ('Release ' + smartify_text(re.sub(r'-rc(\d+)$', r' Rc\1', p.get('slug','').replace('release-',''))) + ' - ROOT' if p['kind'] == 'release' else smartify_text(re.sub(r'<[^>]+>', '', str(title))) + ' - ROOT'),
        'description': desc, 'canonical': 'https://root.cern' + p['url'],
        'body': html_body, 'fm': p['fm'], 'src_path': p['src'],
        'sidebar_html': sidebar_html, 'nav_key': nav_key,
        'breadcrumbs': ' / '.join([x for x in p['url'].strip('/').split('/') if x]).replace('-', ' '),
        'has_math': ('arithmatex' in html_body or '\\(' in html_body or '\\[' in html_body),
        'is_article': p['kind'] in ('post', 'publication'),
        'release': pmeta.get('release'),
        'post_date': p.get('date', p['fm'].get('date', '')),
        'post_author': str(p['fm'].get('author', '') or ''),
    }
    if p['kind'] == 'post':
        rec['post_meta'] = f'{(p.get("date") or "")}'
    changed = write_json_if_changed(rpath, rec, compact=True)
    return route, changed, make_search_entry(rec)

def prepare(source_dir: Path, stage='all', force=False):
    manifest = load_manifest(ROOT)
    if manifest.get('source_dir') != str(source_dir.resolve()):
        manifest = {'source_dir': str(source_dir.resolve())}
    source = source_dir.resolve()
    steps = ['pages', 'assets', 'search', 'track', 'extras'] if stage == 'all' else stage.split(',')
    disc_cache = manifest.setdefault('discover_cache', {})
    pages = discover_pages(source, disc_cache)
    seen_disc = {p['src'] for p in pages}
    for k in list(disc_cache):
        if k not in seen_disc: disc_cache.pop(k, None)
    yaml_sig = yaml_signature(source)
    nav_changed = (manifest.get('yaml_sig') != yaml_sig)
    ctx = make_liquid_context(source, pages, force=force or nav_changed)
    ctx['root'] = source
    all_routes = {p['route'] for p in pages}
    # add special routes
    special = [
        {'kind': 'home', 'src': 'index.html', 'route': 'index', 'url': '/', 'fm': {}},
        {'kind': 'blog-index', 'src': 'blog/index.html', 'route': 'blog/index', 'url': '/blog/', 'fm': {}},
    ]
    all_pages = special + pages
    all_routes = {p['route'] for p in all_pages}
    prev = manifest.setdefault('pages', {})
    old_sig = prev.get('sig', {})
    changed_srcs = set()
    sigs = {}
    hashes = dict(prev.get('hash', {}))
    for p in all_pages:
        fp = source / p['src']
        if not fp.exists():
            continue
        st = fp.stat(); sig = [st.st_size, st.st_mtime_ns]
        sigs[p['src']] = sig
        if force or nav_changed or old_sig.get(p['src']) != sig or prev.get('hash', {}).get(p['src']) is None:
            h = sha256_file(fp)
            if force or nav_changed or hashes.get(p['src']) != h:
                changed_srcs.add(p['src'])
            hashes[p['src']] = h
    hashes = {k: v for k, v in hashes.items() if k in sigs}
    deleted_srcs = sorted(set(prev.get('files', [])) - set(sigs))
    changed_routes = []; deleted_routes = []
    rendered_entries = {}
    assets_changed = False
    if 'pages' in steps:
        t0 = time.perf_counter()
        # remove deleted routes
        for src_rel in deleted_srcs:
            old_route = prev.get('route_by_src', {}).get(src_rel)
            if old_route:
                rf = GEN / 'routes' / (old_route + '.json')
                if rf.exists(): rf.unlink()
                out = PUBLIC / (old_route + '.html')
                if out.exists(): out.unlink()
                deleted_routes.append(old_route)
        # generate missing categories indexes for blog/home etc.
        home_posts = [p for p in pages if p['kind'] == 'post']
        home_posts.sort(key=lambda p: (p.get('date', ''), p['slug']), reverse=True)
        to_render = []
        for p in all_pages:
            route = p['route']
            rpath = GEN / 'routes' / (route + '.json')
            if p['src'] not in changed_srcs and rpath.exists() and not force:
                continue
            to_render.append(p)
        _RW_WORK.clear()
        _RW_WORK.update({'source': source, 'ctx': ctx, 'all_routes': all_routes, 'home_posts': home_posts})
        workers = int(os.environ.get('NIFT_CERN_WORKERS', str(min(4, os.cpu_count() or 1))))
        rendered_entries = {}
        if len(to_render) > 8 and workers > 1:
            import multiprocessing
            from concurrent.futures import ProcessPoolExecutor
            ctxmp = multiprocessing.get_context('fork')
            with ProcessPoolExecutor(max_workers=workers, mp_context=ctxmp) as ex:
                for route, changed, entry in ex.map(_render_rootweb_page, to_render, chunksize=8):
                    if changed: changed_routes.append(route)
                    if entry is not None: rendered_entries[route] = entry
        else:
            for p in to_render:
                route, changed, entry = _render_rootweb_page(p)
                if changed: changed_routes.append(route)
                if entry is not None: rendered_entries[route] = entry
        # homepage latest releases list html replaced by include? handle release listing inside home body: render_liquid already handled? body replaced loop; remaining include releases_list processed in render_liquid yes.
        result_pages = {'authored_pages': len(pages) + len(special), 'converted': len(changed_srcs),
                        'changed_routes': changed_routes, 'deleted_routes': deleted_routes,
                        'seconds': round(time.perf_counter() - t0, 3)}
        route_by_src = {p['src']: p['route'] for p in all_pages if (source / p['src']).exists()}
        # main nav JSON for template (main topbar)
        main_nav = []
        for it in ctx['nav'].get('main', []) or []:
            if isinstance(it, dict):
                u = str(it.get('url', ''))
                href = u if u.startswith(('http://', 'https://')) else '/' + u.strip('/')
                if not href.startswith('http') and not href.endswith('.html') and '#' not in href:
                    href = href.rstrip('/') + '/'
                main_nav.append({'title': str(it.get('title', '')), 'href': href,
                                 'external': href.startswith('http'), 'description': str(it.get('description', ''))})
        write_json_if_changed(PUBLIC / 'data' / 'main-nav.json', main_nav, compact=True)
        # periodic catalog of releases for client/tests
        write_json_if_changed(PUBLIC / 'data' / 'releases.json', ctx['releases'], compact=True)

    if 'assets' in steps:
        t0 = time.perf_counter(); copied = 0
        asset_sig = manifest.setdefault('assets', {})
        # copy upstream assets/ and non-markdown content files
        walk_files = []
        for root, dirs, files in os.walk(source):
            dirs[:] = sorted(d for d in dirs if d not in ('.git', '.github', '_site', '.jekyll-cache'))
            relroot = os.path.relpath(root, source).replace(os.sep, '/')
            for fn in sorted(files):
                rel = fn if relroot == '.' else relroot + '/' + fn
                walk_files.append((Path(root) / fn, rel))
        for p, rel in walk_files:
            if rel.endswith(('.md', '.yml', '.yaml')) and not rel.startswith('assets/'):
                continue
            # skip Ruby/CI/source-only files
            if rel in ('Gemfile', 'README.md') or rel.startswith('_') or rel.startswith('templates/') or rel.startswith('scripts/'):
                continue
            if rel.startswith(('assets/', 'images/', 'gallery/', 'manual/', 'primer/', 'blog/')) or rel.endswith(('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.root', '.ico', '.woff', '.woff2', '.js', '.css', '.json')):
                if rel.endswith('.md'):
                    continue
                st = p.stat(); key = [st.st_size, st.st_mtime_ns]
                if asset_sig.get(rel) == key and (PUBLIC / rel).exists():
                    continue
                if write_bytes_if_changed(PUBLIC / rel, p.read_bytes()):
                    copied += 1
                asset_sig[rel] = key
        for p in sorted((ROOT / 'assets').rglob('*')):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT / 'assets').as_posix()
            dst = PUBLIC / 'assets' / rel
            if write_bytes_if_changed(dst, p.read_bytes()):
                copied += 1
        result_assets = {'copied': copied, 'seconds': round(time.perf_counter() - t0, 3)}

    if 'search' in steps:
        t0 = time.perf_counter()
        cache_path = GEN / 'search-cache.json'
        cache = read_json(cache_path, {}) or {'entries': {}}
        entries = dict(cache.get('entries', {}))
        docs = None
        if (not force) and (PUBLIC / 'search-index.json').exists() and cache_path.exists() and not changed_routes:
            result_search = {'docs': len(entries), 'parsed': 0, 'skipped': True, 'seconds': round(time.perf_counter() - t0, 4)}
        elif (not force) and changed_routes and (PUBLIC / 'search-index.json').exists():
            for route in deleted_routes:
                entries.pop(route, None)
            for route in changed_routes:
                if route in rendered_entries:
                    entries[route] = rendered_entries[route]; continue
                rf = GEN / 'routes' / (route + '.json')
                if not rf.exists(): entries.pop(route, None); continue
                entries[route] = make_search_entry(read_json(rf))
            parsed = len(changed_routes)
            docs = sorted(entries.values(), key=lambda e: e['u'])
        else:
            if rendered_entries and len(rendered_entries) >= len(all_pages):
                entries = dict(rendered_entries); parsed = len(entries)
            else:
                entries = {}; parsed = 0
                for rf in sorted((GEN / 'routes').rglob('*.json')):
                    route = rf.relative_to(GEN / 'routes').with_suffix('').as_posix()
                    entries[route] = make_search_entry(read_json(rf))
                    parsed += 1
            docs = sorted(entries.values(), key=lambda e: e['u'])
        if docs is not None:
            write_json_if_changed(cache_path, {'entries': entries}, compact=True)
            write_text_if_changed(PUBLIC / 'search-index.json', json.dumps({'version': 1, 'docs': docs}, ensure_ascii=False, separators=(',', ':')))
            result_search = {'docs': len(docs), 'parsed': parsed, 'seconds': round(time.perf_counter() - t0, 3)}

    if 'track' in steps:
        t0 = time.perf_counter()
        tracked = []
        for p in sorted(all_pages, key=lambda x: x['route']):
            if not (source / p['src']).exists():
                continue
            tracked.append({'name': p['route'], 'title': str(p['fm'].get('title', p.get('slug', p['route']))),
                            'template': 'templates/page.html'})
        write_json_if_changed(ROOT / '.nift' / 'tracked.json', {'tracked': tracked})
        result_track = {'tracked': len(tracked), 'seconds': round(time.perf_counter() - t0, 3)}

    if 'extras' in steps:
        t0 = time.perf_counter()
        urls = []
        for p in sorted(all_pages, key=lambda x: x['route']):
            if (source / p['src']).exists():
                urls.append(f'<url><loc>https://root.cern{attr(p["url"])}</loc></url>')
        write_text_if_changed(PUBLIC / 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(urls) + '</urlset>\n')
        if MODE == 'agent':
            lines = ['# ROOT', '', 'Unofficial Nift migration of https://root.cern',
                     f'Upstream: https://github.com/root-project/web @ {SOURCE_META.get("commit", "")}', '', '## Pages']
            for p in sorted(all_pages, key=lambda x: x['route']):
                if (source / p['src']).exists():
                    lines.append(f'- [{p["fm"].get("title", p.get("slug", p["route"]))}](https://root.cern{p["url"]})')
            write_text_if_changed(PUBLIC / 'llms.txt', '\n'.join(lines) + '\n')
        result_extras = {'sitemap_urls': len(urls), 'seconds': round(time.perf_counter() - t0, 3)}

    prev['sig'] = sigs
    prev['hash'] = hashes
    prev['files'] = sorted(sigs.keys())
    prev['route_by_src'] = {p['src']: p['route'] for p in all_pages if (source / p['src']).exists()}
    manifest['pages'] = prev
    manifest['yaml_sig'] = yaml_sig
    save_manifest(ROOT, manifest)
    res = {}
    if 'pages' in steps: res['pages'] = result_pages
    if 'assets' in steps: res['assets'] = result_assets
    if 'search' in steps: res['search'] = result_search
    if 'track' in steps: res['track'] = result_track
    if 'extras' in steps: res['extras'] = result_extras
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source-dir', default=str(ROOT / 'source' / 'root-web'))
    ap.add_argument('--stage', default='all')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    print(json.dumps(prepare(Path(a.source_dir), a.stage, a.force), indent=1))
    sys.stdout.flush()
    os._exit(0)
