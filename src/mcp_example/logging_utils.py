"""Логирование вызовов MCP-инструментов.

FastMCP использует stdout для JSON-RPC, поэтому все логи направляются
в stderr через logging и видны в консоли, из которой запущен сервер.
"""

from __future__ import annotations

import functools
import inspect
import logging
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar, cast

logger = logging.getLogger("mcp_example.tools")

F = TypeVar("F", bound=Callable[..., Awaitable[Any]])


def _format_arguments(func: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]) -> str:
    """Собрать аргументы вызова в виде ``name=value`` для лога."""

    try:
        bound = inspect.signature(func).bind_partial(*args, **kwargs)
    except TypeError:
        return f"args={args!r} kwargs={kwargs!r}"

    return ", ".join(f"{name}={value!r}" for name, value in bound.arguments.items())


def _response_size(result: Any) -> int | str:
    """Оценить размер ответа инструмента для лога.

    Обработчики возвращают Pydantic-модель, поэтому размер считаем по её
    JSON-представлению; для строк — по длине строки.
    """

    if isinstance(result, str):
        return len(result)

    dump_json = getattr(result, "model_dump_json", None)
    if callable(dump_json):
        return len(dump_json())

    return "unknown"


def log_tool_call(func: F) -> F:
    """Обернуть инструмент логированием входа, результата и ошибок.

    Декоратор сохраняет сигнатуру исходной функции, поэтому FastMCP
    продолжает строить корректную JSON Schema инструмента.
    """

    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        arguments = _format_arguments(func, args, kwargs)
        logger.info(
            "tool %s called with %s",
            func.__name__,
            arguments or "no arguments",
        )

        try:
            result = await func(*args, **kwargs)
        except Exception as exc:
            logger.error(
                "tool %s failed: %s: %s",
                func.__name__,
                type(exc).__name__,
                exc,
            )
            raise

        logger.info(
            "tool %s completed, response size %s chars",
            func.__name__,
            _response_size(result),
        )
        return result

    return cast(F, wrapper)


__all__ = ["log_tool_call"]
