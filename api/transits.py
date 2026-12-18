"""transits.py — реальные транзиты 2027 к натальной карте питомца.

Считает положения медленных планет (Jupiter, Saturn, Uranus, Neptune, Pluto)
на каждый месяц 2027 и определяет:
  1. В каком натальном доме стоит транзитная планета (какая сфера жизни активирована)
  2. Какие аспекты транзитная планета делает к натальным планетам питомца

На выходе — помесячный прогноз с акцентами.
"""
from __future__ import annotations
from ephemeris import PLANET_BODIES, local_noon_to_time, longitude, sign_info
from calculator import SIGN_MAP, calculate_natal_chart

# 12 сфер жизни (дома) для питомца
HOUSE_THEMES = {
    1: "личность, поведение, как питомец проявляет себя",
    2: "еда, миска, вещи, «моё»",
    3: "прогулки у дома, соседи, короткие выходы",
    4: "дом, лежанка, семья, «своя территория»",
    5: "игра, радость, игрушки, «детское» в питомце",
    6: "здоровье, режим, ветеринар, рутина",
    7: "отношения с другими животными и людьми",
    8: "перемены, стрессы, «кризисы», ветеринар серьёзный",
    9: "дальние прогулки, путешествия, «большой мир»",
    10: "место в «стае», хозяин как авторитет",
    11: "друзья (собаки/кошки), компания, социум",
    12: "тишина, отдых, скрытое, «отшельничество»",
}

# транзитные планеты и их темы
TRANSIT_THEMES = {
    "jupiter": ("Юпитер", "♃", "рост, расширение, удача, «больше»"),
    "saturn": ("Сатурн", "♄", "дисциплина, ограничения, режим, «уроки»"),
    "uranus": ("Уран", "♅", "неожиданности, перемены, «внезапно»"),
    "neptune": ("Нептун", "♆", "туман, мечты, чувствительность, «неясность»"),
    "pluto": ("Плутон", "♇", "трансформация, глубина, «перестройка»"),
}

MONTHS_RU = ["Январь","Февраль","Март","Апрель","Май","Июнь",
             "Июль","Август","Сентябрь","Октябрь","Ноябрь","Декабрь"]


def _abs_pos_of(when, planet_attr: str) -> float:
    """Абсолютная долгота планеты (0-360) через Astronomy Engine."""
    return longitude(PLANET_BODIES[planet_attr], when)


def _sign_ru(sign_en: str) -> str:
    return SIGN_MAP.get(sign_en, (sign_en, ""))[0]


def _house_number(abs_pos: float, houses: list) -> int:
    """Определяет номер дома (1-12) по абсолютной долготе и списку домов.

    houses: список абсолютных долгот начал домов (0-360).
    Возвращает 1-12.
    """
    if not houses:
        return 1
    cusps = [float(h.abs_pos) % 360 for h in houses]
    # дома идут по кругу; найдём, в какой интервал попадает pos
    pos = abs_pos % 360
    for i in range(12):
        start = cusps[i]
        end = cusps[(i + 1) % 12]
        if start < end:
            if start <= pos < end:
                return i + 1
        else:  # переход через 0
            if pos >= start or pos < end:
                return i + 1
    return 1


def _aspect_between(pos1: float, pos2: float) -> tuple[str, float] | None:
    """Определяет аспект между двумя долготами (0-360).
    Возвращает (тип, орб) или None."""
    diff = abs(pos1 - pos2) % 360
    if diff > 180:
        diff = 360 - diff
    # аспекты: соединение 0, оппозиция 180, трин 120, квадрат 90, секстиль 60
    aspects = [
        ("соединение", 0, 3),
        ("секстиль", 60, 3),
        ("квадрат", 90, 3),
        ("трин", 120, 3),
        ("оппозиция", 180, 3),
    ]
    for name, exact, orb_max in aspects:
        orb = abs(diff - exact)
        if orb <= orb_max:
            return (name, round(orb, 2))
    return None


def calculate_transits_2027(natal_chart: dict, lat: float, lon: float, tz_str: str) -> dict:
    """Считает транзиты 2027 к натальной карте.

    Возвращает:
      months: список из 12 dicts (по месяцам) с активностями
      year_themes: ключевые темы года (по положениям медленных планет)
    """
    # дома по солнечному знаку (Whole Sign от Солнца) — нет времени/асцендента
    sun_sign_ru = natal_chart["planets"]["sun"]["sign"]
    ru_to_en = {v[0]: k for k, v in SIGN_MAP.items()}
    sun_sign_en = ru_to_en.get(sun_sign_ru, "Ari")
    sign_idx = list(SIGN_MAP.keys()).index(sun_sign_en)
    # начала домов = начала знаков, 1 дом = знак Солнца
    natal_houses = [(sign_idx + i) * 30.0 for i in range(12)]

    # абсолютные позиции натальных планет (5 основных)
    natal_positions = {}
    for k, p in natal_chart["planets"].items():
        natal_positions[k] = p["abs_pos"]

    months = []
    for mo in range(1, 13):
        # берём 15-е число месяца как репрезентативную дату
        when = local_noon_to_time(2027, mo, 15, tz_str)

        month_activities = []
        for t_attr, (t_name, t_glyph, t_theme) in TRANSIT_THEMES.items():
            t_pos = _abs_pos_of(when, t_attr)
            t_sign_ru = sign_info(t_pos)["sign"]

            # в каком натальном доме стоит транзит
            house = None
            pos = t_pos % 360
            for i in range(12):
                start = natal_houses[i] % 360
                end = natal_houses[(i + 1) % 12] % 360
                if start < end:
                    if start <= pos < end:
                        house = i + 1; break
                else:
                    if pos >= start or pos < end:
                        house = i + 1; break
            if house is None:
                house = 1

            # аспекты к натальным планетам
            aspects_to_natal = []
            for n_name, n_pos in natal_positions.items():
                asp = _aspect_between(t_pos, n_pos)
                if asp:
                    aspects_to_natal.append({
                        "natal_planet": n_name,
                        "aspect": asp[0],
                        "orb": asp[1],
                    })

            if aspects_to_natal or house:
                month_activities.append({
                    "planet": t_name,
                    "glyph": t_glyph,
                    "sign": t_sign_ru,
                    "house": house,
                    "house_theme": HOUSE_THEMES.get(house, "") if house else "",
                    "theme": t_theme,
                    "aspects_to_natal": aspects_to_natal,
                })

        months.append({
            "month": mo,
            "month_name": MONTHS_RU[mo - 1],
            "activities": month_activities,
        })

    # ключевые темы года
    # Jupiter: Лев (до ~26.07) → Дева; Saturn: Овен; Uranus: Близнецы; Neptune: Овен; Pluto: Водолей
    year_themes = [
        {"planet": "Юпитер", "glyph": "♃",
         "movement": "Лев (до 26 июля) → Дева (с 26 июля)",
         "theme": "До конца июля — расширение через игру, радость, «детское». С 26 июля — режим, здоровье, рутина: «рост через дисциплину»."},
        {"planet": "Сатурн", "glyph": "♄",
         "movement": "Овен (весь год)",
         "theme": "Уроки дисциплины и независимости. Давит на тех, у кого асцендент или планеты в Овне/Весах/Раке/Козероге."},
        {"planet": "Уран", "glyph": "♅",
         "movement": "Близнецы (весь год)",
         "theme": "Неожиданности в общении и прогулках. Будоражит Близнецов/Стрельцов/Дев/Рыб."},
        {"planet": "Нептун", "glyph": "♆",
         "movement": "Овен (весь год, недавно вошёл)",
         "theme": "Туман, чувствительность, «странные состояния». Сильнее всего для Овнов и Весов."},
        {"planet": "Плутон", "glyph": "♇",
         "movement": "Водолей (весь год, всерьёз до 2044)",
         "theme": "Глубокая трансформация для Водолеев, Львов, Тельцов, Скорпионов. «Перестройка личности»."},
    ]

    return {
        "year": 2027,
        "months": months,
        "year_themes": year_themes,
        "note": ("Прогноз по реальным транзитам Jupiter/Saturn/Uranus/Neptune/Pluto (Astronomy Engine, MIT). "
                 "Дома определены по солнечному знаку (Whole Sign приближение). "
                 "Показаны аспекты транзитов к 5 натальным планетам."),
    }


# ─── генерация человекочитаемых текстов по транзитам ───

# как аспект транзита к натальной планете читается для питомца
ASPECT_READINGS = {
    "jupiter": {
        "соединение": "усиление: то, что планета означает, расцветает",
        "секстиль": "мягкая поддержка: возможности, лёгкость",
        "трин": "гармония: дела идут сами, питомец в тонусе",
        "квадрат": "перебор: «слишком много», возможна несдержанность",
        "оппозиция": "противоречие: «хочу» сталкивается с «надо»",
    },
    "saturn": {
        "соединение": "давление: требует дисциплины, зажимает",
        "секстиль": "структура: появляется режим, полезно",
        "трин": "устойчивость: спокойствие, опора",
        "квадрат": "ограничение: «нельзя», тревожно",
        "оппозиция": "испытание: проверка на прочность",
    },
    "uranus": {
        "соединение": "возбуждение: непредсказуемое поведение",
        "секстиль": "прорыв: внезапная сообразительность",
        "трин": "свежий импульс: новые игры, идеи",
        "квадрат": "сбой режима: беспокойство, «всё не так»",
        "оппозиция": "потрясение: резкая смена обстоятельств",
    },
    "neptune": {
        "соединение": "туман: рассеянность, «не здесь»",
        "секстиль": "чувствительность: эмпатия, мягкость",
        "трин": "вдохновение: тихая радость, мечтательность",
        "квадрат": "путаница: страхи, дезориентация",
        "оппозиция": "иллюзия: сложно понять, чего хочет",
    },
    "pluto": {
        "соединение": "трансформация: глубинные перемены в поведении",
        "секстиль": "перезагрузка: тихая, но важная",
        "трин": "сила: уверенность, «понял себя»",
        "квадрат": "кризис: напряжённый период, перестройка",
        "оппозиция": "перелом: «до и после»",
    },
}

# что натальная планета значит для питомца (в винительном падеже: «к натальному ...»)
NATAL_MEANING = {
    "sun": ("Солнцу", "характеру"),
    "moon": ("Луне", "эмоциям"),
    "mercury": ("Меркурию", "общению"),
    "venus": ("Венере", "привязанности"),
    "mars": ("Марсу", "энергии"),
    "ascendant": ("Асценденту", "поведению с миром"),
}


def build_transit_forecast(transits_data: dict) -> dict:
    """Превращает сырые транзиты в человекочитаемый помесячный прогноз.

    Возвращает:
      year_themes: список тем года (как есть)
      months: список dicts с month_name + текст прогноза + ключевые акценты
    """
    months_out = []
    for m in transits_data["months"]:
        # собираем акценты месяца: только те, что с аспектами к натальным планетам
        accents = []
        for a in m["activities"]:
            if not a["aspects_to_natal"]:
                continue
            planet_en_key = None
            for k, (name, _, _) in TRANSIT_THEMES.items():
                if name == a["planet"]:
                    planet_en_key = k; break
            for asp in a["aspects_to_natal"]:
                reading = ASPECT_READINGS.get(planet_en_key, {}).get(asp["aspect"], "влияние")
                natal_name, natal_mean = NATAL_MEANING.get(asp["natal_planet"], (asp["natal_planet"], "поведению"))
                accents.append({
                    "glyph": a["glyph"],
                    "planet": a["planet"],
                    "sign": a["sign"],
                    "aspect": asp["aspect"],
                    "natal_planet": asp["natal_planet"],
                    "natal_name": natal_name,
                    "reading": f"{a['planet']} делает {asp['aspect']} к натальному {natal_name} ({natal_mean}): {reading}",
                })

        # формируем текст месяца
        if accents:
            parts = [f"{acc['glyph']} {acc['reading']}." for acc in accents[:3]]
            text = " ".join(parts)
            if len(accents) > 3:
                text += f" И ещё {len(accents) - 3} менее значимых влияний."
        else:
            # нет сильных аспектов — смотрим, в каком доме стоят планеты
            house_mentions = []
            for a in m["activities"]:
                if a["house"]:
                    house_mentions.append(f"{a['glyph']} {a['planet']} в сфере «{a['house_theme']}»")
            if house_mentions:
                text = "Спокойный месяц. Активные сферы: " + "; ".join(house_mentions[:3]) + "."
            else:
                text = "Спокойный месяц без ярких влияний."

        months_out.append({
            "month": m["month"],
            "month_name": m["month_name"],
            "text": text,
            "accents": accents,
        })

    return {
        "year": transits_data["year"],
        "year_themes": transits_data["year_themes"],
        "months": months_out,
        "note": transits_data["note"],
    }


if __name__ == "__main__":
    # smoke-тест
    chart = calculate_natal_chart(2020, 3, 25, 55.75, 37.61, "Europe/Moscow")
    t = calculate_transits_2027(chart, 55.75, 37.61, "Europe/Moscow")
    print(f"=== Транзиты 2027 для карты (Солнце {chart['planets']['sun']['sign']}) ===")
    print(f"месяцев: {len(t['months'])}")
    for m in t["months"][:3]:
        print(f"\n{m['month_name']}:")
        for a in m["activities"]:
            asps = ", ".join(f"{x['aspect']}→{x['natal_planet']}" for x in a["aspects_to_natal"])
            print(f"  {a['glyph']} {a['planet']} в {a['sign']} (дом {a['house']}, {a['house_theme'][:30]}...)")
            if asps:
                print(f"    аспекты: {asps}")
    print(f"\n... всего активностей в году: {sum(len(m['activities']) for m in t['months'])}")
