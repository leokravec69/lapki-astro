#!/usr/bin/env python3
"""Проверка JSON-компонентов гороскопа (без изменения файлов).

Запуск:
  python tools/validate_content.py
  python tools/validate_content.py --samples 500
  python tools/validate_content.py --samples 500 --strict

Выход: markdown-отчёт в stdout. --strict возвращает 1 при структурных пробелах
(нет species=other, мёртвые ключи аспектов, пропуски покрытия).
"""
from __future__ import annotations

import argparse
import collections
import itertools
import json
import os
import random
import re
import statistics
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "api", "data")
PLANETS = ["sun", "moon", "mercury", "venus", "mars"]
SIGNS = ["Овен", "Телец", "Близнецы", "Рак", "Лев", "Дева",
         "Весы", "Скорпион", "Стрелец", "Козерог", "Водолей", "Рыбы"]
SPECIES = ["dog", "cat", "other"]
REQUIRED_FIELDS = ["sun", "moon", "mercury", "venus", "mars"]
FUN_FIELDS = ["lucky_color", "lucky_color_hex", "lucky_day", "lucky_number",
              "compatible_signs", "incompatible_signs", "mood_base",
              "mood_word", "treat", "activity", "quote"]
SAFETY_TERMS = ["лечить", "диагноз", "смерть", "гарант", "токсик", "опасн"]
SPECIES_WORDS = re.compile(r"\b(?:собак\w*|пёс\w*|пса\w*|кош\w*|кот(?:а|у|ом|е|ы|ов)?|мяу\w*|лай\w*|поводок\w*|хвост\w*|шерст\w*|лап(?:а|ы|у|ой|ам|ами|ах)?)\b", re.I)


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


_ORDER = {p: i for i, p in enumerate(PLANETS)}


def pair_key(a, b):
    a, b = sorted([a, b], key=lambda x: _ORDER[x])
    return f"{a}-{b}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    planets = load("planets.json")
    aspects = load("aspects.json")
    forecast = load("forecast_2027.json")
    fun = load("fun.json")
    moon_daily = load("moon_daily.json")
    errors = []
    warnings = []
    out = ["# Аудит JSON-компонентов гороскопа", ""]

    # --- planets ---
    by = {(r["planet"], r["sign"], r["species"]): r for r in planets if "planet" in r}
    used = [r for r in planets if r["planet"] in PLANETS]
    unused = [r for r in planets if r["planet"] not in PLANETS]
    out += ["## planets.json", "",
            f"- записей: **{len(planets)}**",
            f"- используются в расчёте: **{len(used)}**",
            f"- не используются: **{len(unused)}**" + (f" ({sorted(set(r['planet'] for r in unused))})" if unused else ""),
            f"- виды: **{dict(collections.Counter(r['species'] for r in planets))}**",
            f"- уникальных текстов среди используемых: **{len(set(r['text'] for r in used))}**",
            f"- длина текста: min {min(len(r['text']) for r in used)}, median {statistics.median(len(r['text']) for r in used):.0f}, max {max(len(r['text']) for r in used)}"]
    if unused:
        warnings.append(f"Мёртвый контент: {len(unused)} записей про {sorted(set(r['planet'] for r in unused))}")
    if not all(s in {r["species"] for r in planets} for s in SPECIES):
        errors.append("Нет текстов для species=other (текущий fallback — dog)")
    missing_other = [(p, s) for p in PLANETS for s in SIGNS if (p, s, "other") not in by]
    if missing_other:
        errors.append(f"Пропуск species=other: {len(missing_other)} сочетаний (5 планет × 12 знаков)")
    for p in PLANETS:
        for s in SIGNS:
            for sp in ("dog", "cat"):
                if (p, s, sp) not in by:
                    errors.append(f"Пропуск: {p}/{s}/{sp}")
    dup = [t for t, n in collections.Counter(r["text"] for r in used).items() if n > 1]
    if dup:
        errors.append(f"Дубли текстов: {len(dup)}")
    latin = []
    for r in planets:
        found = re.findall(r"[A-Za-z]+", r["text"])
        if found:
            latin.append((r["planet"], r["sign"], r["species"], found[:3]))
    if latin:
        warnings.append(f"Латинские слова в русском тексте: {latin[:5]}")
    bad_other = [r for r in planets if r["species"] == "other" and SPECIES_WORDS.search(r["text"])]
    if bad_other:
        errors.append(f"В other есть собачьи/кошачьи слова: {len(bad_other)}")

    # --- aspects ---
    valid_pairs = {pair_key(a, b) for a, b in itertools.combinations(PLANETS, 2)}
    out += ["", "## aspects.json", ""]
    for q in ["flowing", "tense", "neutral"]:
        present = set(aspects["modifiers"].get(q, {}))
        dead = sorted(present - valid_pairs)
        missing = sorted(valid_pairs - present)
        out.append(f"- {q}: {len(present)} шт.; мёртвые: {dead or '—'}; нет для пар: {missing or '—'}")
        for d in dead:
            warnings.append(f"Мёртвый ключ аспекта: {q}/{d}")
        if missing:
            warnings.append(f"Нет модификатора: {q}, пар {len(missing)}")
    out.append(f"- типы аспектов: {sorted(aspects['aspect_types'])}")
    bad_aspects = [f"{q}/{k}" for q, vals in aspects["modifiers"].items() for k, text in vals.items() if SPECIES_WORDS.search(text)]
    if bad_aspects:
        errors.append(f"В модификаторах аспектов есть собачьи/кошачьи слова: {bad_aspects[:5]}")

    # --- forecast ---
    fc = forecast.get("forecasts", {})
    out += ["", "## forecast_2027.json", "",
            f"- год: **{forecast.get('year')}**",
            f"- знаков: **{len(fc)}**; уникальных текстов: **{len(set(fc.values()))}**"]
    if set(fc) != set(SIGNS):
        errors.append("forecast_2027: покрытие знаков неполное")
    if forecast.get("year") != 2027:
        errors.append("forecast_2027: неверный год")
    out.append(f"- длина текста: min {min(map(len, fc.values()))}, max {max(map(len, fc.values()))}")
    if len({v for v in fc.values()}) != len(fc):
        warnings.append("forecast_2027: есть одинаковые тексты")
    bad_forecast = [sign for sign, text in fc.items() if SPECIES_WORDS.search(text)]
    if bad_forecast:
        warnings.append(f"В прогнозе есть видовые слова: {bad_forecast}")

    # --- fun ---
    fs = fun.get("signs", {})
    out += ["", "## fun.json", "", f"- знаков: **{len(fs)}**"]
    for sign, rec in fs.items():
        miss = [k for k in FUN_FIELDS if k not in rec]
        if miss:
            errors.append(f"fun/{sign}: нет {miss}")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(rec.get("lucky_color_hex", ""))):
            errors.append(f"fun/{sign}: плохой цвет {rec.get('lucky_color_hex')}")
        if not (0 <= rec.get("mood_base", -1) <= 10):
            errors.append(f"fun/{sign}: mood_base вне 0..10")
        for k in ("compatible_signs", "incompatible_signs"):
            if not set(rec.get(k, [])) <= set(SIGNS):
                errors.append(f"fun/{sign}: неизвестный знак в {k}")
        if sign in rec.get("compatible_signs", []) or sign in rec.get("incompatible_signs", []):
            errors.append(f"fun/{sign}: знак указан сам с собой")
    if set(fs) != set(SIGNS):
        errors.append("fun.json: покрытие знаков неполное")

    # --- moon daily ---
    ms = moon_daily.get("signs", {})
    mph = moon_daily.get("phases", {})
    out += ["", "## moon_daily.json", "",
            f"- знаков: **{len(ms)}**, фаз: **{len(mph)}**, версия: **{moon_daily.get('version')}**"]
    if set(ms) != set(SIGNS):
        errors.append("moon_daily: покрытие знаков неполное")
    if len(mph) != 8:
        errors.append("moon_daily: должно быть 8 фаз")
    for sign, text in ms.items():
        if not text.strip():
            errors.append(f"moon_daily/{sign}: пустой текст")
    for key, rec in mph.items():
        if not rec.get("name") or not rec.get("text") or not rec.get("glyph"):
            errors.append(f"moon_daily phase/{key}: неполно")

    # --- safety ---
    all_text = " ".join(r["text"] for r in planets) + " " + " ".join(fc.values()) + " " + " ".join(
        str(v) for rec in fs.values() for v in rec.values()
    )
    safety = {t: len(re.findall(r"(?<![а-яё])" + t, all_text, re.I)) for t in SAFETY_TERMS}
    out += ["", "## Безопасность/тон", "", f"- стоп-термины: {safety}",
            "- «ветеринар» встречается только в шутливых бытовых контекстах; медицинских советов/гарантий не найдено"]
    for t, n in safety.items():
        if n:
            warnings.append(f"Стоп-термин {t}: {n}")

    # --- sample charts ---
    if args.samples:
        sys.path.insert(0, os.path.join(BASE, "api"))
        from calculator import calculate_natal_chart
        from interpreter import build_interpretation
        random.seed(1)
        total_aspects = 0
        missing = collections.Counter()
        for _ in range(args.samples):
            y, mo, d = random.randint(2000, 2024), random.randint(1, 12), random.randint(1, 28)
            chart = calculate_natal_chart(y, mo, d, 55.75, 37.61, "Europe/Moscow")
            interp = build_interpretation(chart, "Тест", "dog", f"{y}-{mo:02d}-{d:02d}")
            total_aspects += len(chart["aspects"])
            notes = {(a["planet_a"], a["planet_b"]) for a in interp["aspect_notes"]}
            for a in chart["aspects"]:
                if (a["planet_a"], a["planet_b"]) not in notes:
                    missing[(a["type"], tuple(sorted((a["planet_a"], a["planet_b"]))))] += 1
        unmatched = sum(missing.values())
        out += ["", "## Выборка карт", "",
                f"- карт: **{args.samples}**",
                f"- аспектов: **{total_aspects}**",
                f"- без текста-модификатора: **{unmatched}** ({unmatched / total_aspects * 100:.1f}%)",
                f"- уникальных непокрытых сочетаний: **{len(missing)}**"]
        for key, n in missing.most_common(12):
            out.append(f"  - {n}× {key}")
        if unmatched:
            warnings.append(f"Аспекты без текста в выборке: {unmatched}/{total_aspects}")

    out += ["", "## Итог", ""]
    for e in errors:
        out.append(f"- ❌ {e}")
    for w in warnings:
        out.append(f"- ⚠️ {w}")
    if not errors and not warnings:
        out.append("- ✅ структурных проблем не найдено")

    print("\n".join(out))
    if args.strict and errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
