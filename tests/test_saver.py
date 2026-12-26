"""
Тесты для dnsight/workers/saver.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.workers.saver import (
    calculate_case_score,
    calculate_cooler_score,
    calculate_motherboard_score,
    calculate_psu_score,
    calculate_ram_score,
    calculate_storage_score,
    clear_seen_products,
    extract_number_and_unit,
    get_seen_product_ids,
    mark_product_seen,
    normalize_gpu_model,
)


class TestSeenProducts:
    """Тесты для отслеживания seen продуктов."""

    def test_mark_and_get_seen(self):
        """Маркировка и получение seen продуктов."""
        seen_ids: set[int] = set()
        clear_seen_products(seen_ids)
        mark_product_seen(1, seen_ids)
        mark_product_seen(2, seen_ids)
        ids = get_seen_product_ids(seen_ids)
        assert 1 in ids
        assert 2 in ids

    def test_clear_seen(self):
        """Очистка seen продуктов."""
        seen_ids: set[int] = set()
        clear_seen_products(seen_ids)
        mark_product_seen(1, seen_ids)
        clear_seen_products(seen_ids)
        assert get_seen_product_ids(seen_ids) == set()


class TestNormalizeGpuModel:
    """Тесты для normalize_gpu_model."""

    def test_normalize_nvidia_rtx(self):
        """Нормализация NVIDIA RTX."""
        result = normalize_gpu_model("NVIDIA GeForce RTX 3060 Ti 12ГБ")
        assert "RTX 3060 Ti" in result

    def test_normalize_nvidia_gtx(self):
        """Нормализация NVIDIA GTX."""
        result = normalize_gpu_model("NVIDIA GeForce GTX 1050 Ti")
        assert "GTX 1050 Ti" in result

    def test_normalize_amd_rx(self):
        """Нормализация AMD Radeon RX."""
        result = normalize_gpu_model("AMD Radeon RX 6600 XT")
        assert "RX 6600 XT" in result

    def test_normalize_unknown(self):
        """Нормализация неизвестной модели."""
        result = normalize_gpu_model("Some Unknown GPU [OEM]")
        assert "Some Unknown GPU" in result


class TestExtractNumberAndUnit:
    """Тесты для extract_number_and_unit."""

    def test_extract_number_and_unit(self):
        """Извлечение числа и единицы."""
        num, unit = extract_number_and_unit("960 ГБ")
        assert num == 960.0
        assert unit == "ГБ"

    def test_extract_number_only(self):
        """Извлечение только числа."""
        num, unit = extract_number_and_unit("1000")
        assert num == 1000.0
        assert unit is None

    def test_extract_none(self):
        """Извлечение из пустой строки."""
        num, unit = extract_number_and_unit("")
        assert num is None
        assert unit is None


class TestMotherboardScore:
    """Тесты для calculate_motherboard_score."""

    def test_mb_score_with_full_specs(self):
        """Скор материнской платы с полными характеристиками."""
        specs = {
            "Количество фаз питания": "12",
            "Версия PCI Express": "PCIe 4.0",
            "Максимальная частота памяти": "3200 МГц",
            "Количество разъемов M.2": "2",
            "Количество слотов памяти": "4",
            "Скорость сетевого адаптера": "2.5 Гбит/с",
        }
        score = calculate_motherboard_score(specs)
        assert score is not None
        assert 0 <= score <= 100

    def test_mb_score_empty_specs(self):
        """Скор материнской платы с пустыми характеристиками."""
        specs = {}
        score = calculate_motherboard_score(specs)
        assert score is not None
        assert 0 <= score <= 100


class TestRamScore:
    """Тесты для calculate_ram_score."""

    def test_ram_score_with_full_specs(self):
        """Скор оперативной памяти с полными характеристиками."""
        specs = {
            "Суммарный объем памяти": "16 ГБ",
            "Тактовая частота": "3200 МГц",
            "CAS Latency": "16",
            "Количество каналов памяти": "2",
            "ECC-память": "Нет",
            "Наличие радиатора": "Есть",
        }
        score = calculate_ram_score(specs)
        assert score is not None
        assert 0 <= score <= 100

    def test_ram_score_empty_specs(self):
        """Скор оперативной памяти с пустыми характеристиками."""
        specs = {}
        score = calculate_ram_score(specs)
        assert score is not None
        assert 0 <= score <= 100


class TestPsuScore:
    """Тесты для calculate_psu_score."""

    def test_psu_score_with_full_specs(self):
        """Скор БП с полными характеристиками."""
        specs = {
            "Мощность": "650 Вт",
            "Сертификат 80 PLUS": "80 PLUS Gold",
            "Отстегивающиеся кабели": "Полная",
            "Технологии защиты": "OVP, UVP, OCP, OPP, SCP",
        }
        score = calculate_psu_score(specs, target_watt=500)
        assert score is not None
        assert 0 <= score <= 100

    def test_psu_score_default_target(self):
        """Скор БП с целевой мощностью по умолчанию."""
        specs = {
            "Мощность": "500 Вт",
            "Сертификат 80 PLUS": "80 PLUS Bronze",
            "Отстегивающиеся кабели": "Нет",
            "Технологии защиты": "OVP",
        }
        score = calculate_psu_score(specs)
        assert score is not None
        assert 0 <= score <= 100


class TestStorageScore:
    """Тесты для calculate_storage_score."""

    def test_storage_score_with_full_specs(self):
        """Скор накопителя с полными характеристиками."""
        specs = {
            "Интерфейс": "NVMe",
            "Максимальная скорость последовательного чтения": "3500 МБ/с",
            "Объем накопителя": "1000 ГБ",
            "Максимальный ресурс записи (TBW)": "600 ТБ",
        }
        score = calculate_storage_score(specs)
        assert score is not None
        assert 0 <= score <= 100

    def test_storage_score_empty_specs(self):
        """Скор накопителя с пустыми характеристиками."""
        specs = {}
        score = calculate_storage_score(specs)
        assert score is not None
        assert 0 <= score <= 100


class TestCaseScore:
    """Тесты для calculate_case_score."""

    def test_case_score_with_full_specs(self):
        """Скор корпуса с полными характеристиками."""
        specs = {
            "Форм-фактор": "ATX",
            "Максимальная длина видеокарты": "300 мм",
            "Максимальная высота кулера CPU": "160 мм",
            "Количество вентиляторов": "3",
        }
        score = calculate_case_score(specs)
        assert score is not None
        assert 0 <= score <= 100

    def test_case_score_empty_specs(self):
        """Скор корпуса с пустыми характеристиками."""
        specs = {}
        score = calculate_case_score(specs)
        assert score is not None
        assert 0 <= score <= 100


class TestCoolerScore:
    """Тесты для calculate_cooler_score."""

    def test_cooler_score_with_full_specs(self):
        """Скор кулера с полными характеристиками."""
        specs = {
            "Рассеиваемая мощность": "150 Вт",
            "Тип конструкции": "Воздушное",
            "Максимальный уровень шума": "25 дБА",
        }
        score = calculate_cooler_score(specs)
        assert score is not None
        assert 0 <= score <= 100

    def test_cooler_score_empty_specs(self):
        """Скор кулера с пустыми характеристиками."""
        specs = {}
        score = calculate_cooler_score(specs)
        assert score is not None
        assert 0 <= score <= 100
