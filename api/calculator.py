"""calculator.py — натальная карта питомца через Astronomy Engine (MIT).

Вход: дата + координаты + часовой пояс (время всегда 12:00).
Выход: 5 планет (Солнце, Луна, Меркурий, Венера, Марс) + аспекты.

Расчётное ядро — astronomy-engine (MIT), без Kerykeion и Swiss Ephemeris.
"""
from __future__ import annotations

import math
from xml.sax.saxutils import escape

from ephemeris import (
    ASPECTS,
    EphemerisError,
    PLANET_BODIES,
    SIGN_MAP,
    aspects_for,
    is_retrograde,
    local_noon_to_time,
    longitude,
    sign_info,
)

PLANETS = [
    ("sun", "Солнце", "☉"),
    ("moon", "Луна", "☽"),
    ("mercury", "Меркурий", "☿"),
    ("venus", "Венера", "♀"),
    ("mars", "Марс", "♂"),
]

ASPECT_MAP = {
    "conjunction": ("соединение", "☌", "neutral"),
    "opposition": ("оппозиция", "☍", "tense"),
    "trine": ("трин", "△", "flowing"),
    "square": ("квадрат", "□", "tense"),
    "sextile": ("секстиль", "⚹", "flowing"),
}


class CalculationError(Exception):
    pass


def calculate_natal_chart(
    year: int, month: int, day: int,
    lat: float, lon: float, tz_str: str,
) -> dict:
    """Считает карту на 12:00 местного времени.

    lat/lon оставлены в сигнатуре для совместимости API; для геоцентрических
    знаков планет они не нужны. Дома/асцендент сознательно не считаются.
    """
    try:
        when = local_noon_to_time(year, month, day, tz_str)
        positions = {key: longitude(PLANET_BODIES[key], when) for key, _, _ in PLANETS}
    except EphemerisError as exc:
        raise CalculationError(f"Ошибка расчёта натальной карты: {exc}") from exc

    planets = {}
    for key, name_ru, glyph in PLANETS:
        info = sign_info(positions[key])
        planets[key] = {
            "name": name_ru,
            "glyph": glyph,
            **info,
            "retrograde": is_retrograde(PLANET_BODIES[key], when),
        }

    try:
        aspects = aspects_for(positions)
    except Exception:
        aspects = []

    return {
        "planets": planets,
        "aspects": aspects,
        "birth_utc_note": f"Расчёт для {year}-{month:02d}-{day:02d} 12:00 {tz_str}",
    }


def _chart_point(cx: float, cy: float, radius: float, lon_deg: float) -> tuple[float, float]:
    angle = math.radians((lon_deg - 90.0) % 360.0)
    return cx + radius * math.cos(angle), cy + radius * math.sin(angle)


def generate_chart_svg(
    pet_name: str,
    year: int, month: int, day: int,
    lat: float, lon: float, tz_str: str,
) -> str:
    """Простая SVG-карта на 5 планет. Без CSS-переменных — cairosvg-friendly."""
    try:
        chart = calculate_natal_chart(year, month, day, lat, lon, tz_str)
    except CalculationError as exc:
        raise CalculationError(str(exc)) from exc

    cx = cy = 280.0
    r_outer, r_sign, r_planet = 230.0, 198.0, 138.0
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 600" width="560" height="600" role="img" aria-label="Натальная карта">',
        '<rect width="560" height="600" fill="#ffffff"/>',
        '<text x="280" y="38" text-anchor="middle" font-family="Georgia,serif" font-size="24" fill="#1a1738">Натальная Карта</text>',
        f'<text x="280" y="60" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" fill="#6b6080">{escape(str(pet_name))}</text>',
        f'<circle cx="{cx}" cy="{cy+20}" r="{r_outer}" fill="none" stroke="#2d2654" stroke-width="2"/>',
        f'<circle cx="{cx}" cy="{cy+20}" r="{r_planet}" fill="none" stroke="#cfc6e0" stroke-width="1"/>',
        f'<circle cx="{cx}" cy="{cy+20}" r="4" fill="#e8b84b"/>',
    ]
    center_y = cy + 20
    for i, key in enumerate(["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]):
        a = _chart_point(cx, center_y, r_planet, i * 30)
        b = _chart_point(cx, center_y, r_outer, i * 30)
        parts.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="#cfc6e0" stroke-width="1"/>')
        gx, gy = _chart_point(cx, center_y, r_sign, i * 30 + 15)
        parts.append(f'<text x="{gx:.1f}" y="{gy+5:.1f}" text-anchor="middle" font-size="20" fill="#2d2654">{SIGN_MAP[key][1]}</text>')
    for idx, (key, name_ru, glyph) in enumerate(PLANETS):
        p = chart["planets"][key]
        px, py = _chart_point(cx, center_y, r_planet - 28, p["abs_pos"])
        fx, fy = _chart_point(cx, center_y, r_planet - 72, p["abs_pos"])
        parts.append(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{fx:.1f}" y2="{fy:.1f}" stroke="#b8911f" stroke-width="1"/>')
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="#2d2654"/>')
        parts.append(f'<text x="{px:.1f}" y="{py+4:.1f}" text-anchor="middle" font-size="11" fill="#ffffff">{glyph}</text>')
        parts.append(f'<text x="{fx:.1f}" y="{fy+4:.1f}" text-anchor="middle" font-size="11" fill="#2d2654">{escape(name_ru)} {p["sign_glyph"]}</text>')
    parts.append(f'<text x="280" y="585" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" fill="#6b6080">Расчёт: Astronomy Engine (MIT), 12:00, Москва</text>')
    parts.append('</svg>')
    return "".join(parts)


def resolve_css_vars(svg: str) -> str:
    """Совместимость с PDF-экспортом. Новый SVG не использует CSS-переменные."""
    return svg


if __name__ == "__main__":
    chart = calculate_natal_chart(2025, 2, 22, 55.75, 37.61, "Europe/Moscow")
    print("=== 2025-02-22 12:00 Москва ===")
    for k, p in chart["planets"].items():
        print(f"  {p['name']:10s} {p['sign_glyph']} {p['sign']:12s} {p['degree']:6.2f}°")
    print(f"  аспектов: {len(chart['aspects'])}")
