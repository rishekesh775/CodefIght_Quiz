(() => {
  const CF = window.CF;
  const $ = (s) => document.querySelector(s);
  const root = $('#quiz');
  let attemptId = null, questions = [], idx = 0, perQ = 30;
  const selected = {}, results = {}, review = new Set(), remaining = {};
  let timer = null, busy = false, finished = false, pendingHref = null;
  const lang = () => CF.lang;
  const pick = (obj) => (obj && (obj[lang()] || obj.en)) || '';

  // ----- sound (WebAudio, no files) -----
  let muted = localStorage.getItem('cf_mute') === '1', ac = null;
  const beep = (freq, dur = .14) => {
    if (muted) return;
    try {
      ac = ac || new (window.AudioContext || window.webkitAudioContext)();
      const o = ac.createOscillator(), g = ac.createGain();
      o.frequency.value = freq; g.gain.value = .06; o.connect(g); g.connect(ac.destination);
      o.start(); o.stop(ac.currentTime + dur);
    } catch (e) { /* audio unavailable */ }
  };
  const muteBtn = $('#mute-btn');
  const paintMute = () => { muteBtn.textContent = muted ? '🔇' : '🔊'; muteBtn.setAttribute('aria-pressed', muted); };
  muteBtn.addEventListener('click', () => { muted = !muted; localStorage.setItem('cf_mute', muted ? '1' : '0'); paintMute(); });
  paintMute();
  $('#fs-btn').addEventListener('click', () => {
    if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen?.();
  });

  // ----- confetti -----
  const confetti = () => {
    if (CF.reduce) return;
    const c = $('#confetti'), x = c.getContext('2d'); c.width = innerWidth; c.height = innerHeight;
    const ps = Array.from({ length: 120 }, () => ({ x: innerWidth / 2, y: innerHeight / 3, vx: (Math.random() - .5) * 14, vy: Math.random() * -12 - 2, r: 3 + Math.random() * 4, c: ['#8b5cf6', '#22d3ee', '#e879f9', '#fb923c', '#22c55e'][(Math.random() * 5) | 0] }));
    let f = 0;
    const go = () => {
      x.clearRect(0, 0, c.width, c.height);
      ps.forEach(p => { p.x += p.vx; p.y += p.vy; p.vy += .35; x.fillStyle = p.c; x.fillRect(p.x, p.y, p.r, p.r * 1.6); });
      if (++f < 110) requestAnimationFrame(go); else x.clearRect(0, 0, c.width, c.height);
    };
    go();
  };

  // ----- start -----
  const showError = (msg, retry) => {
    $('#quiz-loading').hidden = true; const e = $('#quiz-error'); e.textContent = msg; e.hidden = false;
    if (retry) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'btn sm'; b.textContent = CF.t('retry');
      b.addEventListener('click', () => { e.hidden = true; $('#quiz-loading').hidden = false; start(); });
      e.appendChild(document.createElement('br')); e.appendChild(b);
    }
  };
  const sessionLost = (status) => status === 401 || status === 403 || status === 404;
  const start = async () => {
    let r;
    try { r = await CF.post(root.dataset.start, { level_id: +root.dataset.levelId }); }
    catch (e) { return showError(CF.t('network_error'), true); }
    if (!r.ok) {
      if (r.status === 404) return showError(CF.t('coming_soon'));
      if (r.status === 403 || r.status === 401) return showError(CF.t('locked'));
      return showError(CF.t('generic_error'), true);
    }
    const data = await r.json();
    attemptId = data.attempt_id; questions = data.questions; perQ = data.seconds_per_question;
    questions.forEach(q => { remaining[q.id] = perQ; });
    $('#q-total').textContent = questions.length;
    $('#quiz-loading').hidden = true; $('#quiz-body').hidden = false;
    render();
  };

  // ----- render -----
  const cur = () => questions[idx];
  const answeredCount = () => Object.keys(results).length;
  const render = () => {
    const q = cur(), res = results[q.id];
    $('#q-num').textContent = idx + 1;
    $('#progress').style.width = (100 * answeredCount() / questions.length) + '%';
    $('#q-text').textContent = pick(q.text);
    const code = $('#q-code');
    code.hidden = !q.code; code.querySelector('code').textContent = q.code || '';
    const box = $('#options'); box.textContent = '';
    q.options.forEach((o, i) => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'option'; b.setAttribute('role', 'radio'); b.dataset.id = o.id;
      b.setAttribute('aria-checked', selected[q.id] === o.id ? 'true' : 'false');
      b.textContent = `${i + 1}. ${pick(o.text)}`;
      if (selected[q.id] === o.id) b.classList.add('selected');
      if (res) {
        b.disabled = true;
        if (o.id === res.correct_option_id) b.classList.add('correct');
        else if (selected[q.id] === o.id) b.classList.add('wrong');
      }
      b.addEventListener('click', () => choose(o.id));
      box.appendChild(b);
    });
    const hint = $('#hint'), h = pick(q.hint);
    hint.hidden = true; hint.textContent = h; $('#hint-btn').hidden = !h || !!res;
    const fb = $('#feedback'); fb.hidden = !res;
    if (res) {
      fb.className = 'feedback ' + (res.correct ? 'ok' : 'no');
      $('#fb-title').textContent = res.timedOut ? CF.t('time_up') : (res.correct ? CF.t('correct') : CF.t('wrong')) + (res.xp ? ` +${res.xp} XP` : '');
      $('#fb-text').textContent = pick(res.explanation);
    }
    const last = idx === questions.length - 1, all = answeredCount() === questions.length;
    $('#submit-btn').hidden = !!res;
    $('#prev-btn').disabled = idx === 0;
    $('#next-btn').hidden = last;
    $('#finish-btn').hidden = !(last || all);
    const rv = $('#review-btn'); rv.setAttribute('aria-pressed', review.has(q.id));
    rv.style.borderColor = review.has(q.id) ? 'var(--orange)' : '';
    paintNav(); startTimer();
  };
  const paintNav = () => {
    const nav = $('#qnav'); nav.textContent = '';
    questions.forEach((q, i) => {
      const b = document.createElement('button'); b.type = 'button'; b.textContent = i + 1;
      b.className = [i === idx ? 'cur' : '', results[q.id] ? (results[q.id].correct ? 'ok' : 'no') : '', review.has(q.id) ? 'rev' : ''].join(' ');
      b.addEventListener('click', () => { idx = i; render(); });
      nav.appendChild(b);
    });
  };
  document.addEventListener('cf:lang', () => { if (questions.length && !finished) render(); });

  // ----- timer (per question; keeps remaining time when you navigate away) -----
  const startTimer = () => {
    clearInterval(timer);
    const q = cur(), el = $('#timer');
    if (results[q.id]) { el.textContent = '✓'; el.classList.remove('low'); return; }
    const paint = () => { el.textContent = remaining[q.id] + 's'; el.classList.toggle('low', remaining[q.id] <= 5); };
    paint();
    timer = setInterval(() => {
      if (document.hidden) return;
      remaining[q.id] -= 1; paint();
      if (remaining[q.id] <= 0) { clearInterval(timer); submit(true); }
    }, 1000);
  };

  // ----- actions -----
  const choose = (id) => {
    const q = cur(); if (results[q.id]) return;
    selected[q.id] = id; render();
  };
  const submit = async (timedOut = false) => {
    const q = cur();
    if (busy || results[q.id]) return;               // prevents double submission
    if (!timedOut && !selected[q.id]) return CF.toast(CF.t('pick_first'), 'error');
    busy = true; $('#submit-btn').disabled = true; clearInterval(timer);
    try {
      const r = await CF.post(root.dataset.answer, { attempt_id: attemptId, question_id: q.id, option_id: selected[q.id] || null });
      if (!r.ok) {
        if (sessionLost(r.status) || r.status === 400) { CF.toast(CF.t('session_expired'), 'error'); busy = false; $('#submit-btn').disabled = false; return; }
        throw new Error('bad response');
      }
      const data = await r.json(); data.timedOut = timedOut && !selected[q.id];
      results[q.id] = data;
      beep(data.correct ? 880 : 220);
      if (data.correct) CF.toast(CF.t('correct'), 'success');
      render();
    } catch (e) { CF.toast(CF.t('network_error'), 'error'); startTimer(); }
    finally { busy = false; $('#submit-btn').disabled = false; }
  };
  const go = (d) => { const n = idx + d; if (n >= 0 && n < questions.length) { idx = n; render(); } };
  let finishing = false;
  const finish = async () => {
    if (finished || finishing) return; finishing = true; clearInterval(timer);
    let d;
    try {
      const r = await CF.post(root.dataset.finish, { attempt_id: attemptId });
      if (!r.ok) { CF.toast(sessionLost(r.status) ? CF.t('session_expired') : CF.t('generic_error'), 'error'); finishing = false; startTimer(); return; }
      d = await r.json();
    } catch (e) { CF.toast(CF.t('network_error'), 'error'); finishing = false; startTimer(); return; }
    finished = true;
    $('#quiz-body').hidden = true; $('#result').hidden = false;
    $('#r-score').textContent = `${d.score} / ${d.total}`;
    $('#r-acc').textContent = d.accuracy + '%'; $('#r-xp').textContent = '+' + d.xp;
    $('#r-time').textContent = `${Math.floor(d.seconds / 60)}:${String(d.seconds % 60).padStart(2, '0')}`;
    const msg = $('#r-msg');
    msg.textContent = !d.saved ? CF.t('result_guest') : d.passed ? CF.t('result_passed') : CF.t('result_failed');
    $('#r-back').href = d.back_url;
    if (d.next_url) { const n = $('#r-next'); n.href = d.next_url; n.hidden = false; }
    const badges = $('#r-badges'); badges.textContent = '';
    (d.achievements || []).forEach(a => {
      const el = document.createElement('div'); el.className = 'badge glass'; el.textContent = `${a.icon} ${CF.t('badge_unlocked')}: ${pick(a.name)}`;
      badges.appendChild(el); CF.toast(`${a.icon} ${pick(a.name)}`, 'success');
    });
    if (d.passed || (d.achievements || []).length) confetti();
  };

  $('#submit-btn').addEventListener('click', () => submit(false));
  $('#next-btn').addEventListener('click', () => go(1));
  $('#prev-btn').addEventListener('click', () => go(-1));
  $('#finish-btn').addEventListener('click', finish);
  $('#hint-btn').addEventListener('click', () => { $('#hint').hidden = false; });
  $('#review-btn').addEventListener('click', () => { const id = cur().id; review.has(id) ? review.delete(id) : review.add(id); render(); });

  document.addEventListener('keydown', (e) => {
    if (finished || !questions.length || e.target.matches('input, textarea, select')) return;
    const q = cur();
    if (/^[1-4]$/.test(e.key) && q.options[+e.key - 1]) choose(q.options[+e.key - 1].id);
    else if (e.key === 'Enter') { results[q.id] ? go(1) : submit(false); }
    else if (e.key === 'ArrowRight') go(1);
    else if (e.key === 'ArrowLeft') go(-1);
  });

  // ----- confirm before leaving an unfinished quiz -----
  const dlg = $('#exit-dialog');
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href]');
    if (!a || finished || !questions.length || a.closest('#result') || a.getAttribute('href').startsWith('#')) return;
    e.preventDefault(); pendingHref = a.href; dlg.showModal();
  });
  $('#stay').addEventListener('click', () => dlg.close());
  $('#leave').addEventListener('click', () => { finished = true; location.href = pendingHref; });
  addEventListener('beforeunload', (e) => { if (!finished && answeredCount() > 0) { e.preventDefault(); e.returnValue = ''; } });

  start();
})();
