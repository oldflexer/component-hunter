# API.md — REST API Reference (DNSight / Component Hunter)

Базовый URL: `http://localhost:8000`  
Документация Swagger UI: `http://localhost:8000/docs`  
OpenAPI спецификация: `http://localhost:8000/openapi.json`

---

## Содержание

1. [Health & Диагностика](#health--диагностика)
2. [Компоненты](#компоненты)
3. [Сборки (Builds)](#сборки-builds)
4. [Настройки (Settings)](#настройки-settings)
5. [Парсинг](#парсинг)
6. [Ассистент подбора ПК](#ассистент-подбора-пк)
7. [Таблицы (Queries)](#таблицы-queries)
8. [Тепловые карты (Heatmaps)](#тепловые-карты-heatmaps)
9. [История изменений (Change Log)](#история-изменений-change-log)
10. [Графики (Graphs)](#графики-graphs)
11. [Аналитика (Analytics)](#аналитика-analytics)
12. [Статус товаров (Product Status)](#статус-товари-product-status)
13. [Подбор компонентов (Selection)](#подбор-компонентов-selection)
14. [Формы (Forms)](#формы-forms)

---

## Health & Диагностика

### GET /health
Проверка работоспособности API.

**Ответ:**
```json
{"status": "ok"}
```

### GET /api/diagnostics
Общая диагностика системы (БД, диск, парсеры).

### GET /api/diagnostics/database
Диагностика только базы данных.

### GET /api/diagnostics/health/db
Легковесная проверка подключения к БД (`SELECT 1`).

**Ответ:**
```json
{"status": "ok", "database": "connected"}
```

### GET /api/diagnostics/disk
Диагностика дискового пространства.

### GET /api/diagnostics/metrics
Метрики API: количество запросов, время ответа, ошибки по эндпоинтам.

---

## Компоненты

### GET /api/components/
Список всех доступных типов компонентов.

### GET /api/components/{component_type}
Список компонентов указанного типа с пагинацией.

**Параметры запроса:**
- `limit` (int, 0–1000) — максимум записей
- `offset` (int, ≥0) — смещение

**Ответ:**
```json
{
  "type": "CPU",
  "components": [...],
  "total": 42
}
```

### GET /api/components/{type_name}
Алиас для совместимости.

---

## Сборки (Builds)

### GET /api/builds/
Список всех сохранённых сборок.

### GET /api/builds/{build_id}
Получение сборки по ID.

### POST /api/builds/
Создание новой сборки.

**Тело запроса:**
```json
{
  "name": "Игровая сборка",
  "components_json": {"cpu": 1, "gpu": 2, "mb": 3},
  "total_price": 75000.0,
  "total_benefit": 3.5,
  "total_tdp": 450,
  "recommended_psu_power": 650
}
```

### DELETE /api/builds/{build_id}
Удаление сборки по ID.

---

## Настройки (Settings)

### GET /api/settings/{key}
Получение значения настройки по ключу.

### PUT /api/settings/{key}
Обновление или создание настройки.

**Тело запроса:**
```json
{"value": "новое значение"}
```

**Ответ:**
```json
{"key": "...", "value": "...", "status": "saved"}
```

### GET /api/settings/dns/categories
Список категорий DNS-Shop для парсинга.

### GET /api/settings/passmark/categories
Список категорий PassMark для парсинга.

---

## Парсинг

### POST /api/parsing/passmark
Запуск обновления скоров PassMark (CPU/GPU).

**Тело запроса:**
```json
{"update_cpu": false, "update_gpu": false}
```

### POST /api/parsing/recalc
Запуск пересчёта скоров и benefit.

### POST /api/parsing/full-cycle
Полный цикл: парсинг + пересчёт.

**Тело запроса:**
```json
{"categories": []}
```

Все endpoints возвращают `{"task_id": "...", "status": "queued"}`.

---

## Ассистент подбора ПК

### GET /api/assistant/steps
Список рекомендуемых шагов подбора компонентов.

### POST /api/assistant/start?session_id={id}&first_component_type=CPU
Начать новую сессию подбора.

### GET /api/assistant/state/{session_id}
Получить текущее состояние сессии.

### POST /api/assistant/select/{session_id}?component_type=CPU&product_id=1
Выбрать компонент для текущего шага.

### POST /api/assistant/deselect/{session_id}?component_type=CPU
Убрать выбранный компонент.

### POST /api/assistant/reset/{session_id}
Сбросить состояние сессии.

### GET /api/assistant/options/{session_id}/{component_type}
Доступные варианты компонента для типа.

### GET /api/assistant/summary/{session_id}
Сводка текущей сборки.

---

## Таблицы (Queries)

### GET /api/queries/{component_type}
Данные компонентов для табличного представления с фильтрацией.

---

## Тепловые карты (Heatmaps)

### GET /api/heatmaps/
Данные для тепловых карт совместимости компонентов.

---

## История изменений (Change Log)

### GET /api/changelog/
История изменений товаров (цена, benefit, статус).

---

## Графики (Graphs)

### GET /api/graphs/{chart_type}
Данные для графика указанного типа.

Поддерживаемые типы: `price_distribution`, `benefit_distribution`, `score_distribution`, `component_count`.

---

## Аналитика (Analytics)

### GET /api/analytics
Аналитические отчёты: общее количество компонентов, сборок, средний benefit, топ компонентов.

---

## Статус товаров (Product Status)

### GET /api/product-status/
Список всех товаров со статусом активности.

### POST /api/product-status/{product_id}/status
Обновить статус товара (активен/неактивен).

**Тело запроса:**
```json
{"is_active": true}
```

---

## Подбор компонентов (Selection)

### GET /api/selection/{component_type}
Доступные варианты компонента указанного типа для подборщика сборок.

---

## Формы (Forms)

### GET /api/forms/
Получить данные формы.

### POST /api/forms/
Отправить данные формы.

---

## Коды ошибок

| Код | Описание |
|-----|----------|
| 200 | Успешный запрос |
| 400 | Ошибка валидации (например, неверный тип компонента) |
| 404 | Ресурс не найден (компонент, сборка, настройка) |
| 500 | Внутренняя ошибка сервера |

---

## Аутентификация

API не требует аутентификации. Все эндпоинты открыты.

---

## Ограничения

- Пагинация: `limit` максимум 1000 записей
- Celery задачи требуют Redis сервер (`redis://localhost:6379/0`)
- Фоновые задачи выполняются через `BackgroundTasks` fallback, если Celery/Redis недоступны
