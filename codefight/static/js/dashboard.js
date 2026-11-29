window.addEventListener('load', () => {
  if (!window.Chart) return;
  const read = id => JSON.parse(document.getElementById(id).textContent);
  const weekly = read('weekly-data'), by = read('bylang-data');
  const text = getComputedStyle(document.body).color;
  const opts = { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0, color: text } }, x: { ticks: { color: text } } } };
  new Chart(document.getElementById('weekly'), { type: 'bar', data: { labels: weekly.labels, datasets: [{ data: weekly.values, backgroundColor: '#8b5cf6', borderRadius: 6 }] }, options: opts });
  new Chart(document.getElementById('bylang'), { type: 'bar', data: { labels: by.labels, datasets: [{ data: by.values, backgroundColor: '#22d3ee', borderRadius: 6 }] }, options: { ...opts, indexAxis: 'y', scales: { x: { beginAtZero: true, max: 100, ticks: { color: text } }, y: { ticks: { color: text } } } } });
});
