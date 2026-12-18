"""ephemeris.py — MIT-замена Kerykeion/Swiss Ephemeris.

Расчёт положений планет через Astronomy Engine (MIT):
https://github.com/cosinekitty/astronomy

Только геоцентрические эклиптические долготы; без асцендента и домов.
Время: 12:00 локального времени с переводом в UTC.
"""
from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import astronomy as ae

SIGN_ORDER = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]
SIGN_MAP = {
    "Ari": ("Овен", "♈"),
    "Tau": ("Телец", "♉"),
    "Gem": ("Близнецы", "♊"),
    "Can": ("Рак", "♋"),
    "Leo": ("Лев", "♌"),
    "Vir": ("Дева", "♍"),
    "Lib": ("Весы", "♎"),
    "Sco": ("Скорпион", "♏"),
    "Sag": ("Стрелец", "♐"),
    "Cap": ("Козерог", "♑"),
    "Aqu": ("Водолей", "♒"),
    "Pis": ("Рыбы", "♓"),
}
ELEMENT = ["Fire", "Earth", "Air", "Water"]
QUALITY = ["Cardinal", "Fixed", "Mutable"]
PLANET_BODIES = {
    "sun": ae.Body.Sun,
    "moon": ae.Body.Moon,
    "mercury": ae.Body.Mercury,
    "venus": ae.Body.Venus,
    "mars": ae.Body.Mars,
    "jupiter": ae.Body.Jupiter,
    "saturn": ae.Body.Saturn,
    "uranus": ae.Body.Uranus,
    "neptune": ae.Body.Neptune,
    "pluto": ae.Body.Pluto,
}
ASPECTS = [
    ("conjunction", "соединение", "☌", "neutral", 0, 8),
    ("sextile", "секстиль", "⚹", "flowing", 60, 6),
    ("square", "квадрат", "□", "tense", 90, 8),
    ("trine", "трин", "△", "flowing", 120, 8),
    ("opposition", "оппозиция", "☍", "tense", 180, 8),
]


class EphemerisError(Exception):
    pass


def local_noon_to_time(year: int, month: int, day: int, tz_str: str) -> ae.Time:
    """Переводит 12:00 локального времени в UTC и возвращает Astronomy Time."""
    try:
        tz = ZoneInfo(tz_str)
        local = datetime(year, month, day, 12, 0, 0, tzinfo=tz)
        utc = local.astimezone(timezone.utc)
    except (ValueError, ZoneInfoNotFoundError, OverflowError) as exc:
        raise EphemerisError(f"Некорректная дата или часовой пояс: {exc}") from exc
    return ae.Time.Make(utc.year, utc.month, utc.day, utc.hour, utc.minute, utc.second)


def longitude(body: ae.Body, when: ae.Time) -> float:
    """Геоцентрическая эклиптическая долгота 0..360."""
    try:
        vec = ae.GeoVector(body, when, True)
        ecl = ae.Ecliptic(vec)
        return float(ecl.elon) % 360.0
    except Exception as exc:
        raise EphemerisError(f"Ошибка положения тела: {exc}") from exc


def sign_info(lon: float) -> dict:
    lon = lon % 360.0
    index = int(lon // 30) % 12
    key = SIGN_ORDER[index]
    name, glyph = SIGN_MAP[key]
    return {
        "sign_key": key,
        "sign": name,
        "sign_glyph": glyph,
        "degree": round(lon % 30.0, 2),
        "abs_pos": round(lon, 2),
        "element": ELEMENT[index % 4],
        "quality": QUALITY[index % 3],
    }


def is_retrograde(body: ae.Body, when: ae.Time) -> bool:
    """Грубая проверка ретроградности по сдвигу долготы на сутки."""
    if body in (ae.Body.Sun, ae.Body.Moon):
        return False
    try:
        before = longitude(body, ae.Time(when.ut + 0.5))
        after = longitude(body, ae.Time(when.ut - 0.5))
        delta = ((after - before + 180.0) % 360.0) - 180.0
        return delta < 0
    except Exception:
        return False


def aspect_between(a: float, b: float) -> tuple[str, str, str, float] | None:
    """Ближайший аспект между долготами; возвращает (type_en, type_ru, glyph, orb)."""
    diff = abs((a - b) % 360.0)
    if diff > 180.0:
        diff = 360.0 - diff
    best = None
    for key, ru, glyph, quality, angle, orb_max in ASPECTS:
        orb = abs(diff - angle)
        if orb <= orb_max and (best is None or orb < best[0]):
            best = (orb, key, ru, glyph, quality)
    if best is None:
        return None
    orb, key, ru, glyph, quality = best
    return key, ru, glyph, round(orb, 2)


def aspects_for(positions: dict[str, float]) -> list[dict]:
    """Аспекты только между переданными планетами."""
    out = []
    keys = list(positions)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            found = aspect_between(positions[a], positions[b])
            if not found:
                continue
            key, ru, glyph, orb = found
            quality = next(x[3] for x in ASPECTS if x[0] == key)
            out.append({
                "planet_a": a,
                "planet_b": b,
                "type": ru,
                "type_en": key,
                "glyph": glyph,
                "quality": quality,
                "orb": orb,
            })
    return out
