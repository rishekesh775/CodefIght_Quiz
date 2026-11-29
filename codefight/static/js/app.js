(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const UI = JSON.parse($('#ui-strings').textContent);
  const csrf = $('meta[name=csrf]').content;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const CF = window.CF = { UI, csrf, reduce, lang: document.documentElement.lang || 'en' };

  CF.t = (key) => (UI[key] && (UI[key][CF.lang] || UI[key].en)) || key;
  CF.post = (url, data = {}) => fetch(url, {
    method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
    body: JSON.stringify(data),
  });
  CF.toast = (msg, type = '') => {
    const el = document.createElement('div');
    el.className = 'toast ' + type; el.textContent = msg; el.setAttribute('role', 'status');
    $('#toasts').appendChild(el); setTimeout(() => el.remove(), 5000);
  };
  const cookie = (k, v) => { document.cookie = `${k}=${v};path=/;max-age=31536000;samesite=lax`; };

  // ----- live language switching (no reload) -----
  CF.applyLang = (lang, persist = true) => {
    CF.lang = lang;
    document.documentElement.lang = lang;
    $$('[data-t]').forEach(el => { el.textContent = CF.t(el.dataset.t); });
    $$('[data-en]').forEach(el => { el.textContent = el.dataset[lang] || el.dataset.en; });
    $$('[data-tph]').forEach(el => { el.placeholder = CF.t(el.dataset.tph); el.setAttribute('aria-label', CF.t(el.dataset.tph)); });
    $$('[data-tph-title]').forEach(el => { el.title = CF.t(el.dataset.tphTitle); });
    const cur = $('#lang-current'); if (cur) cur.textContent = lang.toUpperCase();
    if (persist) { cookie('cf_lang', lang); CF.post('/api/lang/', { lang }).catch(() => {}); }
    document.dispatchEvent(new CustomEvent('cf:lang', { detail: lang }));
  };
  const langBtn = $('#lang-btn'), langList = $('#lang-list');
  langBtn.addEventListener('click', () => {
    const open = langList.hidden; langList.hidden = !open; langBtn.setAttribute('aria-expanded', open);
  });
  $$('#lang-list [data-lang]').forEach(b => b.addEventListener('click', () => {
    CF.applyLang(b.dataset.lang); langList.hidden = true; langBtn.setAttribute('aria-expanded', false);
  }));
  document.addEventListener('click', e => { if (!e.target.closest('.lang-switch')) langList.hidden = true; });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (!langList.hidden) { langList.hidden = true; langBtn.setAttribute('aria-expanded', false); langBtn.focus(); }
    const m = document.getElementById('menu');
    if (m && m.classList.contains('open')) { m.classList.remove('open'); document.getElementById('burger').setAttribute('aria-expanded', false); document.getElementById('burger').focus(); }
  });

  // ----- theme + mobile menu -----
  $('#theme-toggle').addEventListener('click', () => {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next; cookie('cf_theme', next);
    CF.post('/api/theme/', { theme: next }).catch(() => {});
  });
  const burger = $('#burger'), menu = $('#menu');
  burger.addEventListener('click', () => { const o = menu.classList.toggle('open'); burger.setAttribute('aria-expanded', o); });

  // ----- toasts from server messages fade out -----
  $$('#toasts .toast').forEach(el => setTimeout(() => el.remove(), 6000));

  // ----- animated counters -----
  $$('[data-count]').forEach(el => {
    const target = +el.dataset.count; if (reduce || !target) { el.textContent = target; return; }
    const t0 = performance.now();
    const step = (t) => { const p = Math.min(1, (t - t0) / 1200); el.textContent = Math.round(target * p); if (p < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  });

  // ----- themed background: each path has its own symbols, colors and motion -----
  const THEMES = {
    home:       { chars: ['</>', '{ }', '01', 'def', 'int', '=>', '[]'], colors: ['#8b5cf6', '#22d3ee', '#e879f9', '#fb923c'], mode: 'float' },
    python:     { chars: ['>>>', 'def', 'import', 'print()', '[ ]', ':'], colors: ['#3b82f6', '#facc15'], mode: 'float' },
    c:          { chars: ['0', '1', '#include', 'int main', '{ }', ';'], colors: ['#22c55e', '#86efac'], mode: 'rain' },
    cpp:        { chars: ['class', '::', '<T>', '&', 'new', '~'], colors: ['#22d3ee', '#8b5cf6'], mode: 'orbit' },
    java:       { chars: ['public', 'JVM', 'class', 'void', '{ }'], colors: ['#fb923c', '#ef4444'], mode: 'panels' },
    javascript: { chars: ['=>', 'const', '{ }', '</>', 'async', '()'], colors: ['#facc15', '#e879f9', '#22d3ee'], mode: 'bounce' },
    web:        { chars: ['<div>', '{ }', 'grid', 'flex', '</p>', '#id'], colors: ['#e879f9', '#22d3ee'], mode: 'grid' },
    sql:        { chars: ['SELECT', 'FROM', 'JOIN', '*', 'WHERE', 'COUNT'], colors: ['#22d3ee', '#3b82f6'], mode: 'flow' },
    dsa:        { chars: ['●', '○', '◆'], colors: ['#f472b6', '#8b5cf6'], mode: 'graph' },
    django:     { chars: ['GET', '200', 'SQL', 'view', 'url'], colors: ['#10b981', '#22d3ee'], mode: 'flow' },
    react:      { chars: ['<App/>', 'useState', 'props', '{ }'], colors: ['#38bdf8', '#e879f9'], mode: 'orbit' },
  };
  CF.themeKey = document.body.dataset.themeKey || 'home';
  const cfg = THEMES[CF.themeKey] || THEMES.home;
  const cv = $('#bg'), ctx = cv.getContext('2d');
  let W, H, parts = [];
  const rnd = (a, b) => a + Math.random() * (b - a);
  const resize = () => { W = cv.width = innerWidth; H = cv.height = innerHeight; };
  const make = () => {
    const n = cfg.mode === 'graph' ? 32 : cfg.mode === 'rain' ? 34 : 26;
    parts = Array.from({ length: n }, () => ({
      x: rnd(0, W), y: rnd(0, H), ch: cfg.chars[(Math.random() * cfg.chars.length) | 0],
      c: cfg.colors[(Math.random() * cfg.colors.length) | 0], s: rnd(12, 22), a: rnd(0, 6.28),
      vx: cfg.mode === 'flow' ? rnd(.6, 1.8) : rnd(-.3, .3),
      vy: cfg.mode === 'rain' ? rnd(.8, 2.2) : cfg.mode === 'flow' ? 0 : rnd(-.35, .35),
    }));
  };
  const draw = () => {
    ctx.clearRect(0, 0, W, H);
    for (const p of parts) {
      if (!reduce) {
        p.a += .01;
        if (cfg.mode === 'orbit') { p.x += Math.cos(p.a) * .6; p.y += Math.sin(p.a) * .6; }
        else if (cfg.mode === 'bounce') { p.x += p.vx * 3; p.y += p.vy * 3; if (p.x < 0 || p.x > W) p.vx *= -1; if (p.y < 0 || p.y > H) p.vy *= -1; }
        else { p.x += p.vx; p.y += p.vy; }
        if (p.x > W + 60) p.x = -60; if (p.x < -60) p.x = W + 60; if (p.y > H + 30) p.y = -30; if (p.y < -30) p.y = H + 30;
      }
      ctx.globalAlpha = .55; ctx.fillStyle = p.c; ctx.strokeStyle = p.c;
      if (cfg.mode === 'panels') { ctx.strokeRect(p.x, p.y, p.s * 4, p.s * 2.4); ctx.fillText(p.ch, p.x + 8, p.y + p.s * 1.3); }
      else if (cfg.mode === 'grid') { ctx.strokeRect(p.x, p.y, p.s * 3, p.s * 3); ctx.font = `${p.s * .8}px ui-monospace, monospace`; ctx.fillText(p.ch, p.x + 4, p.y + p.s * 1.8); }
      else { ctx.font = `${p.s}px ui-monospace, Menlo, monospace`; ctx.fillText(p.ch, p.x, p.y); }
    }
    if (cfg.mode === 'graph') {
      ctx.globalAlpha = .18; ctx.lineWidth = 1;
      for (let i = 0; i < parts.length; i++) for (let j = i + 1; j < parts.length; j++) {
        const dx = parts[i].x - parts[j].x, dy = parts[i].y - parts[j].y;
        if (dx * dx + dy * dy < 14000) { ctx.beginPath(); ctx.moveTo(parts[i].x, parts[i].y); ctx.lineTo(parts[j].x, parts[j].y); ctx.stroke(); }
      }
    }
    ctx.globalAlpha = 1;
    if (!reduce) requestAnimationFrame(draw);
  };
  resize(); make(); draw();
  addEventListener('resize', () => { resize(); make(); if (reduce) draw(); });

  // ----- language intro animation (levels page) -----
  const intro = $('#intro');
  if (intro) {
    const LINES = {
      python: '>>> import codefight\n>>> booting python 3...\n>>> ready.', c: '$ gcc main.c -o quiz\n$ ./quiz\n[compiled: 0 errors]',
      cpp: 'class Challenger { public: Challenger(); };\n// objects assembled', java: 'Starting JVM...\nLoading classes... done\nHello, learner',
      javascript: 'document.body.append(quiz);\n// DOM ready', web: '<html>\n  <body>assembling page...</body>\n</html>',
      sql: 'SELECT * FROM levels\nWHERE language = "sql";\n-- 100 rows', dsa: 'insert(root, 50)\ninsert(root, 30)\ninsert(root, 70)\n// tree built',
      django: 'browser -> django -> database\ndatabase -> django -> browser\n200 OK', react: 'render(<App />)\n// components mounted',
    };
    const text = LINES[CF.themeKey] || 'loading...';
    const skipPref = intro.dataset.skip === '1' || localStorage.getItem('cf_skip_intro') === '1';
    const close = () => { intro.hidden = true; };
    if (!skipPref && !reduce) {
      intro.hidden = false; let i = 0; const out = $('#intro-lines');
      const tick = () => { out.textContent = text.slice(0, ++i); if (i < text.length && !intro.hidden) setTimeout(tick, 28); else setTimeout(close, 700); };
      tick();
    }
    $('#intro-skip').addEventListener('click', () => {
      if ($('#intro-remember').checked) { localStorage.setItem('cf_skip_intro', '1'); CF.post('/api/intro/', { skip: true }).catch(() => {}); }
      close();
    });
  }
})();
