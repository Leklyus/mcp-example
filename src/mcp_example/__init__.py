"""mcp-example: MCP-сервер с инструментами Open-Meteo."""

from __future__ import annotations

from typing import Any

__version__ = "0.1.0"


def create_server(*args: Any, **kwargs: Any) -> Any:
    """Ленивая обёртка над mcp_example.server.create_server."""

    from .server import create_server as _create_server

    return _create_server(*args, **kwargs)


__all__ = ["__version__", "create_server"]
