# ARCHITECTURE.md — Архитектура системы Component Hunter (DNSight)

## 1. Стек технологий

| Компонент | Технология | Версия | Назначение |
|-----------|------------|--------|------------|
| Язык | Python | 3.10+ | Основной язык разработки |
| База данных | SQLite | — | Хранение данных (возможен переход на PostgreSQL) |
| ORM | SQLAlchemy | 2.0 | Работа с БД, модели, миграции |
| Миграции | alembic | — | Управление версиями схемы БД |
| Парсинг | requests, BeautifulSoup4, undetected-chromedriver, Selenium | — | Сбор данных с DNS-Shop и PassMark |
| Веб-API | FastAPI, Uvicorn | — | REST API бэкенда |
| Фронтенд | HTML5, CSS3, Vanilla JS | — | Клиентский интерфейс |
| Тестирование | pytest, httpx | 9.2.0 | Автотесты (API + юнит-тесты) |

## 2. Слои архитектуры

```
┌─────────────────────────────────────────────────────────┐
│           PRESENTATION LAYER (FastAPI + HTML/JS)        │
│  frontend/         — HTML, CSS, JS клиент               │
│  app/main.py       — точка входа FastAPI                │
│  app/api/          — REST API роутеры                   │
│  app/services/     — Бизнес-логика для API              │
│  app/static/       — Статические файлы (CSS, JS, img)   │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│               SERVICES LAYER (dnsight/services/)        │
│  component_service.py — работа с компонентами           │
│  compatibility.py — проверка совместимости              │
│  heatmap_service.py — тепловые карты                    │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│             ASSISTANTS LAYER (dnsight/assistants/)      │
│  build_assistant.py — ассистент поэтапной сборки ПК     │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│             COMPONENTS LAYER (dnsight/components/)      │
│  base.py — базовый класс компонента                     │
│  cpu.py, gpu.py, motherboard.py, case.py,               │
│  cooler.py, ram.py, psu.py, storage.py                  │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│             CALCULATORS LAYER (dnsight/calculators/)    │
│  benefit.py — расчёт Benefit, нормализация              │
│  normalization.py — приведение скоров к шкале           │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│               WORKERS LAYER (dnsight/workers/)          │
│  saver.py — сохранение данных в БД                      │
│  recalc.py — пересчёт скоров                            │
│  update_passmark.py — обновление скоров PassMark        │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│              PARSERS LAYER (dnsight/parsers/)           │
│  dns.py — парсер DNS-Shop                               │
│  passmark.py — парсер PassMark                          │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                CONFIG LAYER (dnsight/config/)           │
│  settings.py — конфигурация, константы                  │
│  attributes.py — константы атрибутов                    │
│  colors.py — цветовая палитра                           │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                 CORE LAYER (dnsight/core/)              │
│  database.py — SessionLocal, init_db, движок БД         │
│  models.py — SQLAlchemy модели                          │
│  logging.py — настройка логирования                     │
│  utils/ — утилиты (queries.py — запросы к БД)           │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                  DATA LAYER (SQLite)                    │
└─────────────────────────────────────────────────────────┘
```

### Вспомогательные каталоги и файлы

| Путь | Назначение |
|------|-----------|
| `app/main.py` | Точка входа FastAPI |
| `app/api/` | REST API роутеры (компоненты, сборки, ассистент, парсинг, таблицы, changelog, настройки, запросы) |
| `app/services/` | Бизнес-логика для API |
| `app/static/` | Статические ресурсы (CSS, изображения) |
| `frontend/` | HTML/JS фронтенд (index.html, js/, css/) |
| `run_parser.py` | CLI-точка входа для парсинга DNS |
| `scripts/` | Утилиты: бэкап БД, пересчёт скоров, анализ аномалий, разовые фиксы |
| `migrations/` | Миграции Alembic (версии схемы БД) |
| `static/` | Статические ресурсы (CSS, изображения, favicon) |
| `logs/` | Логи приложения |
| `backups/` | Автоматические бэкапы БД (ротация, последние 3) |
| `dnsight/utils/` | Утилиты (chrome_version.py, queries.py — запросы к БД) |

## 3. Модели данных (SQLAlchemy)

| Модель | Описание | Связи |
|--------|----------|-------|
| `ProductType` | Тип продукта (CPU, GPU, Motherboard, ...) | 1:N с Model, Attribute |
| `Model` | Модель компонента | N:1 с ProductType, 1:N с ModelScore, Product |
| `Product` | Конкретный товар с ценой | N:1 с Model, N:1 с ProductType, 1:N с PriceHistory, AttributeValue, BenefitHistory |
| `Attribute` | Название характеристики | N:1 с ProductType, 1:N с AttributeValue |
| `AttributeValue` | Значение характеристики товара | N:1 с Product, N:1 с Attribute |
| `ModelScore` | Балл производительности модели | N:1 с Model |
| `PriceHistory` | История цены товара | N:1 с Product |
| `BenefitHistory` | История Benefit товара | N:1 с Product |
| `Setting` | Настройки приложения (ключ-значение) | — |
| `SavedBuild` | Сохранённая пользователем сборка ПК (JSON с компонентами, итоговая цена, TDP, рекомендуемая мощность БП) | — |

> **Примечание о схеме БД.** Схема создаётся двумя путями: `init_db()` вызывает `Base.metadata.create_all()` (создаёт недостающие таблицы), а изменения схемы версионируются миграциями Alembic (`migrations/`). При изменении моделей следует создавать миграцию (`alembic revision --autogenerate`), а не полагаться только на `create_all`.

## 4. Поток данных

### Парсинг DNS-Shop
1. `run_parser.py` → `dnsight/parsers/dns.py` → сбор категорий, товаров, характеристик
2. `dnsight/workers/saver.py` → сохранение в БД через SQLAlchemy
3. Бэкап БД перед парсингом (автоматически)

### Обновление PassMark
1. `python -m dnsight.workers.update_passmark` → `dnsight/parsers/passmark.py` → получение скоров
2. Сохранение в `model_scores` через `saver.py`

### Пересчёт скоров и Benefit
1. `python -m dnsight.workers.recalc` → пересчёт скоров по формулам
2. `python scripts/recalc_benefit_for_types.py` → пересчёт Benefit для всех типов

### Работа API
1. `uvicorn app.main:app` → запуск FastAPI сервера
2. Фронтенд (`frontend/`) обращается к API через `fetch()`
3. API роутеры обращаются к `dnsight/services/` для получения данных
4. Сервисы запрашивают БД через SQLAlchemy Session
5. Фоновые задачи парсинга выполняются через `BackgroundTasks` с `task_id` для отслеживания прогресса

## 5. Взаимодействие компонентов

### Ассистент подбора ПК
1. Пользователь выбирает тип первого компонента через выпадающий список на фронтенде
2. `BuildAssistant` (`dnsight/assistants/build_assistant.py`) управляет состоянием сборки
3. На каждом этапе отображаются совместимые компоненты, отсортированные по Benefit
4. Для CPU/GPU — сортировка по комбинированному скору из тепловых карт
5. Отображается итоговая стоимость, TDP системы, рекомендуемая мощность БП

### Тепловые карты
1. `dashboard/pages/heatmaps.py` → `dnsight/services/heatmap_service.py`
2. Загрузка CPU, GPU, Motherboard из БД
3. Построение матриц совместимости (сокет, PCIe, питание)
4. Визуализация через Plotly

## 6. Система бэкапов

- `scripts/backup_db.py` — создание бэкапа с timestamp
- `PRAGMA integrity_check` перед бэкапом
- Ротация: хранятся последние 3 бэкапа
- Автоматические точки бэкапа: запуск app.py, парсинг DNS, обновление PassMark, пересчёт скоров
- Ручной запуск через страницу Настроек

## 7. Ограничения и известные проблемы

| Проблема | Описание | Решение |
|----------|----------|---------|
| `database is locked` | Блокировка SQLite при параллельном доступе | Исправлено: `timeout=30` в `connect_args` + `PRAGMA busy_timeout=30000` при каждом подключении (см. `dnsight/core/database.py`) |
| Нет сервера для APScheduler | Автообновление не работает автоматически | Запуск вручную или через cron/Task Scheduler |
| Тестовые данные в БД | Тесты могут оставлять мусор в БД | Исправлено: teardown_method удаляет тестовые данные |
| Хеш в названиях компонентов | Некоторые товары с DNS имеют хеш в названии | Удалены из БД, парсер оставляет как есть |
| Отсутствие Chrome при парсинге (H.3, C.5) | Парсер не запускался: проверка `parser.driver is None` до ленивой инициализации всегда истинна | Исправлено: публичный `ensure_driver()` в `DNSParser`/`PassMarkParser`; все точки входа используют его (см. `docs/BUG_AUDIT.md`) |
| Устаревание кэша API | Кэш может показывать устаревшие данные после обновления БД | Исправлено: очистка кэша после парсинга/пересчёта через BackgroundTasks; фронтенд кэширует данные в localStorage |

## 8. Мониторинг и логирование

### Ротация логов
- `dnsight/core/logging.py` использует `RotatingFileHandler` вместо `FileHandler`
- Параметры ротации: `max_bytes=10 MB`, `backup_count=5` (по умолчанию)
- Настраиваются через аргументы `setup_logging()` и `get_logger()`

### Метрики API
- `MetricsCollector` в `app/api/diagnostics.py` собирает метрики API в реальном времени
- `GET /api/diagnostics/metrics` — получить все метрики
- `GET /api/diagnostics/health/db` — проверка подключения к БД (`SELECT 1`)
- Middleware логирования в `app/main.py` записывает каждый запрос (метод, путь, статус, время выполнения) в `logs/api_access.log` и в `MetricsCollector`