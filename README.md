# DNSight

Python 3.10+ | SQLite | FastAPI | HTML/JS | Apache-2.0 License

DNSight — инструмент для автоматического сбора и анализа комплектующих ПК с DNS-Shop и PassMark. Рассчитывает метрику выгодности Benefit = Score / Price, ведёт историю цен, бенчмарков и выгодности, предоставляет REST API и HTML/JS фронтенд для подбора сборок.

## Возможности

- Парсинг DNS: категории, цены, технические характеристики (с поддержкой синонимов через spec_types).
- Парсинг PassMark: получение баллов производительности для CPU/GPU.
- Расчёт Benefit: Score / Price — чем выше, тем выгоднее.
- Исторические данные: отслеживание динамики цен, скоров и выгодности во времени.
- Визуализация: интерактивный HTML/JS фронтенд с REST API бэкендом.
- **Ассистент сборки:** поэтапный подбор компонентов (CPU → GPU → Motherboard → RAM → Case → Cooler → PSU → Storage) с проверкой совместимости, отображением итоговой стоимости и TDP системы в реальном времени. Сортировка по Benefit, для CPU/GPU — по комбинированному скору из тепловых карт.
- **Статус товаров:** страница управления статусом товаров (активен, архив, удалён).
- Кэширование: фронтенд кэширует данные в localStorage для ускорения загрузки страниц.
- Конфигуратор ПК: подбор компонентов с максимальным Benefit под заданный бюджет (реализован: страницы «ПК-подбор» и «Ассистент сборки»).
- Гибкая БД: отдельные таблицы для каждого типа компонентов, полиморфные истории, поддержка миграций через SQLAlchemy.
- Автоматическое обновление: по расписанию (APScheduler объявлен, не используется без сервера; запуск вручную или через cron/Task Scheduler).

## Поддерживаемые типы компонентов

| Тип | Класс | Скор рассчитывается | Источник скоров |
|-----|-------|---------------------|-----------------|
| **CPU** | `CPUComponent` | Нет (PassMark) | PassMark CPU Benchmarks |
| **GPU** | `GPUComponent` | Нет (PassMark) | PassMark GPU Benchmarks |
| **Motherboard** | `MotherboardComponent` | Да (формула) | VRM фазы, PCIe, RAM, M.2, LAN |
| **RAM** | `RAMComponent` | Да (формула) | Объём, частота, тайминги, ECC, радиатор |
| **PSU** | `PSUComponent` | Да (формула) | Мощность, сертификат, кабели, защита, сливинг |
| **Storage** | `StorageComponent` | Да (формула) | Объём, интерфейс, скорость, TBW, DWPD, гарантия |
| **Case** | `CaseComponent` | Да (формула) | Форм-фактор, длина GPU, высота кулера, вентиляторы |
| **Cooler** | `CoolerComponent` | Да (формула) | TDP, тип охлаждения, шум |

*CPU и GPU скоры берутся из PassMark. Остальные типы рассчитываются по формулам в `dnsight/workers/saver.py`.*

## Технологии

- Язык: Python 3.10+
- База данных: SQLite (возможен переход на PostgreSQL)
- ORM: SQLAlchemy 2.0
- Парсинг: requests, BeautifulSoup4, undetected-chromedriver, Selenium
- Веб-API: FastAPI, Uvicorn
- Фронтенд: HTML5, CSS3, Vanilla JS (без фреймворков)
- Шрифты и иконки: self-hosted (Inter variable, Font Awesome 6.7.2 Free) — без внешних CDN, см. `static/vendor/`
- Планировщик: APScheduler (объявлен, не используется без сервера)
- Методология разработки: Spec-Driven Development (SDD) — спецификации фич хранятся в `docs/`
- **Docker не используется** — развёртывание только через uvicorn

## Структура проекта

```text
component-hunter/
├── app/                     # FastAPI приложение
│   ├── __init__.py
│   ├── main.py              # Точка входа FastAPI
│   ├── api/                 # REST API роутеры
│   │   ├── __init__.py
│   │   ├── assistant.py     # Ассистент сборки
│   │   ├── analytics.py     # Аналитика (KPI-карточки)
│   │   ├── builds.py        # Сохранённые сборки
│   │   ├── change_log.py    # История изменений
│   │   ├── components.py    # Компоненты (с пагинацией)
│   │   ├── diagnostics.py   # Диагностика БД, диск, метрики, health check
│   │   ├── forms.py         # Формы (GET/POST)
│   │   ├── graphs.py        # Данные для графиков
│   │   ├── heatmaps.py      # Тепловые карты совместимости
│   │   ├── parsing.py       # Парсинг, пересчёт, full-cycle
│   │   ├── product_status.py# Управление статусом товаров
│   │   ├── queries.py       # Таблицы компонентов
│   │   ├── selection.py     # Подбор компонентов по типу
│   │   └── settings.py      # Настройки, категории DNS/PassMark
│   ├── celery.py            # Celery приложение (фонывые задачи)
│   ├── services/            # Бизнес-логика для API
│   ├── static/              # Статические файлы (CSS, JS, img)
│   └── tasks/               # Celery задачи (parsing.py)
├── frontend/                # HTML/JS фронтенд
│   ├── index.html           # Главная страница
│   ├── css/
│   │   └── style.css        # Стили (тёмная тема)
│   └── js/
│       ├── api.js           # API клиент
│       ├── app.js           # Основное приложение, навигация
│       └── pages/           # 16 страниц (summary, components, builds, assistant, parsing, tables, changelog, settings, heatmaps, analytics, graphs, product-status, selection, forms, diagnostics, queries)
├── dnsight/                 # Основной пакет (бизнес-логика, без Streamlit)
│   ├── config/              # Конфигурация (settings.py, attributes.py, colors.py)
│   ├── components/          # Компоненты (CPU, GPU, Motherboard, RAM, PSU, Storage, Case, Cooler)
│   ├── core/                # БД, модели, метрики, логирование (с ротацией)
│   ├── parsers/             # DNS и PassMark парсеры
│   ├── services/            # Сервисы (component_service, compatibility, heatmap_service)
│   ├── assistants/          # Ассистент сборки ПК (build_assistant.py)
│   ├── utils/               # Утилиты (chrome_version.py)
│   └── workers/             # Фоновые задачи (recalc, saver, update_passmark)
├── scripts/                 # Вспомогательные скрипты
│   ├── backup_db.py         # Бэкап БД с ротацией (3 шт.) и integrity check
│   ├── recalc_mb_scores.py  # Пересчёт скоров материнских плат
│   ├── recalc_ram_scores.py # Пересчёт скоров памяти
│   ├── recalc_psu_scores.py # Пересчёт скоров блоков питания
│   ├── recalc_benefit_for_types.py # Пересчёт Benefit
│   └── ...                  # Остальные аналитические скрипты
├── docs/                    # Документация (ARCHITECTURE, API, ROADMAP, WBS, PBS, SDD, BUG_AUDIT, spec_*)
├── migrations/              # Миграции Alembic
├── logs/                    # Логи приложения (с ротацией, до 5 файлов по 10 МБ)
├── backups/                 # Бэкапы БД (автоматические, последние 3)
├── static/                  # Статические ресурсы (CSS, шрифты, изображения)
├── requirements.txt
├── alembic.ini              # Конфигурация Alembic
├── run_parser.py            # Точка входа для парсинга DNS
├── Dockerfile               # Сохранён в репозитории, но не используется (Docker отменён)
├── docker-compose.yml       # Сохранён в репозитории, но не используется (Docker отменён)
├── .github/workflows/       # CI/CD (GitHub Actions)
├── CHANGELOG.md             # История изменений
├── CONTRIBUTING.md          # Руководство для контрибьюторов
├── LICENSE                  # Apache License 2.0
└── README.md
```

## Установка и запуск

1. Клонировать репозиторий:
   ```bash
   git clone https://github.com/oldflexer/dnsight.git
   cd dnsight
   ```

2. Создать виртуальное окружение:
   ```bash
   python -m venv venv
   source venv/bin/activate      # Linux/Mac
   venv\Scripts\activate         # Windows
   ```

3. Установить зависимости:
   ```bash
   pip install -r requirements.txt
   ```

4. Настроить переменные окружения:
   скопировать `.env.example` в `.env` и при необходимости указать прокси или URL БД.

5. Инициализировать базу данных:
   ```bash
   python -c "from dnsight.core.database import init_db; init_db()"
   ```

6. Запустить парсинг DNS (пример):
   ```bash
   python run_parser.py
   ```

7. Запустить обновление PassMark:
   ```bash
   python -m dnsight.workers.update_passmark
   ```

8. Запустить пересчёт скоров:
   ```bash
   python -m dnsight.workers.recalc
   ```

9. Запустить API сервер:
   ```bash
   uvicorn app.main:app --reload
   ```

API будет доступно по адресу http://localhost:8000.  
Документация API (Swagger UI): http://localhost:8000/docs  
Фронтенд: http://localhost:8000/frontend/

**Метрики и мониторинг API:**
- `GET /api/diagnostics/health/db` — проверка подключения к БД
- `GET /api/diagnostics/metrics` — метрики API (запросы, время ответа, ошибки)
- `GET /api/diagnostics/` — общая диагностика системы
- Логи API запросов пишутся в `logs/api_access.log` с ротацией (до 5 файлов по 10 МБ)

**Фоновые задачи (Celery + Redis):**
Задачи парсинга, пересчёта скоров и full-cycle выполняются через Celery с Redis брокером (`redis://localhost:6379/0`). Если Redis недоступен, используется fallback на `BackgroundTasks`.

## Основные команды CLI

- `python -c "from dnsight.core.database import init_db; init_db()"` — инициализация БД (создание таблиц)
- `python run_parser.py` — запуск парсера DNS
- `python -m dnsight.workers.update_passmark` — обновление скоров PassMark
- `python -m dnsight.workers.recalc` — пересчёт скоров по формулам
- `python scripts/recalc_mb_scores.py` — пересчёт скоров материнских плат
- `python scripts/recalc_ram_scores.py` — пересчёт скоров памяти
- `python scripts/recalc_psu_scores.py` — пересчёт скоров блоков питания
- `python scripts/recalc_benefit_for_types.py` — пересчёт Benefit
- `python scripts/backup_db.py` — создание бэкапа БД (с integrity check, ротация 3 файлов)
- `python scripts/backup_db.py --vacuum` — бэкап с выполнением VACUUM для освобождения места

## Система бэкапов

Проект включает встроенную систему автоматического бэкапа базы данных (`scripts/backup_db.py`):

**Особенности:**
- Создаёт копию `dnsight.db` с timestamp в имени (`dnsight_YYYYMMDD_HHMMSS_mmmmmm.db`)
- Проверяет целостность БД перед бэкапом (`PRAGMA integrity_check`)
- Ротация: хранит только **последние 3 бэкапа**, старые удаляются автоматически
- Уникальные имена файлов с микросекундами — исключены коллизии при быстром запуске
- Логирование в `logs/backup.log`

**Автоматические точки бэкапа:**
- При запуске API сервера (`uvicorn app.main:app`)
- Перед парсингом DNS (через UI или `run_parser.py`)
- Перед обновлением PassMark
- Перед пересчётом скоров (recalc)
- Ручной запуск через кнопку «Создать бэкап сейчас» на странице Настроек

**CLI использование:**
```bash
# Обычный бэкап
python scripts/backup_db.py

# Бэкап с VACUUM (рекомендуется периодически для освобождения места)
python scripts/backup_db.py --vacuum
```

**Настройка ежедневного бэкапа:**
Добавьте `python scripts/backup_db.py` в Windows Task Scheduler (ежедневно) или cron (Linux/macOS).

## Страница настроек (Settings)

В веб-интерфейсе доступна страница **Настройки** с тремя разделами:

1. **Категории для парсинга DNS** — мультивыбор категорий, которые будут парситься при нажатии «Только DNS» или «Полный цикл». Кнопки «✅ Все» / «❌ Ни одной» для быстрого выбора.

2. **Категории для обновления PassMark** — выбор категорий (CPU, GPU) для обновления скоров. Настройки сохраняются в БД и применяются автоматически.

3. **Бэкап базы данных** — кнопка «📦 Создать бэкап сейчас» для ручного запуска, список существующих бэкапов с размером и датой создания.

## Примеры использования

Дашборд:
- Главная страница: выбор типа компонента, просмотр текущей цены, скоров, Benefit.
- Графики истории: изменение цены, скоров и Benefit за время.
- Топ-10: компоненты с максимальным Benefit на текущий момент.
- **Ассистент сборки:** поэтапный подбор компонентов с проверкой совместимости, отображением итоговой стоимости и TDP системы.
- Тепловые карты: совместимость CPU/GPU, CPU/MB, power matching.
- **Статус товаров:** управление статусом товаров (активен, архив, удалён).

**Ассистент сборки (текущая версия):**
1. Выберите первый компонент из выпадающего списка (Процессор, Видеокарта, Материнская плата и т.д.).
2. На каждом этапе выбирайте компонент из списка, отсортированного по Benefit (для CPU/GPU — по комбинированному скору из тепловых карт).
3. Следите за итоговой стоимостью, TDP системы и рекомендуемой мощностью БП в реальном времени.
4. Переключайтесь между этапами через кнопки вверху страницы.

Конфигуратор («ПК-подбор»):
1. Укажите общий бюджет сборки.
2. Система подберёт несколько оптимальных вариантов сборок ± от бюджета.

## Разработка

История изменений — в [CHANGELOG.md](CHANGELOG.md). Руководство для контрибьюторов — в [CONTRIBUTING.md](CONTRIBUTING.md).

Проект следует методологии **Spec-Driven Development (SDD)**: перед реализацией любой фичи пишется спецификация (файл в `docs/spec_*.md`), которая отвечает на вопросы «Что?» и «Зачем?». Технические решения принимаются на этапе планирования. Результат сверяется со спецификацией через тесты и ревью.

Добавление нового типа компонента:
- Создать новую таблицу в models.py (например, NVMeComponents).
- Добавить запись в product_types.
- Заполнить column_spec_mapping для характеристик.
- Обновить парсер DNS, добавив обработку нового типа.

Запуск тестов:
```bash
pytest tests/
```
На данный момент: 591 теста, все проходят.

## Планы по развитию

### Ближайшие (из docs/ROADMAP.md)
- Эпик 11 — расширение тестового покрытия: интеграционные, E2E и нагрузочные тесты
- Эпик 12 — новый функционал: сравнение сборок, уведомления о ценах, история изменений
- Эпик 13 — актуализация и доработка документации (завершён)
- Эпик 14 — стабилизация и исправление критических ошибок (завершён, 2026-12)

### Завершённые крупные эпики (из ROADMAP.md)
- Подбор по общему бюджету: пользователь указывает бюджет, система подбирает оптимальные сборки ± от бюджета (Эпик 8)
- Автоподбор компонентов по слотам с учётом совместимости

### Исключено из плана (по решению пользователя)

Поддержка UserBenchmark и 3DMark, экспорт сборок в PDF/JSON, Telegram-бот, миграция на PostgreSQL, APScheduler, pre-commit хуки — см. раздел «Исключено» в [docs/ROADMAP.md](docs/ROADMAP.md).

## Лицензия

Проект распространяется под лицензией **Apache License 2.0**. Подробнее в файле [LICENSE](LICENSE).

Название «Component Hunter» / «DNSight» и логотип не лицензируются: использование названия для продвижения производных продуктов без письменного разрешения правообладателя запрещено (п. 6 Apache-2.0). Производные работы не должны создавать впечатление аффилиации с данным проектом.

## Авторы

[oldflexer](https://github.com/oldflexer) и контрибьюторы проекта.

## Благодарности

- DNS Shop за данные (парсинг осуществляется в образовательных целях, с соблюдением robots.txt и задержками).
- PassMark за бенчмарки.
- FastAPI и SQLAlchemy за отличные инструменты.