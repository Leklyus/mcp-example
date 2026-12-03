"""Тесты логирования вызовов инструментов."""

from __future__ import annotations

import inspect
import logging

import pytest

from mcp_example.errors import InvalidArgumentError
from mcp_example.logging_utils import log_tool_call

LOGGER_NAME = "mcp_example.tools"


async def sample_tool(city: str, days: int = 3) -> str:
    """Тестовый инструмент."""

    return f"{city}:{days}"


@pytest.mark.asyncio
async def test_successful_call_is_logged(caplog) -> None:
    wrapped = log_tool_call(sample_tool)

    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        result = await wrapped("Berlin", days=2)

    assert result == "Berlin:2"
    assert "tool sample_tool called with city='Berlin', days=2" in caplog.text
    assert "tool sample_tool completed" in caplog.text


@pytest.mark.asyncio
async def test_failed_call_is_logged_and_reraised(caplog) -> None:
    @log_tool_call
    async def failing_tool(city: str) -> str:
        raise InvalidArgumentError("city must not be empty")

    with (
        caplog.at_level(logging.INFO, logger=LOGGER_NAME),
        pytest.raises(InvalidArgumentError, match="city must not be empty"),
    ):
        await failing_tool("")

    assert "tool failing_tool failed: InvalidArgumentError" in caplog.text


def test_signature_is_preserved() -> None:
    wrapped = log_tool_call(sample_tool)

    assert inspect.signature(wrapped) == inspect.signature(sample_tool)
