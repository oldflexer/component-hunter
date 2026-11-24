# cpu.py
import re
from typing import Optional
from sqlalchemy.orm import Session
from .base import BaseComponent
from dnsight.core.models import Product, AttributeValue
from dashboard.utils import get_last_score, get_last_benefit
from dnsight.config.attributes import ATTR_SOCKET, ATTR_CPU_PCIE, ATTR_CPU_TDP
# ATTR_SOCKET используется для "Тип памяти" (attribute_id=22)


class CPUComponent(BaseComponent):
    def __init__(self, db: Session, model_id: int, name: str, product=None, attrs=None):
        super().__init__(db, model_id, name)
        if product is not None:
            self._product = product
        else:
            self._product = db.query(Product).filter_by(model_id=model_id).first()
        if attrs is not None:
            self._attrs = attrs
        else:
            self._attrs = self._load_attrs() if self._product else {}

    def _load_attrs(self) -> dict:
        attrs = self.db.query(AttributeValue).filter_by(product_id=self._product.id).all()
        result = {}
        for av in attrs:
            if av.attribute is not None:
                result[av.attribute.name] = av.raw_value
        return result

    def get_score(self) -> Optional[float]:
        return get_last_score(self.db, self.model_id)

    def get_benefit(self) -> float:
        benefit = get_last_benefit(self.db, self._product.id) if self._product else None
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        return self._attrs.get(ATTR_SOCKET, "").strip()

    def get_pcie_version(self) -> float:
        raw = self._attrs.get(ATTR_CPU_PCIE, "")
        if not raw:
            return 0.0
        match = re.search(r'(\d+\.?\d*)', raw)
        return float(match.group(1)) if match else 0.0

    def get_tdp(self) -> int:
        raw = self._attrs.get(ATTR_CPU_TDP, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_memory_type(self) -> str:
        """Возвращает тип поддерживаемой памяти (DDR4, DDR5, DDR3 и т.д.)."""
        # First try to get from attribute
        mem_type = self._attrs.get("Тип поддерживаемой памяти", "").strip()
        if mem_type:
            return mem_type
        # Fallback: extract from product name
        if self._product and self._product.name:
            name_upper = self._product.name.upper()
            # Check for DDR5 first (before DDR4/DDR3)
            if "DDR5" in name_upper:
                return "DDR5"
            if "DDR4" in name_upper:
                return "DDR4"
            if "DDR3L" in name_upper:
                return "DDR3L"
            if "DDR3" in name_upper:
                return "DDR3"
            if "DDR2" in name_upper:
                return "DDR2"
        return ""