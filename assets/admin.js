const SPECIES = {dog:'🐕 собака', cat:'🐈 кот', other:'🐾 другое'};
const tok = () => encodeURIComponent(document.getElementById('tok').value.trim());
function bars(el, obj, fmt) {
  const entries = Object.entries(obj || {}).sort((a,b) => b[1]-a[1]);
  if (!entries.length) { el.innerHTML = '<div class="sub">пока нет данных</div>'; return; }
  const max = Math.max(...entries.map(e => e[1]));
  el.innerHTML = entries.map(([k, n]) =>
    `<div class="bar-row"><div class="lbl">${fmt ? fmt(k) : k}</div>
     <div class="bar" style="width:${Math.round(100*n/max)}%"></div>
     <div class="cnt">${n}</div></div>`).join('');
}
async function load() {
  document.getElementById('err').textContent = '';
  try {
    const t = tok();
    const [sRes, rRes] = await Promise.all([
      fetch('/api/stats' + (t ? '?token=' + t : '')),
      fetch('/api/readings?limit=20' + (t ? '&token=' + t : ''))
    ]);
    if (!sRes.ok || !rRes.ok) throw new Error(sRes.status === 401 ? 'Неверный токен' : 'Ошибка сервера ' + sRes.status);
    const s = await sRes.json(); const r = await rRes.json();
    const cards = document.getElementById('cards');
    cards.hidden = false;
    cards.innerHTML = [
      {n: s.total, t: 'всего расчётов'},
      {n: s.today, t: 'сегодня'},
      {n: (s.by_species.dog || 0), t: ' собакам'},
      {n: (s.by_species.cat || 0), t: ' котам'},
    ].map(c => `<div class="card"><div class="n">${c.n}</div><div class="t">${c.t}</div></div>`).join('');
    bars(document.getElementById('species'), s.by_species, k => SPECIES[k] || k);
    bars(document.getElementById('sun'), s.by_sun_sign);
    bars(document.getElementById('moon'), s.by_moon_sign);
    bars(document.getElementById('days'), s.last_14_days);
    document.querySelector('#tbl tbody').innerHTML = (r.items || []).map(x => {
      const t = tok();
      const link = '/api/readings/' + x.id + (t ? '?token=' + t : '');
      return `<tr><td>${x.created_at.replace('T', ' ')}</td>
       <td>${SPECIES[x.species] || x.species}</td>
       <td>${x.sun_sign}</td><td>${x.moon_sign}</td><td>${x.source}</td>
       <td>${x.content_version || '—'}</td>
       <td><a href="${link}" target="_blank">json</a></td></tr>`;
    }).join('')
      || '<tr><td colspan="7" class="sub">пока нет расчётов</td></tr>';
  } catch (e) {
    document.getElementById('err').textContent = e.message;
  }
}
load();
