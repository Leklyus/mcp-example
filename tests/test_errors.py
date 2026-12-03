"""Тесты иерархии исключений."""

from __future__ import annotations

from mcp_example.errors import (
    CityNotFoundError,
    InvalidArgumentError,
    McpExampleError,
    UpstreamApiError,
)


def test_all_errors_inherit_base() -> None:
    for error in (InvalidArgumentError, CityNotFoundError, UpstreamApiError):
        assert issubclass(error, McpExampleError)


def test_error_message_is_human_readable() -> None:
    error = CityNotFoundError("City not found: Atlantis")

    assert str(error) == "City not found: Atlantis"
