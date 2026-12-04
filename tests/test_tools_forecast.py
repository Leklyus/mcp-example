"""Тесты инструмента get_forecast."""

from __future__ import annotations

import httpx
import pytest
import respx

from mcp_example.errors import InvalidArgumentError
from mcp_example.models import DailyForecast, DayForecast
from mcp_example.tools.forecast import get_forecast

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


@pytest.mark.asyncio
async def test_returns_daily_forecast(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(GEO_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("geocoding_berlin.json"))
        )
        mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("forecast_daily_berlin.json"))
        )

        result = await get_forecast("Berlin", days=3)

    assert result == DailyForecast(
        city="Berlin",
        days=[
            DayForecast(date="2026-12-02", temp_min=-0.4, temp_max=4.1),
            DayForecast(date="2026-12-03", temp_min=-1.2, temp_max=3.5),
            DayForecast(date="2026-12-04", temp_min=-2.0, temp_max=2.8),
        ],
    )


@pytest.mark.asyncio
async def test_default_days_is_three(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(GEO_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("geocoding_berlin.json"))
        )
        forecast_route = mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("forecast_daily_berlin.json"))
        )

        await get_forecast("Berlin")

    request = forecast_route.calls[0].request
    assert request.url.params["forecast_days"] == "3"


@pytest.mark.asyncio
@pytest.mark.parametrize("days", [0, -1, 17, 100])
async def test_invalid_days_is_rejected(days: int) -> None:
    with pytest.raises(InvalidArgumentError, match="days must be between"):
        await get_forecast("Berlin", days=days)
