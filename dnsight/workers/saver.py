# saver.py
import re
import threading
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ..calculators.benefit import update_benefit_for_product
from ..calculators.normalization import (
    CASE_CPU_COOLER_HEIGHT_MAX,
    CASE_FANS_MAX,
    CASE_FORM_FACTOR_MAPPING,
    CASE_GPU_LENGTH_MAX,
    COOLER_NOISE_MAX,
    COOLER_NOISE_MIN,
    COOLER_TDP_MAX,
    COOLER_TYPE_MAPPING,
    LAN_SPEED_MAPPING,
    MB_M2_SLOTS_MAX,
    MB_PHASES_MAX,
    MB_RAM_SLOTS_MAPPING,
    PCIE_VERSION_MAPPING,
    PSU_CABLES_MAPPING,
    PSU_CERT_MAPPING,
    RAM_CAPACITY_THRESHOLDS,
    RAM_CL_MAX,
    RAM_CL_MIN,
    RAM_ECC_MAPPING,
    RAM_FREQ_MAX,
    RAM_FREQ_MIN,
    RAM_HEATSINK_MAPPING,
    STORAGE_CAPACITY_THRESHOLDS,
    STORAGE_INTERFACE_MAPPING,
    STORAGE_READ_MAX,
    STORAGE_READ_MIN,
    STORAGE_TBW_THRESHOLDS,
    extract_number,
    extract_pcie_version,
    get_spec_value,
    norm_categorical,
    norm_inverse_linear,
    norm_linear,
    norm_power_margin,
    norm_threshold,
    sum_phases,
)
from ..config.attributes import (
    ATTR_CASE_CPU_COOLER_HEIGHT,
    ATTR_CASE_FANS,
    ATTR_CASE_FORM_FACTOR,
    ATTR_CASE_GPU_LENGTH,
    ATTR_COOLER_NOISE,
    ATTR_COOLER_TDP,
    ATTR_COOLER_TYPE,
    ATTR_GPU_CHIP,
    ATTR_MODEL,
    ATTR_PSU_CABLES,
    ATTR_PSU_CERT,
    ATTR_PSU_POWER,
    ATTR_PSU_PROTECTIONS,
    ATTR_RAM_CAS,
    ATTR_RAM_CHANNELS,
    ATTR_RAM_ECC,
    ATTR_RAM_FREQ,
    ATTR_RAM_HEATSINK,
    ATTR_STORAGE_CAPACITY,
    ATTR_STORAGE_INTERFACE,
    ATTR_STORAGE_READ,
    ATTR_STORAGE_TBW,
)
from ..config.settings import (
    CASE_SCORE_WEIGHTS,
    COOLER_SCORE_WEIGHTS,
    MB_SCORE_WEIGHTS,
    PSU_POWER_DEFAULT_TARGET,
    PSU_PROTECTIONS_MAX,
    PSU_SCORE_WEIGHTS,
    RAM_ECC_BONUS,
    RAM_HEATSINK_BONUS,
    RAM_SCORE_WEIGHTS,
    STORAGE_SCORE_WEIGHTS,
    TB_TO_GB_MULTIPLIER,
)
from ..core.logging import get_logger
from ..core.models import (
    Attribute,
    AttributeValue,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)

logger = get_logger("saver", "logs/saver.log", mode="a")

def mark_product_seen(product_id: int, seen_ids: set[int] | None = None) -> None:
    """Mark a product as seen during current parsing run.

    Args:
        product_id: ID of the product to mark as seen
        seen_ids: Optional set to track seen products. If None, product is not tracked.
    """
    if seen_ids is not None:
        seen_ids.add(product_id)


def get_seen_product_ids(seen_ids: set[int] | None = None) -> set[int]:
    """Get the set of product IDs seen in current parsing run.

    Args:
        seen_ids: Optional set to return. If None, returns empty set.

    Returns:
        Copy of the seen IDs set, or empty set if None.
    """
    return seen_ids.copy() if seen_ids is not None else set()


def clear_seen_products(seen_ids: set[int] | None = None) -> None:
    """Clear the set of seen product IDs (call at start of new parsing run).

    Args:
        seen_ids: Optional set to clear. If None, does nothing.
    """
    if seen_ids is not None:
        seen_ids.clear()


def mark_unseen_products_inactive(
    db: Session,
    type_name: str | None = None,
    seen_ids: set[int] | None = None,
) -> None:
    """Mark products as inactive if they weren't seen in the current parsing run.

    Args:
        db: Database session
        type_name: Optional product type to limit the scope (e.g., "CPU", "GPU")
        seen_ids: Set of product IDs seen in current run. Products not in this set
                  will be marked inactive. If None, no products are marked.
    """
    from dnsight.core.models import Product, ProductType

    if seen_ids is None:
        return

    query = db.query(Product).filter(Product.is_active.is_(True))

    if type_name:
        pt = db.query(ProductType).filter_by(name=type_name).first()
        if pt:
            query = query.filter(Product.type_id == pt.id)

    active_products = query.all()

    marked_inactive = 0
    for product in active_products:
        if product.id not in seen_ids:
            product.is_active = False
            marked_inactive += 1
            logger.info(
                f"Marked product as inactive: {product.name} (ID: {product.id})"
            )

    if marked_inactive > 0:
        db.commit()
        logger.info(
            f"Marked {marked_inactive} products as inactive for type: {type_name or 'all'}"
        )


def normalize_gpu_model(raw_model: str) -> str:
    """Нормализует название GPU до вида 'GeForce RTX 5060' или 'Radeon RX 7650 GRE'."""
    nvidia_patterns = [
        r"(GeForce\s+RTX\s+\d{3,4}\s*(?:Ti|SUPER)?)",
        r"(GeForce\s+GTX\s+\d{3,4}\s*(?:Ti|SUPER)?)",
    ]
    amd_patterns = [
        r"(Radeon\s+RX\s+\d{4}\s*(?:GRE|XT)?)",
        r"(Radeon\s+RX\s+\d{3}\s*(?:XT)?)",
        r"(Radeon\s+VII)",
        r"(Radeon\s+HD\s+\d{4})",
    ]
    for pattern in nvidia_patterns + amd_patterns:
        match = re.search(pattern, raw_model, re.IGNORECASE)
        if match:
            return match.group(0).strip()
    return re.sub(r"\s*\[.*?\]", "", raw_model).strip()


def ensure_product_type(db: Session, type_name: str) -> ProductType:
    """Получить или создать тип продукта по имени.

    Args:
        db: Активная сессия SQLAlchemy.
        type_name: Имя типа продукта.

    Returns:
        Объект ProductType.
    """
    pt = db.query(ProductType).filter_by(name=type_name).first()
    if not pt:
        pt = ProductType(name=type_name)
        db.add(pt)
        db.flush()
        logger.info(f"Создан новый тип продукта: {type_name}")
    return pt


def ensure_attribute(
    db: Session, attr_name: str, type_id: int | None = None
) -> Attribute:
    """Получить или создать атрибут по имени.

    Args:
        db: Активная сессия SQLAlchemy.
        attr_name: Имя атрибута.
        type_id: ID типа продукта (опционально).

    Returns:
        Объект Attribute.
    """
    attr = db.query(Attribute).filter_by(name=attr_name).first()
    if not attr:
        attr = Attribute(name=attr_name, type_id=type_id)
        db.add(attr)
        db.flush()
        logger.debug(f"Создан новый атрибут: {attr_name}")
    return attr


def get_or_create_model(db: Session, model_name: str, type_id: int) -> Model:
    """Получить или создать модель компонента.

    Args:
        db: Активная сессия SQLAlchemy.
        model_name: Название модели.
        type_id: ID типа продукта.

    Returns:
        Объект Model.
    """
    model = db.query(Model).filter_by(name=model_name, type_id=type_id).first()
    if not model:
        model = Model(name=model_name, type_id=type_id)
        db.add(model)
        db.flush()
        logger.info(f"Создана новая модель: {model_name}")
    return model


def calculate_motherboard_score(specs: dict[str, str]) -> float | None:
    """
    Вычисляет скор материнской платы на основе нормализованных характеристик.

    Веса (сумма = 1.0):
    - VRM фазы: 0.20
    - PCIe версия: 0.25
    - Макс. частота RAM: 0.25
    - M.2 слоты: 0.15
    - Слоты RAM: 0.10
    - LAN: 0.05

    Возвращает скор в диапазоне [0, 100].
    """
    # VRM фазы
    phases_raw = get_spec_value(specs, "Количество фаз питания", "Фазы питания")
    phases = sum_phases(phases_raw) if phases_raw else 0
    phases_norm = norm_linear(phases, 0, MB_PHASES_MAX)

    # PCIe версия
    pcie_raw = get_spec_value(specs, "Версия PCI Express", "PCI Express")
    pcie_version = extract_pcie_version(pcie_raw) if pcie_raw else None
    pcie_norm = norm_categorical(
        str(pcie_version) if pcie_version else None, PCIE_VERSION_MAPPING
    )

    # Макс. частота RAM
    freq_raw = get_spec_value(
        specs, "Максимальная частота памяти", "JEDEC", "Максимальная частота памяти"
    )
    freq = extract_number(freq_raw) if freq_raw else None
    freq_norm = norm_linear(freq, RAM_FREQ_MIN, RAM_FREQ_MAX)

    # M.2 слоты
    m2_raw = get_spec_value(specs, "Количество разъемов M.2", "M.2 слот", "M.2 разъем")
    m2_slots = extract_number(m2_raw) if m2_raw else None
    m2_norm = norm_linear(m2_slots, 0, MB_M2_SLOTS_MAX)

    # Слоты RAM
    slots_raw = get_spec_value(specs, "Количество слотов памяти", "Слоты памяти")
    slots = extract_number(slots_raw) if slots_raw else None
    slots_norm = norm_categorical(
        str(int(slots)) if slots else None, MB_RAM_SLOTS_MAPPING
    )

    # LAN скорость
    lan_raw = get_spec_value(
        specs, "Скорость сетевого адаптера", "LAN", "Ethernet", "Сетевой"
    )
    lan_norm = norm_categorical(lan_raw, LAN_SPEED_MAPPING)

    # Взвешенная сумма
    score_0_1 = (
        MB_SCORE_WEIGHTS["phases"] * phases_norm
        + MB_SCORE_WEIGHTS["pcie"] * pcie_norm
        + MB_SCORE_WEIGHTS["freq"] * freq_norm
        + MB_SCORE_WEIGHTS["m2_slots"] * m2_norm
        + MB_SCORE_WEIGHTS["ram_slots"] * slots_norm
        + MB_SCORE_WEIGHTS["lan"] * lan_norm
    )

    # Масштабируем к [0, 100]
    score = score_0_1 * 100

    logger.info(
        f"Вычислен скор для MB: {score:.1f} "
        f"(фазы={phases}→{phases_norm:.2f}, PCIe={pcie_version}→{pcie_norm:.2f}, "
        f"freq={freq}→{freq_norm:.2f}, M.2={m2_slots}→{m2_norm:.2f}, "
        f"slots={slots}→{slots_norm:.2f}, LAN={lan_raw}→{lan_norm:.2f})"
    )
    return score


def calculate_ram_score(specs: dict[str, str]) -> float | None:
    """
    Вычисляет скор оперативной памяти на основе нормализованных характеристик.

    Веса (сумма = 1.0):
    - Ёмкость (total): 0.40 (пороговая: 8→0.5, 16-32→1.0, 64→0.9)
    - Частота: 0.35 (линейно 2400-6400 МГц)
    - Тайминги CL: 0.15 (обратная: 14→1.0, 22→0.0)
    - Каналы: 0.10 (1→0.0, 2→0.5, 4→1.0)

    ECC и радиатор — небольшие бонусы (множители к итоговому скору).

    Возвращает скор в диапазоне [0, 100].
    """
    # Ёмкость (total)
    total_raw = get_spec_value(specs, "Суммарный объем памяти", "Объем памяти")
    total = extract_number(total_raw) if total_raw else None

    # Частота
    freq_raw = get_spec_value(specs, "Тактовая частота", "Частота", ATTR_RAM_FREQ)
    freq = extract_number(freq_raw) if freq_raw else None

    # CL (CAS Latency)
    cl_raw = get_spec_value(specs, "CAS Latency", "CL", ATTR_RAM_CAS)
    cl = extract_number(cl_raw) if cl_raw else None

    # Каналы памяти
    channels_raw = get_spec_value(
        specs, "Количество каналов памяти", "Каналы памяти", ATTR_RAM_CHANNELS
    )
    channels = extract_number(channels_raw) if channels_raw else None

    # ECC (бонус)
    ecc_raw = get_spec_value(specs, "ECC-память", "ECC", ATTR_RAM_ECC)
    ecc_norm = norm_categorical(ecc_raw, RAM_ECC_MAPPING)

    # Радиатор (бонус)
    heatsink_raw = get_spec_value(
        specs, "Наличие радиатора", "Радиатор", ATTR_RAM_HEATSINK
    )
    heatsink_norm = norm_categorical(heatsink_raw, RAM_HEATSINK_MAPPING)

    # Нормализация основных признаков
    # Ёмкость - пороговая
    cap_norm = norm_threshold(total, RAM_CAPACITY_THRESHOLDS)

    # Частота - линейная
    freq_norm = norm_linear(freq, RAM_FREQ_MIN, RAM_FREQ_MAX)

    # CL - обратная линейная (меньше лучше)
    cl_norm = norm_inverse_linear(cl, RAM_CL_MIN, RAM_CL_MAX)

    # Каналы - категориальная
    channels_norm = norm_categorical(
        str(int(channels)) if channels else None, MB_RAM_SLOTS_MAPPING
    )

    # Взвешенная сумма основных признаков
    score_0_1 = (
        RAM_SCORE_WEIGHTS["capacity"] * cap_norm
        + RAM_SCORE_WEIGHTS["freq"] * freq_norm
        + RAM_SCORE_WEIGHTS["cl"] * cl_norm
        + RAM_SCORE_WEIGHTS["channels"] * channels_norm
    )

    # Бонусы: ECC и радиатор дают небольшой буст (макс +10% каждый)
    bonus_multiplier = 1.0
    if ecc_norm > 0:
        bonus_multiplier *= RAM_ECC_BONUS  # +5% за ECC
    if heatsink_norm > 0:
        bonus_multiplier *= RAM_HEATSINK_BONUS  # +5% за радиатор

    score_0_1 = min(score_0_1 * bonus_multiplier, 1.0)

    # Масштабируем к [0, 100]
    score = score_0_1 * 100

    logger.info(
        f"Вычислен скор для RAM: {score:.1f} "
        f"(total={total}→{cap_norm:.2f}, freq={freq}→{freq_norm:.2f}, "
        f"cl={cl}→{cl_norm:.2f}, channels={channels}→{channels_norm:.2f}, "
        f"ecc={ecc_norm:.2f}, heatsink={heatsink_norm:.2f}, bonus={bonus_multiplier:.2f})"
    )
    return score


def calculate_psu_score(
    specs: dict[str, str], target_watt: float | None = None
) -> float | None:
    """
    Вычисляет скор блока питания на основе нормализованных характеристик.

    Веса (сумма = 1.0):
    - Мощность: 0.50 (нормированная к target_watt)
    - Сертификат 80 PLUS: 0.25
    - Модульность кабелей: 0.15
    - Защиты: 0.10

    Args:
        specs: характеристики БП
        target_watt: целевая мощность системы (TDP CPU + TDP GPU + 100Вт запас).
                     Если не указано, используется 600Вт как дефолт.

    Возвращает скор в диапазоне [0, 100].
    """
    if target_watt is None:
        target_watt = PSU_POWER_DEFAULT_TARGET

    # Мощность
    power_raw = get_spec_value(specs, "Мощность", "Номинал", ATTR_PSU_POWER)
    power = extract_number(power_raw) if power_raw else None
    power_norm = norm_power_margin(power, target_watt)

    # Сертификат 80 PLUS
    cert_raw = get_spec_value(specs, "Сертификат 80 PLUS", "Сертификат", ATTR_PSU_CERT)
    cert_norm = norm_categorical(cert_raw, PSU_CERT_MAPPING)

    # Модульность кабелей
    cables_raw = get_spec_value(
        specs, "Отстегивающиеся кабели", "Модульность", ATTR_PSU_CABLES
    )
    cables_norm = norm_categorical(cables_raw, PSU_CABLES_MAPPING)

    # Защиты
    protections_raw = get_spec_value(
        specs, "Технологии защиты", "Защиты", ATTR_PSU_PROTECTIONS
    )
    # Нормализуем: считаем количество защит, максимум 6 основных (OVP, UVP, OCP, OPP, SCP, OTP)
    protections_count = 0
    if protections_raw:
        protections_list = [
            p.strip().lower() for p in protections_raw.split(",") if p.strip()
        ]
        known_protections = {"ovp", "uvp", "ocp", "opp", "scp", "otp", "oip", "uip"}
        protections_count = sum(
            1 for p in protections_list if any(kp in p for kp in known_protections)
        )
    protections_norm = norm_linear(protections_count, 0, PSU_PROTECTIONS_MAX)

    # Взвешенная сумма
    score_0_1 = (
        PSU_SCORE_WEIGHTS["power"] * power_norm
        + PSU_SCORE_WEIGHTS["cert"] * cert_norm
        + PSU_SCORE_WEIGHTS["cables"] * cables_norm
        + PSU_SCORE_WEIGHTS["protections"] * protections_norm
    )

    # Масштабируем к [0, 100]
    score = score_0_1 * 100

    logger.info(
        f"Вычислен скор для PSU: {score:.1f} "
        f"(power={power}->{power_norm:.2f}, cert={cert_raw}->{cert_norm:.2f}, "
        f"cables={cables_raw}->{cables_norm:.2f}, protections={protections_count}->{protections_norm:.2f}, "
        f"target_watt={target_watt})"
    )
    return score


def extract_number_and_unit(value: str):
    """Извлекает число и единицу измерения из строки, например '960 ГБ' → (960, 'ГБ')."""
    if not value:
        return None, None
    match = re.search(r"([\d.]+)\s*([A-Za-zА-Яа-я/]+)", value)
    if match:
        num = float(match.group(1))
        unit = match.group(2).strip()
        return num, unit
    # если нет единицы, просто число
    match = re.search(r"([\d.]+)", value)
    if match:
        return float(match.group(1)), None
    return None, None


def calculate_storage_score(specs: dict[str, str]) -> float | None:
    """
    Вычисляет скор накопителя на основе нормализованных характеристик.

    Веса (сумма = 1.0):
    - Интерфейс: 0.40 (NVMe 5.0->1.0, 4.0->0.8, 3.0->0.6, SATA->0.4, HDD->0.2)
    - Скорость чтения: 0.30 (линейно 500-7000 МБ/с)
    - Ёмкость: 0.20 (пороговая)
    - TBW: 0.10 (пороговая)

    Возвращает скор в диапазоне [0, 100].
    """
    # Интерфейс
    interface_raw = get_spec_value(
        specs, "Интерфейс", "Тип интерфейса", ATTR_STORAGE_INTERFACE
    )
    interface_norm = norm_categorical(interface_raw, STORAGE_INTERFACE_MAPPING)

    # Скорость чтения
    read_raw = get_spec_value(
        specs,
        "Максимальная скорость последовательного чтения",
        "Скорость чтения",
        ATTR_STORAGE_READ,
    )
    read = extract_number(read_raw) if read_raw else None
    read_norm = norm_linear(read, STORAGE_READ_MIN, STORAGE_READ_MAX)

    # Ёмкость (с обработкой единиц ТБ/ГБ)
    capacity_raw = get_spec_value(
        specs, "Объем накопителя", "Ёмкость", "Объем", ATTR_STORAGE_CAPACITY
    )
    capacity = None
    if capacity_raw:
        num = extract_number(capacity_raw)
        if num is not None:
            # Проверяем единицы измерения
            raw_lower = capacity_raw.lower()
            if "тб" in raw_lower or "tb" in raw_lower:
                capacity = num * TB_TO_GB_MULTIPLIER  # ТБ -> ГБ
            else:
                capacity = num  # считаем ГБ
    capacity_norm = norm_threshold(capacity, STORAGE_CAPACITY_THRESHOLDS)

    # TBW
    tbw_raw = get_spec_value(
        specs,
        "Максимальный ресурс записи (TBW)",
        "TBW",
        "Ресурс записи",
        ATTR_STORAGE_TBW,
    )
    tbw = extract_number(tbw_raw) if tbw_raw else None
    tbw_norm = norm_threshold(tbw, STORAGE_TBW_THRESHOLDS)

    # Взвешенная сумма
    score_0_1 = (
        STORAGE_SCORE_WEIGHTS["interface"] * interface_norm
        + STORAGE_SCORE_WEIGHTS["read_speed"] * read_norm
        + STORAGE_SCORE_WEIGHTS["capacity"] * capacity_norm
        + STORAGE_SCORE_WEIGHTS["tbw"] * tbw_norm
    )

    # Масштабируем к [0, 100]
    score = score_0_1 * 100

    logger.info(
        f"Вычислен скор для Storage: {score:.1f} "
        f"(interface={interface_raw}->{interface_norm:.2f}, read={read}->{read_norm:.2f}, "
        f"capacity={capacity}->{capacity_norm:.2f}, tbw={tbw}->{tbw_norm:.2f})"
    )
    return score


def calculate_case_score(specs: dict[str, str]) -> float | None:
    """
    Вычисляет скор корпуса на основе нормализованных характеристик.

    Веса (сумма = 1.0):
    - Форм-фактор: 0.30
    - Длина GPU: 0.30
    - Высота кулера CPU: 0.20
    - Вентиляторы: 0.20

    Возвращает скор в диапазоне [0, 100].
    """
    # Форм-фактор
    form_factor_raw = get_spec_value(
        specs, "Форм-фактор", "Тип корпуса", ATTR_CASE_FORM_FACTOR
    )
    form_factor_norm = norm_categorical(form_factor_raw, CASE_FORM_FACTOR_MAPPING)

    # Длина GPU
    gpu_length_raw = get_spec_value(
        specs,
        "Максимальная длина видеокарты",
        "Длина GPU",
        "Длина видеокарты",
        ATTR_CASE_GPU_LENGTH,
    )
    gpu_length = extract_number(gpu_length_raw) if gpu_length_raw else None
    gpu_length_norm = norm_linear(gpu_length, 0, CASE_GPU_LENGTH_MAX)

    # Высота кулера CPU
    cooler_height_raw = get_spec_value(
        specs,
        "Максимальная высота кулера CPU",
        "Высота кулера",
        "Высота кулера процессора",
        ATTR_CASE_CPU_COOLER_HEIGHT,
    )
    cooler_height = extract_number(cooler_height_raw) if cooler_height_raw else None
    cooler_height_norm = norm_linear(cooler_height, 0, CASE_CPU_COOLER_HEIGHT_MAX)

    # Вентиляторы
    fans_raw = get_spec_value(
        specs, "Количество вентиляторов", "Вентиляторы", ATTR_CASE_FANS
    )
    fans = extract_number(fans_raw) if fans_raw else None
    fans_norm = norm_linear(fans, 0, CASE_FANS_MAX)

    # Взвешенная сумма
    score_0_1 = (
        CASE_SCORE_WEIGHTS["form_factor"] * form_factor_norm
        + CASE_SCORE_WEIGHTS["gpu_length"] * gpu_length_norm
        + CASE_SCORE_WEIGHTS["cooler_height"] * cooler_height_norm
        + CASE_SCORE_WEIGHTS["fans"] * fans_norm
    )

    # Масштабируем к [0, 100]
    score = score_0_1 * 100

    logger.info(
        f"Вычислен скор для Case: {score:.1f} "
        f"(form_factor={form_factor_raw}->{form_factor_norm:.2f}, gpu_length={gpu_length}->{gpu_length_norm:.2f}, "
        f"cooler_height={cooler_height}->{cooler_height_norm:.2f}, fans={fans}->{fans_norm:.2f})"
    )
    return score


def calculate_cooler_score(specs: dict[str, str]) -> float | None:
    """
    Вычисляет скор системы охлаждения на основе нормализованных характеристик.

    Веса (сумма = 1.0):
    - TDP обработки: 0.60 (нормированная к COOLER_TDP_MAX)
    - Тип: 0.25
    - Шум: 0.15 (обратная линейная)

    Возвращает скор в диапазоне [0, 100].
    """
    # TDP обработки
    tdp_raw = get_spec_value(
        specs,
        "Рассеиваемая мощность",
        "TDP обработки",
        "TDP",
        "Тепловыделение",
        ATTR_COOLER_TDP,
    )
    tdp = extract_number(tdp_raw) if tdp_raw else None
    tdp_norm = norm_linear(tdp, 0, COOLER_TDP_MAX)

    # Тип охлаждения
    type_raw = get_spec_value(
        specs, "Тип конструкции", "Тип охлаждения", "Тип", ATTR_COOLER_TYPE
    )
    type_norm = norm_categorical(type_raw, COOLER_TYPE_MAPPING)

    # Шум
    noise_raw = get_spec_value(
        specs,
        "Максимальный уровень шума",
        "Уровень шума",
        "Шум",
        "Уровень шума (дБА)",
        ATTR_COOLER_NOISE,
    )
    noise = extract_number(noise_raw) if noise_raw else None
    noise_norm = norm_inverse_linear(noise, COOLER_NOISE_MIN, COOLER_NOISE_MAX)

    # Взвешенная сумма
    score_0_1 = (
        COOLER_SCORE_WEIGHTS["tdp"] * tdp_norm
        + COOLER_SCORE_WEIGHTS["type"] * type_norm
        + COOLER_SCORE_WEIGHTS["noise"] * noise_norm
    )

    # Масштабируем к [0, 100]
    score = score_0_1 * 100

    logger.info(
        f"Вычислен скор для Cooler: {score:.1f} "
        f"(tdp={tdp}->{tdp_norm:.2f}, type={type_raw}->{type_norm:.2f}, noise={noise}->{noise_norm:.2f})"
    )
    return score


def save_product_and_attributes(
    db: Session,
    type_name: str,
    product_name: str,
    url: str,
    price: float | None,
    specs: dict[str, str],
    image_url: str | None = None,
    seen_ids: set[int] | None = None,
) -> Product:
    """Сохранить продукт и его характеристики в базу данных.

    Создаёт или обновляет продукт, его модель, атрибуты, цену и рассчитывает скор
    для поддерживаемых типов компонентов (Motherboard, RAM, PSU, Storage, Case, Cooler).

    Args:
        db: Активная сессия SQLAlchemy.
        type_name: Тип компонента.
        product_name: Название продукта.
        url: URL продукта на DNS-Shop.
        price: Цена продукта (опционально).
        specs: Словарь характеристик продукта.

    Returns:
        Объект Product.

    Raises:
        ValueError: Если product_name или url пустые.
    """
    # --- Валидация краевых случаев ---
    if not product_name or not product_name.strip():
        raise ValueError("product_name не может быть пустым")
    if not url or not url.strip():
        raise ValueError("url не может быть пустым")
    if price is not None and price < 0:
        raise ValueError("цена не может быть отрицательной")
    if price == 0:
        price = None  # Нулевая цена считается отсутствующей
    if not specs:
        specs = {}  # Пустые характеристики — допустимо, но без скоров

    product_name = product_name.strip()
    url = url.strip()
    prod_type = db.query(ProductType).filter_by(name=type_name).first()
    if not prod_type:
        raise ValueError(f"Тип продукта {type_name} не найден")
    type_id_value = prod_type.id

    model_name = None

    if type_name == "GPU":
        raw_model = specs.get(ATTR_GPU_CHIP)
        if raw_model:
            model_name = normalize_gpu_model(raw_model)

    # Для CPU и MB используем атрибут "Модель"
    if not model_name:
        model_name = specs.get(ATTR_MODEL)

    model = None
    if model_name and type_name in (
        "CPU",
        "GPU",
        "Motherboard",
        "RAM",
        "PSU",
        "Storage",
        "Case",
        "Cooler",
    ):
        model = get_or_create_model(db, model_name, type_id_value)

    # Сохранение продукта
    product = db.query(Product).filter_by(url=url).first()
    if product:
        product.name = product_name
        product.image_url = image_url
        product.updated_at = datetime.now(UTC)
        if model:
            product.model_id = model.id
    else:
        product = Product(
            type_id=type_id_value,
            model_id=model.id if model else None,
            name=product_name,
            url=url,
            image_url=image_url,
        )
        db.add(product)
        db.flush()
        logger.info(f"Добавлен новый продукт: {product_name}")

    # Цена
    if price is not None:
        price_history = PriceHistory(
            product_id=product.id, price=price, timestamp=datetime.now(UTC)
        )
        db.add(price_history)
        logger.debug(f"Добавлена цена {price} для продукта {product.id}")
    else:
        # Цена не извлечена — товар остаётся активным, но без цены (может быть временно нет в наличии)
        logger.warning(
            f"Цена не извлечена для продукта {product_name} (ID: {product.id}), товар остаётся активным без цены"
        )

    # Характеристики
    for attr_name, value in specs.items():
        attr = ensure_attribute(db, attr_name, type_id_value)
        existing = (
            db.query(AttributeValue)
            .filter_by(product_id=product.id, attribute_id=attr.id)
            .first()
        )
        if existing:
            existing.raw_value = value
            existing.updated_at = datetime.now(UTC)
        else:
            attr_value = AttributeValue(
                product_id=product.id, attribute_id=attr.id, raw_value=value
            )
            db.add(attr_value)
            logger.debug(f"Добавлено значение атрибута '{attr_name}' = '{value}'")

    # Для MB вычисляем и сохраняем скор
    if type_name == "Motherboard" and model:
        score = calculate_motherboard_score(specs)
        if score is not None:
            new_score = ModelScore(
                model_id=model.id,
                score=score,
                source="dns_mb_formula",
                updated_at=datetime.now(UTC),
            )
            db.add(new_score)
            logger.info(f"Добавлен скор {score} для модели MB {model.name}")

    # Для RAM вычисляем скор
    if type_name == "RAM" and model:
        score = calculate_ram_score(specs)
        if score is not None:
            new_score = ModelScore(
                model_id=model.id,
                score=score,
                source="ram_formula",
                updated_at=datetime.now(UTC),
            )
            db.add(new_score)
            logger.info(f"Добавлен скор {score} для модели RAM {model.name}")

    # Для PSU вычисляем скор
    if type_name == "PSU" and model:
        score = calculate_psu_score(specs)
        if score is not None:
            new_score = ModelScore(
                model_id=model.id,
                score=score,
                source="psu_formula",
                updated_at=datetime.now(UTC),
            )
            db.add(new_score)
            logger.info(f"Добавлен скор {score} для модели PSU {model.name}")

    # Для Storage вычисляем скор
    if type_name == "Storage" and model:
        score = calculate_storage_score(specs)
        if score is not None:
            new_score = ModelScore(
                model_id=model.id,
                score=score,
                source="dns_storage_formula",
                updated_at=datetime.now(UTC),
            )
            db.add(new_score)
            logger.info(f"Добавлен скор {score} для модели Storage {model.name}")

    # Для Case вычисляем скор
    if type_name == "Case" and model:
        score = calculate_case_score(specs)
        if score is not None:
            new_score = ModelScore(
                model_id=model.id,
                score=score,
                source="dns_case_formula",
                updated_at=datetime.now(UTC),
            )
            db.add(new_score)
            logger.info(f"Добавлен скор {score} для модели Case {model.name}")

    # Для Cooler вычисляем скор
    if type_name == "Cooler" and model:
        score = calculate_cooler_score(specs)
        if score is not None:
            new_score = ModelScore(
                model_id=model.id,
                score=score,
                source="dns_cooler_formula",
                updated_at=datetime.now(UTC),
            )
            db.add(new_score)
            logger.info(f"Добавлен скор {score} для модели Cooler {model.name}")

    db.commit()
    logger.info(f"Сохранён продукт {product_name} с {len(specs)} характеристиками")
    update_benefit_for_product(product, db)
    mark_product_seen(product.id, seen_ids)
    return product
