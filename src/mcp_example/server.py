"""Создание и запуск FastMCP-сервера mcp-example."""

from __future__ import annotations

import logging
import sys

from mcp.server.fastmcp import FastMCP

from .config import Settings, get_settings
from .tools import TOOL_NAMES, register_tools

SERVER_NAME = "mcp-example"
logger = logging.getLogger(__name__)


def configure_logging(level: str) -> None:
    """Настроить логирование только в stderr: stdout занят JSON-RPC."""

    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        force=True,
    )
    # httpx на уровне INFO печатает каждый HTTP-запрос и засоряет консоль.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def create_server(settings: Settings | None = None) -> FastMCP:
    """Создать экземпляр FastMCP со всеми зарегистрированными инструментами."""

    current = settings or get_settings()
    configure_logging(current.log_level)

    mcp = FastMCP(name=SERVER_NAME)
    register_tools(mcp)

    logger.info("Server %s initialized with tools: %s", SERVER_NAME, ", ".join(TOOL_NAMES))
    return mcp


def run() -> None:
    """Запустить сервер на транспорте stdio."""

    mcp = create_server()
    logger.info("Starting %s on stdio transport", SERVER_NAME)
    try:
        mcp.run(transport="stdio")
    finally:
        logger.info("Server %s stopped", SERVER_NAME)


__all__ = ["SERVER_NAME", "configure_logging", "create_server", "run"]
