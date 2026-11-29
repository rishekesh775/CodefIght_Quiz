(() => {
  const CF = window.CF; if (!CF) return;
  document.querySelectorAll('.fav-btn').forEach(btn => btn.addEventListener('click', async () => {
    const r = await CF.post('/api/favorite/', { slug: btn.dataset.slug });
    if (!r.ok) return;
    const { favorite } = await r.json();
    btn.textContent = favorite ? '★' : '☆'; btn.setAttribute('aria-pressed', favorite);
  }));

  const box = document.getElementById('daily-options');
  if (!box) return;
  const result = document.getElementById('daily-result');
  let lastExplain = null;
  const show = (data) => {
    lastExplain = data;
    box.querySelectorAll('.option').forEach(o => {
      o.disabled = true;
      if (+o.dataset.option === data.correct_option_id) o.classList.add('correct');
    });
    const head = data.already_played ? '' : (data.correct ? `${CF.t('correct')} +${data.bonus} XP ` : `${CF.t('wrong')} `);
    result.textContent = head + (data.explanation[CF.lang] || data.explanation.en);
  };
  box.querySelectorAll('.option').forEach(o => o.addEventListener('click', async () => {
    const r = await CF.post('/api/daily/', { option_id: +o.dataset.option });
    if (!r.ok) return CF.toast(r.status === 401 ? CF.t('session_expired') : CF.t('generic_error'), 'error');
    const data = await r.json();
    if (!data.correct) o.classList.add('wrong');
    show(data);
  }));
  document.addEventListener('cf:lang', () => { if (lastExplain) show(lastExplain); });
})();
