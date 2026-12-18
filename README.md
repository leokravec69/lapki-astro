# Хвостатый лунный гороскоп (pet-astro) — сайт для питомцев

Веб-приложение: пользователь вводит **имя, вид и дату рождения** питомца — получает
персональный гороскоп: натальную карту по 5 планетам, прогноз года **по Луне**,
транзиты 2027 по месяцам и развлекательный блок (счастливые атрибуты, совместимость,
настроение дня). Один клик — скачивание PDF.

Развлекательный проект. Не является ветеринарной рекомендацией.

---

## 1. Как это работает (архитектура)

```
Браузер (index.html — единственная страница, vanilla JS)
   │  POST /api/horoscope {pet_name, species, birth_date}
   ▼
FastAPI (api/main.py)
   │  время всегда 12:00, место всегда Москва (в коде, не у пользователя)
   ▼
api/calculator.py ──► Astronomy Engine (MIT)
   │                  натальная карта: Солнце, Луна, Меркурий, Венера, Марс
   │                  + аспекты между ними (5×5, фильтр по орбису)
   │                  + SVG-карта (active_points = только 5 планет)
   ▼
api/interpreter.py ──► тексты из api/data/*.json
   │    planets.json        — текст «планета × знак × вид» (dog/cat/other)
   │    aspects.json        — модификаторы аспектов (tense/flowing/neutral)
   │    forecast_2027.json  — прогноз года ПО ЛУННОМУ знаку (12 текстов)
   │    fun.json            — развлечения по лунному знаку (12 наборов)
   ▼
api/transits.py ──► реальные транзиты 2027 (Jupiter/Saturn/Uranus/Neptune/Pluto)
   │               дома по Whole Sign от солнечного знака
   ▼
api/storage.py ──► SQLite (data/readings.db): каждый расчёт пишется в историю
   │
   ▼
api/pdf_export.py ──► ReportLab + cairosvg → PDF (6 страниц)
```

Ключевые решения:
- **Время рождения не спрашиваем**: расчёт всегда на 12:00. Асцендент и дома
  без времени ненадёжны, поэтому их нет вообще — только 5 планет.
- **Место рождения не спрашиваем**: геокодинг фиксирован на «Москва, Россия».
  Если Nominatim недоступен (нет интернета) — fallback на зашитые координаты
  Москвы прямо в `main.py`. Приложение полностью работает офлайн.
- **Прогноз года строится по Луне** (эмоции, быт, рутина), а не по Солнцу.
- **Индекс настроения дня** детерминирован: md5(birth_date + сегодня) — у одного
  питомца в конкретный день число стабильное, между днями меняется.
- SVG карты содержит CSS-переменные `var(--...)`. Браузер их понимает, cairosvg —
  нет (рендерил всё чёрным). Перед рендером PDF SVG прогоняется через
  `resolve_css_vars()` (api/calculator.py), которая подставляет hex-значения.

## 2. Состав проекта

```
pet-astro/
├── index.html              # фронтенд: форма (имя/вид/дата) + рендер результата
├── requirements.txt        # Python-зависимости (точные версии)
├── Dockerfile              # образ: python:3.12-slim + libcairo2
├── docker-compose.yml      # развёртывание одной командой (+ volume для БД)
├── api/
│   ├── main.py             # FastAPI: /, /api/horoscope, /api/pdf,
│   │                       #         /api/stats, /api/readings, /admin, /api/health
│   ├── calculator.py       # карта, аспекты, SVG, resolve_css_vars
│   ├── interpreter.py      # сборка текстов + развлечения + индекс дня
│   ├── transits.py         # транзиты 2027 (темы года + 12 месяцев)
│   ├── geocoder.py         # Nominatim + timezonefinder (кэш в памяти)
│   ├── storage.py          # SQLite-история расчётов + статистика
│   ├── pdf_export.py       # PDF: обложка-баннер, карта, планеты, развлечения
│   └── data/               # 4 JSON-базы текстов (см. выше)
└── tests/
    ├── test_calculator.py  # 11 тестов (эталоны знаков, аспекты, SVG, CSS-vars)
    └── test_storage.py     # 9 тестов хранилища (на временной БД, вкл. JSON и миграцию)
```

## 3. Требования

- Python **3.10+** (разработано на 3.12) или Docker
- Интернет НЕ обязателен: геокодинг при отсутствии сети уходит в fallback.
  Нужен только для геокодинга не-Москвы, если вернёте поле места.
- Диск: ~15–25 МБ (зависимости) + место под БД истории
  (~50 КБ на 1000 расчётов)
- RAM: ~150–200 МБ на процесс

Переменные окружения:

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `PET_ASTRO_ADMIN_TOKEN` | не задана (админка отключена, 503) | токен доступа к `/admin`, `/api/stats`, `/api/readings` |
| `PET_ASTRO_DB_PATH` | `<проект>/data/readings.db` | путь к SQLite-БД истории |

## 4. Развёртывание

### Вариант А — Docker (рекомендуется)

```bash
cd pet-astro
PET_ASTRO_ADMIN_TOKEN=ваш-токен docker compose up -d --build
# проверить:
curl http://localhost:8000/api/health        # {"status":"ok"}
# открыть: http://<IP сервера>:8000
# статистика: http://<IP сервера>:8000/admin (ввести токен)
```

В docker-compose токен подхватывается из переменной окружения; volume `./data`
сохраняет БД истории при пересоздании контейнера.

Останов: `docker compose down`. Логи: `docker compose logs -f`.
Обновление: заменить файлы проекта → `docker compose up -d --build`.

### Вариант Б — без Docker (venv + systemd)

```bash
cd /opt && cp -r pet-astro /opt/pet-astro
cd /opt/pet-astro
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# тест перед запуском
.venv/bin/python -m pytest tests/ -q     # должно быть: 32 passed
```

Юнит `/etc/systemd/system/pet-astro.service`:

```ini
[Unit]
Description=Pet Astro horoscope service
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/pet-astro
ExecStart=/opt/pet-astro/.venv/bin/python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3
# токен админа (замените!) и путь к БД истории
Environment=PET_ASTRO_ADMIN_TOKEN=<длинный-случайный-токен>
Environment=PET_ASTRO_DB_PATH=/opt/pet-astro/data/readings.db

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now pet-astro
systemctl status pet-astro
```

### Обратный прокси (nginx, опционально)

```nginx
server {
    listen 80;
    server_name astro.example.com;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

TLS добавляется обычным certbot'ом (`certbot --nginx`).

## 5. API

| Метод | Путь | Вход | Выход |
|---|---|---|---|
| GET | `/` | — | index.html |
| POST | `/api/horoscope` | `{"pet_name":"Бобик","species":"dog","birth_date":"2025-02-22"}` | полный JSON гороскопа |
| POST | `/api/pdf` | то же | PDF-файл (attachment) |
| GET | `/api/health` | — | `{"status":"ok"}` |
| GET | `/admin` | — | страница статистики для админа |
| GET | `/api/stats` | `?token=...` | сводная статистика (см. ниже) |
| GET | `/api/readings` | `?token=...&limit=50` | последние расчёты, новые сверху (сводка) |
| GET | `/api/readings/{id}` | `?token=...` | один расчёт: сводка + полный JSON гороскопа |

`species`: `dog` | `cat` | `other`. Валидация: имя непустое, дата 1900–2100.

Админ-эндпоинты защищены токеном из `PET_ASTRO_ADMIN_TOKEN` (передаётся
через `?token=...` или заголовок `X-Admin-Token`). Если переменная не задана —
эндпоинты отключены (503).

### Статистика (хранилище)

Каждый вызов `/api/horoscope` и `/api/pdf` записывает в SQLite
(`data/readings.db`, таблица `readings`) **обезличенный слепок**: время (UTC),
вид, знаки Солнца и Луны, источник, версию контента и JSON с текстами/знаками
(поле `horoscope_json`).

**Не сохраняются:** кличка, дата рождения, место, координаты, IP, `chart_svg`,
точные градусы/орбы и `mood_today` (производная от даты). Кличка внутри
текстов заменяется на `[имя]`, дата — на `[дата]`. Старые БД с полями
`pet_name`/`birth_date` мигрируются: PII и старые тексты удаляются, остаётся
только сводка. Это сделано в `api/privacy.py`. Просмотр старого гороскопа целиком: `GET /api/readings/{id}`
возвращает объект, где сохранённый гороскоп лежит в поле `horoscope`.
Сбой записи не ломает основной ответ гороскопа. БД, созданные до появления
колонки `horoscope_json`, мигрируются автоматически при старте (`ALTER TABLE`).

`GET /api/stats` возвращает:

```jsonc
{
  "total": 3,                     // всего расчётов
  "today": 3,                     // сегодня (UTC)
  "by_species": {"dog": 2, "cat": 1},
  "by_sun_sign": {"Рыбы": 1, "Рак": 1, "Козерог": 1},
  "by_moon_sign": {"Стрелец": 1, "Овен": 1, "Дева": 1},
  "by_source": {"horoscope": 2, "pdf": 1},
  "last_14_days": {"2026-12-17": 3}
}
```

Страница `/admin` показывает то же визуально: карточки (всего/сегодня/собаки/коты),
распределения по знакам и видам с барами, расчёты по дням за 14 дней и таблицу
последних 20 расчётов. Токен вводится на самой странице.

Резервная копия истории — обычный файл: скопируйте `data/readings.db`
(для горячего копирования: `sqlite3 data/readings.db ".backup backup.db"`).

Ответ `/api/horoscope` (основные поля):

```jsonc
{
  "pet_name": "Тест", "species": "dog",
  "birth_date": "2025-02-22", "birth_time": "12:00",
  "birth_place": "Москва, ...",
  "chart": { "planets": { "sun": {...}, "moon": {...}, ... }, "aspects": [...] },
  "chart_svg": "<svg ...>",              // карта для вставки в HTML
  "interpretation": {
    "summary": "...",                     // Солнце + Луна
    "personality|emotions|communication|love_language|energy": { "text": "..." },
    "aspect_notes": [...],
    "forecast_2027": { "by": "Луне", "sign": "Стрелец", "text": "..." },
    "fun": {                              // развлекательный блок
      "lucky_color": "Бирюзовый", "lucky_color_hex": "#1abc9c",
      "lucky_day": "Четверг", "lucky_number": 3,
      "compatible_signs": [...], "incompatible_signs": [...],
      "treat": "...", "activity": "...", "quote": "...",
      "mood_today": { "score": 8, "word": "..." }
    },
    "chart_summary": "♓ ... · ♐ ..."
  },
  "transit_forecast": { "year": 2027, "year_themes": [...], "months": [...] }
}
```

## 6. Проверка после развёртывания

```bash
# 1. здоровье
curl -s http://localhost:8000/api/health

# 2. полный расчёт (должен вернуть JSON с 5 планетами)
curl -s -X POST http://localhost:8000/api/horoscope \
  -H "Content-Type: application/json" \
  -d '{"pet_name":"Тест","species":"dog","birth_date":"2025-02-22"}' \
  | python3 -c "import json,sys; d=json.load(sys.stdin); \
print(len(d['chart']['planets']), 'планет; луна:', d['chart']['planets']['moon']['sign'])"
# ожидается: "5 планет; луна: Стрелец"

# 3. PDF (6 страниц, ~260 КБ)
curl -s -X POST http://localhost:8000/api/pdf \
  -H "Content-Type: application/json" \
  -d '{"pet_name":"Тест","species":"dog","birth_date":"2025-02-22"}' \
  -o test.pdf && pdfinfo test.pdf | grep Pages

# 4. статистика растёт (total >= 2: horoscope + pdf выше)
curl -s -H "X-Admin-Token: ваш-токен" http://localhost:8000/api/stats

# 5. тесты
python -m pytest tests/ -q    # 32 passed
```

## 7. Что доработать (известные ограничения)

1. **Прогноз прибит к 2027 году**. Тексты `forecast_2027.json` и `transits.py`
   описывают транзиты 2027. На 2028 нужны новые тексты и темы (медленные планеты
   считаются динамически, но тема года и тексты зашиты).
2. **История хранит полный JSON без SVG-карты** (она регенерируется из тех же
   данных, ~100 КБ на расчёт). Если нужна карта в архиве — добавить колонку
   `chart_svg` по аналогии с `horoscope_json`.
3. **Геокодинг не используется по-настоящему**: место всегда Москва. Модуль
   оставлен — если вернёте поле места в форму, он заработает как раньше
   (Nominatim + кэш; лимит ~1 запрос/сек — не для больших нагрузок).
4. **Нет rate-limit**. Токен админа закрывает статистику, но публичный расчёт
   открыт всем; для большого трафика поставить nginx с `limit_req`.
5. **Тексты planets.json**: вид `other` фолбэчится на собачьи тексты.
   Со временем дописать нейтральные формулировки.

## 8. Куда класть контент, если захотите менять

| Что поменять | Файл |
|---|---|
| Текст «планета в знаке» | `api/data/planets.json` (ключи: planet, sign, species, text) |
| Модификаторы аспектов | `api/data/aspects.json` → `modifiers` |
| Прогноз года по Луне | `api/data/forecast_2027.json` → `forecasts` |
| Развлечения (цвет/день/число/лакомство/цитата) | `api/data/fun.json` → `signs` |
| Темы года (медленные планеты) | `api/transits.py` → `year_themes` |
| Палитра/дизайн PDF | `api/pdf_export.py` → константы `C_*` |
| Палитра/дизайн сайта | `index.html` → CSS-переменные `:root` |

JSON редактируются без перезапуска (читаются при каждом запросе),
Python-файлы — с перезапуском (`docker compose restart` / `systemctl restart pet-astro`).

---

## Лицензии

- Расчётное ядро: **Astronomy Engine** — MIT (см. `THIRD_PARTY_NOTICES.md`).
- Kerykeion и Swiss Ephemeris **не используются**; AGPL-зависимостей нет.
- Шрифт Manrope — SIL Open Font License 1.1 (`assets/fonts/OFL-Manrope.txt`).
- Остальные зависимости имеют собственные лицензии (FastAPI/Pydantic — MIT, ReportLab — BSD, CairoSVG — LGPL и т. д.); проверьте notices перед публикацией.
- Сервис можно использовать в закрытом коммерческом проекте при сохранении MIT-уведомления Astronomy Engine.
- Это не юридическая консультация.

## Деплой astro.lapkidoc.ru

- nginx-конфиг: `deploy/nginx-astro.conf` (TLS, HSTS, CSP, rate-limit 10/мин, security headers).
- задать `PET_ASTRO_ADMIN_TOKEN` (см. `.env.example`); без него админка закрыта.
- `docker compose up -d --build`; nginx проксирует `127.0.0.1:8000`.
- После появления оплаты API нельзя оставлять публичным: понадобится авторизация/лимиты по тарифу.

## Новый frontend (17.12.2026)

- Страница: `index.html` + `assets/astro.css` + `assets/astro.js`; старый вариант сохранён как `index-legacy.html`.
- Бренд: **«Хвостатый лунный гороскоп»**, стиль LapkiDoc (зелёный/жёлтый, Manrope локально, без Google Fonts).
- Домен: `https://astro.lapkidoc.ru/`.
- Режим запуска: **бесплатно в тестовом режиме**; оплата/личные кабинеты пока не подключены.
- Страница использует те же API: `POST /api/horoscope`, `POST /api/pdf`.
- Статика монтируется FastAPI по `/assets`; Dockerfile копирует `assets/`.
- Проверено: форма → результат → PDF; axe 0 на 1440/390; 32/32 тестов.


## Контент 2027-v2 (17.12.2026)

- `planets.json` — 180 текстов: 60 dog + 60 cat + 60 other. Асцендент (24) вынесен в `api/data/planets-ascendant.json` как архив под будущий вариант B.
- `aspects.json` — все 30 сочетаний (10 пар × 3 качества), тексты обезличены по виду; `sun-saturn` удалён.
- `forecast_2027.json` — видовые слова убраны.
- Проверка: `python tools/validate_content.py --samples 500 --strict` → exit 0.
- 26 тестов, включая `tests/test_content.py`.


## Луна сегодня (17.12.2026)

- Страница: `GET /luna/` — серверный SEO-слой: знак Луны, фаза, освещённость, настроение дня, текущая неделя (пн–вс) и общий недельный прогноз.
- API: `GET /api/moon/today`, `GET /api/moon/calendar?days=7`, `GET /api/moon/week`.
- Контент: `api/data/moon_daily.json` (12 знаков + 8 фаз).
- `robots.txt` и `sitemap.xml` добавлены; `/admin` закрыт от индексации.
- Ссылки с lapkidoc/lapkidog/lapkicat — см. `design/CROSS-SITE-MOON-LINKS.md`.


## Деплой

- [DEPLOY.md](DEPLOY.md) — установка без Docker, nginx/TLS, systemd, проверки, откат.
- `deploy/install-app.sh`, `deploy/lapki-astro.service`, `deploy/nginx-astro.conf`, `deploy/lapki-astro.env.example`.
- В релизном пакете: `DEPLOY.md`, `deploy/install-app.sh`, `deploy/nginx-astro.conf`.

---

**Публикация:** https://astro.lapkidoc.ru/  
**Окружение:** /opt/lapki-astro, systemd-служба `lapki-astro`, nginx + HTTPS, SQLite в `/opt/lapki-astro/data/readings.db`.  
Инструкция: [DEPLOY.md](DEPLOY.md).
