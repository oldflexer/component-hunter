# Этап 1: Аудит текущих функций расчёта скоров в dnsight/workers/saver.py

**Дата:** 2026-10-31  
**Цель:** Зафиксировать текущее состояние всех функций расчёта скоров, выявить расхождения с согласованными принципами и подготовить базу для этапа 2 (создание модуля нормализации).

---

## 1. Обзор существующих функций

| Функция | Строки | Тип компонента | Статус |
|---------|--------|----------------|--------|
| calculate_motherboard_score | 67-111 | Motherboard | Существует |
| calculate_ram_score | 113-182 | RAM | Существует |
| calculate_psu_score | 184-275 | PSU | Существует |
| calculate_storage_score | 292-411 | Storage | Существует |
| calculate_case_score | - | Case | Отсутствует |
| calculate_cooler_score | - | Cooler / LCS | Отсутствует |

---

## 2. Детальный анализ каждой функции

### 2.1 calculate_motherboard_score(specs: Dict[str, str]) -> Optional[float]

#### Читаемые атрибуты (из specs)

| Внутреннее имя | Ключи поиска в specs (через find_key_contains) | Константа в attributes.py |
|----------------|---------------------------------------------------|----------------------------|
| channels | Количество каналов памяти, Каналы памяти | ATTR_MB_CHANNELS |
| max_ram | Максимальный объем памяти, Макс. объем памяти | ATTR_MB_MAX_RAM |
| freq | Максимальная частота памяти (JEDEC / без разгона), Максимальная частота памяти | ATTR_MB_FREQ |
| pcie | Версия PCI Express, PCI Express | ATTR_MB_PCIE |
| phases | Количество фаз питания, Фазы питания | ATTR_MB_PHASES |

#### Вспомогательные функции

def extract_number(value: str) -> float:
    # Извлекает первое число из строки, дефолт 1.0
    
def sum_phases(value: str) -> int:
    # Суммирует все числа в строке (например, 12+2 -> 14), дефолт 1
    
def find_key_contains(*substrings) -> str | None:
    # Ищет ключ в specs, содержащий все подстроки

#### Значения по умолчанию при отсутствии атрибута

| Атрибут | Дефолт |
|---------|--------|
| channels | 1 |
| max_ram | 1.0 |
| freq | 1.0 |
| pcie | 1.0 |
| phases | 1 |

#### Формула

score = (channels * max_ram * freq * pcie * phases) ** (1 / 2)

#### Проблемы

1. Сырые значения с разными единицами перемножаются напрямую: каналы (1-2), ГБ (32-128), МГц (2400-6000), PCIe (3.0-5.0), фазы (4-16+).
2. Отсутствие данных даёт дефолт 1.0, а не 0 - неполные модели получают завышенный скор.
3. Нет явных весов - все факторы равнозначны в произведении.
4. Результат не ограничен - может быть от единиц до тысяч, нет шкалы 0-100.
5. Квадратный корень - эмпирическое сглаживание, не логарифмическая нормализация.
---

### 2.2 calculate_ram_score(specs: Dict[str, str]) -> Optional[float]

#### Читаемые атрибуты

| Внутреннее имя | Константа в attributes.py |
|----------------|----------------------------|
| total | ATTR_RAM_TOTAL (Суммарный объем памяти всего комплекта) |
| module | ATTR_RAM_MODULE (Объем одного модуля памяти) |
| ecc | ATTR_RAM_ECC (ECC-память) |
| freq | ATTR_RAM_FREQ (Тактовая частота) |
| cl | ATTR_RAM_CAS (CAS Latency (CL)) |
| heatsink | ATTR_RAM_HEATSINK (Наличие радиатора) |

#### Коэффициенты из .env

| Переменная | Дефолт | Описание |
|------------|--------|----------|
| RAM_ECC_NO | 1.0 | Без ECC |
| RAM_ECC_YES | 1.5 | С ECC |
| RAM_HEATSINK_NO | 0.5 | Без радиатора |
| RAM_HEATSINK_YES | 1.0 | С радиатором |

#### Формула

score = (total * module * ecc_coeff * freq * (1.0 / cl) * heatsink_coeff) ** (1 / 1.25)

#### Обработка отсутствия данных

| Условие | Результат |
|---------|-----------|
| total == 0 | None (весь скор теряется) |
| freq == 0 (и альтернативы) | None |
| cl == 0 | None |
| module == 0 | module = total (fallback) |
| ecc / heatsink отсутствуют | Берутся дефолтные коэффициенты из .env |

#### Проблемы

1. Сырые значения перемножаются: ГБ × ГБ × безразмерный × МГц × (1/CL) × безразмерный.
2. Отсутствие любого ключевого поля (total, freq, cl) обнуляет весь скор - возвращается None.
3. Нет нормализации - результат зависит от порядков чисел.
4. Степень 1/1.25 - эмпирическое сглаживание.
---

### 2.3 calculate_psu_score(specs: Dict[str, str]) -> Optional[float]

#### Читаемые атрибуты

| Внутреннее имя | Константа в attributes.py |
|----------------|----------------------------|
| power | ATTR_PSU_POWER (Мощность (номинал)) |
| cert | ATTR_PSU_CERT (Сертификат 80 PLUS) |
| standard | ATTR_PSU_STANDARD (Соответствие стандартам) |
| protections | ATTR_PSU_PROTECTIONS (Технологии защиты) |
| cables | ATTR_PSU_CABLES (Отстегивающиеся кабели) |
| sleeving | ATTR_PSU_SLEEVING (Оплетка проводов) |

#### Коэффициенты из .env

| Переменная | Дефолт | Значения |
|------------|--------|----------|
| PSU_CERT_80PLUS_NO | 1.0 | Нет сертификата |
| PSU_CERT_80PLUS_STANDARD | 1.5 | Standard |
| PSU_CERT_80PLUS_BRONZE | 2.0 | Bronze |
| PSU_CERT_80PLUS_SILVER | 2.5 | Silver |
| PSU_CERT_80PLUS_GOLD | 3.0 | Gold |
| PSU_CERT_80PLUS_PLATINUM | 3.5 | Platinum |
| PSU_CERT_80PLUS_TITANIUM | 4.0 | Titanium |
| PSU_CABLES_NO | 1.0 | Не модульный |
| PSU_CABLES_SEMI | 1.5 | Полумодульный |
| PSU_CABLES_FULL | 2.0 | Полностью модульный |
| PSU_SLEEVING_NO | 0.5 | Без оплетки |
| PSU_SLEEVING_YES | 1.0 | Обычная оплетка |
| PSU_SLEEVING_PROTECTIVE | 1.5 | Защитная оплетка |
| PSU_SLEEVING_INDIVIDUAL | 2.0 | Индивидуальная тканевая |
| PSU_PROTECTIONS_DEFAULT | 0.5 | Базовые защиты |

#### Формула

score = (power * cert_coeff * standard_coeff * protections_coeff * cables_coeff * sleeving_coeff) ** (1 / 1.25)

#### Обработка отсутствия данных

| Условие | Результат |
|---------|-----------|
| power == 0 | None |
| cert отсутствует | PSU_CERT_80PLUS_NO (1.0) |
| standard отсутствует | 1.0 |
| protections отсутствует | PSU_PROTECTIONS_DEFAULT (0.5) |
| cables отсутствует | PSU_CABLES_NO (1.0) |
| sleeving отсутствует | PSU_SLEEVING_NO (0.5) |

#### Проблемы

1. Мощность в ваттах (400-1200+) перемножается с безразмерными коэффициентами - порядок результата определяется ваттами.
2. Нет нормализации по целевой мощности системы - 1000 Вт БП для офисного ПК получит огромный скор.
3. standard_coeff - парсит последнее число из строки (например, ATX 3.0 -> 3.0), что случайно коррелирует с версией стандарта, но не является нормированной метрикой.
4. protections_coeff - просто количество элементов через запятую, без оценки качества.
---

### 2.4 calculate_storage_score(specs: Dict[str, str]) -> Optional[float]

#### Читаемые атрибуты

| Внутреннее имя | Константа в attributes.py | Единица (target_unit) |
|----------------|----------------------------|----------------------|
| capacity | ATTR_STORAGE_CAPACITY (Объем накопителя) | GB |
| read | ATTR_STORAGE_READ (Максимальная скорость последовательного чтения) | MBps |
| write | ATTR_STORAGE_WRITE (Максимальная скорость последовательной записи) | MBps |
| tbw | ATTR_STORAGE_TBW (Максимальный ресурс записи (TBW)) | TB |
| dwpd | ATTR_STORAGE_DWPD (DWPD) | dwpd |
| warranty | Гибкий поиск: гарантия, срок эксплуатации, срок службы | месяцы |

#### Формула (после последнего коммита)

score = (capacity * read * write * tbw * dwpd) ** (1 / 3)

#### Дополнительная логика

- Если tbw отсутствует, но есть warranty и write - вычисляется через tbw = (warranty_seconds * write / 1048576) ** 0.5
- Если dwpd отсутствует, но есть tbw, capacity, warranty - вычисляется через dwpd = tbw / (capacity_tb * 365 * warranty_years)

#### Обработка отсутствия данных

| Условие | Результат |
|---------|-----------|
| Любое из 5 значений (capacity, read, write, tbw, dwpd) равно None | None (весь скор теряется) |

#### Проблемы

1. Перемножение величин с разными размерностями: ГБ × МБ/с × МБ/с × ТБ × DWPD - результат не имеет физического смысла.
2. Кубический корень из 5 множителей - странный выбор (почему не 1/5?).
3. Отсутствие любого поля обнуляет весь скор.
4. Нет разделения по интерфейсу (NVMe vs SATA vs HDD) - согласованные веса интерфейса не учитываются.

---

### 2.5 Отсутствующие функции

| Компонент | Функция | Статус |
|-----------|---------|--------|
| Case | calculate_case_score | Не реализована |
| Cooler / LCS | calculate_cooler_score | Не реализована |

В save_product_and_attributes (строки 486-536) проверка type_name включает Case и Cooler, но соответствующих функций расчёта нет - скор для этих типов просто не считается и не сохраняется.
---

## 3. Сравнение с согласованными принципами

| Принцип | Текущее состояние | Статус |
|---------|-------------------|--------|
| Единая шкала 0-100 | Результат не ограничен, зависит от magnitudes входных данных | Не соблюдён |
| Нормализация признаков перед взвешиванием | Сырые значения перемножаются напрямую | Не соблюдён |
| Логарифм для убывающей полезности | Используются дроби степени (1/2, 1/1.25, 1/3) - эмпирически | Частично (эффект похож, но неявно) |
| Отсутствующие данные -> вклад = 0 | Отсутствие часто возвращает None (весь скор теряется) или дефолт 1.0 | Не соблюдён |
| Игровой фокус (явные веса) | Веса не заданы, все признаки равнозначны в произведении | Не соблюдён |
| Разделение по интерфейсу для Storage | Не реализовано | Не соблюдён |

---

## 4. Таблица соответствия весов (текущие vs согласованные)

### Motherboard

| Признак | Текущий вес (неявный) | Согласованный вес |
|---------|----------------------|-------------------|
| VRM фазы | 1.0 (в произведении) | 0.30 |
| PCIe версия | 1.0 | 0.25 |
| Макс. частота RAM | 1.0 | 0.20 |
| M.2 слоты | - (не учитывается) | 0.15 |
| Слоты RAM | 1.0 | 0.05 |
| LAN | - (не учитывается) | 0.05 |

### RAM

| Признак | Текущий вес (неявный) | Согласованный вес |
|---------|----------------------|-------------------|
| Ёмкость (total) | 1.0 | 0.40 |
| Частота | 1.0 | 0.35 |
| Тайминги CL | 1.0 (как 1/cl) | 0.15 |
| Каналы | - (не учитывается) | 0.10 |
| ECC | Коэфф. 1.0/1.5 | - (не в весах) |
| Радиатор | Коэфф. 0.5/1.0 | - (не в весах) |

### PSU

| Признак | Текущий вес (неявный) | Согласованный вес |
|---------|----------------------|-------------------|
| Мощность | 1.0 (как множитель в Вт) | 0.50 (нормированная к target) |
| Сертификат | Коэфф. 1.0-4.0 | 0.25 |
| Стандарт | Число из строки (например, 3.0) | - (не в весах) |
| Защиты | Количество элементов | 0.10 |
| Модульность | Коэфф. 1.0/1.5/2.0 | 0.15 |
| Оплетка | Коэфф. 0.5-2.0 | - (не в весах) |

### Storage

| Признак | Текущий вес (неявный) | Согласованный вес |
|---------|----------------------|-------------------|
| Интерфейс | - (не учитывается) | 0.40 |
| Скорость чтения | 1.0 | 0.30 |
| Ёмкость | 1.0 | 0.20 |
| TBW | 1.0 | 0.10 |
| DWPD | 1.0 | - (входит в TBW) |
| Скорость записи | 1.0 | - (не в весах) |
---

## 5. Использование атрибутов из dnsight/config/attributes.py

### Используемые атрибуты

| Константа | Используется в |
|-----------|----------------|
| ATTR_MB_PCIE | calculate_motherboard_score |
| ATTR_MB_PHASES | calculate_motherboard_score |
| ATTR_MB_FREQ | calculate_motherboard_score |
| ATTR_MB_MAX_RAM | calculate_motherboard_score |
| ATTR_MB_CHANNELS | calculate_motherboard_score |
| ATTR_RAM_TOTAL | calculate_ram_score |
| ATTR_RAM_MODULE | calculate_ram_score |
| ATTR_RAM_ECC | calculate_ram_score |
| ATTR_RAM_FREQ | calculate_ram_score |
| ATTR_RAM_CAS | calculate_ram_score |
| ATTR_RAM_HEATSINK | calculate_ram_score |
| ATTR_PSU_POWER | calculate_psu_score |
| ATTR_PSU_CERT | calculate_psu_score |
| ATTR_PSU_STANDARD | calculate_psu_score |
| ATTR_PSU_PROTECTIONS | calculate_psu_score |
| ATTR_PSU_CABLES | calculate_psu_score |
| ATTR_PSU_SLEEVING | calculate_psu_score |
| ATTR_STORAGE_CAPACITY | calculate_storage_score |
| ATTR_STORAGE_READ | calculate_storage_score |
| ATTR_STORAGE_WRITE | calculate_storage_score |
| ATTR_STORAGE_TBW | calculate_storage_score |
| ATTR_STORAGE_DWPD | calculate_storage_score |
| ATTR_STORAGE_WARRANTY | calculate_storage_score (fallback) |
| ATTR_STORAGE_WARRANTY_ALT | calculate_storage_score (fallback) |
| ATTR_STORAGE_WARRANTY_ALT2 | calculate_storage_score (fallback) |
| ATTR_GPU_CHIP | normalize_gpu_model (для модели) |
| ATTR_MODEL | save_product_and_attributes (для модели) |

### НЕ используемые атрибуты (определены в attributes.py, но не читаются в saver.py)

| Константа | Компонент | Примечание |
|-----------|-----------|------------|
| ATTR_SOCKET | CPU / MB | Используется в components/ для совместимости, но не в расчёте скоров |
| ATTR_CPU_PCIE | CPU | Только в components/cpu.py |
| ATTR_CPU_TDP | CPU | Только в components/cpu.py |
| ATTR_MB_SLOTS | Motherboard | Не используется в calculate_motherboard_score |
| (нет константы для M.2 слотов) | Motherboard | Нужен новый атрибут |
| (нет константы для LAN) | Motherboard | Нужен новый атрибут |
| (нет констант для Case) | Case | Нужны: форм-фактор, длина GPU, высота кулера, вентиляторы |
| (нет констант для Cooler) | Cooler | Нужны: TDP обработки, тип, шум |
---

## 6. Логика вызова функций в save_product_and_attributes

```python
# Строки 486-536
if type_name == "Motherboard" and model:
    score = calculate_motherboard_score(specs)
    # сохраняет как source="dns_mb_formula"

if type_name == "RAM" and model:
    score = calculate_ram_score(specs)
    # source="ram_formula"

if type_name == "PSU" and model:
    score = calculate_psu_score(specs)
    # source="psu_formula"

if type_name == "Storage" and model:
    score = calculate_storage_score(specs)
    # source="dns_storage_formula"

# Для Case и Cooler - НЕТ вызова функции расчёта
```

**Вывод:** для Case и Cooler скоры не считаются вообще, даже если модель есть.

---

## 7. Зависимости от .env (переменные окружения)

Все коэффициенты вычитываются через os.getenv() внутри функций. Это делает тестирование сложным (нужно мокать окружение) и поведение неочевидным при чтении кода.

| Функция | Переменные .env |
|---------|-------------------|
| calculate_ram_score | RAM_ECC_NO, RAM_ECC_YES, RAM_HEATSINK_NO, RAM_HEATSINK_YES |
| calculate_psu_score | PSU_CERT_80PLUS_* (6 шт.), PSU_CABLES_* (3 шт.), PSU_SLEEVING_* (4 шт.), PSU_PROTECTIONS_DEFAULT |
| calculate_motherboard_score | Не использует .env |
| calculate_storage_score | Не использует .env |
---

## 8. План этапа 2 (на основе аудита)

1. **Создать модуль нормализации** `dnsight/calculators/normalization.py` с функциями:
   - `norm_linear(value, min_val, max_val, cap=True)`
   - `norm_log(value, min_val, max_val)`
   - `norm_categorical(value, mapping, default=0.0)`
   - `norm_threshold(value, thresholds: dict)` - для пороговых функций (ёмкость RAM)

2. **Переписать `calculate_motherboard_score`**:
   - Добавить чтение M.2 слотов и LAN (нужны новые атрибуты в `attributes.py`)
   - Нормализовать каждый признак в [0, 1]
   - Применить согласованные веса
   - Вернуть скор в [0, 100]

3. **Переписать `calculate_ram_score`**:
   - Нормализовать ёмкость (пороговая), частоту (линейно), CL (обратная), каналы (бинарно)
   - ECC и радиатор - как небольшие бонусы (в весах или как множители)
   - Отсутствующие данные -> вклад 0, не `None`

4. **Переписать `calculate_psu_score`**:
   - Ввести `target_watt` (передавать как параметр или считать из TDP CPU+GPU)
   - Нормализовать мощность: `min(actual/target, 1.5)/1.5`
   - Сертификат, модульность, защиты - категориально
   - Убрать `standard_coeff` и `sleeving_coeff` из основных весов (или дать им малые веса)

5. **Переписать `calculate_storage_score`**:
   - Добавить определение интерфейса (NVMe PCIe 3.0/4.0/5.0, SATA, HDD) - нужен новый атрибут
   - Применить согласованные веса интерфейса
   - Нормализовать скорость чтения, ёмкость (логарифмически), TBW (логарифмически)
   - Отсутствующие данные -> вклад 0

6. **Добавить `calculate_case_score` и `calculate_cooler_score`**:
   - Определить необходимые атрибуты в `attributes.py`
   - Реализовать по согласованным формулам

7. **Обновить `recalc.py` и скрипты в `scripts/`** под новые сигнатуры (возможно, передача дополнительных параметров типа `target_watt` для PSU).

8. **Вынести веса в конфиг** (`dnsight/config/settings.py` или отдельный YAML) для лёгкой настройки без кода.

---

## 9. Резюме

Текущие формулы работают как **эвристики "чем больше цифры, тем лучше"**, но не дают сравнимых между собой скоров на шкале 0-100. Основные проблемы:
- Отсутствие нормализации
- Жёсткое требование наличия всех полей (возврат `None`)
- Неявные веса через перемножение
- Нет учёта игрового фокуса (M.2 слоты, PCIe, нормализованная мощность БП, интерфейс накопителя)

Этап 1 завершён. Готов к этапу 2.
