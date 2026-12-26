# PLAN.md — План исправлений, доработок и улучшений

## Статус
- **Дата создания:** 28.11.2026
- **Ветка:** `refactor`
- **Последний коммит:** `2ce186b` — feat: добавить кэширование для ускорения загрузки страниц дашборда

## Текущие приоритеты

### 1. Переход на Spec-Driven Development (SDD)
| # | Задача | Описание | Файлы |
|---|--------|----------|-------|
| 1.1 | ✅ Создать проектный шаблон спецификации | На основе `docs/SDD.md` разработан `docs/SDD_TEMPLATE.md` — заготовка для описания фич (что, зачем, критерии готовности, пользователи, правила поведения) | `docs/SDD_TEMPLATE.md` |
| 1.2 | Обновить `PLAN.md` под SDD workflow | Добавить раздел про SDD: перед реализацией любой задачи пишется спецификация | `PLAN.md` |
| 1.3 | ✅ Написать спецификации для оставшихся задач | Подготовлены спецификации: тесты `build_assistant.py` (4.1), пагинация таблиц (3.1), экспорт CSV/Excel (3.2) | `docs/spec_4.1_tests_build_assistant.md`, `docs/spec_3.1_pagination_tables.md`, `docs/spec_3.2_export_csv_excel.md` |

### 2. Документация
| # | Задача | Описание | Файлы |
|---|--------|----------|-------|
| 2.1 | ✅ Обновить `README.md` | Добавлена информация об ассистенте сборки, кэшировании, статусе товаров, SDD методологии. Исправлены устаревшие строки (APScheduler, конфигуратор). | `README.md` |
| 2.2 | ✅ Docstrings для `dnsight/core/` | Публичные функции в `database.py`, `models.py`, `logging.py` | `dnsight/core/*.py` |
| 2.3 | ✅ Docstrings для `dnsight/services/` | `component_service.py`, `compatibility.py` | `dnsight/services/*.py` |
| 2.4 | ✅ Docstrings для `dnsight/components/` | `base.py`, `cpu.py`, `gpu.py`, `motherboard.py`, `case.py`, `cooler.py`, `ram.py`, `psu.py`, `storage.py` | `dnsight/components/*.py` |
| 2.5 | ✅ Docstrings для `dnsight/calculators/` и `dnsight/workers/` | `benefit.py`, `normalization.py`, `saver.py`, `recalc.py`, `update_passmark.py` | `dnsight/calculators/*.py`, `dnsight/workers/*.py` |
| 2.6 | ✅ Обновить `docs/SDD.md` | Добавлены примеры спецификаций из проекта, интеграция с PLAN.md, порядок работы | `docs/SDD.md` |

### 3. Оставшиеся улучшения дашборда (средний приоритет)
| # | Задача | Описание | Файлы |
|---|--------|----------|-------|
| 3.1 | ✅ Добавить пагинацию в таблицы | Добавлена постраничная загрузка, выбор размера страницы (10/25/50/100), навигация «Назад/Вперёд», индикатор страницы | `dashboard/pages/tables.py` |
| 3.2 | ✅ Добавить экспорт данных в CSV/Excel | Кнопки экспорта на страницах Таблицы и Запросы, учёт фильтров и пагинации, имена файлов с датой | `dashboard/pages/tables.py`, `dashboard/pages/queries.py` |

### 4. Отложенные задачи
| # | Задача | Описание | Файлы | Причина отложения |
|---|--------|----------|-------|-------------------|
| 4.1 | ✅ Написать тесты для `build_assistant.py` | Создан `tests/test_build_assistant.py` с 37 тестами (BuildState + BuildAssistant). Исправлены баги: get_type_id использует type_name.value, compatibility.py добавлен violations = [] | `tests/test_build_assistant.py`, `dnsight/services/component_service.py`, `dnsight/services/compatibility.py` |
| 4.2 | ✅ Обработка ошибок Chrome в парсерах | Добавлена graceful degradation: _get_driver() возвращает None вместо raise RuntimeError, проверки driver is None в методах парсинга, обработка в точках входа (run_parser.py, app.py, update_passmark.py) | `dnsight/parsers/dns.py`, `dnsight/parsers/passmark.py`, `run_parser.py`, `app.py`, `dnsight/workers/update_passmark.py` |

## Workflow: Spec-Driven Development (SDD)

Перед реализацией любой задачи из этого плана необходимо:

1. **Написать спецификацию** по шаблону `docs/SDD_TEMPLATE.md` и сохранить как `docs/spec_<N.N>_<название>.md`.
2. **Согласовать спецификацию** — проверить, что она отвечает на вопросы «Что?» и «Зачем?», но не «Как?» (технические решения принимаются на этапе планирования).
3. **Зафиксировать ID спецификации в PLAN.md** — добавить ссылку на файл спецификации в колонку «Файлы» соответствующей задачи.
4. **Реализовать задачу** — код, тесты, документация.
5. **Сверить результат со спецификацией** — автотесты, чек-лист или ревью подтверждают соответствие критериям готовности из спецификации.
6. **Обновить статус задачи** в PLAN.md (⏭️ → 🔄 → ✅).

Спецификация — это файл в репозитории, доступный для чтения, изменения и ревью всей командой. Без проверки результата со спецификацией задача не считается завершённой.

---

## Исключено из плана (по решению пользователя)
| # | Задача | Причина исключения |
|---|--------|-------------------|
| 5.1 | APScheduler для автоматического обновления | Нет сервера под сервис |
| 5.2 | Dockerfile и docker-compose | Не требуется использование Docker |
| 5.3 | pre-commit хуки | Вероятно, не нужны |

## Порядок выполнения
1. ✅ 1.1 — Создать проектный шаблон спецификации
2. ✅ 1.2 — Обновить PLAN.md под SDD workflow
3. ✅ 1.3 — Написать спецификации для оставшихся задач
4. ✅ 2.1 — Обновить README.md
5. ✅ 2.2 — Добавить docstrings для `dnsight/core/`
6. ✅ 2.3 — Добавить docstrings для `dnsight/services/`
7. ✅ 2.4 — Добавить docstrings для `dnsight/components/`
8. ✅ 2.5 — Добавить docstrings для `dnsight/calculators/` и `dnsight/workers/`
9. ✅ 2.6 — Обновить docs/SDD.md
10. ✅ 3.1 — Пагинация в таблицы
11. ✅ 3.2 — Экспорт данных в CSV/Excel
12. ✅ 4.1 — Тесты для build_assistant.py
13. ✅ 4.2 — Обработка ошибок Chrome в парсерах