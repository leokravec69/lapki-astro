"""moon.py — ежедневная Луна и краткий календарь для питомцев.

Расчёт: Astronomy Engine (MIT), 12:00 Europe/Moscow. Без имён и дат рождения.
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import astronomy as ae

from ephemeris import PLANET_BODIES, local_noon_to_time, longitude, sign_info

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "api", "data")
MOSCOW = ZoneInfo("Europe/Moscow")
ELEMENT_RU = {"Fire": "Огонь", "Earth": "Земля", "Air": "Воздух", "Water": "Вода"}
QUALITY_RU = {"Cardinal": "Кардинальный", "Fixed": "Фиксированный", "Mutable": "Мутабельный"}


def _load_daily() -> dict:
    with open(os.path.join(DATA, "moon_daily.json"), encoding="utf-8") as f:
        return json.load(f)


def _load_fun() -> dict:
    with open(os.path.join(DATA, "fun.json"), encoding="utf-8") as f:
        return json.load(f)["signs"]


def phase_key(angle: float) -> str:
    a = angle % 360.0
    if a < 22.5 or a >= 337.5:
        return "new"
    if a < 67.5:
        return "waxing_crescent"
    if a < 112.5:
        return "first_quarter"
    if a < 157.5:
        return "waxing_gibbous"
    if a < 202.5:
        return "full"
    if a < 247.5:
        return "waning_gibbous"
    if a < 292.5:
        return "last_quarter"
    return "waning_crescent"


def date_in_moscow() -> date:
    return datetime.now(MOSCOW).date()


def moon_day(day: date | None = None) -> dict:
    day = day or date_in_moscow()
    when = local_noon_to_time(day.year, day.month, day.day, "Europe/Moscow")
    info = sign_info(longitude(PLANET_BODIES["moon"], when))
    angle = float(ae.MoonPhase(when))
    illum = float(ae.Illumination(ae.Body.Moon, when).phase_fraction) * 100.0
    daily = _load_daily()
    phase = daily["phases"][phase_key(angle)]
    fun = _load_fun().get(info["sign"], {})
    return {
        "date": day.isoformat(),
        "time": "12:00",
        "timezone": "Europe/Moscow",
        "sign": info["sign"],
        "sign_key": info["sign_key"],
        "sign_glyph": info["sign_glyph"],
        "degree": info["degree"],
        "element": info["element"],
        "element_ru": ELEMENT_RU.get(info["element"], info["element"]),
        "quality": info["quality"],
        "quality_ru": QUALITY_RU.get(info["quality"], info["quality"]),
        "phase": {
            "key": phase_key(angle),
            "name": phase["name"],
            "glyph": phase["glyph"],
            "angle": round(angle, 2),
            "illumination_pct": round(illum),
            "text": phase["text"],
        },
        "sign_text": daily["signs"].get(info["sign"], ""),
        "general": daily.get("general", {}).get(info["sign"], {}),
        "fun": {
            "mood_word": fun.get("mood_word", ""),
            "mood_base": fun.get("mood_base", 5),
            "lucky_color": fun.get("lucky_color", "—"),
            "lucky_color_hex": fun.get("lucky_color_hex", "#888888"),
            "lucky_day": fun.get("lucky_day", "—"),
            "lucky_number": fun.get("lucky_number", "—"),
            "treat": fun.get("treat", "—"),
            "activity": fun.get("activity", "—"),
            "quote": fun.get("quote", "—"),
            "compatible_signs": fun.get("compatible_signs", []),
            "incompatible_signs": fun.get("incompatible_signs", []),
        },
        "content_version": daily.get("version", ""),
    }


def moon_calendar(days: int = 7, start: date | None = None) -> list[dict]:
    days = max(1, min(int(days), 30))
    start = start or date_in_moscow()
    return [moon_day(start + timedelta(days=i)) for i in range(days)]


MONTHS_RU = ["января", "февраля", "марта", "апреля", "мая", "июня",
             "июля", "августа", "сентября", "октября", "ноября", "декабря"]


def week_start(day: date | None = None) -> date:
    """Понедельник текущей недели (Europe/Moscow)."""
    day = day or date_in_moscow()
    return day - timedelta(days=day.weekday())


def moon_week(day: date | None = None) -> list[dict]:
    """Понедельник–воскресенье текущей недели."""
    return moon_calendar(7, week_start(day))


def _ru_range(start: date, end: date) -> str:
    if start.month == end.month:
        return f"{start.day}–{end.day} {MONTHS_RU[end.month - 1]}"
    return (f"{start.day} {MONTHS_RU[start.month - 1]} — "
            f"{end.day} {MONTHS_RU[end.month - 1]}")


def weekly_summary(week: list[dict]) -> dict:
    """Короткий общий (не персональный) прогноз по календарю недели."""
    if not week:
        raise ValueError("пустая неделя")
    start = date.fromisoformat(week[0]["date"])
    end = date.fromisoformat(week[-1]["date"])
    signs: list[str] = []
    phases: list[str] = []
    for x in week:
        if x["sign"] not in signs:
            signs.append(x["sign"])
        if x["phase"]["name"] not in phases:
            phases.append(x["phase"]["name"])
    peak = max(week, key=lambda x: x["phase"]["illumination_pct"])
    first, last = week[0], week[-1]
    return {
        "start": first["date"],
        "end": last["date"],
        "range": _ru_range(start, end),
        "signs": signs,
        "phases": phases,
        "peak": {"date": peak["date"], "sign": peak["sign"],
                 "phase": peak["phase"]["name"],
                 "illumination_pct": peak["phase"]["illumination_pct"]},
        "text": (
            f"Неделя {_ru_range(start, end)}. Луна проходит через знаки: {', '.join(signs)}. "
            f"Неделя начинается с «{first['phase']['name']}», а заканчивается «{last['phase']['name']}». "
            f"Пик освещённости — {peak['date'][8:10]}.{peak['date'][5:7]} "
            f"({peak['phase']['name']}, {peak['phase']['illumination_pct']}%)."
        ),
    }
