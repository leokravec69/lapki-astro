"""privacy.py — обезличенный слепок гороскопа для улучшения качества.

Что НЕ сохраняется: кличка, дата рождения, место, координаты, IP,
chart_svg, точные градусы/орбы и mood_today (производные от даты).
Что сохраняется: вид, знаки планет, аспекты, тексты интерпретации,
транзиты, версия контента/движка.

Это не медицинские/персональные данные владельца; однако дата рождения
и кличка — персональные данные, поэтому они удаляются до записи.
"""
from __future__ import annotations

import copy
import re

APP_VERSION = "3.0.0"
CONTENT_VERSION = "2027-v2"
ENGINE = "astronomy-engine"

# Ключи, которые удаляются рекурсивно из сохраняемого JSON.
_REMOVE_KEYS = {
    "pet_name",
    "birth_date",
    "birth_place",
    "birth_time",
    "geo",
    "chart_svg",
    "birth_utc_note",
    "degree",
    "abs_pos",
    "orb",
    "mood_today",
}


def _scrub(value, name: str | None, birth_date: str | None):
    if isinstance(value, dict):
        out = {}
        for key, val in value.items():
            if key in _REMOVE_KEYS:
                continue
            out[key] = _scrub(val, name, birth_date)
        return out
    if isinstance(value, list):
        return [_scrub(item, name, birth_date) for item in value]
    if isinstance(value, str):
        text = value
        if name:
            text = re.sub(re.escape(name) + r"[а-яёА-ЯЁ]{0,3}", "[имя]", text, flags=re.IGNORECASE)
        if birth_date:
            text = text.replace(birth_date, "[дата]")
        return text
    return value


def anonymize_horoscope(data: dict, pet_name: str | None = None,
                        birth_date: str | None = None) -> dict:
    """Возвращает копию ответа без PII и без полей, из которых восстанавливается дата."""
    name = (pet_name or data.get("pet_name") or "").strip() or None
    date = (birth_date or data.get("birth_date") or "").strip() or None
    snapshot = _scrub(copy.deepcopy(data), name, date)
    snapshot["storage_meta"] = {
        "schema": "anonymous-horoscope-v1",
        "engine": ENGINE,
        "app_version": APP_VERSION,
        "content_version": CONTENT_VERSION,
        "content_year": 2027,
    }
    return snapshot
