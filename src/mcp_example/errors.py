"""Исключения MCP-сервера mcp-example.

FastMCP перехватывает исключения инструментов и возвращает их текст клиенту
с флагом isError=true, поэтому сообщения должны быть человекочитаемыми.
"""

from __future__ import annotations


class McpExampleError(Exception):
    """Базовое исключение проекта."""


class InvalidArgumentError(McpExampleError):
    """Некорректный аргумент инструмента."""


class CityNotFoundError(McpExampleError):
    """Геокодер не нашёл город."""


class UpstreamApiError(McpExampleError):
    """Open-Meteo вернул ошибку или недоступен."""
