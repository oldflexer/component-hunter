# gpu.py
import re
from typing import Optional
from sqlalchemy.orm import Session
from .base import BaseComponent
from dashboard.utils import get_last_score, get_last_benefit
from dnsight.core.models import Product, AttributeValue
from dnsight.config.attributes import (
    ATTR_GPU_CHIP,
    ATTR_GPU_LENGTH,
    ATTR_GPU_POWER,
    ATTR_GPU_PCIE,
)


class GPUComponent(BaseComponent):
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
        return ""

    def get_pcie_version(self) -> float:
        raw = self._attrs.get(ATTR_GPU_PCIE, "")
        if not raw:
            return 0.0
        match = re.search(r'(\d+\.?\d*)', raw)
        return float(match.group(1)) if match else 0.0

    def get_length(self) -> int:
        """Возвращает длину видеокарты в мм."""
        raw = self._attrs.get(ATTR_GPU_LENGTH, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_power(self) -> int:
        """Возвращает потребляемую мощность в Ваттах."""
        raw = self._attrs.get(ATTR_GPU_POWER, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0