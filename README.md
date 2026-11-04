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
├── scripts/                 # Вспомогательные скрипты (пересчёт скоров, анализ)
├── docs/                    # Документация
├── logs/                    # Логи парсинга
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