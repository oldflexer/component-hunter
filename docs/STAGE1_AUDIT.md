# Этап 1: Аудит текущих функций расчёта скоров в dnsight/workers/saver.py

**Дата:** 2026-10-31 (создан), 2026-11-28 (обновлён)
**Цель:** Зафиксировать текущее состояние всех функций расчёта скоров, выявить расхождения с согласованными принципами и подготовить базу для дальнейших улучшений.

---

## 1. Обзор существующих функций

| Функция | Строки | Тип компонента | Статус |
|---------|--------|----------------|--------|
| calculate_motherboard_score | ~141-203 | Motherboard | Реализовано |
| calculate_ram_score | ~205-282 | RAM | Реализовано |
| calculate_psu_score | ~284-344 | PSU | Реализовано |
| calculate_storage_score | ~361-417 | Storage | Реализовано |
| calculate_case_score | ~422-469 | Case | Реализовано |
| calculate_cooler_score | ~472-511 | Cooler / LCS | Реализовано |

Все 6 функций расчёта скоров реализованы в `dnsight/workers/saver.py` и вызываются из `save_product_and_attributes`.

---

## 2. Детальный анализ каждой функции (текущее состояние)

### 2.1 calculate_motherboard_score(specs: Dict[str, str]) -> Optional[float]

**Читаемые атрибуты:**
- Количество фаз питания (через `sum_phases`)
- Версия PCI Express (через `extract_pcie_version`)
- Максимальная частота памяти (через `extract_number`)
- Количество разъемов M.2 (через `extract_number`)
- Количество слотов памяти (через `extract_number`)
- Скорость сетевого адаптера (через `norm_categorical` с `LAN_SPEED_MAPPING`)

**Нормализация:** Каждый признак нормализуется в [0, 1] через `norm_linear` или `norm_categorical`, затем взвешенная сумма по весам из `MB_SCORE_WEIGHTS`, результат масштабируется к [0, 100].

**Веса:** phases=0.30, pcie=0.25, freq=0.20, m2_slots=0.15, ram_slots=0.05, lan=0.05

**Отсутствующие данные:** вклад = 0 (не `None`).

---

### 2.2 calculate_ram_score(specs: Dict[str, str]) -> Optional[float]

**Читаемые атрибуты:**
- Суммарный объем памяти (через `norm_threshold` с `RAM_CAPACITY_THRESHOLDS`)
- Тактовая частота (через `norm_linear` с `RAM_FREQ_MIN`/`RAM_FREQ_MAX`)
- CAS Latency (через `norm_inverse_linear` с `RAM_CL_MIN`/`RAM_CL_MAX`)
- Количество каналов (через `norm_categorical` с `MB_RAM_SLOTS_MAPPING`)
- ECC-память (бонус `RAM_ECC_BONUS`)
- Радиатор (бонус `RAM_HEATSINK_BONUS`)

**Нормализация:** Взвешенная сумма по `RAM_SCORE_WEIGHTS` (capacity=0.40, freq=0.35, cl=0.15, channels=0.10), бонусы ECC и радиатора как множители, результат масштабируется к [0, 100].

**Веса:** capacity=0.40, freq=0.35, cl=0.15, channels=0.10

**Отсутствующие данные:** вклад = 0 (не `None`).

---

### 2.3 calculate_psu_score(specs: Dict[str, str], target_watt=None) -> Optional[float]

**Читаемые атрибуты:**
- Мощность (через `norm_power_margin` с `target_watt`)
- Сертификат 80 PLUS (через `norm_categorical` с `PSU_CERT_MAPPING`)
- Модульность кабелей (через `norm_categorical` с `PSU_CABLES_MAPPING`)
- Защиты (подсчет известных защит, через `norm_linear` с `PSU_PROTECTIONS_MAX`)

**Нормализация:** Взвешенная сумма по `PSU_SCORE_WEIGHTS` (power=0.50, cert=0.25, cables=0.15, protections=0.10), результат масштабируется к [0, 100].

**Веса:** power=0.50, cert=0.25, cables=0.15, protections=0.10

**Отсутствующие данные:** вклад = 0 (не `None`).

---

### 2.4 calculate_storage_score(specs: Dict[str, str]) -> Optional[float]

**Читаемые атрибуты:**
- Интерфейс (через `norm_categorical` с `STORAGE_INTERFACE_MAPPING`)
- Скорость чтения (через `norm_linear` с `STORAGE_READ_MIN`/`STORAGE_READ_MAX`)
- Ёмкость (с конвертацией ТБ->ГБ, через `norm_threshold` с `STORAGE_CAPACITY_THRESHOLDS`)
- TBW (через `norm_threshold` с `STORAGE_TBW_THRESHOLDS`)

**Нормализация:** Взвешенная сумма по `STORAGE_SCORE_WEIGHTS` (interface=0.40, read_speed=0.30, capacity=0.20, tbw=0.10), результат масштабируется к [0, 100].

**Веса:** interface=0.40, read_speed=0.30, capacity=0.20, tbw=0.10

**Отсутствующие данные:** вклад = 0 (не `None`).

---

### 2.5 calculate_case_score(specs: Dict[str, str]) -> Optional[float]

**Читаемые атрибуты:**
- Форм-фактор (через `norm_categorical` с `CASE_FORM_FACTOR_MAPPING`)
- Максимальная длина видеокарты (через `norm_linear` с `CASE_GPU_LENGTH_MAX`)
- Максимальная высота кулера CPU (через `norm_linear` с `CASE_CPU_COOLER_HEIGHT_MAX`)
- Количество вентиляторов (через `norm_linear` с `CASE_FANS_MAX`)

**Нормализация:** Взвешенная сумма по `CASE_SCORE_WEIGHTS` (form_factor=0.30, gpu_length=0.30, cooler_height=0.20, fans=0.20), результат масштабируется к [0, 100].

**Веса:** form_factor=0.30, gpu_length=0.30, cooler_height=0.20, fans=0.20

**Отсутствующие данные:** вклад = 0 (не `None`).

---

### 2.6 calculate_cooler_score(specs: Dict[str, str]) -> Optional[float]

**Читаемые атрибуты:**
- TDP обработки (через `norm_linear` с `COOLER_TDP_MAX`)
- Тип охлаждения (через `norm_categorical` с `COOLER_TYPE_MAPPING`)
- Уровень шума (через `norm_inverse_linear` с `COOLER_NOISE_MIN`/`COOLER_NOISE_MAX`)

**Нормализация:** Взвешенная сумма по `COOLER_SCORE_WEIGHTS` (tdp=0.60, type=0.25, noise=0.15), результат масштабируется к [0, 100].

**Веса:** tdp=0.60, type=0.25, noise=0.15

**Отсутствующие данные:** вклад = 0 (не `None`).


---

## 3. Сравнение с согласованными принципами

| Принцип | Текущее состояние | Статус |
|---------|-------------------|--------|
| Единая шкала 0-100 | Все функции возвращают скор в [0, 100] | OK |
| Нормализация признаков перед взвешиванием | Каждый признак нормализуется через norm_linear/norm_categorical/norm_threshold/norm_inverse_linear/norm_power_margin | OK |
| Отсутствующие данные -> вклад = 0 | Отсутствующие атрибуты дают вклад 0, не None | OK |
| Явные веса | Веса определены в settings.py (MB_SCORE_WEIGHTS, RAM_SCORE_WEIGHTS, PSU_SCORE_WEIGHTS, STORAGE_SCORE_WEIGHTS, CASE_SCORE_WEIGHTS, COOLER_SCORE_WEIGHTS) | OK |
| Разделение по интерфейсу для Storage | Интерфейс имеет вес 0.40 через STORAGE_INTERFACE_MAPPING | OK |
| Нормализация мощности БП по целевой | norm_power_margin с target_watt (дефолт 600 Вт) | OK |

---

## 4. Использование атрибутов из dnsight/config/attributes.py

Все основные атрибуты используются в расчётах скоров. Дополнительные атрибуты для компонентов (Case, Cooler) определены в attributes.py и используются в corresponding calculate_* функциях.

---

## 5. Логика вызова функций в save_product_and_attributes

Все 6 типов компонентов (Motherboard, RAM, PSU, Storage, Case, Cooler) имеют вызов соответствующей функции расчёта скора с сохранением в ModelScore с соответствующим source.

---

## 6. Зависимости от .env (переменные окружения)

Константы вынесены в dnsight/config/settings.py и импортируются в saver.py. Некоторые коэффициенты всё ещё можно переопределить через .env (RAM_ECC_BONUS, RAM_HEATSINK_BONUS, PSU_PROTECTIONS_MAX, PSU_POWER_DEFAULT_TARGET и др.).

---

## 7. Резюме

Все функции расчёта скоров реализованы с нормализацией в [0, 100], явными весами и обработкой отсутствующих данных (вклад = 0). Основные проблемы из первоначального аудита устранены. Документ актуализирован для отражения текущего состояния кода.
