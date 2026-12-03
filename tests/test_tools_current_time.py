"""Тесты инструмента get_current_time."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from mcp_example.errors import InvalidArgumentError
from mcp_example.tools.current_time import format_utc_offset, get_current_time

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (0, "+00:00"),
        (3600, "+01:00"),
        (-18000, "-05:00"),
        (19800, "+05:30"),
        (-34200, "-09:30"),
    ],
)
def test_format_utc_offset(seconds: int, expected: str) -> None:
    assert format_utc_offset(seconds) == expected


@pytest.mark.asyncio
async def test_iana_timezone_needs_no_network() -> None:
    with respx.mock as mock:
        raw = await get_current_time("Europe/Moscow")
        calls = len(mock.calls)

    payload = json.loads(raw)
    assert calls == 0
    assert payload["timezone"] == "Europe/Moscow"
    assert payload["utc_offset"] == "+03:00"
    assert payload["datetime"].endswith("+03:00")


@pytest.mark.asyncio
async def test_city_is_resolved_to_timezone(fixture_loader) -> None:
    with respx.mock as mock:
        mock.get(GEO_URL).mock(
            return_value=httpx.Response(200, json=fixture_loader("geocoding_berlin.json"))
        )
        mock.get(FORECAST_URL).mock(
            return_value=httpx.Response(
                200, json=fixture_loader("forecast_timezone_berlin.json")
            )
        )

        raw = await get_current_time("Berlin")

    payload = json.loads(raw)
    assert payload["timezone"] == "Europe/Berlin"
    assert payload["utc_offset"] == "+01:00"
    assert payload["datetime"].endswith("+01:00")


@pytest.mark.asyncio
async def test_empty_timezone_is_rejected() -> None:
    with pytest.raises(InvalidArgumentError, match="timezone must not be empty"):
        await get_current_time("   ")
