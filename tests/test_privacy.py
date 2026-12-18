"""tests/test_privacy.py — обезличивание сохранённого гороскопа."""
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from privacy import anonymize_horoscope, APP_VERSION, CONTENT_VERSION


def _sample():
    return {
        "pet_name": "Барсик",
        "species": "cat",
        "birth_date": "2020-05-15",
        "birth_time": "12:00",
        "birth_place": "Москва, Россия",
        "geo": {"lat": 55.75, "lon": 37.61, "tz": "Europe/Moscow"},
        "chart_svg": "<svg>Барсик</svg>",
        "chart": {
            "birth_utc_note": "2020-05-15 12:00 Europe/Moscow",
            "planets": {
                "sun": {"name": "Солнце", "sign": "Телец", "degree": 24.9,
                         "abs_pos": 54.9, "retrograde": False},
                "moon": {"name": "Луна", "sign": "Рыбы", "degree": 3.8,
                          "abs_pos": 333.8, "retrograde": False},
            },
            "aspects": [{"planet_a": "sun", "planet_b": "moon", "type": "квадрат",
                         "quality": "tense", "orb": 0.9}],
        },
        "interpretation": {
            "summary": "Барсик — Телец по Солнцу. Дата 2020-05-15.",
            "chart_summary": "☉ Телец",
            "emotions": {"sign": "Рыбы", "degree": 3.8},
            "aspect_notes": [{"aspect_type": "квадрат", "orb": 0.9, "note": "текст"}],
            "forecast_2027": {"sign": "Рыбы", "text": "Прогноз для Барсика"},
            "fun": {"quote": "Барсик любит спать", "mood_today": {"score": 7}},
        },
        "transit_forecast": {
            "year": 2027,
            "months": [{"month_name": "Январь", "text": "Барсик гуляет"}],
            "note": "транзиты",
        },
    }


def test_removes_name_date_place_svg_and_derived_fields():
    data = _sample()
    out = anonymize_horoscope(data, "Барсик", "2020-05-15")
    text = json.dumps(out, ensure_ascii=False)

    assert "Барсик" not in text
    assert "2020-05-15" not in text
    assert "Москва" not in text
    assert "<svg>" not in text
    assert "pet_name" not in out
    assert "birth_date" not in out
    assert "geo" not in out
    assert "degree" not in out["chart"]["planets"]["sun"]
    assert "orb" not in out["chart"]["aspects"][0]
    assert "mood_today" not in out["interpretation"]["fun"]
    assert "birth_utc_note" not in out["chart"]

    assert out["interpretation"]["summary"] == "[имя] — Телец по Солнцу. Дата [дата]."
    assert out["interpretation"]["forecast_2027"]["text"] == "Прогноз для [имя]"
    assert out["chart"]["planets"]["sun"]["sign"] == "Телец"
    assert out["species"] == "cat"
    assert out["storage_meta"]["app_version"] == APP_VERSION
    assert out["storage_meta"]["content_version"] == CONTENT_VERSION


def test_does_not_store_mood_or_degree():
    out = anonymize_horoscope(_sample())
    assert "degree" not in json.dumps(out, ensure_ascii=False)
    assert "mood_today" not in json.dumps(out, ensure_ascii=False)
