from .base import BaseComponent
from .case import CaseComponent
from .cooler import CoolerComponent
from .cpu import CPUComponent
from .gpu import GPUComponent
from .motherboard import MotherboardComponent
from .psu import PSUComponent
from .ram import RAMComponent
from .storage import StorageComponent

from dnsight.config.settings import ComponentType

__all__ = [
    "BaseComponent",
    "CPUComponent",
    "CaseComponent",
    "CoolerComponent",
    "GPUComponent",
    "MotherboardComponent",
    "PSUComponent",
    "RAMComponent",
    "StorageComponent",
    "COMPONENT_REGISTRY",
]

# Единый реестр ComponentType → класс компонента.
# Позволяет добавлять новые типы компонентов без правки 5+ файлов.
COMPONENT_REGISTRY: dict[ComponentType, type[BaseComponent]] = {
    ComponentType.CPU: CPUComponent,
    ComponentType.GPU: GPUComponent,
    ComponentType.MOTHERBOARD: MotherboardComponent,
    ComponentType.RAM: RAMComponent,
    ComponentType.PSU: PSUComponent,
    ComponentType.STORAGE: StorageComponent,
    ComponentType.CASE: CaseComponent,
    ComponentType.COOLER: CoolerComponent,
}


def get_component_class(type_name: ComponentType) -> type[BaseComponent] | None:
    """Вернуть класс компонента по типу или None, если тип не зарегистрирован."""
    return COMPONENT_REGISTRY.get(type_name)
