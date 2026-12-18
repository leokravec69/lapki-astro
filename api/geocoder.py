"""geocoder.py — место → координаты + часовой пояс.

Использует Nominatim (OpenStreetMap) — бесплатно, без ключа.
Часовой пояс через timezonefinder — по координатам, оффлайн.
Кэш в памяти на время работы процесса.
"""
from __future__ import annotations
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderServiceError, GeocoderTimedOut
import time

# timezonefinder может отсутствовать — тогда работаем с дефолтной зоной.
# (Приложение в main.py всё равно использует фиксированные Москва/12:00.)
try:
    from timezonefinder import TimezoneFinder
    _tf = TimezoneFinder()
except ImportError:
    _tf = None

# Nominatim требует User-Agent (не-generic). Один экземпляр на процесс.
_geolocator = Nominatim(user_agent="pet-astro-mvp/1.0 (z.ai sandbox)", timeout=5)
_cache: dict[str, dict] = {}


class GeocodeError(Exception):
    """Место не найдено или сервис недоступен."""
    pass


def geocode(place: str) -> dict:
    """Принимает строку места (напр. 'Москва, Россия'), возвращает
    {lat, lon, tz_str, display_name}.

    Кэширует результат в памяти. Бросает GeocodeError при неудаче.
    """
    if not place or not place.strip():
        raise GeocodeError("Пустое название места")

    key = place.strip().lower()
    if key in _cache:
        return _cache[key]

    # Nominatim: 1 запрос/сек по политике. Спим чуть-чуть для вежливости.
    time.sleep(1.0)
    try:
        loc = _geolocator.geocode(place, language="ru", addressdetails=False)
    except GeocoderTimedOut:
        raise GeocodeError(f"Таймаут геокодинга для «{place}». Попробуйте ещё раз.")
    except GeocoderServiceError as e:
        raise GeocodeError(f"Сервис геокодинга недоступен: {e}")

    if loc is None:
        raise GeocodeError(f"Место «{place}» не найдено. Уточните название (город, страна).")

    lat, lon = float(loc.latitude), float(loc.longitude)
    if _tf is not None:
        tz_str = _tf.timezone_at(lat=lat, lng=lon)
        if not tz_str:
            # редко — точка в океане. Берём ближайшую зону.
            tz_str = _tf.closest_timezone_at(lat=lat, lng=lon) or "UTC"
    else:
        tz_str = "Europe/Moscow"  # timezonefinder не установлен

    result = {
        "lat": lat,
        "lon": lon,
        "tz_str": tz_str,
        "display_name": loc.address or place,
    }
    _cache[key] = result
    return result


if __name__ == "__main__":
    # быстрый smoke-тест
    for p in ["Москва, Россия", "Париж, Франция", "Владивосток, Россия"]:
        try:
            r = geocode(p)
            print(f"{p:30s} -> lat={r['lat']:.3f} lon={r['lon']:.3f} tz={r['tz_str']}")
        except GeocodeError as e:
            print(f"{p:30s} -> ERROR: {e}")
