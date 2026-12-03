"""Тесты HTTP-клиентов Open-Meteo на моках respx."""

from __future__ import annotations

import httpx
import pytest
import respx

from mcp_example.client import ForecastClient, GeocodingClient
from mcp_example.errors import CityNotFoundError, UpstreamApiError
from mcp_example.models import Location

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

LOCATION = Location(
    name="Berlin",
    latitude=52.52,
    longitude=13.42,
    timezone="Europe/Berlin",
    country="Germany",
)


@pytest.mark.asyncio
async def test_geocoding_returns_location(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(GEO_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("geocoding_berlin.json"))
        )

        location = await GeocodingClient().search("Berlin")

    assert location.name == "Berlin"
    assert location.latitude == 52.52437
    assert location.longitude == 13.41053
    assert location.timezone == "Europe/Berlin"
    assert location.country == "Germany"


@pytest.mark.asyncio
async def test_geocoding_raises_when_city_missing(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(GEO_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("geocoding_empty.json"))
        )

        with pytest.raises(CityNotFoundError, match="City not found: Atlantis"):
            await GeocodingClient().search("Atlantis")


@pytest.mark.asyncio
async def test_geocoding_maps_client_error() -> None:
    with respx.mock as mock:
        mock.get(GEO_URL).mock(return_value=httpx.Response(404))

        with pytest.raises(UpstreamApiError, match="404"):
            await GeocodingClient().search("Berlin")


@pytest.mark.asyncio
async def test_current_weather(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(
                200, json=fixture_loader("forecast_current_berlin.json")
            )
        )

        weather = await ForecastClient().current(LOCATION)

    assert weather.city == "Berlin"
    assert weather.temp_c == 2.4
    assert weather.wind_kmh == 11.5
    assert weather.condition == "Overcast"


@pytest.mark.asyncio
async def test_daily_forecast(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("forecast_daily_berlin.json"))
        )

        forecast = await ForecastClient().daily(LOCATION, 3)

    assert forecast.city == "Berlin"
    assert len(forecast.days) == 3
    assert forecast.days[0].date == "2026-12-02"
    assert forecast.days[0].temp_min == -0.4
    assert forecast.days[2].temp_max == 2.8


@pytest.mark.asyncio
async def test_time_info(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(
                200, json=fixture_loader("forecast_timezone_berlin.json")
            )
        )

        info = await ForecastClient().time_info(LOCATION)

    assert info.timezone == "Europe/Berlin"
    assert info.utc_offset_seconds == 3600


@pytest.mark.asyncio
async def test_retries_on_server_error() -> None:
    with respx.mock as mock:
        route = mock.get(FORECAST_URL).mock(return_value=httpx.Response(503))

        with pytest.raises(UpstreamApiError, match="503"):
            await ForecastClient().current(LOCATION)

    assert route.call_count == 2
