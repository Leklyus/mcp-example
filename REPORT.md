# Проект
## 1. MCP SDK + FastMCP (stdio) для Агент SourceCraft Code Assistant
## 2. Инструменты Open-Meteo:
| Инструмент          | Описание                      | Входные параметры    | Результат (JSON)                                     |
| ------------------- | ----------------------------- | -------------------- | ---------------------------------------------------- |
| get_current_weather | Текущая погода в городе       | city: str            | {"city", "temp_c", "wind_kmh", "condition"}          |
| get_forecast        | Прогноз на N дней             | city: str, days: int | {"city", "days": [{"date", "temp_min", "temp_max"}]} |
| get_current_time    | Текущее время в часовом поясе | timezone: str        | {"timezone", "datetime", "utc_offset"}               |

### 1. Имя и назначение проекта

`mcp-example` — локальный MCP-сервер на Python (MCP SDK + FastMCP, транспорт stdio),
который предоставляет Агенту SourceCraft Code Assistant три инструмента погоды/времени
поверх публичного API Open-Meteo. Аутентификация не требуется: данные публичные,
поэтому сервер не запрашивает ключи и не хранит секретов — только настройки URL, таймаутов и кеша.

Корень проекта — корень репозитория `mcp-example` (текущий workspace), без вложенной папки-обёртки.
Имя Python-пакета: `mcp_example`.

### 2. Используемые внешние эндпоинты

| Назначение | Базовый URL | Где используется |
| --- | --- | --- |
| Геокодирование города в координаты и часовой пояс | `https://geocoding-api.open-meteo.com/v1/search` | все три инструмента через общий resolver |
| Текущая погода и прогноз | `https://api.open-meteo.com/v1/forecast` | `get_current_weather`, `get_forecast`, `get_current_time` |

Важно: ресурс `geocoding-api.open-meteo.com/v1` умеет только искать город и возвращает
`latitude`, `longitude`, `timezone`, `country`, `name`, но не отдаёт погоду. Погодные
данные запрашиваются у `api.open-meteo.com/v1/forecast` по координатам из геокодера.
Разделение зафиксировано в слое `client.py` двумя клиентами: `GeocodingClient` и `ForecastClient`.

### 3. Дерево проекта

```
mcp-example/
├── pyproject.toml                  # метаданные пакета, зависимости, entry point, настройки ruff/pytest
├── uv.lock                         # lock-файл uv: точные версии всех зависимостей для воспроизводимости
├── README.md                       # описание, установка, запуск, подключение к SourceCraft
├── LICENSE                         # лицензия проекта
├── .gitignore                      # .venv, __pycache__, .pytest_cache, .env
├── .env.example                    # пример переменных окружения без секретов
├── Makefile                        # install / run / test / lint / format
│
├── src/
│   └── mcp_example/
│       ├── __init__.py             # версия пакета, публичный экспорт create_server
│       ├── __main__.py             # точка входа: python -m mcp_example
│       ├── server.py               # создание FastMCP, регистрация инструментов, запуск stdio
│       ├── config.py               # Settings: базовые URL, таймауты, TTL кеша, язык, лог-уровень
│       ├── client.py               # httpx.AsyncClient-обёртки: GeocodingClient, ForecastClient
│       ├── errors.py               # GeocodingError, CityNotFoundError, UpstreamApiError, InvalidArgumentError
│       ├── models.py               # pydantic-модели запросов/ответов и промежуточные DTO
│       ├── cache.py                # простой TTL-кеш для результатов геокодирования
│       ├── weather_codes.py        # маппинг WMO weather_code -> текстовое condition
│       │
│       └── tools/
│           ├── __init__.py         # register_tools(mcp): единая точка подключения инструментов
│           ├── common.py           # resolve_city(city) -> Location: геокод + валидация + кеш
│           ├── current_weather.py  # инструмент get_current_weather
│           ├── forecast.py         # инструмент get_forecast
│           └── current_time.py     # инструмент get_current_time
│
├── tests/
│   ├── conftest.py                 # фикстуры: тестовый FastMCP, httpx MockTransport, загрузка фикстур
│   ├── test_config.py
│   ├── test_client.py
│   ├── test_tools_current_weather.py
│   ├── test_tools_forecast.py
│   ├── test_tools_current_time.py
│   ├── test_errors.py
│   └── fixtures/
│       ├── geocoding_berlin.json
│       ├── geocoding_empty.json
│       ├── forecast_current_berlin.json
│       ├── forecast_daily_berlin.json
│       └── forecast_timezone_berlin.json
│
├── scripts/
│   └── smoke_stdio.py              # JSON-RPC smoke-тест: initialize, tools/list, tools/call через stdio
│
└── docs/
    ├── architecture.md             # схема слоёв, поток данных, обработка ошибок
    ├── tools.md                    # контракты инструментов и примеры вызовов
    └── mcp-settings.example.json   # готовый блок конфигурации для mcp_settings.json
```

### 4. Назначение ключевых модулей

| Файл | Ответственность |
| --- | --- |
| `pyproject.toml` | Зависимости: `mcp[cli]`, `httpx`, `pydantic`, `pydantic-settings`; dev: `pytest`, `pytest-asyncio`, `respx`, `ruff`; entry point `mcp-example = mcp_example.__main__:main` |
| `src/mcp_example/server.py` | Единственный экземпляр `FastMCP(name="mcp-example")`, вызов `register_tools`, `mcp.run(transport="stdio")`; логирование только в stderr |
| `src/mcp_example/__main__.py` | Читает настройки, вызывает `create_server()`, завершает процесс с ненулевым кодом при фатальной ошибке |
| `src/mcp_example/config.py` | `Settings` из env: `OPEN_METEO_GEOCODING_URL`, `OPEN_METEO_FORECAST_URL`, `HTTP_TIMEOUT`, `CACHE_TTL`, `DEFAULT_LANGUAGE`, `LOG_LEVEL` |
| `src/mcp_example/client.py` | `GeocodingClient.search(name)` и `ForecastClient.current(...)` / `.daily(...)` / `.timezone_info(...)`; ретраи, таймауты, нормализация ошибок |
| `src/mcp_example/errors.py` | Типизированные исключения, преобразуемые в `isError: true` с человекочитаемым текстом |
| `src/mcp_example/models.py` | `Location`, `CurrentWeather`, `DailyForecast`, `DayForecast`, `TimezoneInfo`, `ToolResult` |
| `src/mcp_example/cache.py` | In-memory TTL-кеш результатов геокодирования: город меняется редко, экономит лимиты API |
| `src/mcp_example/weather_codes.py` | Таблица WMO-кодов 0..99 → `condition` |
| `src/mcp_example/tools/common.py` | Общий resolver `city → Location`, валидация пустой строки, кеш, единая ошибка `CityNotFoundError` |

### 5. Контракты MCP-инструментов

| Инструмент | Входные параметры | Выходной JSON | Внешние вызовы |
| --- | --- | --- | --- |
| `get_current_weather` | `city: str` | `{"city", "temp_c", "wind_kmh", "condition"}` | geocoding search → forecast `current=temperature_2m,wind_speed_10m,weather_code` |
| `get_forecast` | `city: str`, `days: int = 3` в диапазоне 1..16 | `{"city", "days": [{"date", "temp_min", "temp_max"}]}` | geocoding search → forecast `daily=temperature_2m_max,temperature_2m_min&forecast_days=N` |
| `get_current_time` | `timezone: str` — город или IANA-зона | `{"timezone", "datetime", "utc_offset"}` | geocoding search при передаче города, затем forecast `timezone=...&current=...`; для IANA-имени достаточно `zoneinfo` |

Общие правила для всех инструментов:
- входные модели — pydantic с `Field(description=...)`, чтобы FastMCP сгенерировал JSON Schema;
- возврат — Pydantic-модель ответа (`CurrentWeather`, `DailyForecast`, `CurrentTime`); FastMCP сам формирует `structuredContent` и текстовый блок;
- ошибки — `isError: true` и текст вида `City not found: <name>` или `Upstream API error: <status>`;
- никаких `print()` в stdout: stdout занят JSON-RPC, логи идут только в stderr.

### 6. Поток данных

```mermaid
flowchart TD
    A[SourceCraft Code Assistant] -->|stdio JSON-RPC| B[FastMCP server]
    B --> C{Tool router}
    C -->|get_current_weather| D[current_weather handler]
    C -->|get_forecast| E[forecast handler]
    C -->|get_current_time| F[current_time handler]
    D --> G[common.resolve_city]
    E --> G
    F --> G
    G --> H[cache TTL]
    G --> I[GeocodingClient]
    I -->|search| J[geocoding-api.open-meteo.com/v1]
    D --> K[ForecastClient]
    E --> K
    F --> K
    K -->|forecast| L[api.open-meteo.com/v1/forecast]
```

Последовательность для `get_current_weather`:
1. `resolve_city` проверяет кеш, при промахе вызывает geocoding `search?name=<city>&count=1`.
2. Пустой `results` → `CityNotFoundError` → `isError: true`.
3. `ForecastClient.current(lat, lon, timezone)` запрашивает `current`-поля.
4. `weather_codes` переводит `weather_code` в `condition`, модели собирают ответ.

### 7. Зависимости и упаковка

- Runtime: `mcp[cli]` (FastMCP + stdio), `httpx` (async), `pydantic`, `pydantic-settings`.
- Dev: `pytest`, `pytest-asyncio`, `respx` для мока httpx, `ruff`, опционально `mypy`.
- Сборка: `hatchling`, layout `src/`, Python ≥ 3.10 из-за `zoneinfo` и современного синтаксиса типов.
- Запуск: `python -m mcp_example` или `mcp-example`; транспорт только `stdio`.
- Воспроизводимость: `uv.lock` фиксирует точные версии всех зависимостей (включая `dev`); установка — `uv sync --extra dev --frozen`.

### 8. Подключение к Агенту SourceCraft Code Assistant

Блок для `mcp_settings.json`, он же в `docs/mcp-settings.example.json`:

```json
{
  "mcpServers": {
    "mcp-example": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/mcp-example", "python", "-m", "mcp_example"],
      "env": {
        "HTTP_TIMEOUT": "15",
        "CACHE_TTL": "600",
        "LOG_LEVEL": "INFO"
      },
      "disabled": false,
      "alwaysAllow": [],
      "disabledTools": []
    }
  }
}
```

Альтернатива без `uv`: `"command": "python"` и `"args": ["-m", "mcp_example"]` при активированном venv.

#### Пошаговая инструкция подключения (5 шагов)

1. Установить зависимости в корне репозитория: `uv sync --extra dev`
   (или `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`).
2. Открыть в SourceCraft Code Assistant панель **MCP Servers** (иконка MCP в боковой
   панели) и нажать кнопку с шестерёнкой **Edit MCP Settings** — либо выполнить
   команду палитры `SourceCraft: MCP Servers` → **Edit MCP Settings**. Откроется файл
   конфигурации.
3. Точное расположение конфигурации в SourceCraft (расширение
   `yandex-cloud.sourcecraft-code-assist`, текущая версия `0.11.175`):
   - macOS: `~/Library/Application Support/Code/User/globalStorage/yandex-cloud.sourcecraft-code-assist/settings/mcp_settings.json`
   - Linux: `~/.config/Code/User/globalStorage/yandex-cloud.sourcecraft-code-assist/settings/mcp_settings.json`
   - Windows: `%APPDATA%\Code\User\globalStorage\yandex-cloud.sourcecraft-code-assist\settings\mcp_settings.json`
4. Вставить блок `mcpServers` из `docs/mcp-settings.example.json`, заменив
   `/absolute/path/to/mcp-example` на абсолютный путь к репозиторию, и сохранить файл.
5. Вернуться в панель **MCP Servers**, нажать **Restart** у сервера `mcp-example` и
   убедиться, что доступны инструменты `get_current_weather`, `get_forecast`,
   `get_current_time`.

### 9. Порядок реализации

1. Каркас пакета: `pyproject.toml`, `__init__.py`, `__main__.py`, `config.py`, `.env.example`.
2. Слой доступа к API: `client.py`, `errors.py`, `models.py`, `cache.py`, `weather_codes.py`.
3. Инструменты: `tools/common.py`, затем `current_weather.py`, `forecast.py`, `current_time.py`.
4. `server.py` и `tools/__init__.py` — регистрация инструментов и запуск stdio.
5. Тесты на `respx` с фикстурами ответов и `scripts/smoke_stdio.py`.
6. Документация: `README.md`, `docs/architecture.md`, `docs/tools.md`, `docs/mcp-settings.example.json`.

# Реализация: файлы, диапазоны строк, логи и контракт результата

## 1. MCP-сервер (FastMCP, транспорт stdio)

| Что именно | Файл и диапазон строк |
| --- | --- |
| Создание экземпляра `FastMCP(name="mcp-example")`, настройка логирования и вызов `register_tools(mcp)` | `src/mcp_example/server.py:31–41` |
| Регистрация всех трёх инструментов в одном месте (`TOOL_NAMES` + `register_tools`) | `src/mcp_example/tools/__init__.py:12–24` |
| Запуск сервера на транспорте stdio (`mcp.run(transport="stdio")`) и логи старта/остановки | `src/mcp_example/server.py:44–52` |
| Точка входа `python -m mcp_example`: обработка `KeyboardInterrupt` и фатальных ошибок | `src/mcp_example/__main__.py:11–28` |
| Настройка логирования только в `stderr` (stdout занят JSON-RPC), уровень из `LOG_LEVEL` | `src/mcp_example/server.py:17–28` |
| Правило «никаких `print()` в stdout» | `docs/architecture.md:5–6` |

## 2. Инструменты

Общий механизм логирования для всех трёх инструментов:

| Что именно | Файл и диапазон строк |
| --- | --- |
| Декоратор `log_tool_call` (обёртка входа/результата/ошибок) | `src/mcp_example/logging_utils.py:48–82` |
| Формирование аргументов вызова `name=value` для лога | `src/mcp_example/logging_utils.py:20–28` |
| Размер ответа для лога: `model_dump_json()` для Pydantic-модели, `len()` для строки | `src/mcp_example/logging_utils.py:31–45` |
| Лог «вызов начат» (INFO) | `src/mcp_example/logging_utils.py:58–62` |
| Лог «вызов завершился ошибкой» (ERROR) | `src/mcp_example/logging_utils.py:67–73` |
| Лог «вызов завершён» + размер ответа (INFO) | `src/mcp_example/logging_utils.py:75–79` |
| Подключение обработчика `stderr` + уровень логирования | `src/mcp_example/server.py:17–28` |
| Вывод логов сервера на экран в smoke-скрипте (поток-читатель `stderr`) | `scripts/smoke_stdio.py:44–58`, запуск — `scripts/smoke_stdio.py:75`, допечатка остатков — `scripts/smoke_stdio.py:127–136` |

### 2.1 `get_current_weather`

| Что именно | Файл и диапазон строк |
| --- | --- |
| Реализация инструмента (геокод → запрос текущей погоды → `CurrentWeather`) | `src/mcp_example/tools/current_weather.py:22–34` |
| Регистрация в FastMCP и навешивание `log_tool_call` | `src/mcp_example/tools/current_weather.py:37–42` |
| Общий resolver `city → Location` (валидация, кеш, геокодер) | `src/mcp_example/tools/common.py:45–66` |

Пример вывода (реальный запуск, `city='Moscow'`):

```
2026-12-02 07:55:42,101 INFO mcp_example.tools: tool get_current_weather called with city='Moscow'
2026-12-02 07:55:42,747 INFO mcp_example.tools: tool get_current_weather completed, response size 69 chars
{"city":"Москва","temp_c":-4.8,"wind_kmh":2.9,"condition":"Overcast"}
```

### 2.2 `get_forecast`

| Что именно | Файл и диапазон строк |
| --- | --- |
| Реализация инструмента (прогноз на N дней → `DailyForecast`) | `src/mcp_example/tools/forecast.py:26–44` |
| Валидация `days` в диапазоне 1..16 (границы — `forecast.py:22–23`) | `src/mcp_example/tools/forecast.py:37–40` |
| Регистрация в FastMCP и навешивание `log_tool_call` | `src/mcp_example/tools/forecast.py:47–52` |

Пример вывода (реальный запуск, `city='Moscow', days=3`):

```
2026-12-02 07:55:52,631 INFO mcp_example.tools: tool get_forecast called with city='Moscow', days=3
2026-12-02 07:55:53,203 INFO mcp_example.tools: tool get_forecast completed, response size 188 chars
{"city":"Москва","days":[{"date":"2026-12-02","temp_min":-5.3,"temp_max":-3.9},{"date":"2026-12-03","temp_min":-6.3,"temp_max":-4.9},{"date":"2026-12-04","temp_min":-7.0,"temp_max":-6.0}]}
```

### 2.3 `get_current_time`

| Что именно | Файл и диапазон строк |
| --- | --- |
| Реализация инструмента (IANA-зона или город → локальное время → `CurrentTime`) | `src/mcp_example/tools/current_time.py:36–70` |
| Форматирование смещения `±HH:MM` | `src/mcp_example/tools/current_time.py:26–33` |
| Определение пояса по городу (геокод) или по IANA-имени | `src/mcp_example/tools/common.py:69–89` |
| Регистрация в FastMCP и навешивание `log_tool_call` | `src/mcp_example/tools/current_time.py:73–78` |

Пример вывода (реальный запуск через stdio smoke-тест, `timezone='Europe/Moscow'`):

```
[server] 2026-12-02 07:54:50,629 INFO mcp_example.tools: tool get_current_time called with timezone='Europe/Moscow'
[server] 2026-12-02 07:54:50,630 INFO mcp_example.tools: tool get_current_time completed, response size 89 chars
tools/call: {"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": "{\n  \"timezone\": \"Europe/Moscow\",\n  \"datetime\": \"2026-12-04T06:56:54+03:00\",\n  \"utc_offset\": \"+03:00\"\n}"}], "structuredContent": {"timezone": "Europe/Moscow", "datetime": "2026-12-04T06:56:54+03:00", "utc_offset": "+03:00"}, "isError": false}}
```

## 3. Контракт формата результата инструмента

| Что именно | Файл и диапазон строк |
| --- | --- |
| Основной контракт: входные параметры, JSON-примеры выхода для всех трёх инструментов | `docs/tools.md:1–50` |
| Контракт ошибок: `isError: true` и тексты `City not found`, `Upstream API error`, `Invalid argument` | `docs/tools.md:52–55` |
| Машинный контракт `get_current_weather` (поля `city`, `temp_c`, `wind_kmh`, `condition`) | `src/mcp_example/models.py:18–24` |
| Машинный контракт `get_forecast` (`city`, `days[].date/temp_min/temp_max`) | `src/mcp_example/models.py:27–39` |
| Машинный контракт `get_current_time` (`timezone`, `datetime`, `utc_offset`) | `src/mcp_example/models.py:49–54` |
| Возврат Pydantic-модели из обработчиков (`CurrentWeather`/`DailyForecast`/`CurrentTime`); FastMCP формирует `structuredContent` | `current_weather.py:34`, `forecast.py:44`, `current_time.py:66–70` |
| Типизированные исключения, превращаемые в `isError: true` | `src/mcp_example/errors.py:10–23` |
| Краткая таблица контрактов в README | `README.md:6–12` |
| Раздел README про логирование вызовов и `LOG_LEVEL` | `README.md:57–68` |

# Промпты
## Prompt 1
Сформируй структуру проекта со следующими требованиями, код не пиши.
Проект на Python, MCP SDK + FastMCP (stdio) для Агент SourceCraft Code Assistant. Инструменты MCP ресурса Open-Meteo(https://geocoding-api.open-meteo.com/v1): get_current_weather, get_forecast, get_current_time
## Result 1
Сформирована структура проекта с уточнением по функциям эндпоинтов.
## Prompt 2
Измени имя проекта на mcp-example.
Создай структуру каталогов и файлов согласно плану.
## Result 2
Создана структура проекта.
## Prompt 3
Напиши в файлайх соответствующий реализации код.
## Result 3
Файлы заполнены реализацией кода.
## Prompt 4
Сколько времени?
## Result 4
Агент логирует команду использования MCP сервера и выдает ответ.
## Prompt 5
Добавь логирование команд обращения к серверу на экран.
## Result 5
Реализация логирования добавлена в код.
## Prompt 6
Добавь в файл REPORT.md инструкцию подключения mcp сервера  в 2–5 шагов с точным расположением конфигурации в SourceCraft
## Result 6
В файл REPORT.md добавлена инструкция подключения. MCP сервера.
## Prompt 7
Сейчас обработчики возвращают строку model_dump_json(), и MCP-ответ содержит JSON внутри текстового блока. Сделай так, чтобы обработчики возвращаи Pydantic-модель. 
## Result 7
Обработчики сервера возвращают Pydantic-модель.
## Prompt 8
Сейчас зависимости заданы диапазонами версий, для воспроизводимости окружения добавь в проект lock-файл.
## Result 8
В проект добавлен lock-файл.

# Тестовые запросы
## Prompt 1
Какая погода в Москве?
### Ожидаемый инструмент
get_current_weather
## Result 1
![Вызов get_current_weather](docs/screenshots/Xnip2026-12-04_07-51-13.jpg)


Погода в Москве сейчас:
🌡️ Температура: −5,9 °C
💨 Ветер: 4,9 км/ч
🌨️ Условия: небольшой снег (Slight snow fall)
На улице морозно и идёт небольшой снег — стоит одеться тепло.
## Prompt 2
Что с погодой в Казани?
### Ожидаемый инструмент
get_current_weather
## Result 2
![Вызов get_current_weather](docs/screenshots/Xnip2026-12-04_07-55-32.jpg)
Погода в Казани сейчас:
Температура: −5.2 °C
Ветер: 9.0 км/ч
Условия: облачно (Overcast)
Данные получены через MCP-инструмент get_current_weather.

## Prompt 3
Скажи сколько времени?
### Ожидаемый инструмент
get_current_time
## Result 3
![Вызов get_current_time](docs/screenshots/Xnip2026-12-04_07-58-01.jpg)
Текущее время по московскому часовому поясу (Europe/Moscow, UTC+3):

07:57 — 4 декабря 2026 года
ISO 8601: 2026-12-04T07:57:40+03:00
Данные получены через MCP-инструмент get_current_time.
## Promtp 4
Расскажи погоду на неделю в Сызрани
### Ожидаемый инструмент
Данные получены через MCP-инструмент get_forecast.

## Result 4
![Вызов get_forecast](docs/screenshots/Xnip2026-12-04_08-01-27.jpg)
Прогноз погоды в Сызрани на неделю (4–10 декабря 2026):

Дата	Мин. температура	Макс. температура
04.12.2026	−7.2 °C	−4.6 °C
05.12.2026	−11.7 °C	−7.2 °C
06.12.2026	−12.4 °C	−7.6 °C
07.12.2026	−10.0 °C	−7.3 °C
08.12.2026	−8.6 °C	−6.7 °C
09.12.2026	−11.8 °C	−7.4 °C
10.12.2026	−10.9 °C	−7.2 °C
В целом неделя морозная: днём от −4.6 °C до −7.6 °C, ночью от −8.6 °C до −12.4 °C. Самый холодный день — 6 декабря.

Данные получены через MCP-инструмент get_forecast.
## Prompt 5
Приведи пример поиска файлов в терминале MacOs через find.
### Ожидаемый инструмент
Тестовый MCP серевер не вызывался.
## Result 5
![Без вызова MCP сервера](docs/screenshots/Xnip2026-12-04_08-05-00.jpg)
Тестовый MCP серевер не вызывался.

Поиск файлов в macOS через find
Синтаксис: find <где искать> <условия> <действия>

Базовые примеры

 Все файлы в текущем каталоге и подкаталогах
find .

 Только файлы (не директории) с расширением .py
find . -type f -name "*.py"
