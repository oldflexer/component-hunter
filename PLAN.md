# План доработок Component Hunter

## Статус выполнения
- [x] 1. Исправить отступ в dnsight/parsers/dns.py (строка ~138) в `dnsight/parsers/dns.py` (строка ~138)
- [x] 2. Создать `dnsight/components/ram.py` (RAMComponent)
- [x] 3. Создать `dnsight/components/psu.py` (PSUComponent)
- [x] 4. Создать `dnsight/components/storage.py` (StorageComponent)
- [x] 5. Обновить `dnsight/components/__init__.py` (экспорт новых классов)
- [x] 6. Обновить `dnsight/services/component_service.py` (методы для RAM, PSU, Storage)
- [x] 7. Добавить `db.close()` в `run_parser.py` (блок finally)
- [x] 8. Изменить `headless=True` на `headless=False` в `dnsight/workers/update_passmark.py`

---

## Подробное описание задач

### 1. Исправить отступ в `dnsight/parsers/dns.py` (строка ~138)
**Проблема:** После блока `except` в методе `_parse_category_attempt` комментарий `# --- Парсинг ---` находится на уровне модуля (0 отступов), а следующий код метода — с отступом 8 пробелов.

**Решение:** Выровнять комментарий под отступ метода (8 пробелов).

**Файл:** `dnsight/parsers/dns.py`

---

### 2. Создать `dnsight/components/ram.py` — RAMComponent
**Проблема:** Отсутствует реализация компонента RAM, хотя скоры рассчитываются в `saver.py`.

**Реализация по паттерну существующих компонентов:**
- Класс `RAMComponent(BaseComponent)`
- Методы: `get_score()`, `get_benefit()`, `get_socket()` → `""`, `get_pcie_version()` → `0.0`
- Дополнительно: `get_capacity()`, `get_freq()`, `get_cl()`, `get_ecc()`, `get_heatsink()`, `get_channels()`
- Загрузка атрибутов через константы из `dnsight.config.attributes`:
  - `ATTR_RAM_TOTAL`, `ATTR_RAM_MODULE`, `ATTR_RAM_FREQ`, `ATTR_RAM_CAS`, `ATTR_RAM_ECC`, `ATTR_RAM_HEATSINK`, `ATTR_RAM_CHANNELS`

---

### 3. Создать `dnsight/components/psu.py` — PSUComponent
**Проблема:** Отсутствует реализация компонента PSU.

**Реализация:**
- Класс `PSUComponent(BaseComponent)`
- Методы: `get_score()`, `get_benefit()`, `get_socket()` → `""`, `get_pcie_version()` → `0.0`
- Дополнительно: `get_power()`, `get_cert()`, `get_cables()`, `get_sleeving()`, `get_protections()`
- Загрузка атрибутов:
  - `ATTR_PSU_POWER`, `ATTR_PSU_CERT`, `ATTR_PSU_CABLES`, `ATTR_PSU_SLEEVING`, `ATTR_PSU_PROTECTIONS`

---

### 4. Создать `dnsight/components/storage.py` — StorageComponent
**Проблема:** Отсутствует реализация компонента Storage.

**Реализация:**
- Класс `StorageComponent(BaseComponent)`
- Методы: `get_score()`, `get_benefit()`, `get_socket()` → `""`, `get_pcie_version()` → `0.0`
- Дополнительно: `get_capacity()`, `get_interface()`, `get_read_speed()`, `get_write_speed()`, `get_tbw()`, `get_dwpd()`, `get_warranty()`
- Загрузка атрибутов:
  - `ATTR_STORAGE_CAPACITY`, `ATTR_STORAGE_INTERFACE`, `ATTR_STORAGE_READ`, `ATTR_STORAGE_WRITE`, `ATTR_STORAGE_TBW`, `ATTR_STORAGE_DWPD`, `ATTR_STORAGE_WARRANTY`

---

### 5. Обновить `dnsight/components/__init__.py`
Добавить экспорт новых классов:
```python
from .ram import RAMComponent
from .psu import PSUComponent
from .storage import StorageComponent

__all__ = [
    "BaseComponent",
    "CPUComponent",
    "GPUComponent",
    "MotherboardComponent",
    "CaseComponent",
    "CoolerComponent",
    "RAMComponent",
    "PSUComponent",
    "StorageComponent",
]
```

---

### 6. Обновить `dnsight/services/component_service.py`
Добавить методы для получения компонентов (по паттерну `get_cpu_components`, `get_gpu_components`):
- `get_ram_components()` → `List[RAMComponent]`
- `get_psu_components()` → `List[PSUComponent]`
- `get_storage_components()` → `List[StorageComponent]`

Использовать `ComponentType.RAM`, `ComponentType.PSU`, `ComponentType.STORAGE` из `dnsight.config.settings`.

---

### 7. Добавить `db.close()` в `run_parser.py`
**Проблема:** В функции `main()` создаётся сессия `db = get_db()`, но в блоке `finally` закрывается только драйвер (`parser.close()`), сессия БД не закрывается.

**Решение:** Добавить `db.close()` после `parser.close()`:
```python
finally:
    parser.close()
    db.close()
```

---

### 8. Изменить `headless=True` на `headless=False` в `update_passmark.py`
**Проблема:** Функция `update_passmark_scores()` имеет дефолт `headless=True`, а в `__main__` вызывается с `headless=True`. Это несоответствует `run_parser.py` и `app.py` (там `headless=False`).

**Решение:**
- В сигнатуре функции: `headless: bool = False`
- В `__main__`: `update_passmark_scores(headless=False)` или просто `update_passmark_scores()`

---

## Приоритеты
| Приоритет | Задачи |
|-----------|--------|
| 🔴 Высокий | 1, 7 |
| 🟡 Средний | 2, 3, 4, 5, 6 |
| 🟢 Низкий | 8 |

---

## Тестирование
После выполнения всех задач:
1. Запустить `python -m pytest tests/ -v` — все 62 теста должны пройти
2. Проверить импорт новых компонентов: `from dnsight.components import RAMComponent, PSUComponent, StorageComponent`
3. Проверить работу `run_parser.py` (нет утечек сессий БД)
4. Проверить работу дашборда `streamlit run app.py`