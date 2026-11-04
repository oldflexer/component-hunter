# case.py
import re
from typing import Optional
from sqlalchemy.orm import Session
from .base import BaseComponent
from dnsight.core.models import Product, AttributeValue
from dashboard.utils import get_last_score, get_last_benefit
from dnsight.config.attributes import (
    ATTR_CASE_FORM_FACTOR,
    ATTR_CASE_GPU_LENGTH,
    ATTR_CASE_CPU_COOLER_HEIGHT,
    ATTR_CASE_FANS,
)


class CaseComponent(BaseComponent):
    def __init__(self, db: Session, product_id: int, name: str, model_id: Optional[int] = None):
        super().__init__(db, model_id, name)
        self.product_id = product_id
        self._product = db.query(Product).filter_by(id=product_id).first()
        self._attrs = self._load_attrs()

    def _load_attrs(self) -> dict:
        attrs = self.db.query(AttributeValue).filter_by(product_id=self.product_id).all()
        result = {}
        for av in attrs:
            if av.attribute is not None:
                result[av.attribute.name] = av.raw_value
        return result

    def get_score(self) -> Optional[float]:
        if self.model_id:
            return get_last_score(self.db, self.model_id)
        return 0.0

    def get_benefit(self) -> float:
        benefit = get_last_benefit(self.db, self.product_id)
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        return ""

    def get_pcie_version(self) -> float:
        return 0.0

    def get_form_factor(self) -> str:
        return self._attrs.get(ATTR_CASE_FORM_FACTOR, "").strip().lower()

    def get_gpu_length_max(self) -> int:
        raw = self._attrs.get(ATTR_CASE_GPU_LENGTH, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_cooler_height_max(self) -> int:
        raw = self._attrs.get(ATTR_CASE_CPU_COOLER_HEIGHT, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_fans_count(self) -> int:
        raw = self._attrs.get(ATTR_CASE_FANS, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0