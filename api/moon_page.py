"""moon_page.py — серверная SEO-страница «Луна сегодня»."""
from __future__ import annotations

from datetime import date
from html import escape

MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня",
          "июля", "августа", "сентября", "октября", "ноября", "декабря"]
WEEKDAYS = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]

FEEDBACK = r'''<!-- lapki-feedback:start -->
<div class="lp-fb-spacer" aria-hidden="true"></div>
<details class="lp-fb" id="lapki-feedback">
  <summary class="lp-fb__btn" aria-controls="lapki-fb-panel" aria-expanded="false">Обратная связь</summary>
  <div class="lp-fb__panel" id="lapki-fb-panel" role="dialog" aria-label="Связаться с разработчиками">
    <p class="lp-fb__title">Связаться с разработчиками</p>
    <a class="lp-fb__link" href="https://t.me/kravetstv" target="_blank" rel="noopener"><span>Telegram</span><span class="lp-fb__handle">@kravetstv</span></a>
    <a class="lp-fb__link lp-fb__link--tel" href="tel:+79180330051">MAX: +7 918 033-00-51</a>
  </div>
</details>
<style>.lp-fb{--lp-bg:#103b2c;--lp-fg:#fffdf7;--lp-hover:#17543a;--lp-panel:#fffdf7;--lp-ink:#163b2b;--lp-muted:#4b6255;--lp-line:#dedfd1;--lp-accent:#f3bd35;--lp-on-accent:#103b2c;--lp-radius:18px;--lp-shadow:0 16px 40px rgba(16,59,44,.24);--lp-font:"Manrope",system-ui,-apple-system,"Segoe UI",sans-serif;--lp-cookie-offset:0px;position:fixed;right:max(16px,env(safe-area-inset-right));bottom:calc(max(16px,env(safe-area-inset-bottom)) + var(--lp-cookie-offset));z-index:10001;font-family:var(--lp-font);font-size:14px;line-height:1.2;text-align:left}
.lp-fb[data-offset="nav"]{bottom:calc(78px + env(safe-area-inset-bottom) + var(--lp-cookie-offset))}
.lp-fb-spacer{height:76px;pointer-events:none}
.lp-fb .lp-fb__btn{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:var(--lp-radius);border:1px solid var(--lp-line);background:var(--lp-bg);color:var(--lp-fg);font:inherit;font-weight:700;box-shadow:var(--lp-shadow);-webkit-tap-highlight-color:transparent;user-select:none}
.lp-fb .lp-fb__btn::-webkit-details-marker{display:none}
.lp-fb .lp-fb__btn::before{content:"\2709";font-size:15px;line-height:1}
.lp-fb .lp-fb__btn:hover{background:var(--lp-hover)}
.lp-fb .lp-fb__btn:focus-visible,.lp-fb .lp-fb__link:focus-visible{outline:3px solid var(--lp-accent);outline-offset:2px}
.lp-fb[open] .lp-fb__btn{background:var(--lp-hover)}
.lp-fb .lp-fb__panel{position:absolute;right:0;bottom:calc(100% + 10px);width:min(280px,calc(100vw - 32px));box-sizing:border-box;display:grid;gap:8px;padding:14px;border-radius:var(--lp-radius);background:var(--lp-panel);border:1px solid var(--lp-line);box-shadow:var(--lp-shadow);color:var(--lp-ink)}
.lp-fb .lp-fb__title{margin:0 0 2px;font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--lp-muted)}
.lp-fb .lp-fb__link{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:4px 8px;min-height:44px;padding:0 14px;border-radius:var(--lp-radius);background:var(--lp-bg);color:var(--lp-fg);text-decoration:none;font-weight:700;text-align:center}
.lp-fb .lp-fb__link:hover{background:var(--lp-hover)}
.lp-fb .lp-fb__link + .lp-fb__link{background:var(--lp-accent);color:var(--lp-on-accent)}
.lp-fb .lp-fb__link + .lp-fb__link:hover{filter:brightness(.92)}
.lp-fb .lp-fb__handle{font-weight:400;opacity:.82;font-size:13px}
@media (prefers-reduced-motion:no-preference){.lp-fb .lp-fb__panel{animation:lp-fb-in .16s ease-out}}
@keyframes lp-fb-in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
@media print{.lp-fb,.lp-fb-spacer{display:none}}
</style>
<script src="/assets/feedback.js" defer></script>
<!-- lapki-feedback:end -->
'''


def _ru_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def _weekday(iso: str) -> str:
    return WEEKDAYS[date.fromisoformat(iso).weekday()]


def _e(value) -> str:
    return escape(str(value))


def render_luna_page(day: dict, calendar: list[dict], weekly: dict | None = None) -> str:
    phase = day["phase"]
    fun = day["fun"]
    date_label = _ru_date(day["date"])
    title = f"Луна сегодня — {day['sign_glyph']} {day['sign']}, {phase['name'].lower()} — Лапки"
    desc = (f"Луна сегодня, {date_label}: Луна в {day['sign']} ({day['element_ru']}), "
            f"{phase['name'].lower()}, освещённость {phase['illumination_pct']}%. "
            f"Короткий лунный прогноз для питомца, календарь на неделю и ссылка на личный гороскоп.")
    rows = "".join(
        f'<div class="moon-day{" is-today" if x["date"] == day["date"] else ""}" role="listitem">'
        f'<div class="moon-day__date"><b>{x["date"][8:10]}.{x["date"][5:7]}</b><span>{_weekday(x["date"])}</span></div>'
        f'<div class="moon-day__sign"><span class="moon-glyph">{_e(x["sign_glyph"])}</span>{_e(x["sign"])}</div>'
        f'<div class="moon-day__phase"><span>{_e(x["phase"]["glyph"])}</span>{_e(x["phase"]["name"])}'
        f'<small>{x["phase"]["illumination_pct"]}%</small></div>'
        f'</div>'
        for x in calendar
    )
    weekly_block = ""
    if weekly:
        weekly_block = f"""<section class="panel moon-weekly" aria-labelledby="weekly-title">
        <p class="kicker">ОБЩИЙ ПРОГНОЗ НА НЕДЕЛЮ</p>
        <h2 id="weekly-title">Неделя {_e(weekly['range'])}</h2>
        <p class="moon-weekly__text">{_e(weekly['text'])}</p>
        <p class="moon-weekly__note">Это общий лунный фон для всех. Персональный прогноз на 2027 строится по лунному знаку вашего питомца — его можно рассчитать на главной.</p>
      </section>"""
    comp = ", ".join(fun.get("compatible_signs", [])) or "—"
    incompat = ", ".join(fun.get("incompatible_signs", [])) or "—"
    html = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>{_e(title)}</title>
  <meta name="description" content="{_e(desc)}">
  <link rel="canonical" href="https://astro.lapkidoc.ru/luna/">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{_e(title)}">
  <meta property="og:description" content="{_e(desc)}">
  <meta property="og:url" content="https://astro.lapkidoc.ru/luna/">
  <meta property="og:image" content="https://lapkidoc.ru/assets/og.png">
  <meta name="theme-color" content="#103b2c">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/assets/astro.css">
  <link rel="stylesheet" href="/assets/luna.css">
  <link rel="stylesheet" href="/assets/consent.css?v=20261221">
  <script src="/assets/analytics.js?v=20261221" defer></script>
  <script src="/assets/consent.js?v=20261221" defer></script>
</head>
<body>
  <a class="skip" href="#main">К содержанию</a>
  <header class="site-head">
    <div class="site-head__in">
      <a class="brand" href="https://lapkidoc.ru/">
        <svg viewBox="0 0 44 44" aria-hidden="true" focusable="false">
          <rect width="44" height="44" rx="13" fill="#f3bd35"/>
          <g fill="#103b2c"><ellipse cx="22" cy="27" rx="10" ry="8"/><circle cx="11" cy="20" r="4"/><circle cx="18" cy="14" r="4"/><circle cx="26" cy="14" r="4"/><circle cx="33" cy="20" r="4"/></g>
        </svg>
        <span>ЛАПКИ<small>Хвостатый лунный гороскоп</small></span>
      </a>
      <nav class="site-nav" aria-label="Навигация">
        <a href="https://lapkidoc.ru/app/">Дневник</a>
        <a href="https://lapkidog.ru/">Собаки</a>
        <a href="https://lapkicat.ru/">Кошки</a>
        <a href="/luna/" aria-current="page">Луна</a>
        <a class="nav-cta" href="/">Гороскоп</a>
      </nav>
    </div>
  </header>

  <main id="main">
    <section class="moon-hero" aria-labelledby="moon-title">
      <div class="moon-hero__in">
        <div class="moon-hero__copy">
          <p class="kicker">ЛУНА СЕГОДНЯ · 12:00 МСК</p>
          <h1 id="moon-title">Луна <br>сегодня</h1>
          <p class="moon-date">{_e(date_label)} · {_e(day['sign_glyph'])} {_e(day['sign'])}</p>
          <div class="moon-badges">
            <span class="moon-badge">{_e(phase['glyph'])} {_e(phase['name'])}</span>
            <span class="moon-badge moon-badge--ghost">освещённость {phase['illumination_pct']}%</span>
          </div>
        </div>
        <div class="moon-disc" aria-hidden="true">
          <span>{_e(phase['glyph'])}</span>
          <small>{_e(day['element_ru'])} · {_e(day['quality_ru'])}</small>
        </div>
      </div>
    </section>

    <div class="wrap luna-wrap">
      <section class="panel moon-lead" aria-labelledby="lead-title">
        <p class="kicker">ЛУННЫЙ ФОН ДНЯ</p>
        <h2 id="lead-title">Луна в {_e(day['sign'])}: {_e(phase['name'])}</h2>
        <p class="moon-lead__text">{_e(day['sign_text'])}</p>
        <p class="moon-lead__phase">{_e(phase['text'])}</p>
        <div class="moon-actions">
          <a class="btn-gold" href="/">Узнать лунный знак питомца <span aria-hidden="true">→</span></a>
          <a class="btn-ghost" href="#week">Календарь на неделю</a>
        </div>
      </section>

      {weekly_block}

      <div class="moon-grid">
        <section class="panel moon-fun" aria-labelledby="fun-title">
          <h2 id="fun-title">Настроение по лунному знаку</h2>
          <p class="moon-mood">{_e(fun['mood_word'])}</p>
          <p class="moon-mood__num">Базовое настроение знака: <b>{_e(fun['mood_base'])}/10</b></p>
          <div class="moon-facts">
            <div><span>Счастливый цвет</span><b><i style="background:{_e(fun['lucky_color_hex'])}"></i>{_e(fun['lucky_color'])}</b></div>
            <div><span>Счастливый день</span><b>{_e(fun['lucky_day'])}</b></div>
            <div><span>Счастливое число</span><b>{_e(fun['lucky_number'])}</b></div>
          </div>
          <p class="moon-quote">«{_e(fun['quote'])}»</p>
        </section>
        <section class="panel moon-tips" aria-labelledby="tips-title">
          <h2 id="tips-title">Что поможет сегодня</h2>
          <dl class="moon-tips__list">
            <div><dt>Лакомство</dt><dd>{_e(day.get("general", {}).get("treat", fun["treat"]))}</dd></div>
            <div><dt>Занятие</dt><dd>{_e(day.get("general", {}).get("activity", fun["activity"]))}</dd></div>
            <div><dt>Дружит с</dt><dd>{_e(comp)}</dd></div>
            <div><dt>Сложные знаки</dt><dd>{_e(incompat)}</dd></div>
          </dl>
          <p class="moon-note">Это развлекательный слой по лунному знаку. Он не заменяет ветеринарную консультацию и не является медицинской рекомендацией.</p>
        </section>
      </div>

      <section class="panel" id="week" aria-labelledby="week-title">
        <div class="section-head">
          <div>
            <p class="kicker">ТЕКУЩАЯ НЕДЕЛЯ</p>
            <h2 id="week-title">Луна на неделю</h2>
          </div>
          <p class="section-note">Понедельник–воскресенье, каждый день — на 12:00 по Москве. Сегодняшний день подсвечен.</p>
        </div>
        <div class="moon-week" role="list">{rows}</div>
      </section>

      <section class="panel moon-about">
        <h2>Как читать лунный календарь</h2>
        <p>Луна проходит через знак примерно за два с половиной дня, а полный цикл фаз занимает около 29,5 суток. В лунном календаре мы показываем знак и фазу на 12:00 по Москве — это удобная точка отсчёта, а не точное время смены знака.</p>
        <p>Лунный знак — это про настроение, реакции и быт. Солнечный знак — про характер. В личном гороскопе питомца мы считаем оба: они дают разные стороны портрета. Нажмите «Узнать лунный знак питомца», чтобы перейти к расчёту по кличке, виду и дате рождения.</p>
      </section>
    </div>
  </main>

  <footer class="site-foot">
    <div class="site-foot__in">
      <div><strong>ЛАПКИ</strong><p>Дневник питомца, мир собак и кошки Шрёдингера. Лунный календарь — ещё один повод смотреть на питомца внимательнее.</p></div>
      <nav class="foot-links" aria-label="Сайты Лапок">
        <a href="https://lapkidoc.ru/">ЛапкиДок</a><a href="https://lapkidoc.ru/app/">Дневник</a>
        <a href="https://lapkidog.ru/">LapkiDog</a><a href="https://lapkicat.ru/">LapkiCat</a>
        <a href="/">Гороскоп</a>
        <a href="https://lapkidoc.ru/privacy.html">Политика данных</a>
      </nav>
    </div>
  </footer>
</body>
</html>"""
    return html.replace("</body>", FEEDBACK + "\n</body>", 1)
