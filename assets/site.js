(() => {
  const root = document.documentElement;
  const store = 'root-theme';
  const apply = (t) => { root.dataset.theme = t; document.body && (document.body.dataset.theme = t); };
  try { apply(localStorage.getItem(store) || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')); } catch (e) { apply('light'); }
  document.addEventListener('click', (ev) => {
    const t = ev.target.closest('button, a');
    if (!t) return;
    if (t.classList.contains('theme-toggle') || t.id === 'theme-toggle') {
      const next = (root.dataset.theme === 'dark') ? 'light' : 'dark';
      apply(next); try { localStorage.setItem(store, next); } catch (e) {}
    }
    if (t.classList.contains('nav-toggle') || t.id === 'nav-toggle') {
      const sb = document.getElementById('sidebar');
      if (sb) { const open = sb.classList.toggle('open'); t.setAttribute('aria-expanded', String(open)); }
    }
  });

  // Agent variant renders navigation from the compact shared JSON.
  const nav = document.getElementById('nav');
  if (nav && nav.dataset.navUrl && !nav.querySelector('ul')) {
    fetch(nav.dataset.navUrl).then(r => r.json()).then(nodes => {
      const render = (list) => {
        const ul = document.createElement('ul');
        for (const n of list) {
          const li = document.createElement('li');
          if (n.type === 'section') {
            const d = document.createElement('details');
            d.open = true;
            const s = document.createElement('summary'); s.textContent = n.title; d.appendChild(s);
            if (n.items && n.items.length) d.appendChild(render(n.items));
            li.appendChild(d);
          } else {
            const a = document.createElement('a');
            a.href = n.href; a.textContent = n.title;
            if (location.pathname === n.href) a.setAttribute('aria-current', 'page');
            li.appendChild(a);
          }
          ul.appendChild(li);
        }
        return ul;
      };
      nav.replaceChildren(render(nodes));
    }).catch(() => {});
  }

  const dlg = document.getElementById('search-dialog');
  const input = document.getElementById('search-input');
  const results = document.getElementById('search-results');
  const status = document.getElementById('search-status');
  let index = null;
  const open = () => { if (!dlg) return; if (typeof dlg.showModal === 'function') dlg.showModal(); else dlg.setAttribute('open', ''); if (input) input.focus(); load(); };
  const close = () => { if (!dlg) return; if (typeof dlg.close === 'function') dlg.close(); else dlg.removeAttribute('open'); };
  const load = () => { if (index) return Promise.resolve(index); index = fetch('/search-index.json').then(r => r.json()).then(d => d.docs || []); return index; };
  document.addEventListener('click', (ev) => {
    const t = ev.target.closest('button');
    if (!t) return;
    if (t.classList.contains('search-open') || t.id === 'search-open') { ev.preventDefault(); open(); }
    if (t.classList.contains('search-close') || t.id === 'search-close') { ev.preventDefault(); close(); }
  });
  document.addEventListener('keydown', (ev) => {
    if (ev.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) { ev.preventDefault(); open(); }
    if (ev.key === 'Escape' && dlg && dlg.open) close();
  });
  if (input) {
    let timer = null;
    input.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        const q = input.value.trim().toLowerCase();
        if (!q) { results.replaceChildren(); if (status) status.textContent = ''; return; }
        const docs = await load();
        const terms = q.split(/\s+/).filter(Boolean);
        const scored = [];
        for (const d of docs) {
          const title = (d.t || '').toLowerCase();
          const heads = (d.h || []).join(' ').toLowerCase();
          const text = (d.x || '').toLowerCase();
          let score = 0;
          for (const term of terms) {
            if (title.includes(term)) score += 8;
            if (heads.includes(term)) score += 4;
            if (text.includes(term)) score += 1;
            if (!title.includes(term) && !heads.includes(term) && !text.includes(term)) { score = -1; break; }
          }
          if (score > 0) scored.push({ d, score });
        }
        scored.sort((a, b) => b.score - a.score || a.d.t.localeCompare(b.d.t));
        const top = scored.slice(0, 30);
        results.replaceChildren();
        for (const { d } of top) {
          const a = document.createElement('a'); a.href = d.u; a.setAttribute('role', 'option');
          a.textContent = d.t + (d.h && d.h.length ? ' — ' + d.h.slice(0, 4).join(' · ') : '');
          results.appendChild(a);
        }
        if (status) status.textContent = scored.length ? `${scored.length} result${scored.length === 1 ? '' : 's'}` : 'No results';
      }, 70);
    });
  }
})();
