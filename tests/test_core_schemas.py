"""Тесты для dnsight.core.schemas."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from pydantic import ValidationError

from dnsight.core.schemas import (
    CPUComponentSchema,
    ComponentBase,
    ComponentItem,
    ComponentListResponse,
    CoolerComponentSchema,
    GPUComponentSchema,
    MotherboardComponentSchema,
    PSUComponentSchema,
    ProductHistoryResponse,
    RAMComponentSchema,
    SavedBuildBase,
    StorageComponentSchema,
    CaseComponentSchema,
)


def test_component_base_creation():
    """Создание базовой схемы компонента."""
    comp = ComponentBase(
        id=1,
        name="Test CPU",
        component_type="CPU",
        score=5000.0,
        benefit=2.5,
        price=2000.0,
        socket="AM4",
        pcie_version=4.0,
    )
    assert comp.id == 1
    assert comp.name == "Test CPU"
    assert comp.component_type == "CPU"
    assert comp.score == 5000.0
    assert comp.benefit == 2.5


def test_component_base_required_fields():
    """Обязательные поля: id, name, component_type."""
    try:
        ComponentBase(id=1, name="Test")
        assert False, "Should have raised ValidationError"
    except ValidationError:
        pass


def test_cpu_component_schema():
    """Схема процессора с дополнительными полями."""
    comp = CPUComponentSchema(
        id=1,
        name="Ryzen 5 5600",
        component_type="CPU",
        score=15000.0,
        benefit=3.0,
        price=5000.0,
        socket="AM4",
        pcie_version=4.0,
        tdp=65,
        memory_type="DDR4",
    )
    assert comp.tdp == 65
    assert comp.memory_type == "DDR4"


def test_gpu_component_schema():
    """Схема видеокарты."""
    comp = GPUComponentSchema(
        id=1,
        name="RTX 3060",
        component_type="GPU",
        score=12000.0,
        benefit=2.0,
        price=6000.0,
        socket="",
        pcie_version=4.0,
        length=240,
        power=170,
    )
    assert comp.length == 240
    assert comp.power == 170


def test_motherboard_component_schema():
    """Схема материнской платы."""
    comp = MotherboardComponentSchema(
        id=1,
        name="Test MB",
        component_type="Motherboard",
        score=87.5,
        benefit=1.5,
        price=15000.0,
        socket="AM4",
        pcie_version=4.0,
        phases=12,
        memory_type="DDR5",
        form_factor="ATX",
    )
    assert comp.phases == 12
    assert comp.memory_type == "DDR5"
    assert comp.form_factor == "ATX"


def test_ram_component_schema():
    """Схема оперативной памяти."""
    comp = RAMComponentSchema(
        id=1,
        name="Test RAM",
        component_type="RAM",
        score=80.0,
        benefit=1.2,
        price=8000.0,
        socket="",
        pcie_version=0.0,
        capacity=32,
        freq=6000,
        cl=36,
        ecc="no",
        heatsink="yes",
        channels=2,
    )
    assert comp.capacity == 32
    assert comp.freq == 6000
    assert comp.cl == 36


def test_psu_component_schema():
    """Схема блока питания."""
    comp = PSUComponentSchema(
        id=1,
        name="Test PSU",
        component_type="PSU",
        score=75.0,
        benefit=1.0,
        price=8000.0,
        socket="",
        pcie_version=0.0,
        power=650,
        cert="Gold",
        cables="Full",
        sleeving="Individual",
        protections="OVP, UVP, SCP",
    )
    assert comp.power == 650
    assert comp.cert == "Gold"


def test_storage_component_schema():
    """Схема накопителя."""
    comp = StorageComponentSchema(
        id=1,
        name="Test SSD",
        component_type="Storage",
        score=90.0,
        benefit=2.0,
        price=5000.0,
        socket="",
        pcie_version=0.0,
        capacity=1000,
        interface="NVMe",
        read_speed=7000,
        write_speed=5000,
        tbw=600,
        dwpd=1.0,
        warranty="5 лет",
    )
    assert comp.capacity == 1000
    assert comp.interface == "NVMe"


def test_case_component_schema():
    """Схема корпуса."""
    comp = CaseComponentSchema(
        id=1,
        name="Test Case",
        component_type="Case",
        score=70.0,
        benefit=1.0,
        price=5000.0,
        socket="",
        pcie_version=0.0,
        form_factor="ATX",
        gpu_length_max=350,
        cooler_height_max=160,
        fans_count=3,
    )
    assert comp.form_factor == "ATX"
    assert comp.gpu_length_max == 350


def test_cooler_component_schema():
    """Схема системы охлаждения."""
    comp = CoolerComponentSchema(
        id=1,
        name="Test Cooler",
        component_type="Cooler",
        score=80.0,
        benefit=1.5,
        price=4000.0,
        socket="",
        pcie_version=0.0,
        tdp=180,
        type="Air",
        noise=25,
        sockets=["AM4", "LGA1700"],
        height=155,
    )
    assert comp.tdp == 180
    assert comp.type == "Air"
    assert comp.sockets == ["AM4", "LGA1700"]


def test_component_list_response():
    """Список компонентов в ответе API."""
    comp = ComponentItem(
        product_id=1,
        product_name="Test CPU",
        component_name="Test CPU",
        score=5000.0,
        benefit=2.5,
        product_price=2000.0,
    )
    response = ComponentListResponse(type="CPU", total=1, components=[comp])
    assert response.type == "CPU"
    assert response.total == 1
    assert len(response.components) == 1
    assert response.components[0].product_name == "Test CPU"


def test_saved_build_base():
    """Схема сохранённой сборки."""
    build = SavedBuildBase(
        id=1,
        name="Моя сборка",
        total_price=100000.0,
        total_benefit=15.5,
        total_tdp=450,
        recommended_psu_power=650,
        created_at="2026-12-21T10:00:00",
    )
    assert build.name == "Моя сборка"
    assert build.total_price == 100000.0


def test_product_history_response():
    """История цен и benefit продукта."""
    response = ProductHistoryResponse(
        product_id=1,
        name="Test CPU",
        price_history=[
            {"timestamp": "2026-12-20T10:00:00", "price": 20000.0},
            {"timestamp": "2026-12-21T10:00:00", "price": 19000.0},
        ],
        benefit_history=[
            {"timestamp": "2026-12-20T10:00:00", "benefit": 0.75},
            {"timestamp": "2026-12-21T10:00:00", "benefit": 0.79},
        ],
    )
    assert response.product_id == 1
    assert len(response.price_history) == 2
    assert len(response.benefit_history) == 2
