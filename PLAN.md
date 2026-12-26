# План по доработке покрытия тестами

## Текущее состояние
- **Всего тестов:** 531 (все проходят ✅)
- **Общее покрытие кода:** 58%
- **Целевое покрытие:** 70%+

---

## Приоритеты выполнения

### 🔴 Приоритет 1: Критические файлы дашборда (<30% покрытия)
Требуют использования `streamlit.AppTest` для тестирования UI-компонентов.

| # | Файл | Покрытие | Строк | Описание | Время | Сложность |
|---|------|----------|-------|----------|-------|-----------|
| 1.1 | `dashboard/pages/settings.py` | 98% | 63 | Настройки парсинга DNS/PassMark, бэкап | 1-2 ч | Низкая |
| 1.2 | `dashboard/pages/build_assistant.py` | 5% | 384 | Ассистент сборки ПК, состояния, совместимость | 5-6 ч | Средняя |
| 1.3 | `dashboard/pages/selection.py` | 17% | 126 | Подбор компонентов по бюджету | 3-4 ч | Средняя |
| 1.4 | `dashboard/pages/tables.py` | 21% | 215 | Загрузка таблиц БД, пагинация, удаление | 4-5 ч | Средняя |
| 1.5 | `dashboard/pages/builds.py` | 28% | 468 | Подбор сборок по бюджету, сохранение, рендер | 5-6 ч | Средняя |

**Итого Приоритет 1:** ~19-23 часов

**Тестовые файлы:**
- `tests/test_settings_page_apptest.py`
- `tests/test_build_assistant_apptest.py`
- `tests/test_selection_page_apptest.py`
- `tests/test_tables_page_apptest.py`
- `tests/test_builds_page.py`

### 🟡 Приоритет 2: Средние файлы дашборда (30-60% покрытия)

| # | Файл | Покрытие | Строк | Описание | Время | Сложность |
|---|------|----------|-------|----------|-------|-----------|
| 2.1 | `dashboard/pages/diagnostics.py` | 32% | 82 | Диагностика данных, удаление товаров | 2-3 ч | Низкая |
| 2.2 | `dashboard/pages/heatmaps.py` | 42% | 205 | Тепловые карты, матричные вычисления | 2-3 ч | Низкая |
| 2.3 | `dashboard/pages/product_status.py` | 45% | 150 | Статус товаров, массовые действия | 2-3 ч | Низкая |
| 2.4 | `dashboard/pages/forms.py` | 58% | 120 | Редактирование товаров, цены, скоры | 2-3 ч | Низкая |
| 2.5 | `dashboard/utils.py` | 48% | 97 | Утилиты: safe_image, normalize_matrix, цены | 3-4 ч | Низкая |

**Итого Приоритет 2:** ~11-16 часов

**Тестовые файлы:**
- `tests/test_diagnostics_page.py` (дополнить)
- `tests/test_heatmaps.py` (дополнить)
- `tests/test_product_status_page.py` (дополнить)
- `tests/test_forms_page.py` (дополнить)

### 🟢 Приоритет 3: Остальные файлы дашборда (<20% покрытия)

| # | Файл | Покрытие | Строк | Описание | Время | Сложность |
|---|------|----------|-------|----------|-------|-----------|
| 3.1 | `dashboard/pages/graphs.py` | 16% | 51 | Графики и визуализация | 3-4 ч | Средняя |
| 3.2 | `dashboard/pages/analytics.py` | 14% | 72 | Аналитические отчёты | 3-4 ч | Средняя |

**Итого Приоритет 3:** ~6-8 часов

**Тестовые файлы:**
- `tests/test_graphs_page.py`
- `tests/test_analytics_page.py`

### 🔵 Приоритет 4: dnsight компоненты и утилиты

| # | Файл | Покрытие | Строк | Описание | Время | Сложность |
|---|------|----------|-------|----------|-------|-----------|
| 4.1 | `dnsight/utils/chrome_version.py` | 53% | 83 | Детекция версии Chrome | 2-3 ч | Низкая |
| 4.2 | `dnsight/components/storage.py` | 86% | 97 | Компонент накопителей | 2-3 ч | Низкая |
| 4.3 | `dnsight/components/ram.py` | 90% | 86 | Компонент оперативной памяти | 1-2 ч | Низкая |
| 4.4 | `dnsight/components/cooler.py` | 95% | 65 | Компонент кулеров | 1-2 ч | Низкая |
| 4.5 | `dnsight/components/case.py` | 95% | 65 | Компонент корпусов | 1-2 ч | Низкая |
| 4.6 | `dnsight/components/psu.py` | 98% | 48 | Компонент блоков питания | 1-2 ч | Низкая |
| 4.7 | `dnsight/components/cpu.py` | 100% | 47 | Компонент процессоров | 1-2 ч | Низкая |
| 4.8 | `dnsight/core/logging.py` | 59% | 32 | Логирование | 2-3 ч | Низкая |
| 4.9 | `dnsight/core/backup.py` | 64% | 118 | Бэкап базы данных | 2-3 ч | Низкая |
| 4.10 | `dnsight/services/component_service.py` | 59% | 327 | Сервис компонентов | 3-4 ч | Средняя |
| 4.11 | `dnsight/workers/recalc.py` | 71% | 87 | Пересчёт скоров | 2-3 ч | Низкая |
| 4.12 | `dnsight/workers/saver.py` | 67% | 295 | Сохранение товаров | 3-4 ч | Средняя |
| 4.13 | `dnsight/parsers/dns.py` | 50% | 318 | Парсер DNS-Shop.ru | 4-5 ч | Средняя |
| 4.14 | `dnsight/parsers/passmark.py` | 35% | 172 | Парсер PassMark | 3-4 ч | Средняя |
| 4.15 | `dnsight/workers/update_passmark.py` | 37% | 100 | Обновление PassMark скоров | 3-4 ч | Средняя |

**Итого Приоритет 4:** ~36-44 часа

**Тестовые файлы:**
- `tests/test_chrome_version.py` (дополнить)
- `tests/test_storage_component.py` (дополнить)
- `tests/test_ram_component.py` (дополнить)
- `tests/test_cooler_component.py` (дополнить)
- `tests/test_case_component.py` (дополнить)
- `tests/test_psu_component.py` (дополнить)
- `tests/test_cpu_component.py` (дополнить)
- `tests/test_logging_extended.py`
- `tests/test_backup.py` (дополнить)
- `tests/test_component_service_extended.py`
- `tests/test_recalc.py` (дополнить)
- `tests/test_saver_extended.py`
- `tests/test_parsers_extended.py`
- `tests/test_passmark_parser.py` (дополнить)
- `tests/test_update_passmark.py` (дополнить)

## 📊 Оценочное время реализации

| Приоритет | Задачи | Время | Ожидаемое покрытие |
|-----------|--------|-------|-------------------|
| 1 | settings, build_assistant, selection, tables, builds (AppTest) | 19-23 ч | +15% |
| 2 | diagnostics, heatmaps, product_status, forms, utils | 11-16 ч | +8% |
| 3 | graphs, analytics | 6-8 ч | +5% |
| 4 | dnsight компоненты, парсеры, утилиты | 36-44 ч | +10% |
| **Итого** | | **72-91 часов** | **+38%** |

**Прогнозное итоговое покрытие:** 58% + 38% = **96%+**

---

## 🛠 Технические рекомендации

### Для Streamlit UI файлов (AppTest)
Использовать `streamlit.AppTest` для тестирования рендеринга:

```python
from streamlit.testing.v1 import AppTest

def test_settings_page_render():
    at = AppTest.from_file("dashboard/pages/settings.py")
    at.run()
    assert not at.exception
```

### Для логики без UI
Прямое тестирование функций с моками БД (как уже сделано для summary, queries, heatmaps).

### Для парсеров (требуют Chrome)
Использовать моки для `undetected_chromedriver` и тестировать логику парсинга без реального браузера.

## 📋 Чек-лист выполнения

### Приоритет 1 (AppTest)
- [x] settings.py — тесты настроек DNS/PassMark, бэкапа
- [x] build_assistant.py — тесты состояний ассистента, совместимости (format_price, format_tdp)
- [x] selection.py — тесты подбора по бюджету (test_selection_page.py существует)
- [x] tables.py — исправлены баги (unbound variable id_col_name), тесты таблиц БД, пагинации, удаления
- [x] builds.py — тесты подборки сборок, save_build, select_builds_by_budget, render_cpu_gpu_tab, render_cpu_mb_tab, render_budget_tab

### Приоритет 2 (дополнение существующих)
- [ ] diagnostics.py — render_problem_table, поток удаления
- [ ] heatmaps.py — compute_heatmap_power, combined_cpu_mb, сортировка сокетов
- [x] product_status.py — исправлен баг (unbound variable product_ids_with_price), массовые действия, data_editor
- [ ] forms.py — редактирование характеристик, скоров, ошибки
- [ ] dashboard/utils.py — safe_image, normalize_matrix, цены

### Приоритет 3 (новые файлы)
- [ ] graphs.py — логика графиков без Plotly
- [ ] analytics.py — аналитические вычисления

### Приоритет 4 (dnsight)
- [ ] chrome_version.py — detect_chrome_version, is_chrome_installed
- [ ] storage.py — скоры, benefit, TDP для накопителей (дополнить)
- [ ] ram.py — скоры для памяти (дополнить)
- [ ] cooler.py — TDP и совместимость (дополнить)
- [ ] case.py — длина GPU, высота кулера (дополнить)
- [ ] psu.py — мощность БП (дополнить)
- [ ] cpu.py — граничные случаи (дополнить)
- [x] logging.py — get_logger с режимами w/a (тесты в test_logging_extended.py)
- [x] backup.py — исправлены баги (VACUUM string literal, порядок импортов, возвращаемое значение), граничные случаи бэкапа (дополнить)
- [ ] component_service.py — получение компонентов (дополнить)
- [ ] recalc.py — пересчёт скоров (дополнить)
- [ ] saver.py — сохранение товаров (дополнить)
- [ ] dns.py — парсинг категорий, изображений, ошибок (дополнить)
- [ ] passmark.py — парсинг PassMark данных (дополнить)
- [ ] update_passmark.py — обновление PassMark скоров (дополнить)

---

## ⚠️ Ограничения

1. **Chrome dependency:** Парсеры DNS и PassMark требуют установленного Google Chrome. Тесты для них должны использовать моки.
2. **Streamlit AppTest:** Требует streamlit >= 1.28.0. Нужно проверить версию в проекте.
3. **Сессии БД:** Все тесты с БД должны использовать изолированные сессии и откатывать изменения.

---

## 🚀 Следующие шаги

1. Начать с Приоритета 1 (settings.py через AppTest)
2. После каждого файла запускать `pytest` для проверки
3. По завершении всех приоритетов запустить полный отчёт покрытия:
   ```bash
   .venv\Scripts\python.exe -m pytest tests/ --cov=dnsight --cov=dashboard --cov-report=term-missing
   ```
- `tests/test_dashboard_utils_extended.py`