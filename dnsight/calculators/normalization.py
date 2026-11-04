# normalization.py
# Модуль нормализации признаков для расчёта скоров компонентов
# Все функции возвращают значения в диапазоне [0, 1]

import math
from typing import Optional, Dict, Any


def norm_linear(value: Optional[float], min_val: float, max_val: float, cap: bool = True) -> float:
    if value is None:
        return 0.0
    if max_val <= min_val:
        return 0.0
    result = (value - min_val) / (max_val - min_val)
    if cap:
        return max(0.0, min(1.0, result))
    return max(0.0, result)


def norm_log(value: Optional[float], min_val: float, max_val: float, cap: bool = True) -> float:
    if value is None or value <= 0:
        return 0.0
    if min_val <= 0:
        min_val = 1.0
    if max_val <= min_val:
        return 0.0
    log_min = math.log(min_val)
    log_max = math.log(max_val)
    log_val = math.log(value)
    result = (log_val - log_min) / (log_max - log_min)
    if cap:
        return max(0.0, min(1.0, result))
    return max(0.0, result)


def norm_categorical(value: Optional[str], mapping: Dict[Any, float], default: float = 0.0) -> float:
    """
    Категориальная нормализация через словарь соответствий.
    
    Args:
        value: строковое значение (None -> default)
        mapping: словарь {категория: нормализованное_значение} (ключи могут быть строками или числами)
        default: значение по умолчанию
    
    Returns:
        Нормализованное значение
    """
    if value is None:
        return default
    
    # Нормализуем ключ для поиска (lowercase, strip)
    key = value.strip().lower()
    
    # Прямое совпадение (ключи приводятся к строке)
    for cat_key, cat_val in mapping.items():
        if str(cat_key).lower() == key:
            return cat_val
    
    # Частичное совпадение (подстрока)
    for cat_key, cat_val in mapping.items():
        cat_key_str = str(cat_key).lower()
        if cat_key_str in key or key in cat_key_str:
            return cat_val
    
    return default


def norm_threshold(value: Optional[float], thresholds: Dict[float, float], default: float = 0.0) -> float:
    if value is None:
        return default
    sorted_thresholds = sorted(thresholds.items())
    result = default
    for threshold, val in sorted_thresholds:
        if value >= threshold:
            result = val
        else:
            break
    return result


def norm_inverse_linear(value: Optional[float], min_val: float, max_val: float, cap: bool = True) -> float:
    if value is None:
        return 0.0
    if max_val <= min_val:
        return 0.0
    result = (max_val - value) / (max_val - min_val)
    if cap:
        return max(0.0, min(1.0, result))
    return max(0.0, result)


def norm_power_margin(actual_watt: Optional[float], target_watt: float, max_margin: float = 1.5) -> float:
    if actual_watt is None or actual_watt <= 0 or target_watt <= 0:
        return 0.0
    ratio = actual_watt / target_watt
    if ratio >= max_margin:
        return 1.0
    elif ratio >= 1.0:
        return (ratio - 1.0) / (max_margin - 1.0)
    else:
        return max(0.0, ratio)


# Предустановленные маппинги для категориальных признаков

# Сертификаты 80 PLUS
PSU_CERT_MAPPING = {
    'нет': 0.0,
    'standard': 0.3,
    'bronze': 0.5,
    'silver': 0.7,
    'gold': 0.85,
    'platinum': 0.95,
    'titanium': 1.0,
}

# Модульность кабелей
PSU_CABLES_MAPPING = {
    'не модульный': 0.0,
    'fixed': 0.0,
    'полумодульный': 0.5,
    'semi': 0.5,
    'полностью модульный': 1.0,
    'full': 1.0,
    'modular': 1.0,
}

# Тип охлаждения
COOLER_TYPE_MAPPING = {
    'lc': 1.0,
    'lcs': 1.0,
    'жидкостное': 1.0,
    'water': 1.0,
    'aio': 1.0,
    'башенный': 0.8,
    'tower': 0.8,
    'воздушное': 0.8,
    'air': 0.8,
    'низкопрофильный': 0.4,
    'low profile': 0.4,
    'низкий': 0.4,
}

# Интерфейс накопителя
STORAGE_INTERFACE_MAPPING = {
    'pcie 5.0': 1.0,
    'pci-e 5.0': 1.0,
    'pci express 5.0': 1.0,
    'nvme 5.0': 1.0,
    'gen5': 1.0,
    'pcie 4.0': 0.8,
    'pci-e 4.0': 0.8,
    'pci express 4.0': 0.8,
    'nvme 4.0': 0.8,
    'gen4': 0.8,
    'pcie 3.0': 0.6,
    'pci-e 3.0': 0.6,
    'pci express 3.0': 0.6,
    'nvme 3.0': 0.6,
    'gen3': 0.6,
    'nvme': 0.6,
    'sata': 0.4,
    'sata ssd': 0.4,
    'ssd sata': 0.4,
    'hdd': 0.2,
    'hard drive': 0.2,
    'жёсткий диск': 0.2,
}

# Форм-фактор корпуса
CASE_FORM_FACTOR_MAPPING = {
    'atx': 1.0,
    'full tower': 1.0,
    'mid tower': 1.0,
    'matx': 0.8,
    'micro atx': 0.8,
    'itx': 0.6,
    'mini itx': 0.6,
    'sff': 0.5,
}

# PCIe версия
PCIE_VERSION_MAPPING = {
    '5.0': 1.0,
    '5': 1.0,
    '4.0': 0.8,
    '4': 0.8,
    '3.0': 0.5,
    '3': 0.5,
    '2.0': 0.2,
    '2': 0.2,
}

# LAN скорость
LAN_SPEED_MAPPING = {
    '10 gb': 1.0,
    '10g': 1.0,
    '2.5 gb': 1.0,
    '2.5g': 1.0,
    '2.5 gbit': 1.0,
    '1 gb': 0.5,
    '1g': 0.5,
    '1 gbit': 0.5,
    'gigabit': 0.5,
}

# ECC память
RAM_ECC_MAPPING = {
    'да': 1.0,
    'yes': 1.0,
    'есть': 1.0,
    'поддерживается': 1.0,
    'нет': 0.0,
    'no': 0.0,
    'отсутствует': 0.0,
    'не поддерживается': 0.0,
}

# Радиатор на памяти
RAM_HEATSINK_MAPPING = {
    'да': 1.0,
    'yes': 1.0,
    'есть': 1.0,
    'присутствует': 1.0,
    'нет': 0.0,
    'no': 0.0,
    'отсутствует': 0.0,
}

# Пороговые значения для ёмкости RAM (ГБ)
RAM_CAPACITY_THRESHOLDS = {
    4: 0.2,
    8: 0.5,
    16: 1.0,
    32: 1.0,
    64: 0.9,
    128: 0.8,
}

# Пороговые значения для частоты RAM (МГц)
RAM_FREQ_MIN = 2400
RAM_FREQ_MAX = 6400

# Пороговые значения для CL
RAM_CL_MIN = 14
RAM_CL_MAX = 40

# Пороговые значения для VRM фаз
MB_PHASES_MAX = 16

# Пороговые значения для M.2 слотов
MB_M2_SLOTS_MAX = 4

# Пороговые значения для слотов RAM
MB_RAM_SLOTS_MAPPING = {
    2: 0.5,
    4: 1.0,
}

# Пороговые значения для скорости чтения накопителя (МБ/с)
STORAGE_READ_MIN = 500
STORAGE_READ_MAX = 7000

# Пороговые значения для ёмкости накопителя (ГБ)
STORAGE_CAPACITY_THRESHOLDS = {
    128: 0.2,
    256: 0.4,
    512: 0.6,
    1024: 1.0,
    2048: 1.0,
    4096: 0.9,
    8192: 0.8,
}

# Пороговые значения для TBW (ТБ)
STORAGE_TBW_THRESHOLDS = {
    100: 0.3,
    300: 0.5,
    600: 0.7,
    1000: 0.85,
    2000: 1.0,
    3000: 1.0,
}

# Пороговые значения для DWPD
STORAGE_DWPD_THRESHOLDS = {
    0.1: 0.2,
    0.3: 0.5,
    0.5: 0.7,
    1.0: 1.0,
    3.0: 1.0,
    10.0: 1.0,
}

# Case constants
CASE_FORM_FACTOR_MAPPING = {
    "atx": 1.0,
    "full tower": 1.0,
    "mid tower": 1.0,
    "matx": 0.8,
    "micro atx": 0.8,
    "itx": 0.6,
    "mini itx": 0.6,
    "sff": 0.5,
}

CASE_GPU_LENGTH_MAX = 400  # мм
CASE_CPU_COOLER_HEIGHT_MAX = 180  # мм
CASE_FANS_MAX = 4

# Cooler constants
COOLER_TYPE_MAPPING = {
    "lc": 1.0,
    "lcs": 1.0,
    "жидкостное": 1.0,
    "water": 1.0,
    "aio": 1.0,
    "башенный": 0.8,
    "tower": 0.8,
    "воздушное": 0.8,
    "air": 0.8,
    "низкопрофильный": 0.4,
    "low profile": 0.4,
    "низкий": 0.4,
}

COOLER_TDP_MAX = 300  # Вт
COOLER_NOISE_MAX = 40  # дБА
COOLER_NOISE_MIN = 15  # дБА


def extract_number(value: str) -> Optional[float]:
    if not value:
        return None
    import re
    match = re.search(r'(\d+(?:\.\d+)?)', value.replace(',', '.'))
    return float(match.group(1)) if match else None


def extract_pcie_version(value: str) -> Optional[float]:
    if not value:
        return None
    import re
    match = re.search(r'(\d+\.?\d*)', value)
    return float(match.group(1)) if match else None


def extract_lan_speed(value: str) -> Optional[float]:
    if not value:
        return None
    import re
    match = re.search(r'(\d+\.?\d*)\s*(гбит|гб|gb|gbit|g)', value, re.IGNORECASE)
    if match:
        return float(match.group(1))
    match = re.search(r'(\d+\.?\d*)', value)
    return float(match.group(1)) if match else None


def sum_phases(value: str) -> int:
    if not value:
        return 0
    import re
    numbers = re.findall(r'\d+', value)
    return sum(int(n) for n in numbers) if numbers else 0


def find_key_contains(specs: Dict[str, str], *substrings) -> Optional[str]:
    """
    Ищет ключ в specs, содержащий ХОТЯ БЫ ОДНУ из подстрок (OR логика).
    """
    for key in specs.keys():
        key_lower = key.lower()
        if any(sub.lower() in key_lower for sub in substrings):
            return key
    return None


def get_spec_value(specs: Dict[str, str], *substrings) -> Optional[str]:
    key = find_key_contains(specs, *substrings)
    return specs.get(key) if key else None
