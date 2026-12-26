# Changelog

Все заметные изменения в проекте документируются в этом файле.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/),
версионирование — [Semantic Versioning](https://semver.org/lang/ru/).

Теги в git пока не создавались; история ниже сгруппирована по эпикам из `docs/ROADMAP.md` / `docs/WBS.md`.

## [Unreleased]

### Added

- **Эпик 14 — Стабилизация (2026-12):** регрессионные тесты `tests/test_parsers.py` (15 тестов: ленивая инициализация ChromeDriver, `PRAGMA busy_timeout`, `parse_id_input`); всего 166 тестов.
- **Эпик 13 — Документация (2026-12):** актуализация README, ARCHITECTURE, WBS, ROADMAP, PBS, PROJECT_VISION, SDD; спецификации spec_3.1/3.2/4.1 переведены в статус «Завершено»; добавлены `LICENSE` (Apache-2.0), `NOTICE`, `CHANGELOG.md`, `CONTRIBUTING.md`.
- **Эпик 12.2 — Сравнение сборок (2026-12):** вкладка «Сравнение сборок» на странице «ПК-подбор» — side-by-side сравнение 2–3 сохранённых сборок по цене, TDP, Benefit и комплектующим.
- **Эпик 12.4 — История изменений (2026-12):** модель `ChangeLog`, функция `log_change()`, страница «История изменений» в дашборде, интеграция аудит-лога в `save_build()` и `delete_saved_build()`.
- **Эпик 12.5 — Экспорт сборок (2026-12):** кнопка «Экспорт в JSON» на странице сохранённых сборок — скачивание `.json` с полной информацией о сборке (название, цена, Benefit, TDP, рекомендуемая мощность БП, компоненты).
- **Эпик 9 — UI/UX (2026-11/12):** тёмная тема по умолчанию с цифровым зелёным акцентом (#00ff41), единая цветовая палитра (`dnsight/config/colors.py`), отказ от эмодзи в интерфейсе, адаптивная вёрстка (viewport, медиа-запросы), шрифт Inter, анимации и переходы, «жидкое стекло» и фоновое изображение дашборда, компактная боковая панель с кнопками управления в одну строку.
- **Эпик 8 — Подбор по бюджету (2026-11):** подбор оптимальных сборок ± от заданного бюджета, критерий оптимизации, сохранение и загрузка сборок (`saved_builds`), рекомендация мощности БП, учёт TDP, интеграция с ассистентом сборки.
- **Эпик 7 — Документация (2026-11):** PROJECT_VISION, PBS, WBS, ROADMAP, ARCHITECTURE, SDD, docstrings для публичных функций.
- **Эпик 6 — Тестирование (2026-11):** 151 автотест (pytest): normalization, benefit, compatibility, component_service, components, product_status, backup, build_assistant, builds.
- **Эпик 5 — Дашборд (2026-06/11):** 13 страниц Streamlit (сводка, таблицы, диагностика, формы, графики, аналитика, запросы, подбор, тепловые карты, ПК-подбор, ассистент сборки, настройки, статус товаров); пагинация таблиц; экспорт CSV/Excel; кэширование `@st.cache_data`; страница статуса товаров; бэкап БД с ротацией (3 файла) и integrity check.
- **Эпик 4 — Ассистент сборки (2026-11):** поэтапный подбор компонентов (CPU → GPU → Motherboard → RAM → Case → Cooler → PSU → Storage), проверка совместимости, сортировка по Benefit и комбинированному скору тепловых карт, итоговая стоимость и TDP в реальном времени.
- **Эпик 3 — Метрики (2026-05/06):** Benefit = Score / Price, нормализация скоров, формулы скоров для Motherboard, RAM, PSU, Storage, Case, Cooler; история цен, скоров и выгодности.
- **Эпик 2 — БД и ORM (2026-05):** SQLAlchemy 2.0 модели, Alembic-миграции, `init_db()`, валидация цен.
- **Эпик 1 — Парсинг (2026-05):** парсер DNS-Shop (undetected-chromedriver), парсер PassMark (CPU/GPU), сохранение в БД.
- **Компоненты:** CPU, GPU, Motherboard, RAM, PSU, Storage, Case, Cooler (`dnsight/components/`).
- **Инфраструктура:** автоматический бэкап БД (при старте app.py, перед парсингом/пересчётом, вручную из «Настроек»), логирование в `logs/`, конфигурация через `.env`.

### Changed

- **Эпик 10 — Стабильность (2026-11):** валидация краевых случаев (product_name, url, цена ≥ 0, нулевая цена → None, пустые specs); обработка ValueError/Exception в парсерах и `run_full_update`; graceful degradation при отсутствии Chrome; индексы БД; пакетная загрузка атрибутов и скоров; ленивая загрузка страниц таблиц и запросов; кэш тепловых карт 24 ч.
- Рефакторинг: `ComponentService` как единая точка доступа к данным; централизованная конфигурация (`dnsight/config/settings.py`); миграция CSS во внешний файл `static/style.css`; консолидация констант; удаление дублирующихся определений в `settings.py`.
- Переименование модели `Component` → `Product`; переход на async-парсеры; упрощение схемы БД.
- Производительность: параллельная загрузка данных, session-per-cache, настройка engine, `PRAGMA foreign_keys=ON`.

### Fixed

- **Критично:** парсинг DNS/PassMark не запускался — `app.py`, `run_parser.py`, `update_passmark.py` проверяли `parser.driver is None` сразу после конструктора, хотя драйвер создаётся лениво; добавлен публичный метод `ensure_driver()` в `DNSParser` и `PassMarkParser`.
- `KeyError` при удалении товаров на странице «Диагностика» (`edited_df[""]` → `edited_df["Удалить"]`); исправлена подпись кнопки удаления.
- Устаревшие данные в таблицах после удаления: добавлен `st.cache_data.clear()` в обоих путях удаления (`dashboard/pages/tables.py`).
- `database is locked` в SQLite: `timeout=30` в `connect_args` + `PRAGMA busy_timeout=30000` при каждом подключении.
- Логи затирались при каждом запуске (`mode='w'`): parser/passmark/dashboard переведены на append-режим (`mode='a'`).
- Иконки Font Awesome и шрифт Inter переведены на self-hosting: внешние CDN-ссылки убраны из `app.py`. Шрифты встроены в CSS как base64 data-URI (`static/vendor/fontawesome/all.inline.css`, `static/vendor/inter/inter.inline.css`; генерируются `scripts/build_inline_assets.py`), т.к. Streamlit отдаёт `.woff2` как `application/octet-stream` + `nosniff`, и браузер отказывался загружать шрифты («квадратики» вместо иконок). Дополнительно зарегистрированы MIME-типы шрифтов в `app.py`.
- Ошибка кэша в heatmaps: убран `@st.cache_data` с component getters (f3dcd72).
- Ошибки типизации Pylance в `queries`, `component_service`, `recalc` (63f4940).
- Квадратные summary-карточки с hover-эффектом (e3b858d).
- `StorageComponent`: ошибка атрибута `product_id` в builds.py (94169fe).
- UNIQUE constraint на `models.name` при парсинге Storage (8de24d7).
- Утечки сессий БД, детекция 403, retry-логика парсера, `safe_get` с повторами.
- `None`-цены в выборе CPU/GPU; фильтрация товаров без цены; фильтр свежести цен.
- `MOTHERBOARD` добавлен в `ComponentType`; исправлен импорт `RETRY_DELAY` в dns.py.
- Дублирующиеся константы в `settings.py`; отступы в `app.py`.

### Security

- Лицензия изменена на Apache-2.0 с явным запретом использования названия «Component Hunter» / «DNSight» без разрешения (п. 6).
- `.env`, `dnsight.db`, `logs/`, `backups/` исключены из git (`.gitignore`).

[Unreleased]: https://github.com/oldflexer/dnsight/commits/refactor
