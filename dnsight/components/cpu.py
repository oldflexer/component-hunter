# cpu.py
import re

from sqlalchemy.orm import Session

from dnsight.config.attributes import ATTR_CPU_PCIE, ATTR_CPU_TDP, ATTR_SOCKET
from dnsight.core.metrics import get_last_benefit, get_last_score
from dnsight.core.models import AttributeValue, Product

from .base import BaseComponent

# ATTR_SOCKET используется для получения сокета процессора


class CPUComponent(BaseComponent):
    """Компонент процессора (CPU)."""

    def __init__(self, db: Session, model_id: int, name: str, product=None, attrs=None):
        """Инициализация компонента процессора.

        Args:
            db: Активная сессия SQLAlchemy.
            model_id: ID модели процессора.
            name: Название процессора.
            product: Объект продукта (опционально).
            attrs: Словарь атрибутов (опционально).
        """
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
        """Загрузить атрибуты продукта из базы данных.

        Returns:
            Словарь с именами и значениями атрибутов.
        """
        attrs = (
            self.db.query(AttributeValue).filter_by(product_id=self._product.id).all()
        )
        result = {}
        for av in attrs:
            if av.attribute is not None:
                result[av.attribute.name] = av.raw_value
        return result

    def get_score(self) -> float | None:
        """Возвращает последний скор производительности процессора."""
        return get_last_score(self.db, self.model_id)

    def get_benefit(self) -> float:
        """Возвращает последний Benefit процессора (score/price)."""
        benefit = get_last_benefit(self.db, self._product.id) if self._product else None
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        """Возвращает сокет процессора."""
        raw = self._attrs.get(ATTR_SOCKET)
        return raw.strip() if raw else ""

    def get_pcie_version(self) -> float:
        """Возвращает версию PCIe процессора."""
        raw = self._attrs.get(ATTR_CPU_PCIE, "")
        if not raw:
            return 0.0
        match = re.search(r"(\d+\.?\d*)", raw)
        return float(match.group(1)) if match else 0.0

    def get_tdp(self) -> int:
        """Возвращает тепловыделение процессора (TDP) в Ваттах."""
        raw = self._attrs.get(ATTR_CPU_TDP, "")
        if not raw:
            return 0
        match = re.search(r"\d+", raw)
        return int(match.group()) if match else 0

    def get_memory_type(self) -> str:
        """Возвращает тип поддерживаемой памяти (DDR4, DDR5, DDR3 и т.д.)."""
        # First try to get from attribute
        mem_type = self._attrs.get("Тип поддерживаемой памяти", "").strip()
        if mem_type:
            return mem_type
        return ""
