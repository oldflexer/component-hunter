# AGENTS.md — DNSight / Component Hunter

Краткое описание структуры проекта, точек входа и правил разработки для быстрого онбординга.

## 1. Структура проекта

```
hermes-agent-work/
├── dnsight/                 # Основной пакет (бизнес-логика, без Streamlit)
│   ├── __init__.py
│   ├── config/              # Конфигурация (settings.py, attributes.py, colors.py)
│   │   ├── settings.py      # ComponentType enum, константы, загрузка .env
│   │   ├── attributes.py    # ATTR_* константы характеристик
│   │   └── colors.py        # Цветовая палитра UI
│   ├── components/          # Классы компонентов (CPU, GPU, MB, RAM, PSU, Storage, Case, Cooler)
│   │   ├── __init__.py      # COMPONENT_REGISTRY: ComponentType → класс компонента
│   │   ├── base.py          # BaseComponent (ABC)
│   │   ├── cpu.py, gpu.py, motherboard.py, ram.py, psu.py, storage.py, case.py, cooler.py
│   ├── core/                # БД, модели, метрики, схемы, логирование, бэкап
│   │   ├── models.py        # SQLAlchemy 2.0 модели (Product, Model, ProductType, ...)
│   │   ├── database.py      # init_db(), get_db(), engine, SessionLocal
│   │   ├── metrics.py       # get_last_price/score/benefit, get_delta_ratio
│   │   ├── schemas.py       # Pydantic-схемы для Future FastAPI API
│   │   ├── backup.py        # create_backup(), safe_create_backup()
│   │   ├── logging.py       # get_logger()
│   │   └── utils.py
│   ├── parsers/             # Парсеры DNS-Shop и PassMark
│   │   ├── __init__.py
│   │   ├── base.py          # Базовый парсер
│   │   ├── dns.py           # DNSParser (undetected-chromedriver)
│   │   └── passmark.py      # PassMarkParser (CPU/GPU скоры)
│   ├── services/            # Сервисы для доступа к данным
│   │   ├── __init__.py
│   │   ├── component_service.py   # ComponentService: get_components(), get_product_component(), ...
│   │   ├── compatibility.py       # CompatibilityService (проверка совместимости)
│   │   └── heatmap_service.py     # Тепловые карты совместимости
│   ├── assistants/          # Ассистент сборки ПК
│   │   └── build_assistant.py     # BuildAssistant, BuildState
│   ├── utils/               # Утилиты (chrome_version.py)
│   └── workers/             # Фоновые задачи (сохранение, пересчёт, PassMark)
│       ├── __init__.py
│       ├── saver.py         # save_product_and_attributes(), mark_unseen_products_inactive()
│       ├── recalc.py        # Пересчёт скоров и benefit
│       └── update_passmark.py   # Обновление PassMark скоров
├── dashboard/               # Streamlit UI (планируется замена на FastAPI + HTML/JS)
│   ├── __init__.py
│   ├── utils.py             # render_delete_confirmation, safe_image, normalize_matrix
│   └── pages/               # 14 страниц дашборда (summary, tables, builds, ...)
├── scripts/                 # CLI скрипты (backup, recalc, load_test, ...)
├── migrations/              # Alembic миграции (8 шт.)
├── static/                  # Статические файлы (CSS, шрифты, изображения)
├── tests/                   # ~890 pytest тестов
├── docs/                    # Документация (ARCHITECTURE, ROADMAP, WBS, PBS, SDD, spec_*)
├── app.py                   # Точка входа Streamlit
├── run_parser.py            # Точка входа парсинга DNS
├── requirements.txt         # Зависимости Python
├── alembic.ini              # Конфигурация Alembic
├── .env.example             # Пример файла окружения
├── PLAN.md                  # План развития проекта
├── README.md                # Основное описание проекта
└── CHANGELOG.md             # История изменений
```

## 2. Точки входа

| Команда | Назначение |
|---------|------------|
| `streamlit run app.py` | Запуск веб-дашборда (порт 8501) |
| `python run_parser.py` | Парсинг DNS-Shop (все категории) |
| `python -m dnsight.workers.update_passmark` | Обновление скоров PassMark (CPU/GPU) |
| `python -m dnsight.workers.recalc` | Пересчёт скоров и benefit по формулам |
| `python scripts/backup_db.py` | Бэкап БД с integrity check и ротацией |
| `pytest tests/` | Запуск всех тестов |

## 3. Ключевые абстракции

### ComponentType (dnsight/config/settings.py)
Enum со значениями: `CPU`, `GPU`, `RAM`, `PSU`, `CASE`, `COOLER`, `STORAGE`, `MOTHERBOARD`.

### COMPONENT_REGISTRY (dnsight/components/__init__.py)
Единый реестр `ComponentType → класс компонента`. Новые типы добавляются только здесь — не нужно править 5+ файлов.

### BaseComponent (dnsight/components/base.py)
Абстрактный базовый класс. Все компоненты наследуются от него. Интерфейс: `get_score()`, `get_benefit()`, `get_socket()`, `get_pcie_version()`.

### ComponentService (dnsight/services/component_service.py)
Единая точка доступа к данным компонентов:
- `get_components(type_name)` — получить все компоненты типа (через COMPONENT_REGISTRY)
- `get_product_component(product)` — создать компонент для продукта по его типу
- `get_all_components_with_products(type_name)` — получить (product, component) пары
- `get_cpu_components()` ... `get_cooler_components()` — обратная совместимость (обёртки над `get_components`)

### Модели БД (dnsight/core/models.py)
- `ProductType` — тип продукта (CPU, GPU, ...)
- `Model` — модель компонента (Ryzen 5 5600, RTX 3060, ...)
- `ModelScore` — скор производительности (PassMark или расчётный)
- `Product` — конкретный товар с ценой
- `Attribute` / `AttributeValue` — характеристики товара
- `PriceHistory` / `BenefitHistory` — история изменений

## 4. Правила разработки

1. **Никаких импортов streamlit/pandas в `dnsight/`** — бизнес-логика должна быть независима от UI. UI-слой живёт в `dashboard/`.
2. **Новые типы компонентов** — добавлять только в `COMPONENT_REGISTRY` (`dnsight/components/__init__.py`), не править `component_service.py` вручную.
3. **Исключения** — не использовать `except Exception: pass` без логирования. Критичные ошибки логируются с `traceback.format_exc()`.
4. **Сессии БД** — использовать `SessionLocal` из `dnsight.core.database`, закрывать сессии после использования.
5. **Тесты** — `pytest tests/`, все должны проходить. Новый функционал — с тестами.
6. **Миграции** — Alembic, `migrations/versions/`. При изменении моделей создавать новую миграцию.
7. **Логирование** — через `dnsight.core.logging.get_logger(name, log_file, mode="a")`, append-режим.

## 5. Текущий фокус (технический долг T.11–T.16)

| ID | Задача | Статус |
|----|--------|--------|
| T.11 | COMPONENT_REGISTRY | ✅ Завершено |
| T.12 | Убрать дубли в component_service.py | ✅ Завершено |
| T.13 | Упростить seen / mark_unseen_products_inactive | ✅ Завершено (убран двойной clear) |
| T.14 | Уменьшить SQL-запросы в get_all_components_with_products | ✅ Завершено (selectinload, 1 SQL-запрос на ветку вместо 5/4) |
| T.15 | Явная обработка ошибок в парсерах | ✅ Частично (логирование в dns.py) |
| T.16 | AGENTS.md / CLAUDE.md | ✅ Завершено (этот файл) |
