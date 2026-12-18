"""storage.py — SQLite-хранилище обезличенных гороскопов + статистика.

Хранится только то, что нужно для улучшения качества:
вид, знаки, источник, версия контента, обезличенный JSON ответа
(без клички, даты, места, IP, SVG, градусов/орбов).

Старые БД с полями pet_name/birth_date мигрируются: PII и старые
horoscope_json удаляются (создаётся новая таблица только со сводкой).
"""
from __future__ import annotations
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # pet-astro/
DB_PATH = os.environ.get("PET_ASTRO_DB_PATH", os.path.join(BASE_DIR, "data", "readings.db"))

_SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT NOT NULL,          -- ISO 8601 UTC
    species     TEXT NOT NULL,          -- dog | cat | other
    sun_sign    TEXT NOT NULL,
    moon_sign   TEXT NOT NULL,
    source      TEXT NOT NULL DEFAULT 'horoscope',  -- horoscope | pdf
    content_version TEXT,               -- например 2027-v1
    horoscope_json TEXT                 -- обезличенный JSON без chart_svg
);
CREATE INDEX IF NOT EXISTS idx_readings_created ON readings (created_at);
"""


@contextmanager
def _conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA journal_mode=WAL")
        yield con
        con.commit()
    finally:
        con.close()


def _migrate_legacy(con) -> None:
    """Убирает старую схему с pet_name/birth_date и старым JSON.

    Старые тексты могли содержать кличку/дату и производные от даты поля,
    поэтому переносим только агрегаты. Сами старые тексты не сохраняем.
    """
    con.execute("DROP INDEX IF EXISTS idx_readings_created")
    con.execute("ALTER TABLE readings RENAME TO readings_legacy")
    con.executescript(_SCHEMA)
    con.execute(
        "INSERT INTO readings (created_at, species, sun_sign, moon_sign, source, content_version) "
        "SELECT created_at, "
        "       CASE WHEN species IN ('dog','cat','other') THEN species ELSE 'other' END, "
        "       sun_sign, moon_sign, "
        "       CASE WHEN source IN ('horoscope','pdf') THEN source ELSE 'horoscope' END, "
        "       'legacy' "
        "FROM readings_legacy"
    )
    con.commit()
    con.execute("DROP TABLE IF EXISTS readings_legacy")
    con.commit()


def init_db() -> None:
    with _conn() as con:
        existing = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='readings'"
        ).fetchone()
        if existing:
            cols = {r[1] for r in con.execute("PRAGMA table_info(readings)")}
            if "pet_name" in cols or "birth_date" in cols:
                _migrate_legacy(con)
            else:
                con.executescript(_SCHEMA)
                if "content_version" not in cols:
                    con.execute("ALTER TABLE readings ADD COLUMN content_version TEXT")
                # если предыдущая миграция оставила старую таблицу с PII — удалить
                con.execute("DROP TABLE IF EXISTS readings_legacy")
        else:
            con.executescript(_SCHEMA)


def save_reading(species: str, sun_sign: str, moon_sign: str,
                 source: str = "horoscope",
                 horoscope_json: str | None = None,
                 content_version: str = "2027-v2") -> int:
    """Записать обезличенный расчёт. Возвращает id строки.

    pet_name/birth_date в API больше не передаются и не хранятся.
    """
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO readings (created_at, species, sun_sign, moon_sign, source, content_version, horoscope_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                species if species in {"dog", "cat", "other"} else "other",
                sun_sign,
                moon_sign,
                source if source in {"horoscope", "pdf"} else "horoscope",
                content_version,
                horoscope_json,
            ),
        )
        return cur.lastrowid


def get_stats() -> dict:
    """Сводная статистика: сколько и каких гороскопов сгенерировано."""
    with _conn() as con:
        total = con.execute("SELECT COUNT(*) FROM readings").fetchone()[0]

        def _group(col: str) -> dict:
            rows = con.execute(
                f"SELECT {col} AS k, COUNT(*) AS n FROM readings GROUP BY {col} ORDER BY n DESC"
            ).fetchall()
            return {r["k"]: r["n"] for r in rows}

        by_source = _group("source")

        by_day = {
            r["day"]: r["n"]
            for r in con.execute(
                "SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS n "
                "FROM readings GROUP BY day ORDER BY day DESC LIMIT 14"
            ).fetchall()
        }
        today = datetime.now(timezone.utc).date().isoformat()
        today_n = con.execute(
            "SELECT COUNT(*) FROM readings WHERE substr(created_at, 1, 10) = ?",
            (today,),
        ).fetchone()[0]

        return {
            "total": total,
            "today": today_n,
            "by_species": _group("species"),
            "by_sun_sign": _group("sun_sign"),
            "by_moon_sign": _group("moon_sign"),
            "by_source": by_source,
            "by_content_version": _group("content_version"),
            "last_14_days": dict(sorted(by_day.items())),
        }


def get_recent(limit: int = 50) -> list[dict]:
    """Последние N обезличенных расчётов (новые сверху)."""
    limit = max(1, min(int(limit), 200))
    with _conn() as con:
        rows = con.execute(
            "SELECT id, created_at, species, sun_sign, moon_sign, source, content_version "
            "FROM readings ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_reading(reading_id: int) -> dict | None:
    """Один расчёт по id, включая сохранённый обезличенный JSON."""
    with _conn() as con:
        row = con.execute(
            "SELECT id, created_at, species, sun_sign, moon_sign, source, content_version, horoscope_json "
            "FROM readings WHERE id = ?",
            (int(reading_id),),
        ).fetchone()
    if row is None:
        return None
    result = dict(row)
    if result.get("horoscope_json"):
        try:
            import json
            result["horoscope"] = json.loads(result.pop("horoscope_json"))
        except (ValueError, TypeError):
            result["horoscope"] = None
    else:
        result["horoscope"] = None
    return result


if __name__ == "__main__":
    init_db()
    rid = save_reading("dog", "Рыбы", "Стрелец")
    print("записан id:", rid)
    print("stats:", get_stats())
    print("recent:", get_recent(5))
