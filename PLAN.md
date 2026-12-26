# План по исправлению ошибок и доработкам

## Текущее состояние

- **Все 742 теста проходят** ✅
- Общее покрытие: **75%** (цель 70% превышена)
- Ветка `refactor`, опережает `origin/refactor` на 2 коммита
- Все модули импортируются без ошибок

## Проблемы линтинга (ruff)

### Всего ошибок: 524 (379 в продакшн-коде, 145 в тестах)

| Код | Количество | Описание | Приоритет |
|-----|-----------|----------|-----------|
| F401 | 145 | Неиспользуемый импорт | Высокий |
| I001 | 88 | Неотсортированные импорты | Средний |
| UP045 | 57 | Не PEP 604 аннотации (Optional[X]) | Низкий |
| UP006 | 40 | Не PEP 585 аннотации (List[X]) | Низкий |
| BLE001 | 37 | Ловит Exception/BaseException | Высокий |
| SIM117 | 32 | Вложенные `with` вместо одного | Низкий |
| UP017 | 30 | `datetime.timezone.utc` вместо `datetime.UTC` | Низкий |
| F841 | 20 | Локальная переменная не используется | Средний |
| S110 | 7 | `try-except-pass` без логирования | Высокий |
| E722 | 2 | Голый `except:` | Критический |
| SIM102 | 8 | Вложенные `if` можно объединить | Низкий |
| F541 | 5 | f-string без плейсхолдеров | Низкий |
| Остальные | ~70 | Разные (RUF, PIE, C4, PERF, PLW, TRY, B0) | Низкий |

**374 ошибки можно исправить автоматически** (`ruff --fix`), 39 — с `--unsafe-fixes`.

### Форматирование
- 97 из 107 файлов требуют переформатирования (`ruff format`)
- Только 10 файлов уже отформатированы корректно

---

## План действий

### Этап 1: Автофикс (безопасный)

1. Запустить `ruff check --fix` для исправления 374 ошибок
   - F401: удаление неиспользуемых импортов
   - I001: сортировка импортов
   - UP045/UP006: обновление аннотаций типов
   - F841: удаление неиспользуемых переменных
   - F541: удаление лишнего `f` в f-strings
   - PIE790/PIE807: упрощение лямбд и плейсхолдеров

2. Запустить `ruff format` для форматирования 97 файлов

3. Запустить все тесты для проверки, что автофикс не сломал ничего

### Этап 2: Ручной фикс критических проблем

#### BLE001 (37 шт.) — широкий `except Exception:`
Проверить каждый случай, добавить конкретные типы исключений или логирование.

Файлы с наибольшим количеством:
- `dashboard/pages/product_status.py` — массовые блоки активации/деактивации/удаления
- `dashboard/pages/builds.py` — функции сохранения/загрузки сборок
- `dashboard/pages/tables.py` — удаление записей
- `dnsight/services/component_service.py` — получение компонентов
- `dnsight/parsers/dns.py` — парсинг DNS
- `dnsight/core/backup.py` — операции с бэкапом

#### E722 (2 шт.) — голый `except:`
Найти и заменить на конкретные исключения.

#### S110 (7 шт.) — `try-except-pass`
Добавить логирование или комментарий объясняющий, почему исключение игнорируется.

### Этап 3: Исправление проблем в тестах

#### `tests/test_builds_page.py`
- Удалить дублирующий `assert result == []` на строке 625
- Переместить тесты `_select_best_by_criterion` и `_filter_by_budget` из класса `TestGetBuildComponentsFromSaved` в соответствующие классы (`TestSelectBestByCriterion`, `TestFilterByBudget`)
- Исправить сортировку импортов (I001)

#### `tests/test_tables.py`
- Удалить неиспользуемую переменную `mock_render_editor` (строки 213, 230)
- Заменить `lambda: []` на `list` (строки 269, 313)
- Удалить неиспользуемые импорты `Session`, `text` (F401)

#### `tests/test_component_service_extended.py`
- Удалить неиспользуемые импорты `MagicMock`, `patch` (F401)
- Исправить сортировку импортов (I001)

#### `tests/test_selection_page.py`
- Удалить неиспользуемые импорты `text`, `Session`, `Attribute` и др. (F401)
- Исправить сортировку импортов (I001)

#### `tests/test_update_passmark.py`
- Объединить вложенные `with` в один (SIM117, строки 128–129)
- Исправить сортировку импортов (I001)

### Этап 4: Покрытие тестами (опционально, если нужно довести до 70%+)

Файлы ниже 70%:
- `dashboard/pages/builds.py` — 56% (строки 547–788 не покрыты: `render_budget_tab`, `render`, `render_saved_builds_tab`)
- `dashboard/pages/tables.py` — 62% (строки 143–415 не покрыты: пагинация, удаление, экспорт)
- `dashboard/pages/product_status.py` — 45% (строки 125–239 не покрыты: массовые действия, быстрые действия)
- `dnsight/parsers/dns.py` — 50% (требует Chrome/Selenium)

### Этап 5: Финальная проверка

1. `ruff check dashboard/ dnsight/ tests/` — 0 ошибок
2. `ruff format --check dashboard/ dnsight/ tests/` — все файлы отформатированы
3. `pytest tests/` — все тесты проходят
4. `pytest tests/ --cov=dnsight --cov=dashboard` — покрытие >= 75%

---

## Команды для выполнения

```bash
# Автофикс безопасных ошибок
.venv\Scripts\python.exe -m ruff check --fix dashboard/ dnsight/ tests/

# Форматирование
.venv\Scripts\python.exe -m ruff format dashboard/ dnsight/ tests/

# Проверка что всё проходит
.venv\Scripts\python.exe -m ruff check dashboard/ dnsight/ tests/
.venv\Scripts\python.exe -m ruff format --check dashboard/ dnsight/ tests/
.venv\Scripts\python.exe -m pytest tests/
```
