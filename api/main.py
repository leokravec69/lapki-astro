"""main.py — FastAPI приложение: персональный гороскоп для питомца.

Эндпоинты:
  GET  /              — отдаёт index.html (фронтенд)
  POST /api/horoscope — принимает имя/вид/дату, отдаёт персональный гороскоп
  POST /api/pdf       — то же, но возвращает PDF-файл
  GET  /api/stats     — статистика расчётов (админ)
  GET  /api/readings  — последние расчёты (админ)
  GET  /admin         — страница статистики для админа
  GET  /api/health

Время и место не запрашиваются у пользователя:
  время = 12:00, место = Москва (Europe/Moscow).

Админ-эндпоинты защищены токеном из переменной окружения
PET_ASTRO_ADMIN_TOKEN (передавать ?token=... или заголовок X-Admin-Token).
Если переменная не задана — доступ открыт (dev-режим).
"""
from __future__ import annotations
import os, sys
from datetime import date
from fastapi import FastAPI, HTTPException, Query, Header
from fastapi.responses import FileResponse, Response, HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

sys.path.insert(0, os.path.dirname(__file__))
from geocoder import geocode, GeocodeError
from calculator import calculate_natal_chart, generate_chart_svg, CalculationError
from interpreter import build_interpretation, InterpreterError
from transits import calculate_transits_2027, build_transit_forecast
import storage
from privacy import anonymize_horoscope, CONTENT_VERSION
from moon import moon_day, moon_calendar as get_moon_calendar, moon_week, weekly_summary, date_in_moscow
from moon_page import render_luna_page

ADMIN_TOKEN = os.environ.get("PET_ASTRO_ADMIN_TOKEN", "").strip()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # pet-astro/
STATIC_DIR = os.path.join(BASE_DIR)

# значения по умолчанию: время 12:00, место — Москва
DEFAULT_PLACE = "Москва, Россия"
DEFAULT_TZ = "Europe/Moscow"
DEFAULT_LAT = 55.75
DEFAULT_LON = 37.61

app = FastAPI(
    title="Хвостатый лунный гороскоп — Лапки",
    description="Персональный гороскоп для питомца: 12:00, Москва, 2027 год. Бесплатно в тестовом режиме.",
    version="3.0.0",
)

# история расчётов: БД создаётся при старте, один раз
app.mount("/assets", StaticFiles(directory=os.path.join(STATIC_DIR, "assets")), name="assets")

storage.init_db()


def _check_admin(token: str | None, x_admin_token: str | None) -> None:
    """Токен админа: query ?token= или заголовок X-Admin-Token.
    PET_ASTRO_ADMIN_TOKEN не задан → доступ отключён (503).
    Пустая строка считается «токен не передан»."""
    if not ADMIN_TOKEN or ADMIN_TOKEN == "change-me":
        raise HTTPException(503, "Админ-доступ отключён: задайте PET_ASTRO_ADMIN_TOKEN")
    provided = [t for t in (token, x_admin_token) if t]
    if ADMIN_TOKEN not in provided:
        raise HTTPException(401, "Неверный токен админа")


class PetRequest(BaseModel):
    pet_name: str
    species: str = "dog"
    birth_date: str  # "YYYY-MM-DD"

    @field_validator("pet_name")
    @classmethod
    def name_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Имя питомца обязательно")
        return v.strip()

    @field_validator("birth_date")
    @classmethod
    def date_valid(cls, v):
        try:
            d = date.fromisoformat(v)
        except ValueError:
            raise ValueError("Дата должна быть в формате YYYY-MM-DD")
        if d.year < 1900 or d.year > 2100:
            raise ValueError("Год рождения должен быть между 1900 и 2100")
        return v


@app.get("/")
async def index():
    path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.exists(path):
        raise HTTPException(500, "index.html не найден")
    return FileResponse(path)


@app.get("/luna/", response_class=HTMLResponse)
async def luna_page():
    """Серверная SEO-страница «Луна сегодня» + общий прогноз на текущую неделю."""
    week = moon_week()
    return render_luna_page(moon_day(), week, weekly_summary(week))


@app.get("/api/moon/today")
async def moon_today():
    return moon_day()


@app.get("/api/moon/calendar")
async def moon_calendar(days: int = Query(7, ge=1, le=30)):
    return {"days": days, "timezone": "Europe/Moscow", "items": get_moon_calendar(days)}


@app.get("/api/moon/week")
async def moon_week_api():
    week = moon_week()
    return {"timezone": "Europe/Moscow", "items": week, "summary": weekly_summary(week)}


@app.get("/robots.txt", response_class=PlainTextResponse)
async def robots_txt():
    return "User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/\nSitemap: https://astro.lapkidoc.ru/sitemap.xml\n"


@app.get("/sitemap.xml")
async def sitemap_xml():
    today = date_in_moscow().isoformat()
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f'<url><loc>https://astro.lapkidoc.ru/</loc><lastmod>{today}</lastmod></url>'
        f'<url><loc>https://astro.lapkidoc.ru/luna/</loc><lastmod>{today}</lastmod></url>'
        '</urlset>'
    )
    return Response(content=xml, media_type="application/xml")


def _compute_horoscope(req: PetRequest) -> dict:
    """Общая логика: карта (12:00, Москва) → интерпретация → SVG → транзиты."""
    # геокодинг места (кэшируется; Москва — почти всегда из кэша)
    try:
        geo = geocode(DEFAULT_PLACE)
    except GeocodeError as e:
        # fallback на жёстко заданные координаты Москвы
        geo = {"display_name": DEFAULT_PLACE, "lat": DEFAULT_LAT, "lon": DEFAULT_LON, "tz_str": DEFAULT_TZ}

    y, mo, d = map(int, req.birth_date.split("-"))

    try:
        chart = calculate_natal_chart(
            year=y, month=mo, day=d,
            lat=geo["lat"], lon=geo["lon"], tz_str=geo["tz_str"],
        )
    except CalculationError as e:
        raise HTTPException(500, f"Ошибка расчёта карты: {e}")

    try:
        interpretation = build_interpretation(chart, req.pet_name, req.species, req.birth_date)
    except InterpreterError as e:
        raise HTTPException(500, f"Ошибка интерпретации: {e}")

    svg = None
    try:
        svg = generate_chart_svg(
            pet_name=req.pet_name,
            year=y, month=mo, day=d,
            lat=geo["lat"], lon=geo["lon"], tz_str=geo["tz_str"],
        )
    except Exception:
        svg = None

    transit_forecast = None
    try:
        transits_raw = calculate_transits_2027(chart, geo["lat"], geo["lon"], geo["tz_str"])
        transit_forecast = build_transit_forecast(transits_raw)
    except Exception:
        transit_forecast = None

    return {
        "pet_name": req.pet_name,
        "species": req.species,
        "birth_date": req.birth_date,
        "birth_time": "12:00",
        "birth_place": geo["display_name"],
        "geo": {"lat": geo["lat"], "lon": geo["lon"], "tz": geo["tz_str"]},
        "chart": chart,
        "chart_svg": svg,
        "interpretation": interpretation,
        "transit_forecast": transit_forecast,
    }


def _save_history(data: dict, source: str) -> int | None:
    """Записать обезличенный слепок ответа: тексты, знаки, версия контента.

    Кличка, дата, место, SVG, градусы/орбы и mood_today удаляются в privacy.py.
    Возвращает id для возможной обратной связи; ошибка записи не ломает ответ.
    """
    import json as _json
    try:
        snapshot = anonymize_horoscope(data)
        planets = data.get("chart", {}).get("planets", {})
        return storage.save_reading(
            species=data.get("species", "other"),
            sun_sign=planets.get("sun", {}).get("sign", "—"),
            moon_sign=planets.get("moon", {}).get("sign", "—"),
            source=source,
            horoscope_json=_json.dumps(snapshot, ensure_ascii=False),
            content_version=CONTENT_VERSION,
        )
    except Exception:
        return None


@app.post("/api/horoscope")
async def horoscope(req: PetRequest):
    """Главный эндпоинт: данные питомца → персональный гороскоп (JSON)."""
    data = _compute_horoscope(req)
    reading_id = _save_history(data, source="horoscope")
    if reading_id is not None:
        data["reading_id"] = reading_id
    return data


@app.post("/api/pdf")
async def horoscope_pdf(req: PetRequest):
    """Тот же расчёт, но возвращает PDF-файл."""
    from pdf_export import generate_pdf
    from urllib.parse import quote
    data = _compute_horoscope(req)
    try:
        pdf_bytes = generate_pdf(data)
    except Exception as e:
        raise HTTPException(500, f"Ошибка генерации PDF: {e}")
    reading_id = _save_history(data, source="pdf")
    ascii_name = "".join(c for c in (req.pet_name or "pet") if c.isascii() and (c.isalnum() or c in " _-")) or "pet"
    quoted_name = quote(f"{req.pet_name or 'pet'}_horoscope.pdf")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=\"{ascii_name}_horoscope.pdf\"; filename*=UTF-8''{quoted_name}",
            **({"X-Reading-Id": str(reading_id)} if reading_id is not None else {}),
        },
    )


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/api/stats")
async def stats(
    token: str | None = Query(None),
    x_admin_token: str | None = Header(None, alias="X-Admin-Token"),
):
    """Сводная статистика: сколько и каких гороскопов сгенерировано."""
    _check_admin(token, x_admin_token)
    return storage.get_stats()


@app.get("/api/readings")
async def readings(
    limit: int = Query(50, ge=1, le=200),
    token: str | None = Query(None),
    x_admin_token: str | None = Header(None, alias="X-Admin-Token"),
):
    """Последние N расчётов, новые сверху (без тяжёлых JSON)."""
    _check_admin(token, x_admin_token)
    return {"items": storage.get_recent(limit), "limit": limit}


@app.get("/api/readings/{reading_id}")
async def reading_detail(
    reading_id: int,
    token: str | None = Query(None),
    x_admin_token: str | None = Header(None, alias="X-Admin-Token"),
):
    """Один расчёт по id: сводка + сохранённый JSON гороскопа целиком
    (в поле `horoscope`; chart_svg не сохраняется)."""
    _check_admin(token, x_admin_token)
    item = storage.get_reading(reading_id)
    if item is None:
        raise HTTPException(404, "Расчёт не найден")
    return item


_ADMIN_PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Хвостатый лунный гороскоп — статистика</title>
<link rel="stylesheet" href="/assets/admin.css">
</head>
<body>
<div class="wrap">
  <h1>🐈 Статистика гороскопов</h1>
  <div class="sub">Сколько и каких расчётов сгенерировано. Данные обезличены: нет клички, даты рождения, места и IP; сохраняются тексты, знаки и версия контента.</div>

  <div class="token-row">
    <input id="tok" type="password" placeholder="Токен админа (если задан PET_ASTRO_ADMIN_TOKEN)">
    <button onclick="load()">Обновить</button>
  </div>
  <div id="err" class="err"></div>

  <div id="cards" class="cards" hidden></div>

  <section><h2>Виды питомцев</h2><div id="species"></div></section>
  <section><h2>Солнце (знак)</h2><div id="sun"></div></section>
  <section><h2>Луна (знак)</h2><div id="moon"></div></section>
  <section><h2>Расчёты по дням (последние 14)</h2><div id="days"></div></section>

  <section><h2>Последние расчёты</h2>
    <div class="tbl-wrap">
      <table id="tbl"><thead><tr>
        <th>Когда (UTC)</th><th>Вид</th><th>Солнце</th><th>Луна</th><th>Источник</th><th>Версия</th><th></th>
      </tr></thead><tbody></tbody></table>
    </div>
  </section>
</div>

<script src="/assets/admin.js" defer></script>
</body>
</html>"""


@app.get("/admin", response_class=HTMLResponse)
async def admin_page():
    """Страница статистики для админа (токен вводится на самой странице)."""
    return _ADMIN_PAGE


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
