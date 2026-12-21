const form = document.getElementById('pet-form');
    const errorBox = document.getElementById('error-box');
    const loading = document.getElementById('loading');
    const result = document.getElementById('result');
    const submitBtn = document.getElementById('submit-btn');

    const PLANET_RU = {sun:'Солнце',moon:'Луна',mercury:'Меркурий',venus:'Венера',mars:'Марс'};

    /* Дата рождения: день / месяц / год → скрытое поле birth_date (YYYY-MM-DD) */
    const DATE_MONTHS = ['Январь','Февраль','Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь'];
    const birthDateEl = document.getElementById('birth_date');
    const birthDayEl = document.getElementById('birth_day');
    const birthMonthEl = document.getElementById('birth_month');
    const birthYearEl = document.getElementById('birth_year');

    if (birthDateEl && birthDayEl && birthMonthEl && birthYearEl) {
      const today = new Date();
      const maxYear = today.getFullYear();
      const minYear = 1990;

      DATE_MONTHS.forEach((name, i) => {
        const o = document.createElement('option');
        o.value = String(i + 1).padStart(2, '0');
        o.textContent = name;
        birthMonthEl.appendChild(o);
      });
      for (let y = maxYear; y >= minYear; y--) {
        const o = document.createElement('option');
        o.value = String(y);
        o.textContent = String(y);
        birthYearEl.appendChild(o);
      }

      function syncBirthDate() {
        let value = '';
        const y = birthYearEl.value, m = birthMonthEl.value, d = birthDayEl.value;
        if (y && m && d) {
          const dt = new Date(Number(y), Number(m) - 1, Number(d));
          const valid = dt.getFullYear() === Number(y) && dt.getMonth() === Number(m) - 1 && dt.getDate() === Number(d) && dt <= today;
          if (valid) value = `${y}-${m}-${d}`;
        }
        birthDateEl.value = value;
      }

      function refreshDays() {
        const y = birthYearEl.value ? Number(birthYearEl.value) : null;
        const m = birthMonthEl.value ? Number(birthMonthEl.value) : null;
        let maxDay = m ? new Date(y || 2000, m, 0).getDate() : 31;
        if (y === maxYear && m) {
          if (m > today.getMonth() + 1) maxDay = 0;
          else if (m === today.getMonth() + 1) maxDay = Math.min(maxDay, today.getDate());
        }
        const prev = birthDayEl.value;
        while (birthDayEl.options.length > 1) birthDayEl.remove(1);
        for (let d = 1; d <= maxDay; d++) {
          const o = document.createElement('option');
          o.value = String(d).padStart(2, '0');
          o.textContent = String(d);
          birthDayEl.appendChild(o);
        }
        birthDayEl.value = (prev && Number(prev) <= maxDay) ? prev : '';
        syncBirthDate();
      }

      birthMonthEl.addEventListener('change', refreshDays);
      birthYearEl.addEventListener('change', refreshDays);
      birthDayEl.addEventListener('change', syncBirthDate);
      refreshDays();
    }

    function showError(msg) {
      errorBox.textContent = msg; errorBox.style.display = 'block';
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
    function hideError() { errorBox.style.display = 'none'; }
    function hideAll() { hideError(); loading.style.display = 'none'; result.classList.remove('show'); result.innerHTML = ''; }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      hideAll();
      const payload = {
        pet_name: document.getElementById('pet_name').value,
        species: document.getElementById('species').value,
        birth_date: document.getElementById('birth_date').value,
      };
      if (!payload.pet_name.trim()) { showError('Введите имя питомца'); return; }
      if (!payload.birth_date) { showError('Выберите дату рождения'); return; }
      loading.style.display = 'block';
      submitBtn.disabled = true;
      try {
        const resp = await fetch('/api/horoscope', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify(payload),
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || 'HTTP ' + resp.status);
        renderResult(data);
      } catch (err) {
        showError('Не удалось построить гороскоп: ' + err.message);
      } finally {
        loading.style.display = 'none';
        submitBtn.disabled = false;
      }
    });

    function escapeHtml(s) {
      if (s === null || s === undefined) return '';
      return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    function renderResult(d) {
      const interp = d.interpretation;
      const transit = d.transit_forecast;
      const fun = interp.fun || {};
      let html = '';

      // шапка результата
      html += `<div class="res-head">
        <div class="pet-name">${escapeHtml(d.pet_name)}</div>
        <div style="font-size:0.85rem;opacity:0.8;">${escapeHtml(d.birth_place)} · ${d.birth_date} · 12:00 мск</div>
        <p class="summary">${escapeHtml(interp.summary)}</p>
        <div class="chart-strip">${interp.chart_summary}</div>
        ${interp.emotions ? `<div class="moon-tag">☽ Лунный знак: ${interp.emotions.sign_glyph} ${escapeHtml(interp.emotions.sign)} — прогноз по нему</div>` : ''}
      </div>`;

      html += `<button class="pdf-btn" id="pdf-btn">⬇ Скачать PDF-гороскоп</button>`;

      // SVG карта
      if (d.chart_svg) {
        html += `<h2 class="section"><span class="ico">⊙</span>Натальная карта</h2>
          <div class="chart-svg-wrap">${d.chart_svg}</div>`;
      }

      // 5 планет (Луну выделяем)
      html += `<h2 class="section"><span class="ico">★</span>Характер и темперамент</h2>`;
      const order = ['personality','emotions','communication','love_language','energy'];
      for (const key of order) {
        const b = interp[key];
        if (!b) continue;
        const cls = key === 'emotions' ? 'body-card moon-card' : 'body-card';
        html += `<div class="${cls}">
          <div class="lab"><span class="glyph">${b.sign_glyph}</span>${escapeHtml(b.label)} — ${escapeHtml(b.sign)}<span class="deg">${b.degree !== null && b.degree !== undefined ? b.degree.toFixed(2) + '°' : ''}</span></div>
          <div class="txt">${escapeHtml(b.text)}</div>
        </div>`;
      }

      // аспекты
      if (interp.aspect_notes && interp.aspect_notes.length) {
        html += `<h2 class="section"><span class="ico">∆</span>Связи между планетами</h2>`;
        for (const a of interp.aspect_notes) {
          const cls = a.quality === 'tense' ? 'tense' : (a.quality === 'flowing' ? 'flow' : 'neutral');
          const pa = PLANET_RU[a.planet_a] || a.planet_a;
          const pb = PLANET_RU[a.planet_b] || a.planet_b;
          html += `<div class="aspect-note ${cls}">
            <div class="ahead">${a.aspect_glyph} ${escapeHtml(a.aspect_type)}: ${escapeHtml(pa)} — ${escapeHtml(pb)} <span class="orb">(${a.quality_name}, орб ${a.orb}°)</span></div>
            <div>${escapeHtml(a.note)}</div>
          </div>`;
        }
      }

      // прогноз по Луне
      const f = interp.forecast_2027;
      html += `<h2 class="section"><span class="ico">☽</span>Прогноз на ${f.year} год (по Луне)</h2>
        <div class="forecast-box">
          <div class="ftitle">☽ ${f.sign_glyph} ${escapeHtml(f.sign)} — ${escapeHtml(d.pet_name)} в ${f.year} году</div>
          <div class="ftext">${escapeHtml(f.text)}</div>
        </div>`;

      // развлекательный блок
      if (fun && fun.quote) {
        html += `<h2 class="section"><span class="ico">✦</span>Развлекательная астрология</h2>`;
        html += `<div class="fun-quote">«${escapeHtml(fun.quote)}»</div>`;
        const mood = fun.mood_today || {};
        const moodPct = (mood.score || 0) * 10;
        html += `<div class="fun-grid">
          <div class="fun-item"><div class="fl">Счастливый цвет</div><div class="fv"><span class="swatch" style="background:${fun.lucky_color_hex||'#888'}"></span>${escapeHtml(fun.lucky_color||'—')}</div></div>
          <div class="fun-item"><div class="fl">Счастливый день</div><div class="fv">${escapeHtml(fun.lucky_day||'—')}</div></div>
          <div class="fun-item"><div class="fl">Счастливое число</div><div class="fv">${escapeHtml(String(fun.lucky_number||'—'))}</div></div>
          <div class="fun-item"><div class="fl">Настроение сегодня</div><div class="fv">${mood.score||'—'}/10</div>
            <div class="mood-bar"><div class="fill" style="width:${moodPct}%"></div></div>
            <div style="font-size:0.78rem;color:var(--c-muted);margin-top:4px">${escapeHtml(mood.word||'')}</div></div>
        </div>`;
        html += `<div style="margin-bottom:16px">
          <div class="fl" style="font-size:0.78rem;text-transform:uppercase;letter-spacing:1px;color:var(--c-gold-dark);font-weight:600;margin-bottom:4px">Любимое лакомство</div>
          <div style="font-size:0.95rem">${escapeHtml(fun.treat||'—')}</div>
        </div>`;
        html += `<div style="margin-bottom:16px">
          <div class="fl" style="font-size:0.78rem;text-transform:uppercase;letter-spacing:1px;color:var(--c-gold-dark);font-weight:600;margin-bottom:4px">Идеальное занятие</div>
          <div style="font-size:0.95rem">${escapeHtml(fun.activity||'—')}</div>
        </div>`;
        // совместимость
        const friends = (fun.compatible_signs||[]).join(' + ') || '—';
        const foes = (fun.incompatible_signs||[]).join(' + ') || '—';
        html += `<div class="compat">
          <div class="col friends"><div class="cl">✓ Дружит с</div><div class="cv">${escapeHtml(friends)}</div></div>
          <div class="col foes"><div class="cl">✗ «Сложные»</div><div class="cv">${escapeHtml(foes)}</div></div>
        </div>`;
      }

      // транзиты
      if (transit && transit.months) {
        html += `<h2 class="section"><span class="ico">♃</span>Реальные транзиты ${transit.year}</h2>`;
        if (transit.year_themes && transit.year_themes.length) {
          html += `<div class="transit-themes"><div class="tt-title">Ключевые темы года</div>`;
          for (const yt of transit.year_themes) {
            html += `<div class="tt-item"><span class="tt-glyph">${yt.glyph}</span><b>${escapeHtml(yt.planet)}</b>: ${escapeHtml(yt.movement)}<div class="tt-theme">${escapeHtml(yt.theme)}</div></div>`;
          }
          html += `</div>`;
        }
        html += `<div class="months-grid">`;
        for (const m of transit.months) {
          html += `<div class="month-card"><div class="month-name">${escapeHtml(m.month_name)}</div><div class="month-text">${escapeHtml(m.text)}</div></div>`;
        }
        html += `</div>`;
        if (transit.note) html += `<div class="transit-note">${escapeHtml(transit.note)}</div>`;
      }

      html += `<button class="retry-btn" onclick="document.getElementById('pet-form').scrollIntoView({behavior:'smooth'});document.getElementById('pet_name').focus();">Построить другой гороскоп</button>`;

      result.innerHTML = html;
      result.classList.add('show');
      result.scrollIntoView({ behavior: 'smooth', block: 'start' });

      const pdfBtn = document.getElementById('pdf-btn');
      if (pdfBtn) pdfBtn.addEventListener('click', () => downloadPdf());
    }

    async function downloadPdf() {
      const data = {
        pet_name: document.getElementById('pet_name').value,
        species: document.getElementById('species').value,
        birth_date: document.getElementById('birth_date').value,
      };
      const btn = document.getElementById('pdf-btn');
      const orig = btn.textContent;
      btn.disabled = true; btn.textContent = 'Генерируем PDF…';
      try {
        const resp = await fetch('/api/pdf', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify(data),
        });
        if (!resp.ok) {
          const j = await resp.json().catch(() => ({}));
          throw new Error(j.detail || 'HTTP ' + resp.status);
        }
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url; a.download = (data.pet_name || 'pet') + '_horoscope.pdf';
        document.body.appendChild(a); a.click(); a.remove();
        URL.revokeObjectURL(url);
      } catch (e) {
        alert('Не удалось создать PDF: ' + e.message);
      } finally {
        btn.disabled = false; btn.textContent = orig;
      }
    }

/* Prefill from a safe query (name/species only; birth date is never accepted via URL). */
(() => {
  try {
    const q = new URLSearchParams(location.search);
    const name = q.get('name');
    const species = q.get('species');
    const nameEl = document.getElementById('pet_name');
    const speciesEl = document.getElementById('species');
    if (name && nameEl && !nameEl.value) nameEl.value = name.slice(0, 40);
    if (species && speciesEl && [...speciesEl.options].some(o => o.value === species)) speciesEl.value = species;
  } catch {}
})();
