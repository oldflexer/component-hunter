# ARCHITECTURE.md — Архитектура системы Component Hunter (DNSight)

## 1. Стек технологий

| Компонент | Технология | Версия | Назначение |
|-----------|------------|--------|------------|
| Язык | Python | 3.10+ | Основной язык разработки |
| База данных | SQLite | — | Хранение данных (возможен переход на PostgreSQL) |
| ORM | SQLAlchemy | 2.0 | Работа с БД, модели, миграции |
| Миграции | alembic | — | Управление версиями схемы БД |
| Парсинг | requests, BeautifulSoup4, undetected-chromedriver, Selenium | — | Сбор данных с DNS-Shop и PassMark |
| Веб-интерфейс | Streamlit, Plotly | — | Дашборд, интерактивные графики |
| Планировщик | APScheduler | — | Объявлен, не используется (нет сервера) |
| Тестирование | pytest | 9.2.0 | Автотесты (857 тестов) |

## 2. Слои архитектуры

```
┌─────────────────────────────────────────────────────────┐
│              PRESENTATION LAYER (Streamlit)             │
│  dashboard/pages/  — 13 страниц дашборда                │
│  dashboard/utils.py — утилиты для дашборда              │
│  app.py — точка входа Streamlit                         │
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
│  colors.py — цветовая палитра дашборда                  │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                 CORE LAYER (dnsight/core/)              │
│  database.py — SessionLocal, init_db, движок БД         │
│  models.py — SQLAlchemy модели                          │
│  logging.py — настройка логирования                     │
│  utils.py — вспомогательные функции                     │
└─────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────┐
│                  DATA LAYER (SQLite)                    │
│  dnsight.db — основная база данных                      │
│  *.db-journal — журнал транзакций SQLite                │
└─────────────────────────────────────────────────────────┘
```

### Вспомогательные каталоги и файлы

| Путь | Назначение |
|------|-----------|
| `run_parser.py` | CLI-точка входа для парсинга DNS |
| `scripts/` | Утилиты: бэкап БД, пересчёт скоров, анализ аномалий, разовые фиксы |
| `migrations/` | Миграции Alembic (версии схемы БД) |
| `static/` | Статические ресурсы дашборда (CSS, изображения, favicon); `static/vendor/` — self-hosted Font Awesome 6.7.2 и Inter (variable), раздаются через `server.enableStaticServing` по URL `/app/static/...` |
| `logs/` | Логи приложения (parser.log, saver.log, backup.log и др.) |
| `backups/` | Автоматические бэкапы БД (ротация, последние 3) |
| `dnsight/utils/` | Утилиты (chrome_version.py — определение версии Chrome) |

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

### Работа дашборда
1. `streamlit run app.py` → загрузка 13 страниц
2. Страницы обращаются к `dnsight/services/` для получения данных
3. Сервисы запрашивают БД через SQLAlchemy Session
4. Тяжелые запросы кэшируются через `@st.cache_data`

## 5. Взаимодействие компонентов

### Ассистент подбора ПК
1. Пользователь выбирает тип первого компонента через `st.selectbox`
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
| Устаревание кэша `@st.cache_data` (M.3) | Кэш может показывать устаревшие данные после обновления БД | Исправлено: `st.cache_data.clear()` после удаления в `tables.py` и после парсинга/пересчёта в `app.py`; убран `@st.cache_data` с component getters в heatmaps (f3dcd72) |