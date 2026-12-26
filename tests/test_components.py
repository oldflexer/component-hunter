"""
Тесты для функций расчёта скоров компонентов (dnsight/workers/saver.py)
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
)


class TestCalculateCaseScore:
    """Тесты для calculate_case_score."""

    def test_basic(self):
        specs = {
            "Форм-фактор": "ATX",
            "Максимальная длина видеокарты": "400 мм",
            "Максимальная высота кулера CPU": "170 мм",
            "Количество вентиляторов": "3",
        }
        score = calculate_case_score(specs)
        assert score is not None
        assert 0.0 <= score <= 100.0

    def test_minimal(self):
        specs = {
            "Форм-фактор": "ITX",
            "Максимальная длина видеокарты": "200 мм",
            "Максимальная высота кулера CPU": "100 мм",
            "Количество вентиляторов": "0",
        }
        score = calculate_case_score(specs)
        assert score is not None
        assert 0.0 <= score <= 100.0

    def test_empty_specs(self):
        score = calculate_case_score({})
        assert score is not None
        assert score == 0.0


class TestCalculateCoolerScore:
    """Тесты для calculate_cooler_score."""

    def test_air_cooler(self):
        specs = {
            "TDP обработки": "200 W",
            "Тип охлаждения": "воздушное",
            "Уровень шума": "30 дБА",
        }
        score = calculate_cooler_score(specs)
        assert score is not None
        assert 0.0 <= score <= 100.0

    def test_aio_cooler(self):
        specs = {
            "TDP обработки": "300 W",
            "Тип охлаждения": "жидкостное",
            "Уровень шума": "35 дБА",
        }
        score = calculate_cooler_score(specs)
        assert score is not None
        assert 0.0 <= score <= 100.0

    def test_empty_specs(self):
        score = calculate_cooler_score({})
        assert score is not None
        assert score == 0.0


class TestCalculateMotherboardScore:
    """Тесты для calculate_motherboard_score."""

    def test_basic(self):
        specs = {
            "Количество фаз питания": "12+2",
            "PCIe версия": "4.0",
            "Макс. частота RAM": "4400 МГц",
            "M.2 слоты": "2",
            "Слоты RAM": "4",
            "LAN": "2.5 Gb",
        }
        score = calculate_motherboard_score(specs)
        assert score is not None
        assert 0.0 <= score <= 100.0

    def test_empty_specs(self):
        score = calculate_motherboard_score({})
        assert score is not None
        assert score == 0.0


class TestCalculateRamScore:
    """Тесты для calculate_ram_score."""

    def test_basic(self):
        specs = {
            "Объём памяти": "32 ГБ",
            "Частота": "3600 МГц",
            "Тайминги": "CL18",
            "ECC": "нет",
            "Рассекатель тепла": "есть",
        }
        score = calculate_ram_score(specs)
        assert score is not None
        assert 0.0 <= score <= 100.0

    def test_empty_specs(self):
        score = calculate_ram_score({})
        assert score is not None
        assert score == 0.0


class TestCalculatePsuScore:
    """Тесты для calculate_psu_score."""

    def test_basic(self):
        specs = {
            "Мощность": "750 W",
            "Сертификат": "Gold",
            "Кабели": "Full Modular",
            "Стандарт": "ATX 3.0",
            "Защиты": "OCP, OVP, SCP",
            "Сливинг": "нет",
        }
        score = calculate_psu_score(specs)
        assert score is not None
        assert 0.0 <= score <= 100.0

    def test_empty_specs(self):
        score = calculate_psu_score({})
        assert score is not None
        assert score == 0.0


class TestCalculateStorageScore:
    """Тесты для calculate_storage_score."""

    def test_basic(self):
        specs = {
            "Объём": "1 TB",
            "Интерфейс": "NVMe",
            "Скорость чтения": "7000 MB/s",
            "TBW": "600 TBW",
            "DWPD": "0.3",
            "Гарантия": "5 лет",
        }
        score = calculate_storage_score(specs)
        assert score is not None
        assert 0.0 <= score <= 100.0

    def test_empty_specs(self):
        score = calculate_storage_score({})
        assert score is not None
        assert score == 0.0


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
