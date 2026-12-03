"""Общие фикстуры тестов mcp-example."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from mcp_example.config import reset_settings
from mcp_example.tools import common

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict[str, Any]:
    """Прочитать JSON-фикстуру из tests/fixtures."""

    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def clean_state() -> Any:
    """Сбрасывать кеш настроек и геокодирования между тестами."""

    reset_settings()
    common.reset_cache()
    yield
    reset_settings()
    common.reset_cache()


@pytest.fixture
def fixture_loader() -> Callable[[str], dict[str, Any]]:
    """Вернуть функцию загрузки фикстур."""

    return load_fixture
