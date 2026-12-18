"""tests/test_moon.py — ежедневная Луна, фазы и страница."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from moon import moon_day, moon_calendar, moon_week, weekly_summary, phase_key
from moon_page import render_luna_page


def test_known_moon_day():
    d = moon_day(date(2026, 12, 17))
    assert d["sign"] == "Рыбы"
    assert d["phase"]["name"] == "Первая четверть"
    assert d["phase"]["illumination_pct"] == 52
    assert d["time"] == "12:00"
    assert d["timezone"] == "Europe/Moscow"
    assert "Барсик" not in str(d)


def test_phase_boundaries():
    assert phase_key(0) == "new"
    assert phase_key(22.49) == "new"
    assert phase_key(22.5) == "waxing_crescent"
    assert phase_key(67.5) == "first_quarter"
    assert phase_key(112.5) == "waxing_gibbous"
    assert phase_key(157.5) == "full"
    assert phase_key(202.5) == "waning_gibbous"
    assert phase_key(247.5) == "last_quarter"
    assert phase_key(292.5) == "waning_crescent"
    assert phase_key(337.5) == "new"
    assert phase_key(360) == "new"


def test_calendar_length_and_order():
    items = moon_calendar(7, date(2026, 12, 17))
    assert len(items) == 7
    assert items[0]["date"] == "2026-12-17"
    assert items[-1]["date"] == "2026-12-23"
    assert items[0]["sign"] == "Рыбы"
    assert items[0]["phase"]["name"] == "Первая четверть"


def test_luna_page_renders():
    d = moon_day(date(2026, 12, 17))
    week = moon_week(date(2026, 12, 17))
    html = render_luna_page(d, week, weekly_summary(week))
    assert "Луна сегодня" in html
    assert "Рыбы" in html
    assert "Первая четверть" in html
    assert "https://astro.lapkidoc.ru/luna/" in html
    assert "Барсик" not in html
    assert "Узнать лунный знак питомца" in html
    assert "ОБЩИЙ ПРОГНОЗ НА НЕДЕЛЮ" in html


def test_week_is_monday_to_sunday():
    week = moon_week(date(2026, 12, 18))
    assert week[0]["date"] == "2026-12-14"
    assert week[-1]["date"] == "2026-12-20"
    s = weekly_summary(week)
    assert s["range"] == "14–20 декабря"
    assert "Общий" not in s["text"]  # общность помечается в интерфейсе
    assert s["signs"]

