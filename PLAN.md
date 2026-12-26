# План доработок Component Hunter

## Оставшиеся задачи

### 🔴 Критические
- [x] 1. Восстановить PLAN.md в git (удалён, помечен как D PLAN.md)
- [x] 2. Исправить дублирующийся импорт CATEGORY_TO_TYPE в app.py (строки 18 и 20)

### 🟡 Средние
- [x] 3. Удалить неиспользуемые импорты:
    - import os из dnsight/workers/recalc.py (строка 16)
    - import os из dnsight/workers/update_passmark.py (строка 9)
    - import pandas as pd из dnsight/workers/update_passmark.py (строка 6)
    - ATTR_CPU_TDP, ATTR_GPU_CHIP, ATTR_MODEL, Session из dnsight/workers/recalc.py

### 🟡 Жёсткие значения в dnsight/parsers/dns.py (вынести в settings.py/.env)
- [x] 4. COOLDOWN_SECONDS = 300 (строка 18) → вынести в настройки
- [x] 5. time.sleep(5) в safe_get (строка 68) → использовать RETRY_DELAY
- [x] 6. time.sleep(random.uniform(5, 10)) — 7 вхождений (строка 305) → вынести в настройки
- [x] 7. max_attempts: int = 3 (строка 60) → использовать URL_LOAD_ATTEMPTS

### 🟡 Жёсткие значения в run_parser.py
- [x] 8. time.sleep(0.5) (строка 36) → вынести в настройки

### 🟡 Документация настроек
- [x] 9. Добавить в .env и .env.example все настраиваемые константы:
    - RETRY_ATTEMPTS_EMPTY, RETRY_DELAY_EMPTY, URL_LOAD_ATTEMPTS, SCROLL_MAX_ATTEMPTS
    - ANOMALY_THRESHOLD, MAX_REASONABLE_PRICE, MIN_REASONABLE_PRICE
    - PASSMARK_REQUEST_DELAY
    - TB_TO_GB_MULTIPLIER
    - PSU_PROTECTIONS_MAX, PSU_POWER_DEFAULT_TARGET
    - COOLER_TDP_MAX, COOLER_NOISE_MAX, COOLER_NOISE_MIN
    - RAM_ECC_BONUS, RAM_HEATSINK_BONUS
    - COOLDOWN_SECONDS (новая)
    - SAFE_GET_MAX_ATTEMPTS (новая)
    - EXPAND_SLEEP_MIN, EXPAND_SLEEP_MAX (новые)
    - ITEM_SLEEP_DELAY (новая)
    - DRIVER_RESTART_PAGES (новая)

### 🟢 Низкий приоритет
- [x] 10. Привести импорты к единому стилю (относительные from ..config.settings import ...)
- [x] 11. Добавить периодический перезапуск драйвера в DNSParser

---

## Приоритеты
🔴 Высокий: 1, 2, 3, 4-8 (убрать жёсткие значения) ✅
🟡 Средний: 9 (документация .env) ✅
🟢 Низкий: 10, 11 ✅

---

## Статус: ВСЕ ЗАДАЧИ ВЫПОЛНЕНЫ ✅