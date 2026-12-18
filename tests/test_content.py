"""tests/test_content.py — структурные проверки JSON-контента."""
import json
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "api", "data")


def _load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def test_planet_coverage_and_uniqueness():
    rows = _load("planets.json")
    planets = ["sun", "moon", "mercury", "venus", "mars"]
    signs = ["Овен", "Телец", "Близнецы", "Рак", "Лев", "Дева",
             "Весы", "Скорпион", "Стрелец", "Козерог", "Водолей", "Рыбы"]
    species = ["dog", "cat", "other"]
    assert len(rows) == 180
    assert {r["planet"] for r in rows} == set(planets)
    assert {r["species"] for r in rows} == set(species)
    keys = {(r["planet"], r["sign"], r["species"]) for r in rows}
    assert len(keys) == 180
    for p in planets:
        for s in signs:
            for sp in species:
                assert (p, s, sp) in keys
    assert len({r["text"] for r in rows}) == 180


def test_other_is_species_neutral():
    rows = [r for r in _load("planets.json") if r["species"] == "other"]
    bad = re.compile(r"\b(?:собак\w*|пёс\w*|пса\w*|кош\w*|кот(?:а|у|ом|е|ы|ов)?|мяу\w*|лай\w*|поводок\w*|хвост\w*|шерст\w*|лап(?:а|ы|у|ой|ам|ами|ах)?)\b", re.I)
    for r in rows:
        assert not bad.search(r["text"]), (r["planet"], r["sign"], r["text"])


def test_aspects_complete_and_neutral():
    data = _load("aspects.json")
    pairs = {f"{a}-{b}" for a, b in __import__("itertools").combinations(
        ["sun", "moon", "mercury", "venus", "mars"], 2)}
    for q in ["flowing", "tense", "neutral"]:
        assert set(data["modifiers"][q]) == pairs
    bad = re.compile(r"\b(?:собак\w*|пёс\w*|пса\w*|кош\w*|кот(?:а|у|ом|е|ы|ов)?|мяу\w*|лай\w*|поводок\w*|хвост\w*|шерст\w*|лап(?:а|ы|у|ой|ам|ами|ах)?)\b", re.I)
    for q, vals in data["modifiers"].items():
        for k, text in vals.items():
            assert not bad.search(text), (q, k, text)


def test_forecast_and_fun_cover_all_signs():
    signs = {"Овен", "Телец", "Близнецы", "Рак", "Лев", "Дева",
             "Весы", "Скорпион", "Стрелец", "Козерог", "Водолей", "Рыбы"}
    assert set(_load("forecast_2027.json")["forecasts"]) == signs
    assert set(_load("fun.json")["signs"]) == signs


def test_moon_daily_coverage():
    data = _load("moon_daily.json")
    assert len(data["signs"]) == 12
    assert len(data["phases"]) == 8
    assert all(data["signs"].values())
    assert all(p["name"] and p["text"] for p in data["phases"].values())
