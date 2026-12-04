# mcp-example

Локальный MCP-сервер на Python (MCP SDK + FastMCP, транспорт `stdio`) с инструментами
погоды и времени на базе Open-Meteo. Предназначен для Агента SourceCraft Code Assistant.

## Инструменты

| Инструмент | Входные параметры | Результат |
| --- | --- | --- |
| `get_current_weather` | `city: str` | `{city, temp_c, wind_kmh, condition}` |
| `get_forecast` | `city: str`, `days: int` | `{city, days: [{date, temp_min, temp_max}]}` |
| `get_current_time` | `timezone: str` | `{timezone, datetime, utc_offset}` |

## Структура

```
src/mcp_example/       # код сервера
tests/                 # тесты и JSON-фикстуры
scripts/               # smoke-тест stdio
docs/                  # архитектура, контракты, пример конфигурации
```

## Установка

Через `uv`:

```bash
uv sync --extra dev
```

Точные версии зависимостей зафиксированы в `uv.lock`. Для воспроизводимого окружения
используйте `--frozen` (не будет обновлять lock), а для пересборки lock — `uv lock`:

```bash
uv sync --extra dev --frozen   # установить строго по uv.lock
uv lock                        # пересобрать uv.lock из pyproject.toml
```

Или через `venv` и `pip`:

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Запуск

```bash
uv run python -m mcp_example
```

Без `uv`:

```bash
PYTHONPATH=src .venv/bin/python -m mcp_example
```

## Проверка

```bash
.venv/bin/python -m pytest -q
.venv/bin/python scripts/smoke_stdio.py
```

## Логирование

Каждый вызов MCP-инструмента пишется в stderr: имя инструмента, аргументы,
успешное завершение или ошибка. stdout занят JSON-RPC, поэтому логи туда не попадают.

```
2026-12-02 07:23:00,123 INFO mcp_example.tools: tool get_current_weather called with city='Moscow'
2026-12-02 07:23:00,456 INFO mcp_example.tools: tool get_current_weather completed, response size 74 chars
```

Уровень задаётся переменной `LOG_LEVEL` (`DEBUG`, `INFO`, `WARNING`, `ERROR`).
По умолчанию `INFO`. При запуске сервера вручную логи видны прямо в терминале.

## Подключение к SourceCraft

См. [`docs/mcp-settings.example.json`](docs/mcp-settings.example.json).

## Документация

- [`docs/architecture.md`](docs/architecture.md)
- [`docs/tools.md`](docs/tools.md)
- [`REPORT.md`](REPORT.md) — исходный план и обоснование структуры
