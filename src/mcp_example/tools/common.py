"""Общие помощники инструментов: геокодирование и определение часового пояса."""

from __future__ import annotations

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..cache import TTLCache
from ..client import ForecastClient, GeocodingClient
from ..config import Settings, get_settings
from ..errors import InvalidArgumentError
from ..models import Location

_cache: TTLCache[Location] | None = None
_cache_ttl: float | None = None


def _get_cache(settings: Settings) -> TTLCache[Location]:
    global _cache, _cache_ttl

    if _cache is None or _cache_ttl != settings.cache_ttl:
        _cache = TTLCache(settings.cache_ttl)
        _cache_ttl = settings.cache_ttl
    return _cache


def reset_cache() -> None:
    """Сбросить кеш геокодирования, используется в тестах."""

    global _cache, _cache_ttl

    _cache = None
    _cache_ttl = None


def build_forecast_client(settings: Settings | None = None) -> ForecastClient:
    """Создать клиент прогнозов по текущим настройкам."""

    current = settings or get_settings()
    return ForecastClient(
        base_url=current.open_meteo_forecast_url,
        timeout=current.http_timeout,
    )


async def resolve_city(city: str, settings: Settings | None = None) -> Location:
    """Превратить название города в координаты и часовой пояс."""

    current = settings or get_settings()
    normalized = (city or "").strip()
    if not normalized:
        raise InvalidArgumentError("city must not be empty")

    cache = _get_cache(current)
    key = normalized.casefold()
    cached = cache.get(key)
    if cached is not None:
        return cached

    client = GeocodingClient(
        base_url=current.open_meteo_geocoding_url,
        timeout=current.http_timeout,
        language=current.default_language,
    )
    location = await client.search(normalized)
    cache.set(key, location)
    return location


async def resolve_timezone(
    value: str,
    settings: Settings | None = None,
) -> tuple[str, Location | None]:
    """Определить IANA-часовой пояс по IANA-имени или названию города.

    Возвращает кортеж: имя часового пояса и Location, если потребовалось
    геокодирование города, иначе None.
    """

    raw = (value or "").strip()
    if not raw:
        raise InvalidArgumentError("timezone must not be empty")

    try:
        ZoneInfo(raw)
    except (ZoneInfoNotFoundError, ValueError):
        location = await resolve_city(raw, settings)
        return location.timezone or "UTC", location

    return raw, None


__all__ = [
    "build_forecast_client",
    "reset_cache",
    "resolve_city",
    "resolve_timezone",
]
