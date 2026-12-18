"""interpreter.py — сборщик персонального гороскопа из натальной карты + базы.

Берёт chart (от calculator.py), ищет тексты в planets.json,
применяет модификаторы аспектов из aspects.json, добавляет прогноз 2027
по ЛУННОМУ знаку и развлекательную часть (fun.json).
"""
from __future__ import annotations
import json, os, hashlib

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

PLANET_ORDER = {"sun": 1, "moon": 2, "mercury": 3, "venus": 4, "mars": 5}

PLANET_LABELS = {
    "sun": "Личность (Солнце)",
    "moon": "Эмоции (Луна)",
    "mercury": "Общение (Меркурий)",
    "venus": "Любовь (Венера)",
    "mars": "Энергия (Марс)",
}

SECTION_KEYS = {
    "sun": "personality",
    "moon": "emotions",
    "mercury": "communication",
    "venus": "love_language",
    "mars": "energy",
}


class InterpreterError(Exception):
    pass


def _load_json(name: str) -> dict | list:
    path = os.path.join(DATA_DIR, name)
    if not os.path.exists(path):
        raise InterpreterError(f"Файл данных не найден: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _sort_pair(a: str, b: str) -> tuple[str, str]:
    pair = sorted([a, b], key=lambda x: PLANET_ORDER.get(x, 99))
    return (pair[0], pair[1])


def _aspect_key(planet_a: str, planet_b: str) -> str:
    p1, p2 = _sort_pair(planet_a, planet_b)
    return f"{p1}-{p2}"


def _get_planet_text(planets_db: list, planet: str, sign: str, species: str = "dog") -> str:
    for rec in planets_db:
        if rec["planet"] == planet and rec["sign"] == sign and rec["species"] == species:
            return rec["text"]
    for rec in planets_db:
        if rec["planet"] == planet and rec["sign"] == sign and rec["species"] == "dog":
            return rec["text"]
    return f"{planet} в {sign}: описание недоступно."


def _day_mood_index(birth_date: str, mood_base: int) -> dict:
    """Детерминированный индекс настроения дня (0-10).

    На основе даты рождения + текущей даты — чтобы у одного питомца
    в один день индекс был стабильным, но менялся по дням.
    """
    from datetime import date
    today = date.today().isoformat()
    seed = f"{birth_date}|{today}"
    h = hashlib.md5(seed.encode()).hexdigest()
    # смещение от -2 до +2
    offset = int(h[:4], 16) % 5 - 2
    score = max(0, min(10, mood_base + offset))
    if score >= 9: word = "Звёзды на стороне — можно просить добавку"
    elif score >= 7: word = "Хороший день для затей"
    elif score >= 5: word = "Спокойный, ровный день"
    elif score >= 3: word = "Лучше полежать и не геройствовать"
    else: word = "День «не трогайте меня». Грозите строго."
    return {"score": score, "word": word, "today": today}


def build_interpretation(chart: dict, pet_name: str = "питомец",
                         species: str = "dog", birth_date: str = "") -> dict:
    """Собирает персональный гороскоп из натальной карты.

    Возвращает dict:
      summary:            2-3 предложения из Солнце+Луна
      personality ... energy: тексты по 5 планетам
      aspect_notes:       модификаторы по аспектам
      forecast_2027:      прогноз по ЛУНЕ (не по Солнцу)
      fun:                развлекательная часть (по лунному знаку)
      chart_summary:      короткая сводка знаков всех тел
    """
    planets_db = _load_json("planets.json")
    aspects_db = _load_json("aspects.json")
    forecast_db = _load_json("forecast_2027.json")
    fun_db = _load_json("fun.json")

    interp = {}
    chart_summary_parts = []
    planets = chart["planets"]

    # --- тексты по 5 планетам ---
    for key, label in PLANET_LABELS.items():
        if key not in planets:
            interp[SECTION_KEYS[key]] = None
            continue
        body = planets[key]
        text = _get_planet_text(planets_db, key, body["sign"], species)
        interp[SECTION_KEYS[key]] = {
            "label": label,
            "sign": body["sign"],
            "sign_glyph": body["sign_glyph"],
            "degree": body.get("degree"),
            "text": text,
        }
        chart_summary_parts.append(f"{body['sign_glyph']} {body['sign']}")

    # --- summary: связка Солнце + Луна ---
    sun_sign = planets["sun"]["sign"]
    moon_sign = planets["moon"]["sign"]
    sun_glyph = planets["sun"]["sign_glyph"]
    moon_glyph = planets["moon"]["sign_glyph"]
    species_word = {"dog": "пёс", "cat": "кот", "other": "питомец"}.get(species, "питомец")
    summary = (
        f"{pet_name} — {sun_glyph} {sun_sign} по Солнцу и {moon_glyph} {moon_sign} по Луне. "
        f"Это сочетание задаёт ядро характера: то, кем {species_word} «является» ({sun_sign}), "
        f"и то, что он «чувствует» ({moon_sign}). Лунный знак — это внутренний мир, "
        f"эмоции и реакция на быт, поэтому прогноз года строим именно по Луне."
    )
    interp["summary"] = summary

    # --- модификаторы аспектов ---
    modifiers = aspects_db["modifiers"]
    aspect_notes = []
    for asp in chart["aspects"]:
        quality = asp["quality"]
        key = _aspect_key(asp["planet_a"], asp["planet_b"])
        mod_text = modifiers.get(quality, {}).get(key)
        if not mod_text:
            # запасной вариант: описание типа аспекта, если модификатор не задан
            mod_text = aspects_db.get("aspect_types", {}).get(quality, {}).get("desc", "")
        if mod_text:
            aspect_notes.append({
                "planet_a": asp["planet_a"],
                "planet_b": asp["planet_b"],
                "aspect_type": asp["type"],
                "aspect_glyph": asp["glyph"],
                "quality": quality,
                "quality_name": aspects_db["aspect_types"][quality]["name"],
                "note": mod_text,
                "orb": asp["orb"],
            })
    quality_rank = {"tense": 0, "flowing": 1, "neutral": 2}
    aspect_notes.sort(key=lambda x: (quality_rank.get(x["quality"], 9), x["orb"]))
    interp["aspect_notes"] = aspect_notes

    # --- прогноз 2027 по ЛУНЕ (не Солнцу) ---
    forecast_text = forecast_db["forecasts"].get(moon_sign)
    if not forecast_text:
        forecast_text = "Прогноз на 2027 для этого знака недоступен."
    interp["forecast_2027"] = {
        "year": forecast_db["year"],
        "intro": forecast_db["intro"],
        "by": "Луне",  # помечаем, что прогноз по Луне
        "sign": moon_sign,
        "sign_glyph": moon_glyph,
        "text": forecast_text,
    }

    # --- развлекательная часть (по лунному знаку) ---
    fun = fun_db["signs"].get(moon_sign, {})
    # Для «другого питомца» не показываем собачье-кошачьи лакомства/занятия:
    # берём нейтральные daily-поля из moon_daily.json.
    neutral = {}
    if species == "other":
        try:
            neutral = _load_json("moon_daily.json").get("general", {}).get(moon_sign, {})
        except Exception:
            neutral = {}
    mood_today = _day_mood_index(birth_date, fun.get("mood_base", 5))
    interp["fun"] = {
        "lucky_color": fun.get("lucky_color", "—"),
        "lucky_color_hex": fun.get("lucky_color_hex", "#888"),
        "lucky_day": fun.get("lucky_day", "—"),
        "lucky_number": fun.get("lucky_number", "—"),
        "compatible_signs": fun.get("compatible_signs", []),
        "incompatible_signs": fun.get("incompatible_signs", []),
        "treat": neutral.get("treat", fun.get("treat", "—")),
        "activity": neutral.get("activity", fun.get("activity", "—")),
        "quote": fun.get("quote", "—"),
        "mood_today": mood_today,
    }

    interp["chart_summary"] = " · ".join(chart_summary_parts)

    return interp


if __name__ == "__main__":
    from calculator import calculate_natal_chart
    chart = calculate_natal_chart(2025, 2, 22, 55.75, 37.61, "Europe/Moscow")
    result = build_interpretation(chart, "Тест", "dog", "2025-02-22")
    print("=== summary ===")
    print(result["summary"])
    print()
    moon = result["emotions"]
    print(f"=== Луна: {moon['sign_glyph']} {moon['sign']} ({moon['degree']}°) ===")
    print(moon["text"][:150], "...")
    print()
    print("=== forecast 2027 (по Луне) ===")
    f = result["forecast_2027"]
    print(f"по: {f['by']} | знак: {f['sign_glyph']} {f['sign']}")
    print(f["text"][:200], "...")
    print()
    print("=== Развлекательная часть ===")
    fun = result["fun"]
    print(f"цвет: {fun['lucky_color']} ({fun['lucky_color_hex']})")
    print(f"день: {fun['lucky_day']} | число: {fun['lucky_number']}")
    print(f"совместимость: {', '.join(fun['compatible_signs'])}")
    print(f"лакомство: {fun['treat']}")
    print(f"цитата: {fun['quote']}")
    print(f"настроение дня: {fun['mood_today']['score']}/10 — {fun['mood_today']['word']}")
