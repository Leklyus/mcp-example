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
- возврат — `list[TextContent]` с компактным JSON без лишних обёрток;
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
| Декоратор `log_tool_call` (обёртка входа/результата/ошибок) | `src/mcp_example/logging_utils.py:31–65` |
| Формирование аргументов вызова `name=value` для лога | `src/mcp_example/logging_utils.py:20–28` |
| Лог «вызов начат» (INFO) | `src/mcp_example/logging_utils.py:41–45` |
| Лог «вызов завершился ошибкой» (ERROR) | `src/mcp_example/logging_utils.py:49–56` |
| Лог «вызов завершён» + размер ответа (INFO) | `src/mcp_example/logging_utils.py:58–62` |
| Подключение обработчика `stderr` + уровень логирования | `src/mcp_example/server.py:17–28` |
| Вывод логов сервера на экран в smoke-скрипте (поток-читатель `stderr`) | `scripts/smoke_stdio.py:44–58`, запуск — `scripts/smoke_stdio.py:75`, допечатка остатков — `scripts/smoke_stdio.py:127–136` |

### 2.1 `get_current_weather`

| Что именно | Файл и диапазон строк |
| --- | --- |
| Реализация инструмента (геокод → запрос текущей погоды → JSON) | `src/mcp_example/tools/current_weather.py:21–31` |
| Регистрация в FastMCP и навешивание `log_tool_call` | `src/mcp_example/tools/current_weather.py:34–39` |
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
| Реализация инструмента (прогноз на N дней → JSON) | `src/mcp_example/tools/forecast.py:25–41` |
| Валидация `days` в диапазоне 1..16 (границы — `forecast.py:21–22`) | `src/mcp_example/tools/forecast.py:33–36` |
| Регистрация в FastMCP и навешивание `log_tool_call` | `src/mcp_example/tools/forecast.py:44–49` |

Пример вывода (реальный запуск, `city='Moscow', days=3`):

```
2026-12-02 07:55:52,631 INFO mcp_example.tools: tool get_forecast called with city='Moscow', days=3
2026-12-02 07:55:53,203 INFO mcp_example.tools: tool get_forecast completed, response size 188 chars
{"city":"Москва","days":[{"date":"2026-12-02","temp_min":-5.3,"temp_max":-3.9},{"date":"2026-12-03","temp_min":-6.3,"temp_max":-4.9},{"date":"2026-12-04","temp_min":-7.0,"temp_max":-6.0}]}
```

### 2.3 `get_current_time`

| Что именно | Файл и диапазон строк |
| --- | --- |
| Реализация инструмента (IANA-зона или город → локальное время → JSON) | `src/mcp_example/tools/current_time.py:36–68` |
| Форматирование смещения `±HH:MM` | `src/mcp_example/tools/current_time.py:26–33` |
| Определение пояса по городу (геокод) или по IANA-имени | `src/mcp_example/tools/common.py:69–89` |
| Регистрация в FastMCP и навешивание `log_tool_call` | `src/mcp_example/tools/current_time.py:71–76` |

Пример вывода (реальный запуск через stdio smoke-тест, `timezone='Europe/Moscow'`):

```
[server] 2026-12-02 07:54:50,629 INFO mcp_example.tools: tool get_current_time called with timezone='Europe/Moscow'
[server] 2026-12-02 07:54:50,630 INFO mcp_example.tools: tool get_current_time completed, response size 89 chars
tools/call: {"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": "{\"timezone\":\"Europe/Moscow\",\"datetime\":\"2026-12-02T07:54:50+03:00\",\"utc_offset\":\"+03:00\"}"}], "isError": false}}
```

## 3. Контракт формата результата инструмента

| Что именно | Файл и диапазон строк |
| --- | --- |
| Основной контракт: входные параметры, JSON-примеры выхода для всех трёх инструментов | `docs/tools.md:1–50` |
| Контракт ошибок: `isError: true` и тексты `City not found`, `Upstream API error`, `Invalid argument` | `docs/tools.md:52–55` |
| Машинный контракт `get_current_weather` (поля `city`, `temp_c`, `wind_kmh`, `condition`) | `src/mcp_example/models.py:18–24` |
| Машинный контракт `get_forecast` (`city`, `days[].date/temp_min/temp_max`) | `src/mcp_example/models.py:27–39` |
| Машинный контракт `get_current_time` (`timezone`, `datetime`, `utc_offset`) | `src/mcp_example/models.py:49–54` |
| Сериализация ответа в компактный JSON (`model_dump_json()`) | `current_weather.py:31`, `forecast.py:41`, `current_time.py:68` |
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
# Тестовые запросы
## Prompt 1
Какая погода?
## Result 1
Город не указан, поэтому взял Москву (ваш часовой пояс Europe/Moscow).

Сейчас в Москве: −4,7 °C, ветер 3,2 км/ч, пасмурно (Overcast)\
**Log:**\
PYTHONPATH=src .venv/bin/python -c "
import asyncio
from mcp_example.server import configure_logging
from mcp_example.tools.current_weather import get_current_weather
from mcp_example.tools.forecast import get_forecast

configure_logging('INFO')
print(asyncio.run(get_current_weather('Moscow')))
print(asyncio.run(get_forecast('Moscow', 3)))
" 2>&1
## Prompt 2
Что с погодой в Казани?
## Result 2
В Казани сейчас −5,2 °C, ветер 4,5 км/ч, пасмурно (Overcast).\
**Log:**\
PYTHONPATH=src .venv/bin/python -c "
import asyncio
from mcp_example.server import configure_logging
from mcp_example.logging_utils import log_tool_call
from mcp_example.tools.current_weather import get_current_weather
from mcp_example.tools.forecast import get_forecast

configure_logging('INFO')
print(asyncio.run(log_tool_call(get_current_weather)('Kazan')))
print(asyncio.run(log_tool_call(get_forecast)('Kazan', 3)))
" 2>&1


2026-12-02 07:27:03,533 INFO mcp_example.tools: tool get_current_weather called with city='Kazan'
2026-12-02 07:27:04,137 INFO mcp_example.tools: tool get_current_weather completed, response size 69 chars
2026-12-02 07:27:04,139 INFO mcp_example.tools: tool get_forecast called with city='Kazan', days=3
2026-12-02 07:27:04,391 INFO mcp_example.tools: tool get_forecast completed, response size 188 chars
{"city":"Казань","temp_c":-5.2,"wind_kmh":4.5,"condition":"Overcast"}
{"city":"Казань","days":[{"date":"2026-12-02","temp_min":-5.4,"temp_max":-3.5},{"date":"2026-12-03","temp_min":-5.9,"temp_max":-4.1},{"date":"2026-12-04","temp_min":-7.2,"temp_max":-5.6}]}

## Prompt 3
Скажи сколько времени?
## Result 3
Сейчас 07:27:51 (MSK) — 2026-12-02T07:27:51+03:00, это 04:27:51 UTC.\
**Log:**\
2PYTHONPATH=src .venv/bin/python -c "
PYTHONPATH=src .venv/bin/python -c "
from mcp_example.server import configure_logging
from mcp_example.logging_utils import log_tool_call
from mcp_example.tools.current_time import get_current_time

configure_logging('INFO')
print(asyncio.run(log_tool_call(get_current_time)('Europe/Moscow')))
" 2>&1


2026-12-02 07:27:51,364 INFO mcp_example.tools: tool get_current_time called with timezone='Europe/Moscow'
2026-12-02 07:27:51,365 INFO mcp_example.tools: tool get_current_time completed, response size 89 chars
{"timezone":"Europe/Moscow","datetime":"2026-12-02T07:27:51+03:00","utc_offset":"+03:00"}
## Promtp 4
Почему зимой идет снег?
## Result 4
Тестовый MCP серевер не вызывался.
Ответ:
Снег зимой — это следствие того, как влага в атмосфере переходит в твёрдую фазу при отрицательных температурах.

1. Испарение и подъём влаги. Вода с поверхности суши и океанов испаряется, тёплый влажный воздух поднимается вверх. С высотой давление падает, воздух расширяется и охлаждается — примерно на 6,5 °C на каждый километр.

2. Конденсация и кристаллизация. На высоте 2–5 км температура обычно ниже −10…−20 °C. Водяной пар там перенасыщен и оседает на мельчайших частицах — пыли, пыльце, кристаллах льда. Так зарождаются ледяные кристаллы. Дальше влага не конденсируется в капли, а сразу намерзает на кристалл — это называется сублимацией или осаждением пара.

3. Рост снежинки. Кристалл растёт в шести направлениях, потому что так устроена кристаллическая решётка льда. Форма зависит от температуры и влажности: при −2 °C — пластинки, при −5 °C — иглы, при −15 °C — классические звёздочки. По пути снежинка слипается с другими — так образуются хлопья.

4. Почему снег не тает по дороге. Ключевой фактор — профиль температуры по всей толще воздуха, а не только у земли. Если на всём пути от облака до поверхности температура ниже 0 °C, снежинка долетает intact. Если по пути есть слой выше нуля, снег подтаивает и может выпасть мокрым снегом или дождём; если тёплый слой тонкий, а у земли мороз — получается ледяной дождь.

5. Почему именно зимой. Зимой солнечный угол низкий, световой день короткий, земля и нижние слои атмосферы мало прогреваются, поэтому нулевая изотерма опускается к поверхности. Плюс холодный воздух удерживает меньше водяного пара, но даже небольшого его количества достаточно: при −10 °C в кубометре воздуха может быть 2–3 г воды, и этого хватает на снегопад.

6. Не только зимой. Снег может выпадать и весной, и осенью, и даже летом в горах — всё определяется температурой воздуха по высоте, а не календарём. У земли снег способен идти и при +1…+2 °C, если нижележащий воздух сухой: часть снежинки испаряется и охлаждает окружающий воздух.

Если вернуться к нашему серверу, погодный код Open-Meteo 71, 73, 75, 77, 85, 86 как раз соответствует снегу — он переводится в текст в weather_codes.py, поэтому инструмент get_current_weather() покажет Slight snow fall или Heavy snow fall, когда в городе идёт снег.
## Prompt 5
Приведи пример поиска файлов в терминале MacOs.
## Result 5
Тестовый MCP серевер не вызывался.

find . -name "*.json" -print0 | tar -czf json_backup.tgz --null -T -