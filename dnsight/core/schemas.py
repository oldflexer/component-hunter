"""Pydantic-схемы для будущего FastAPI-интерфейса.

Подготовка к миграции с Streamlit на FastAPI + HTML/JS (Эпик 15).
Схемы описывают контракты ответов API для компонентов, сборок, цен и метрик.
"""

from pydantic import BaseModel, ConfigDict
from typing import Any, Optional


class ComponentBase(BaseModel):
    """Базовая схема компонента."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    component_type: str
    score: Optional[float] = None
    benefit: Optional[float] = None
    price: Optional[float] = None
    socket: Optional[str] = None
    pcie_version: Optional[float] = None


class CPUComponentSchema(ComponentBase):
    """Схема процессора."""

    tdp: Optional[int] = None
    memory_type: Optional[str] = None


class GPUComponentSchema(ComponentBase):
    """Схема видеокарты."""

    length: Optional[int] = None
    power: Optional[int] = None


class MotherboardComponentSchema(ComponentBase):
    """Схема материнской платы."""

    socket: Optional[str] = None
    pcie_version: Optional[float] = None
    phases: Optional[int] = None
    memory_type: Optional[str] = None
    form_factor: Optional[str] = None


class RAMComponentSchema(ComponentBase):
    """Схема оперативной памяти."""

    capacity: Optional[int] = None
    freq: Optional[int] = None
    cl: Optional[int] = None
    ecc: Optional[str] = None
    heatsink: Optional[str] = None
    channels: Optional[int] = None


class PSUComponentSchema(ComponentBase):
    """Схема блока питания."""

    power: Optional[int] = None
    cert: Optional[str] = None
    cables: Optional[str] = None
    sleeving: Optional[str] = None
    protections: Optional[str] = None


class StorageComponentSchema(ComponentBase):
    """Схема накопителя."""

    capacity: Optional[int] = None
    interface: Optional[str] = None
    read_speed: Optional[int] = None
    write_speed: Optional[int] = None
    tbw: Optional[int] = None
    dwpd: Optional[float] = None
    warranty: Optional[str] = None


class CaseComponentSchema(ComponentBase):
    """Схема корпуса."""

    form_factor: Optional[str] = None
    gpu_length_max: Optional[int] = None
    cooler_height_max: Optional[int] = None
    fans_count: Optional[int] = None


class CoolerComponentSchema(ComponentBase):
    """Схема системы охлаждения."""

    tdp: Optional[int] = None
    type: Optional[str] = None
    noise: Optional[int] = None
    sockets: Optional[list[str]] = None
    height: Optional[int] = None


class ComponentItem(BaseModel):
    """Одна компонента в списке ответа API."""
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    product_name: str
    product_price: Optional[float] = None
    product_url: Optional[str] = None
    image_url: Optional[str] = None
    is_active: bool = True
    component_name: str
    score: Optional[float] = None
    benefit: Optional[float] = None
    socket: Optional[str] = None
    pcie_version: Optional[float] = None
    attrs: Optional[dict[str, str]] = None


class ComponentListResponse(BaseModel):
    """Ответ со списком компонентов одного типа."""
    type: str
    total: int
    components: list[ComponentItem]


class BuildCreate(BaseModel):
    """Схема для создания новой сборки."""
    name: str
    components_json: dict[str, Any]
    total_price: float
    total_benefit: float
    total_tdp: int
    recommended_psu_power: int


class SavedBuildBase(BaseModel):
    """Схема сохранённой сборки."""
    id: int
    name: str
    total_price: float
    total_benefit: float
    total_tdp: int
    recommended_psu_power: int
    created_at: Optional[str] = None


class SavedBuildResponse(SavedBuildBase):
    """Схема сохранённой сборки с компонентами."""
    components: dict[str, Any] = {}


class BuildExport(BaseModel):
    """Схема для экспорта сборки в JSON."""
    name: str
    total_price: float
    total_benefit: float
    total_tdp: int
    recommended_psu_power: int
    created_at: Optional[str] = None
    components: dict[str, Any] = {}


class SettingUpdate(BaseModel):
    """Схема для обновления настройки."""
    value: str


class PricePoint(BaseModel):
    """Точка истории цены."""

    timestamp: str
    price: float


class BenefitPoint(BaseModel):
    """Точка истории benefit."""

    timestamp: str
    benefit: float


class ProductHistoryResponse(BaseModel):
    """История цен и benefit продукта."""

    product_id: int
    name: str
    price_history: list[PricePoint]
    benefit_history: list[BenefitPoint]
