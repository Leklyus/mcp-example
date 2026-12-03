# Архитектура mcp-example

## Слои

1. **Транспорт и сервер** — `server.py` создаёт `FastMCP` и запускает `stdio`.
   stdout занят JSON-RPC, поэтому логирование допускается только в stderr.
2. **Инструменты** — `tools/*.py` описывают входные pydantic-модели, вызывают слой
   доступа к API и формируют компактный JSON-ответ.
3. **Общий resolver** — `tools/common.py` превращает название города в `Location`
   через геокодер и TTL-кеш.
4. **Доступ к API** — `client.py` содержит `GeocodingClient` и `ForecastClient`
   на базе `httpx.AsyncClient`.
5. **Модели и ошибки** — `models.py`, `errors.py`, `weather_codes.py`.

## Внешние эндпоинты

| Назначение | URL |
| --- | --- |
| Геокодирование | `https://geocoding-api.open-meteo.com/v1/search` |
| Погода и прогноз | `https://api.open-meteo.com/v1/forecast` |

Геокодер возвращает только координаты и часовой пояс. Погодные данные запрашиваются
у forecast-эндпоинта по этим координатам.

## Поток данных

```mermaid
flowchart TD
    A[SourceCraft Code Assistant] -->|stdio JSON-RPC| B[FastMCP server]
    B --> C{Tool router}
    C -->|get_current_weather| D[current_weather]
    C -->|get_forecast| E[forecast]
    C -->|get_current_time| F[current_time]
    D --> G[resolve_city]
    E --> G
    F --> G
    G --> H[TTL cache]
    G --> I[GeocodingClient]
    I --> J[geocoding-api.open-meteo.com/v1]
    D --> K[ForecastClient]
    E --> K
    F --> K
    K --> L[api.open-meteo.com/v1/forecast]
```

## Обработка ошибок

- Пустой результат геокодирования → `CityNotFoundError` → `isError: true`.
- Не-2xx ответ или таймаут → `UpstreamApiError` → `isError: true` с кодом статуса.
- Некорректные аргументы → `InvalidArgumentError` до сетевого вызова.

## Конфигурация

Переменные окружения описаны в `.env.example`:
`OPEN_METEO_GEOCODING_URL`, `OPEN_METEO_FORECAST_URL`, `HTTP_TIMEOUT`,
`CACHE_TTL`, `DEFAULT_LANGUAGE`, `LOG_LEVEL`.
