# DNSight

Python 3.10+ | SQLite | Streamlit | MIT License

DNSight — инструмент для автоматического сбора и анализа комплектующих ПК с DNS-Shop и PassMark. Рассчитывает метрику выгодности Benefit = Score / Price, ведёт историю цен, бенчмарков и выгодности, предоставляет дашборд и конфигуратор сборок.

## Возможности

- Парсинг DNS: категории, цены, технические характеристики (с поддержкой синонимов через spec_types).
- Парсинг PassMark: получение баллов производительности для CPU/GPU.
- Расчёт Benefit: Score / Price — чем выше, тем выгоднее.
- Исторические данные: отслеживание динамики цен, скоров и выгодности во времени.
- Визуализация: интерактивные графики на Streamlit (Plotly).
- Конфигуратор ПК: подбор компонентов с максимальным Benefit под заданный бюджет.
- Гибкая БД: отдельные таблицы для каждого типа компонентов, полиморфные истории, поддержка миграций через SQLAlchemy.
- Автоматическое обновление: по расписанию (APScheduler или cron).

## Поддерживаемые типы компонентов

| Тип | Класс | Скор рассчитывается | Источник скоров |
|-----|-------|---------------------|-----------------|
| **CPU** | `CPUComponent` | Нет (PassMark) | PassMark CPU Benchmarks |
| **GPU** | `GPUComponent` | Нет (PassMark) | PassMark GPU Benchmarks |
| **Motherboard** | `MotherboardComponent` | Да (формула) | VRM фазы, PCIe, RAM, M.2, LAN |
| **RAM** | — | Да (формула) | Объём, частота, тайминги, ECC, радиатор |
| **PSU** | — | Да (формула) | Мощность, сертификат, кабели, защита, сливинг |
| **Storage** | — | Да (формула) | Объём, интерфейс, скорость, TBW, DWPD, гарантия |
| **Case** | `CaseComponent` | Да (формула) | Форм-фактор, длина GPU, высота кулера, вентиляторы |
| **Cooler** | `CoolerComponent` | Да (формула) | TDP, тип охлаждения, шум |

*CPU и GPU скоры берутся из PassMark. Остальные типы рассчитываются по формулам в `dnsight/workers/saver.py`.*

## Технологии

- Язык: Python 3.10+
- База данных: SQLite (возможен переход на PostgreSQL)
- ORM: SQLAlchemy 2.0
- Парсинг: requests, BeautifulSoup4, undetected-chromedriver, Selenium
- Веб-интерфейс: Streamlit, Plotly
- Планировщик: APScheduler

## Структура проекта

```
component-hunter/
├── dnsight/                 # Основной пакет
│   ├── config/              # Конфигурация (settings.py, attributes.py)
│   ├── calculators/         # Нормализация и расчёт benefit
│   ├── components/          # Компоненты (CPU, GPU, Motherboard, Case, Cooler)
│   ├── core/                # БД, модели, логирование
│   ├── parsers/             # DNS и PassMark парсеры
│   ├── services/            # Сервисы для дашборда
│   └── workers/             # Фоновые задачи (recalc, saver, update_passmark)
├── dashboard/               # Streamlit дашборд
│   ├── pages/               # Страницы дашборда
│   └── utils.py             # Утилиты для дашборда
├── scripts/                 # Вспомогательные скрипты
│   ├── backup_db.py         # Бэкап БД с ротацией (3 шт.) и integrity check
│   ├── recalc_mb_scores.py  # Пересчёт скоров материнских плат
│   ├── recalc_ram_scores.py # Пересчёт скоров памяти
│   ├── recalc_psu_scores.py # Пересчёт скоров блоков питания
│   ├── recalc_benefit_for_types.py # Пересчёт Benefit
│   └── ...                  # Остальные аналитические скрипты
├── docs/                    # Документация
├── logs/                    # Логи парсинга
├── backups/                 # Бэкапы БД (автоматические, последние 3)
├── requirements.txt
├── app.py                   # Точка входа Streamlit
├── run_parser.py            # Точка входа для парсинга DNS
└── README.md
```

## Установка и запуск

1. Клонировать репозиторий:
   ```bash
   git clone https://github.com/yourusername/dnsight.git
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

9. Запустить веб-дашборд:
   ```bash
   streamlit run app.py
   ```

Дашборд будет доступен по адресу http://localhost:8501.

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
- При запуске веб-приложения (`app.py`)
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
- Конфигуратор: задайте бюджет, получите список оптимальных деталей.
- Тепловые карты: совместимость CPU/GPU, CPU/MB, power matching.

Конфигуратор (первая версия):
1. Выберите целевое назначение (игры, работа, универсал).
2. Укажите бюджет.
3. Система подберёт для каждого слота (CPU, GPU, RAM…) компонент с максимальным Benefit, укладывающийся в бюджет.

## Разработка

Добавление нового типа компонента:
- Создать новую таблицу в models.py (например, NVMeComponents).
- Добавить запись в product_types.
- Заполнить column_spec_mapping для характеристик.
- Обновить парсер DNS, добавив обработку нового типа.

Запуск тестов (если будут):
```bash
pytest tests/
```

## Планы по развитию

- Поддержка UserBenchmark и 3DMark.
- Умный конфигуратор с проверкой совместимости (сокеты, TDP, питание).
- Экспорт сборок в PDF/JSON.
- Telegram-бот для уведомлений о падении цен.
- Миграция на PostgreSQL для больших объёмов данных.

## Лицензия

MIT License. Подробнее в файле LICENSE.

## Авторы

Ваше имя / команда

## Благодарности

- DNS Shop за данные (парсинг осуществляется в образовательных целях, с соблюдением robots.txt и задержками).
- PassMark за бенчмарки.
- Streamlit и SQLAlchemy за отличные инструменты.