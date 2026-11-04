# cooler.py
import re
from typing import Optional
from sqlalchemy.orm import Session
from .base import BaseComponent
from dnsight.core.models import Product, AttributeValue
from dashboard.utils import get_last_score, get_last_benefit
from dnsight.config.attributes import (
    ATTR_COOLER_TDP,
    ATTR_COOLER_TYPE,
    ATTR_COOLER_NOISE,
)


class CoolerComponent(BaseComponent):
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

    def get_tdp(self) -> int:
        raw = self._attrs.get(ATTR_COOLER_TDP, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_type(self) -> str:
        return self._attrs.get(ATTR_COOLER_TYPE, "").strip().lower()

    def get_noise(self) -> int:
        raw = self._attrs.get(ATTR_COOLER_NOISE, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0