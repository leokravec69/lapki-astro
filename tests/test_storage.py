"""tests/test_storage.py — тесты SQLite-хранилища обезличенных расчётов."""
import os, sys, tempfile
import pytest

_tmpdir = tempfile.mkdtemp(prefix="pet-astro-test-")
os.environ["PET_ASTRO_DB_PATH"] = os.path.join(_tmpdir, "test.db")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

import storage
from storage import save_reading, get_stats, get_recent, get_reading, init_db


@pytest.fixture(scope="module", autouse=True)
def _fresh_db():
    init_db()
    yield
    try:
        os.remove(os.environ["PET_ASTRO_DB_PATH"])
        os.rmdir(_tmpdir)
    except OSError:
        pass


def test_save_and_count():
    assert get_stats()["total"] == 0
    rid = save_reading("dog", "Рыбы", "Стрелец")
    assert rid == 1
    save_reading("cat", "Овен", "Козерог")
    assert get_stats()["total"] == 2


def test_stats_grouping():
    save_reading("dog", "Козерог", "Скорпион")
    s = get_stats()
    assert s["by_species"] == {"dog": 2, "cat": 1}
    assert s["by_sun_sign"]["Рыбы"] == 1
    assert s["by_moon_sign"]["Стрелец"] == 1
    assert s["today"] == 3
    assert s["by_source"] == {"horoscope": 3}


def test_source_pdf():
    save_reading("dog", "Рыбы", "Лев", source="pdf")
    assert get_stats()["by_source"]["pdf"] == 1


def test_recent_order_and_fields():
    items = get_recent(10)
    assert len(items) == 4
    assert items[0]["source"] == "pdf"
    assert set(items[0].keys()) == {
        "id", "created_at", "species", "sun_sign", "moon_sign",
        "source", "content_version",
    }


def test_schema_has_no_pii_columns():
    """В схеме нет клички и даты рождения."""
    import sqlite3
    con = sqlite3.connect(os.environ["PET_ASTRO_DB_PATH"])
    cols = {r[1] for r in con.execute("PRAGMA table_info(readings)")}
    con.close()
    assert "pet_name" not in cols
    assert "birth_date" not in cols
    assert "horoscope_json" in cols


def test_bad_species_and_source_fallback():
    save_reading("dragon", "Близнецы", "Весы", source="evil")
    items = get_recent(1)
    assert items[0]["species"] == "other"
    assert items[0]["source"] == "horoscope"


def test_limit_bounds():
    assert len(get_recent(1000)) == 5
    assert len(get_recent(0)) == 1


def test_save_and_get_full_json():
    import json as _json
    payload = {"species": "cat", "chart": {"planets": {"sun": {"sign": "Лев"}}}}
    rid = save_reading("cat", "Козерог", "Близнецы",
                       horoscope_json=_json.dumps(payload, ensure_ascii=False),
                       content_version="2027-v1")
    item = get_reading(rid)
    assert item is not None
    assert item["horoscope"]["chart"]["planets"]["sun"]["sign"] == "Лев"
    assert item["content_version"] == "2027-v1"


def test_get_reading_without_json_and_missing():
    rid = save_reading("dog", "Козерог", "Весы")
    item = get_reading(rid)
    assert item["horoscope"] is None
    assert get_reading(999999) is None
    assert len(get_recent(2)) == 2
