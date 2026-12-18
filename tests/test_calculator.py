"""tests/test_calculator.py — тесты калькулятора натальной карты (v2).

Новая логика: время всегда 12:00 (передаётся внутри функции), асцендента нет,
карта = 5 основных планет (Солнце, Луна, Меркурий, Венера, Марс) + аспекты.

Проверяем:
1. Корректность знаков на известных датах (эталоны — Astronomy Engine).
2. Учёт часового пояса (Москва, Париж DST, Владивосток UTC+10).
3. В карте ровно 5 планет, асцендента нет.
4. Аспекты считаются и фильтруются (только между 5 планетами).
5. SVG-карта генерируется и содержит резолвленные цвета (без var(--...)).
6. resolve_css_vars резолвит CSS-переменные.
"""
import sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from calculator import (
    calculate_natal_chart, generate_chart_svg,
    resolve_css_vars, CalculationError, SIGN_MAP,
)


def test_known_chart_moscow_2000():
    """01.01.2000 12:00 Москва: Солнце в Козероге, Луна в Скорпионе."""
    chart = calculate_natal_chart(2000, 1, 1, 55.75, 37.61, "Europe/Moscow")
    assert chart["planets"]["sun"]["sign"] == "Козерог"
    assert chart["planets"]["sun"]["sign_glyph"] == "♑"
    assert chart["planets"]["moon"]["sign"] == "Скорпион"
    assert chart["planets"]["moon"]["sign_glyph"] == "♏"
    assert chart["planets"]["mercury"]["sign"] == "Козерог"
    assert chart["planets"]["venus"]["sign"] == "Стрелец"
    assert chart["planets"]["mars"]["sign"] == "Водолей"


def test_known_chart_paris_summer():
    """15.06.1985 12:00 Париж: учёт летнего времени (DST 1985)."""
    chart = calculate_natal_chart(1985, 6, 15, 48.86, 2.35, "Europe/Paris")
    assert chart["planets"]["sun"]["sign"] == "Близнецы"
    assert chart["planets"]["moon"]["sign"] == "Телец"


def test_vladivostok_timezone():
    """15.07.1990 12:00 Владивосток: UTC+10 сдвиг, Солнце в Раке."""
    chart = calculate_natal_chart(1990, 7, 15, 43.12, 131.88, "Asia/Vladivostok")
    assert chart["planets"]["sun"]["sign"] == "Рак"


def test_five_planets_no_ascendant():
    """В карте ровно 5 планет, асцендента и has_time нет."""
    chart = calculate_natal_chart(2020, 5, 15, 48.86, 2.35, "Europe/Paris")
    assert set(chart["planets"].keys()) == {"sun", "moon", "mercury", "venus", "mars"}
    assert "ascendant" not in chart
    assert "has_time" not in chart
    assert chart["planets"]["sun"]["sign"] == "Телец"
    assert chart["planets"]["moon"]["sign"] == "Рыбы"


def test_aspects_filtered():
    """Аспекты только между нашими 5 планетами."""
    chart = calculate_natal_chart(2000, 1, 1, 55.75, 37.61, "Europe/Moscow")
    allowed = {"sun", "moon", "mercury", "venus", "mars"}
    assert len(chart["aspects"]) > 0
    for a in chart["aspects"]:
        assert a["planet_a"] in allowed, f"недопустимое тело: {a['planet_a']}"
        assert a["planet_b"] in allowed, f"недопустимое тело: {a['planet_b']}"
        assert a["type"] in {"соединение", "оппозиция", "трин", "квадрат", "секстиль"}
        assert a["quality"] in {"flowing", "tense", "neutral"}
        assert a["orb"] >= 0


def test_glyphs_present():
    """У каждой планеты есть глиф и глиф знака."""
    chart = calculate_natal_chart(2020, 5, 15, 48.86, 2.35, "Europe/Paris")
    for k, p in chart["planets"].items():
        assert p["glyph"], f"нет глифа планеты {k}"
        assert p["sign_glyph"] in {"♈","♉","♊","♋","♌","♍","♎","♏","♐","♑","♒","♓"}, \
            f"недопустимый глиф знака: {p['sign_glyph']}"


def test_sign_map_completeness():
    """Все 12 знаков замаплены."""
    assert len(SIGN_MAP) == 12
    all_glyphs = {v[1] for v in SIGN_MAP.values()}
    expected = {"♈","♉","♊","♋","♌","♍","♎","♏","♐","♑","♒","♓"}
    assert all_glyphs == expected


def test_degree_in_range():
    """Градус планеты в пределах 0-30 (внутри знака)."""
    chart = calculate_natal_chart(2000, 1, 1, 55.75, 37.61, "Europe/Moscow")
    for k, p in chart["planets"].items():
        assert 0 <= p["degree"] < 30, f"{k}: degree={p['degree']} вне диапазона знака"


def test_invalid_date_raises():
    """Некорректная дата → CalculationError."""
    with pytest.raises(CalculationError):
        calculate_natal_chart(2020, 13, 40, 55.75, 37.61, "Europe/Moscow")


def test_svg_generated():
    """SVG генерируется, содержит круги карты и подписи."""
    svg = generate_chart_svg("Тест", 2025, 2, 22, 55.75, 37.61, "Europe/Moscow")
    assert svg.startswith("<!---") or svg.strip().startswith("<svg") or "<svg" in svg
    assert "<circle" in svg
    assert "Натальная Карта" in svg or "Natal" in svg


def test_svg_hex_colors():
    """Новый SVG не использует CSS-переменные и пригоден для cairosvg."""
    svg = generate_chart_svg("Тест", 2025, 2, 22, 55.75, 37.61, "Europe/Moscow")
    resolved = resolve_css_vars(svg)
    assert "var(--" not in svg
    assert resolved == svg
    assert "#ffffff" in resolved
