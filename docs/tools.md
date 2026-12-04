# Контракты инструментов

## get_current_weather

Текущая погода в городе.

Вход:

| Параметр | Тип | Обязательный | Описание |
| --- | --- | --- | --- |
| `city` | `str` | да | Название города, например `Moscow` |

Выход:

```json
{"city": "Moscow", "temp_c": -3.4, "wind_kmh": 11.2, "condition": "Overcast"}
```

## get_forecast

Прогноз на N дней.

Вход:

| Параметр | Тип | Обязательный | Описание |
| --- | --- | --- | --- |
| `city` | `str` | да | Название города |
| `days` | `int` | нет, по умолчанию 3 | Количество дней, 1..16 |

Выход:

```json
{"city": "Moscow", "days": [{"date": "2026-12-02", "temp_min": -6.1, "temp_max": -2.0}]}
```

## get_current_time

Текущее время в часовом поясе.

Вход:

| Параметр | Тип | Обязательный | Описание |
| --- | --- | --- | --- |
| `timezone` | `str` | да | Город или IANA-зона, например `Europe/Moscow` |

Выход:

```json
{"timezone": "Europe/Moscow", "datetime": "2026-12-02T06:53:00+03:00", "utc_offset": "+03:00"}
```

## Формат ответа

Обработчики инструментов возвращают Pydantic-модели (`CurrentWeather`, `DailyForecast`,
`CurrentTime`). FastMCP сам формирует MCP-ответ: `structuredContent` с полями модели и
текстовый блок `content` с тем же JSON. Ручная сериализация через `model_dump_json()`
в коде не используется.

## Ошибки

Все инструменты при ошибке возвращают `isError: true` и текст:
`City not found: <name>`, `Upstream API error: <status>` или `Invalid argument: <detail>`.
