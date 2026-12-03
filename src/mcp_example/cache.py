"""Простой TTL-кеш для результатов геокодирования."""

from __future__ import annotations

import time
from collections import OrderedDict
from typing import Generic, TypeVar

T = TypeVar("T")


class TTLCache(Generic[T]):
    """Кеш с временем жизни записей и ограничением по количеству элементов.

    Используется в однопоточном asyncio-контексте, поэтому блокировки не нужны.
    """

    def __init__(self, ttl: float, max_entries: int = 512) -> None:
        self._ttl = ttl
        self._max_entries = max_entries
        self._store: OrderedDict[str, tuple[float, T]] = OrderedDict()

    def get(self, key: str) -> T | None:
        """Вернуть значение по ключу или None, если запись отсутствует или истекла."""

        item = self._store.get(key)
        if item is None:
            return None

        expires_at, value = item
        if expires_at <= time.monotonic():
            self._store.pop(key, None)
            return None

        self._store.move_to_end(key)
        return value

    def set(self, key: str, value: T) -> None:
        """Сохранить значение, если TTL положительный."""

        if self._ttl <= 0:
            return

        if key in self._store:
            self._store.pop(key, None)
        elif len(self._store) >= self._max_entries:
            self._store.popitem(last=False)

        self._store[key] = (time.monotonic() + self._ttl, value)

    def clear(self) -> None:
        """Очистить кеш."""

        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)


__all__ = ["TTLCache"]
