"""Тесты инструмента get_current_weather."""

from __future__ import annotations

import httpx
import pytest
import respx

from mcp_example.errors import CityNotFoundError, InvalidArgumentError
from mcp_example.models import CurrentWeather
from mcp_example.tools.current_weather import get_current_weather

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


@pytest.mark.asyncio
async def test_returns_expected_json(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(GEO_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("geocoding_berlin.json"))
        )
        mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(
                200, json=fixture_loader("forecast_current_berlin.json")
            )
        )

        result = await get_current_weather("Berlin")

    assert result == CurrentWeather(
        city="Berlin",
        temp_c=2.4,
        wind_kmh=11.5,
        condition="Overcast",
    )


@pytest.mark.asyncio
async def test_geocoding_result_is_cached(fixture_loader) -> None:
    with respx.mock as mock:
        geo_route = mock.get(GEO_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("geocoding_berlin.json"))
        )
        mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(
                200, json=fixture_loader("forecast_current_berlin.json")
            )
        )

        await get_current_weather("Berlin")
        await get_current_weather("  berlin  ")

    assert geo_route.call_count == 1


@pytest.mark.asyncio
async def test_empty_city_is_rejected() -> None:
    with pytest.raises(InvalidArgumentError, match="city must not be empty"):
        await get_current_weather("   ")


@pytest.mark.asyncio
async def test_unknown_city_is_reported(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(GEO_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("geocoding_empty.json"))
        )

        with pytest.raises(CityNotFoundError, match="City not found: Atlantis"):
            await get_current_weather("Atlantis")
