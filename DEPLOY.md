# Деплой astro.lapkidoc.ru без Docker

**Сайт:** `https://astro.lapkidoc.ru/` — новый отдельный сайт «Хвостатый лунный гороскоп».  
**Сервис:** `pet-astro` (FastAPI + Astronomy Engine MIT).  
**Сервер:** Ubuntu 24.04 / nginx 1.24 / Python 3.12 (проверить на месте).  
**Docker не требуется.** На сервере — venv + systemd + nginx.

## 1. Что умеет сайт

- **`/`** — персональный расчёт: кличка, вид (собака/кошка/другой), дата рождения.
  - 5 планет, аспекты, SVG-карта;
  - прогноз на 2027 по лунному знаку;
  - транзиты 2027;
  - развлекательный блок;
  - PDF на 6 страниц.
- **`/luna/`** — общий слой для всех:
  - Луна сегодня на 12:00 мск;
  - фаза и освещённость;
  - общий прогноз на текущую неделю (пн–вс);
  - лунный календарь на текущую неделю.
- **`/api/horoscope`, `/api/pdf`** — персональный расчёт.
- **`/api/moon/today`, `/api/moon/calendar?days=7`, `/api/moon/week`** — лунные данные.
- **`/admin`** — просмотр обезличенных текстов и статистики; нужен `PET_ASTRO_ADMIN_TOKEN`.
- **`robots.txt`, `sitemap.xml`** — SEO.
- **Бесплатно** в тестовом режиме. Платный контур пока не подключён.

## 2. Что входит в релиз

```
api/                    FastAPI, расчёт, интерпретация, PDF, SQLite, moon
api/data/               planets, aspects, forecast_2027, fun, moon_daily
assets/                 CSS/JS/шрифты Manrope, favicon, admin.css/js
index.html              главная (персональный гороскоп)
requirements.txt        Python-зависимости
tools/validate_content.py
tests/                  32 теста
deploy/                 nginx, systemd, env, install, backup
README.md
THIRD_PARTY_NOTICES.md
DEPLOY.md
```

Не входит и не должно быть на сервере: `data/readings.db`, `.venv`, `.env`, локальные бэкапы.

## 3. Требования

- Ubuntu 24.04 (или другой Linux с Python 3.10+).
- root/sudo.
- nginx.
- `python3-venv`, `python3-pip`, `libcairo2`, `sqlite3`.
- DNS A/AAAA для `astro.lapkidoc.ru`.
- Свободный localhost-порт `8000`.

Проверка:

```bash
python3 --version
python3 -m venv --help >/dev/null && echo venv-ok
nginx -v
systemctl --version | head -1
ss -ltnp | grep ':8000 ' || echo port-8000-free
```

## 4. Быстрый путь

Из каталога распакованного релиза:

```bash
sudo bash deploy/install-app.sh
```

Скрипт создаёт пользователя `lapki`, `/opt/lapki-astro`, venv, зависимости, `/etc/lapki-astro.env` (генерирует токен, если файла нет), systemd-службу и запускает её.

**Скрипт не настраивает nginx, DNS и TLS.** Это ниже.

## 5. Ручной путь (если не хотим скрипт)

```bash
sudo useradd --system --create-home --home-dir /opt/lapki-astro --shell /usr/sbin/nologin lapki
sudo install -d -o lapki -g lapki -m 750 /opt/lapki-astro /opt/lapki-astro/data
sudo cp -a api assets tools tests deploy README.md THIRD_PARTY_NOTICES.md requirements.txt index.html /opt/lapki-astro/
sudo chown -R lapki:lapki /opt/lapki-astro
sudo -u lapki python3 -m venv /opt/lapki-astro/venv
sudo -u lapki /opt/lapki-astro/venv/bin/pip install --upgrade pip
sudo -u lapki /opt/lapki-astro/venv/bin/pip install -r /opt/lapki-astro/requirements.txt
```

`/etc/lapki-astro.env`:

```dotenv
PET_ASTRO_ADMIN_TOKEN=<длинный случайный токен>
PET_ASTRO_DB_PATH=/opt/lapki-astro/data/readings.db
PYTHONUNBUFFERED=1
PYTHONDONTWRITEBYTECODE=1
```

Права `600`, владелец root.

```bash
sudo install -m 644 deploy/lapki-astro.service /etc/systemd/system/lapki-astro.service
sudo systemctl daemon-reload
sudo systemctl enable --now lapki-astro
curl -sS http://127.0.0.1:8000/api/health
```

## 6. DNS, nginx и TLS

1. Добавить A/AAAA `astro.lapkidoc.ru` → IP сервера. Дождаться обновления TTL.

2. Установить временный HTTP-конфиг:

```bash
sudo cp deploy/nginx-astro-http.conf /etc/nginx/sites-available/astro.lapkidoc.ru
sudo ln -sf /etc/nginx/sites-available/astro.lapkidoc.ru /etc/nginx/sites-enabled/astro.lapkidoc.ru
sudo nginx -t && sudo systemctl reload nginx
```

3. Выпустить сертификат:

```bash
sudo certbot certonly --webroot -w /var/www/html -d astro.lapkidoc.ru
```

(Если используется `certbot --nginx` — порядок может отличаться; главное, чтобы к моменту финального конфига сертификат уже существовал.)

4. Заменить конфиг на боевой:

```bash
sudo cp deploy/nginx-astro.conf /etc/nginx/sites-available/astro.lapkidoc.ru
sudo nginx -t && sudo systemctl reload nginx
```

В боевом конфиге:

- редирект 80 → 443;
- HSTS, CSP, X-Frame-Options, Referrer-Policy, Permissions-Policy;
- rate-limit `/api/`: 10 запросов/мин на IP, burst 5, ответ 429;
- `limit_req_zone` должен быть в http-контексте; если nginx ругается — вынести зону в `/etc/nginx/conf.d/astro-limits.conf`;
- порт 8000 наружу не открывать.

## 7. Проверка после деплоя

```bash
curl -sSI https://astro.lapkidoc.ru/ | grep -iE 'HTTP/|content-security|strict-transport|x-frame'
curl -sS https://astro.lapkidoc.ru/api/health
curl -sS https://astro.lapkidoc.ru/api/moon/week | head -c 300
curl -sS -o /dev/null -w '%{http_code}\n' https://astro.lapkidoc.ru/api/stats   # 503 без токена
```

Открыть в браузере:

- `https://astro.lapkidoc.ru/` — форма, расчёт, результат, PDF.
- `https://astro.lapkidoc.ru/luna/` — Луна сегодня, текущая неделя, общий прогноз.
- `https://astro.lapkidoc.ru/admin` — с токеном.
- Проверить 390 и 1440, axe/консоль.
- Проверить 429: больше 5 быстрых запросов к `/api/horoscope`.
- Проверить рестарт: `sudo systemctl restart lapki-astro`.

На сервере:

```bash
sudo systemctl status lapki-astro --no-pager
sudo journalctl -u lapki-astro -n 100 --no-pager
cd /opt/lapki-astro && sudo -u lapki ./venv/bin/python -m pytest tests/ -q
sudo -u lapki ./venv/bin/python tools/validate_content.py --samples 500 --strict
```

## 8. Обновление и откат

Перед обновлением:

```bash
sudo systemctl stop lapki-astro
sudo -u lapki bash /opt/lapki-astro/deploy/backup.sh
```

Скопировать новый код (api/assets/index.html/requirements.txt/deploy) поверх `/opt/lapki-astro`, не затирая `data/` и `.env`; выполнить `pip install -r`; `systemctl start lapki-astro`.

Откат: вернуть предыдущую копию кода, восстановить SQLite из бэкапа, перезапустить службу. Хранить хотя бы 2 последних бэкапа.

Бэкап вручную:

```bash
sudo apt install -y sqlite3
sudo -u lapki bash /opt/lapki-astro/deploy/backup.sh
```

## 9. Контент и версии

- `api/data/planets.json` — 180 текстов (dog/cat/other).
- `api/data/aspects.json` — 30 сочетаний (10 пар × 3 качества).
- `api/data/planets-ascendant.json` — архив 24 текстов асцендента под будущий вариант B.
- `api/data/forecast_2027.json` — 12 знаков.
- `api/data/fun.json` — 12 знаков.
- `api/data/moon_daily.json` — 12 знаков + 8 фаз + нейтральные daily-поля.
- Текущая версия контента: **`2027-v2`** (см. `api/privacy.py`).
- После правок: `python tools/validate_content.py --samples 500 --strict`; поднять версию; перезапустить.

## 10. Админка и обезличенные данные

Каждый расчёт сохраняется в SQLite **без клички, даты рождения, места, IP, SVG, градусов/орбов**. Хранятся вид, знаки, тексты, версия контента. Подробнее — `README.md` и `design/CONTENT-QUALITY-STORAGE.md`.

Без `PET_ASTRO_ADMIN_TOKEN` (или с `change-me`) `/admin`, `/api/stats`, `/api/readings` отдают 503. Не публиковать токен.

## 11. Бесплатно → платно

Сейчас API публичный, потому что тест бесплатный. Перед платным запуском:

- закрыть `/api/horoscope` и `/api/pdf` авторизацией/тарифом;
- не оставлять бесплатный полный PDF;
- добавить оферту, возвраты, чеки, платёжного провайдера;
- решить: бесплатный короткий результат / платный полный.

Без этого платный тариф включать нельзя.

## 12. Ограничения

- Время рождения фиксировано 12:00, место — Москва; асцендент и дома не считаются.
- 5 планет; 2027 год.
- «Другой питомец» поддержан текстами и нейтральными daily-полями; вычитка продолжается.
- Нет оплаты, аккаунтов, email-уведомлений, share-карточек.
- Нет автоматической очистки БД; решить срок хранения.
- `nginx -t` и `systemctl` на локальной машине не проверялись; проверять на сервере.

## 13. Ссылки с трёх сайтов

Готовые сниппеты: `deploy/CROSS-SITE-LINKS.md`. (в рабочем репозитории — `design/CROSS-SITE-MOON-LINKS.md`).

- `lapkidoc.ru/lapkidog.ru/lapkicat.ru` → `https://astro.lapkidoc.ru/` и `https://astro.lapkidoc.ru/luna/`.
- Не дублировать сервис на трёх доменах.
- Не передавать кличку/дату в URL.
