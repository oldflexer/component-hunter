# settings.py
import os
from enum import Enum
from dotenv import load_dotenv

load_dotenv()  # загружаем .env

# --- Переменные из .env с дефолтами ---
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///dnsight.db")

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "120"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "5"))
RETRY_DELAY = int(os.getenv("RETRY_DELAY", "5"))

SCRIPT_TIMEOUT = int(os.getenv("SCRIPT_TIMEOUT", "60"))

CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))
GPU_TARGET_MULTIPLIER = float(os.getenv("GPU_TARGET_MULTIPLIER", "1.25"))
PHASE_TDP_RATIO = float(os.getenv("PHASE_TDP_RATIO", "10.58"))
TDP_PHASE_RATIO = float(os.getenv("TDP_PHASE_RATIO", "35"))
INF_REPLACEMENT = float(os.getenv("INF_REPLACEMENT", "0.0"))


LOG_FILE = os.getenv("LOG_FILE", "logs/app.log")

# --- DNS категории (можно переопределить через .env) ---
DNS_CATEGORIES = {
    "cpu": os.getenv("DNS_CPU_URL", "https://www.dns-shop.ru/catalog/17a899cd16404e77/processory/"),
    "gpu": os.getenv("DNS_GPU_URL", "https://www.dns-shop.ru/catalog/17a89aab16404e77/videokarty/"),
    "motherboard": os.getenv("DNS_MOTHERBOARD_URL", "https://www.dns-shop.ru/catalog/17a89a0416404e77/materinskie-platy/"),
    "ram_dimm": os.getenv("DNS_RAM_DIMM_URL", "https://www.dns-shop.ru/catalog/17a89a3916404e77/operativnaa-pamat-dimm/"),
    "ram_sodimm": os.getenv("DNS_RAM_SODIMM_URL", "https://www.dns-shop.ru/catalog/17a9b91b16404e77/operativnaa-pamat-so-dimm/"),
    "psu": os.getenv("DNS_PSU_URL", "https://www.dns-shop.ru/catalog/17a89c2216404e77/bloki-pitania/"),
    "case": os.getenv("DNS_CASE_URL", "https://www.dns-shop.ru/catalog/17a89c5616404e77/korpusa/"),
    "cooler": os.getenv("DNS_COOLER_URL", "https://www.dns-shop.ru/catalog/17a9cc2d16404e77/kulery-dla-processorov/"),
    "lcs": os.getenv("DNS_LCS_URL", "https://www.dns-shop.ru/catalog/17a9cc9816404e77/sistemy-zidkostnogo-ohlazdenia/"),
    "ssd": os.getenv("DNS_SSD_URL", "https://www.dns-shop.ru/catalog/8a9ddfba20724e77/ssd-nakopiteli/"),
    "ssdm2": os.getenv("DNS_SSDM2_URL", "https://www.dns-shop.ru/catalog/dd58148920724e77/ssd-m2-nakopiteli/"),
    "hdd35": os.getenv("DNS_HDD35_URL", "https://www.dns-shop.ru/catalog/17a8914916404e77/zestkie-diski-35/"),
    "hdd25": os.getenv("DNS_HDD25_URL", "https://www.dns-shop.ru/catalog/f09d15560cdd4e77/zestkie-diski-25/"),
}

# --- PassMark категории ---
PASSMARK_CATEGORIES = {
    "cpu": os.getenv("PASSMARK_CPU_URL", "https://www.cpubenchmark.net/CPU_mega_page.html"),
    "gpu": os.getenv("PASSMARK_GPU_URL", "https://www.videocardbenchmark.net/GPU_mega_page.html"),
}

# Маппинг ключей PassMark категорий на типы компонентов
PASSMARK_CATEGORY_TO_TYPE = {
    "cpu": "CPU",
    "gpu": "GPU",
}

# --- Константы (не зависят от окружения) ---
class ComponentType(str, Enum):
    CPU = "CPU"
    GPU = "GPU"
    RAM = "RAM"
    PSU = "PSU"
    CASE = "Case"
    COOLER = "Cooler"
    STORAGE = "Storage"
    MOTHERBOARD = "Motherboard"

# Формулы расчёта скора материнской платы (весовые коэффициенты)
MB_SCORE_WEIGHTS = {
    "phases": 0.30,
    "pcie": 0.25,
    "freq": 0.20,
    "m2_slots": 0.15,
    "ram_slots": 0.05,
    "lan": 0.05
}

# Формулы расчёта скора RAM (весовые коэффициенты)
RAM_SCORE_WEIGHTS = {
    "capacity": 0.40,
    "freq": 0.35,
    "cl": 0.15,
    "channels": 0.10
}

# Бонусы для RAM
RAM_ECC_BONUS = 1.05
RAM_HEATSINK_BONUS = 1.05

# Пороговые значения для ёмкости RAM (ГБ)
RAM_CAPACITY_THRESHOLDS = {
    4: 0.2,
    8: 0.5,
    16: 1.0,
    32: 1.0,
    64: 0.9,
    128: 0.8
}

# Пороговые значения для частоты RAM (МГц)
RAM_FREQ_MIN = 2400
RAM_FREQ_MAX = 6400

# Пороговые значения для CL
RAM_CL_MIN = 14
RAM_CL_MAX = 40

# Формулы расчёта скора PSU (весовые коэффициенты)
PSU_SCORE_WEIGHTS = {
    "power": 0.50,
    "cert": 0.25,
    "cables": 0.15,
    "protections": 0.10
}

# Пороговые значения для мощности PSU
PSU_POWER_DEFAULT_TARGET = 600

# Маппинги для PSU
PSU_CERT_MAPPING = {
    "нет": 0.0,
    "standard": 0.3,
    "bronze": 0.5,
    "silver": 0.7,
    "gold": 0.85,
    "platinum": 0.95,
    "titanium": 1.0
}

PSU_CABLES_MAPPING = {
    "не модульный": 0.0,
    "fixed": 0.0,
    "полумодульный": 0.5,
    "semi": 0.5,
    "полностью модульный": 1.0,
    "full": 1.0,
    "modular": 1.0
}

# Пороговые значения для защиты PSU
PSU_PROTECTIONS_MAX = 6

# Формулы расчёта скора Storage (весовые коэффициенты)
STORAGE_SCORE_WEIGHTS = {
    "interface": 0.40,
    "read_speed": 0.30,
    "capacity": 0.20,
    "tbw": 0.10
}

# Маппинги для Storage
STORAGE_INTERFACE_MAPPING = {
    "pcie 5.0": 1.0,
    "pci-e 5.0": 1.0,
    "pci express 5.0": 1.0,
    "nvme 5.0": 1.0,
    "gen5": 1.0,
    "pcie 4.0": 0.8,
    "pci-e 4.0": 0.8,
    "pci express 4.0": 0.8,
    "nvme 4.0": 0.8,
    "gen4": 0.8,
    "pcie 3.0": 0.6,
    "pci-e 3.0": 0.6,
    "pci express 3.0": 0.6,
    "nvme 3.0": 0.6,
    "gen3": 0.6,
    "nvme": 0.6,
    "sata": 0.4,
    "sata ssd": 0.4,
    "ssd sata": 0.4,
    "hdd": 0.2,
    "hard drive": 0.2,
    "жёсткий диск": 0.2
}

# Пороговые значения для скорости чтения (МБ/с)
STORAGE_READ_MIN = 500
STORAGE_READ_MAX = 7000

# Пороговые значения для ёмкости Storage (ГБ)
STORAGE_CAPACITY_THRESHOLDS = {
    128: 0.2,
    256: 0.4,
    512: 0.6,
    1024: 1.0,
    2048: 1.0,
    4096: 0.9,
    8192: 0.8
}

# Пороговые значения для TBW (ТБ)
STORAGE_TBW_THRESHOLDS = {
    100: 0.3,
    300: 0.5,
    600: 0.7,
    1000: 0.85,
    2000: 1.0,
    3000: 1.0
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

# Маппинги для RAM
RAM_ECC_MAPPING = {
    'нет': 1.0,
    'no': 1.0,
    'да': 1.5,
    'yes': 1.5,
}

RAM_HEATSINK_MAPPING = {
    'нет': 0.5,
    'no': 0.5,
    'да': 1.0,
    'yes': 1.0,
}

# Маппинги для PSU
PSU_CERT_MAPPING = {
    'нет': 0.0,
    'standard': 0.3,
    'bronze': 0.5,
    'silver': 0.7,
    'gold': 0.85,
    'platinum': 0.95,
    'titanium': 1.0,
}

PSU_CABLES_MAPPING = {
    'нет': 0.0,
    'no': 0.0,
    'частично': 0.5,
    'semi': 0.5,
    'полностью': 1.0,
    'full': 1.0,
    'модульный': 1.0,
    'modular': 1.0,
}

# Маппинги для Storage
STORAGE_INTERFACE_MAPPING = {
    'pcie 5.0': 1.0,
    'pci-e 5.0': 1.0,
    'pci express 5.0': 1.0,
    'gen5': 1.0,
    'nvme 5.0': 1.0,
    'pcie 4.0': 0.8,
    'pci-e 4.0': 0.8,
    'pci express 4.0': 0.8,
    'gen4': 0.8,
    'nvme 4.0': 0.8,
    'pcie 3.0': 0.6,
    'pci-e 3.0': 0.6,
    'pci express 3.0': 0.6,
    'gen3': 0.6,
    'nvme': 0.6,
    'nvme 3.0': 0.6,
    'sata': 0.4,
    'sata ssd': 0.4,
    'ssd sata': 0.4,
    'hdd': 0.2,
    'hard drive': 0.2,
    'жёсткий диск': 0.2
}

# Формулы расчёта скора Case (весовые коэффициенты)
CASE_SCORE_WEIGHTS = {
    "form_factor": 0.30,
    "gpu_length": 0.30,
    "cooler_height": 0.20,
    "fans": 0.20
}

# Маппинги для Case
CASE_FORM_FACTOR_MAPPING = {
    "atx": 1.0,
    "full tower": 1.0,
    "mid tower": 1.0,
    "matx": 0.8,
    "micro atx": 0.8,
    "itx": 0.6,
    "mini itx": 0.6,
    "sff": 0.5
}

CASE_GPU_LENGTH_MAX = 400
CASE_CPU_COOLER_HEIGHT_MAX = 180
CASE_FANS_MAX = 4

# Формулы расчёта скора Cooler (весовые коэффициенты)
COOLER_SCORE_WEIGHTS = {
    "tdp": 0.60,
    "type": 0.25,
    "noise": 0.15
}

# Маппинги для Cooler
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
    "низкий": 0.4
}

COOLER_TDP_MAX = 250
COOLER_NOISE_MAX = 40
COOLER_NOISE_MIN = 15

# Пороговые значения для PCIe версии
PCIE_VERSION_MAPPING = {
    "5.0": 1.0,
    "5": 1.0,
    "4.0": 0.8,
    "4": 0.8,
    "3.0": 0.5,
    "3": 0.5,
    "2.0": 0.2,
    "2": 0.2
}

# Пороговые значения для LAN скорости
LAN_SPEED_MAPPING = {
    "10 gb": 1.0,
    "10g": 1.0,
    "2.5 gb": 1.0,
    "2.5g": 1.0,
    "2.5 gbit": 1.0,
    "1 gb": 0.5,
    "1g": 0.5,
    "1 gbit": 0.5,
    "gigabit": 0.5
}

# Пороговые значения для M.2 слотов
MB_M2_SLOTS_MAX = 4

# Пороговые значения для слотов RAM
MB_RAM_SLOTS_MAPPING = {
    2: 0.5,
    4: 1.0
}

# Пороговые значения для VRM фаз
MB_PHASES_MAX = 16

# Пороговые значения для частоты RAM (МГц)
RAM_FREQ_MIN = 2400
RAM_FREQ_MAX = 6400

# Пороговые значения для CL
RAM_CL_MIN = 14
RAM_CL_MAX = 40

# Конфигурация для дашборда (маппинг ключей категорий на типы)
CATEGORY_MAPPING = {
    "cpu": "CPU",
    "gpu": "GPU",
    "motherboard": "Motherboard",
    "ram_dimm": "RAM",
    "ram_sodimm": "RAM",
    "psu": "PSU",
    "case": "Case",
    "cooler": "Cooler",
    "lcs": "Cooler",
    "ssd": "Storage",
    "ssdm2": "Storage",
    "hdd35": "Storage",
    "hdd25": "Storage",
}



# --- Константы для парсера DNS ---
RETRY_ATTEMPTS_EMPTY = int(os.getenv('RETRY_ATTEMPTS_EMPTY', '3'))
RETRY_DELAY_EMPTY = int(os.getenv('RETRY_DELAY_EMPTY', '30'))
URL_LOAD_ATTEMPTS = int(os.getenv('URL_LOAD_ATTEMPTS', '2'))
SCROLL_MAX_ATTEMPTS = int(os.getenv('SCROLL_MAX_ATTEMPTS', '10'))
COOLDOWN_SECONDS = int(os.getenv('COOLDOWN_SECONDS', '300'))
SAFE_GET_MAX_ATTEMPTS = int(os.getenv('SAFE_GET_MAX_ATTEMPTS', '3'))
EXPAND_SLEEP_MIN = int(os.getenv('EXPAND_SLEEP_MIN', '5'))
EXPAND_SLEEP_MAX = int(os.getenv('EXPAND_SLEEP_MAX', '10'))
ITEM_SLEEP_DELAY = float(os.getenv('ITEM_SLEEP_DELAY', '0.5'))
DRIVER_RESTART_PAGES = int(os.getenv('DRIVER_RESTART_PAGES', '50'))

# --- Константы для детекции аномальных цен ---
ANOMALY_THRESHOLD = int(os.getenv('ANOMALY_THRESHOLD', '10000000'))
MAX_REASONABLE_PRICE = int(os.getenv('MAX_REASONABLE_PRICE', '500000'))
MIN_REASONABLE_PRICE = int(os.getenv('MIN_REASONABLE_PRICE', '1000'))

# --- Константы для актуальности цен компонентов ---
COMPONENT_PRICE_MAX_AGE_DAYS = int(os.getenv('COMPONENT_PRICE_MAX_AGE_DAYS', '30'))

# --- Константы для PassMark ---
PASSMARK_REQUEST_DELAY = int(os.getenv('PASSMARK_REQUEST_DELAY', '2'))

# --- Константы для конвертации единиц ---
TB_TO_GB_MULTIPLIER = int(os.getenv('TB_TO_GB_MULTIPLIER', '1000'))

# --- Константы для PSU ---
PSU_PROTECTIONS_MAX = int(os.getenv('PSU_PROTECTIONS_MAX', '6'))

# Коэффициент для расчета динамики (по умолчанию)
