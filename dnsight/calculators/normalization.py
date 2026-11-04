# normalization.py
# Модуль нормализации признаков для расчёта скоров компонентов
# Все функции возвращают значения в диапазоне [0, 1]

import math
from typing import Optional, Dict, Any

from dnsight.config.settings import (
    MB_PHASES_MAX, MB_M2_SLOTS_MAX, MB_RAM_SLOTS_MAPPING,
    RAM_FREQ_MIN, RAM_FREQ_MAX, RAM_CL_MIN, RAM_CL_MAX,
    RAM_CAPACITY_THRESHOLDS, RAM_ECC_MAPPING, RAM_HEATSINK_MAPPING,
    PSU_CERT_MAPPING, PSU_CABLES_MAPPING,
    STORAGE_INTERFACE_MAPPING, STORAGE_READ_MIN, STORAGE_READ_MAX,
    STORAGE_CAPACITY_THRESHOLDS, STORAGE_TBW_THRESHOLDS, STORAGE_DWPD_THRESHOLDS,
    CASE_FORM_FACTOR_MAPPING, CASE_GPU_LENGTH_MAX, CASE_CPU_COOLER_HEIGHT_MAX, CASE_FANS_MAX,
    COOLER_TYPE_MAPPING, COOLER_TDP_MAX, COOLER_NOISE_MAX, COOLER_NOISE_MIN,
    PCIE_VERSION_MAPPING, LAN_SPEED_MAPPING,
)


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
    if value is None:
        return default
    key = value.strip().lower()
    for cat_key, cat_val in mapping.items():
        if str(cat_key).lower() == key:
            return cat_val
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
    for key in specs.keys():
        key_lower = key.lower()
        if any(sub.lower() in key_lower for sub in substrings):
            return key
    return None


def get_spec_value(specs: Dict[str, str], *substrings) -> Optional[str]:
    key = find_key_contains(specs, *substrings)
    return specs.get(key) if key else None