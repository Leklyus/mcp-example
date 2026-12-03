"""Точка входа: python -m mcp_example."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from .server import run


def main(argv: Sequence[str] | None = None) -> int:
    """Запустить MCP-сервер и вернуть код выхода."""

    del argv

    try:
        run()
    except KeyboardInterrupt:
        return 0
    except Exception as exc:  # noqa: BLE001 - на верхнем уровне логируем любую ошибку
        print(f"mcp-example: fatal error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
