"""HTTP-клиенты Open-Meteo: геокодирование и прогнозы."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from .errors import CityNotFoundError, UpstreamApiError
from .models import CurrentWeather, DailyForecast, DayForecast, Location, TimezoneInfo
from .weather_codes import describe

_MAX_ATTEMPTS = 2
_RETRY_DELAY = 0.2


class _BaseOpenMeteoClient:
    """Общая логика HTTP-запросов и обработки ошибок."""

    def __init__(self, base_url: str, timeout: float = 15.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        last_error: Exception | None = None

        for attempt in range(1, _MAX_ATTEMPTS + 1):
            try:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    response = await client.get(url, params=params)
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt < _MAX_ATTEMPTS:
                    await asyncio.sleep(_RETRY_DELAY * attempt)
                    continue
                raise UpstreamApiError(f"Open-Meteo request failed: {exc}") from exc

            if response.status_code >= 500:
                last_error = UpstreamApiError(
                    f"Upstream API error: {response.status_code}"
                )
                if attempt < _MAX_ATTEMPTS:
                    await asyncio.sleep(_RETRY_DELAY * attempt)
                    continue
                raise last_error

            if response.status_code >= 400:
                raise UpstreamApiError(
                    f"Upstream API error: {response.status_code}"
                )

            try:
                payload = response.json()
            except ValueError as exc:
                raise UpstreamApiError("Upstream API returned invalid JSON") from exc

            if not isinstance(payload, dict):
                raise UpstreamApiError("Upstream API returned unexpected payload")
            return payload

        raise UpstreamApiError(f"Open-Meteo request failed: {last_error}")


class GeocodingClient(_BaseOpenMeteoClient):
    """Клиент геокодирования: название города -> координаты и часовой пояс."""

    def __init__(
        self,
        base_url: str = "https://geocoding-api.open-meteo.com/v1",
        timeout: float = 15.0,
        language: str = "ru",
    ) -> None:
        super().__init__(base_url=base_url, timeout=timeout)
        self._language = language

    async def search(self, name: str, count: int = 1) -> Location:
        payload = await self._get(
            "/search",
            {
                "name": name,
                "count": count,
                "language": self._language,
                "format": "json",
            },
        )

        results = payload.get("results") or []
        if not results:
            raise CityNotFoundError(f"City not found: {name}")

        item = results[0]
        try:
            latitude = float(item["latitude"])
            longitude = float(item["longitude"])
        except (KeyError, TypeError, ValueError) as exc:
            raise UpstreamApiError("Geocoding API returned invalid coordinates") from exc

        return Location(
            name=str(item.get("name") or name),
            latitude=latitude,
            longitude=longitude,
            timezone=str(item.get("timezone") or "UTC"),
            country=item.get("country"),
        )


class ForecastClient(_BaseOpenMeteoClient):
    """Клиент погоды и прогноза Open-Meteo."""

    def __init__(
        self,
        base_url: str = "https://api.open-meteo.com/v1",
        timeout: float = 15.0,
    ) -> None:
        super().__init__(base_url=base_url, timeout=timeout)

    def _coords(self, location: Location) -> dict[str, Any]:
        return {
            "latitude": location.latitude,
            "longitude": location.longitude,
            "timezone": location.timezone or "auto",
        }

    async def current(self, location: Location) -> CurrentWeather:
        payload = await self._get(
            "/forecast",
            {
                **self._coords(location),
                "current": "temperature_2m,wind_speed_10m,weather_code",
                "wind_speed_unit": "kmh",
            },
        )

        current = payload.get("current") or {}
        if "temperature_2m" not in current:
            raise UpstreamApiError("Forecast API returned no current weather")

        try:
            temperature = float(current["temperature_2m"])
            wind_speed = float(current.get("wind_speed_10m") or 0.0)
            weather_code = int(current.get("weather_code") or 0)
        except (TypeError, ValueError) as exc:
            raise UpstreamApiError("Forecast API returned invalid current weather") from exc

        return CurrentWeather(
            city=location.name,
            temp_c=temperature,
            wind_kmh=wind_speed,
            condition=describe(weather_code),
        )

    async def daily(self, location: Location, days: int) -> DailyForecast:
        payload = await self._get(
            "/forecast",
            {
                **self._coords(location),
                "daily": "temperature_2m_max,temperature_2m_min",
                "forecast_days": days,
            },
        )

        daily = payload.get("daily") or {}
        dates = daily.get("time") or []
        maxima = daily.get("temperature_2m_max") or []
        minima = daily.get("temperature_2m_min") or []

        forecast_days: list[DayForecast] = []
        for date, temp_max, temp_min in zip(dates, maxima, minima):
            if date is None or temp_max is None or temp_min is None:
                continue
            forecast_days.append(
                DayForecast(
                    date=str(date),
                    temp_min=float(temp_min),
                    temp_max=float(temp_max),
                )
            )

        if not forecast_days:
            raise UpstreamApiError("Forecast API returned no daily forecast")

        return DailyForecast(city=location.name, days=forecast_days)

    async def time_info(self, location: Location) -> TimezoneInfo:
        payload = await self._get(
            "/forecast",
            {
                **self._coords(location),
                "current": "temperature_2m",
            },
        )

        offset = payload.get("utc_offset_seconds")
        if offset is None:
            raise UpstreamApiError("Forecast API returned no utc_offset_seconds")

        try:
            offset_seconds = int(offset)
        except (TypeError, ValueError) as exc:
            raise UpstreamApiError("Forecast API returned invalid utc offset") from exc

        return TimezoneInfo(
            timezone=str(payload.get("timezone") or location.timezone or "UTC"),
            utc_offset_seconds=offset_seconds,
        )


__all__ = ["ForecastClient", "GeocodingClient"]
