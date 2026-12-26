# motherboard.py
import re

from sqlalchemy.orm import Session

from dnsight.config.attributes import (
    ATTR_MB_FORM_FACTOR,
    ATTR_MB_MEMORY_TYPE,
    ATTR_MB_PCIE,
    ATTR_MB_PHASES,
    ATTR_SOCKET,
)
from dnsight.core.metrics import get_last_benefit, get_last_score
from dnsight.core.models import AttributeValue, Product

from .base import BaseComponent


class MotherboardComponent(BaseComponent):
    """Компонент материнской платы (Motherboard).

    Предоставляет доступ к характеристикам материнской платы и вычисляет benefit.
    Скор хранится в БД и рассчитывается через calculate_motherboard_score.
    """

    def __init__(
        self,
        db: Session,
        model_id: int | None = None,
        name: str = "",
        product_id: int | None = None,
        product=None,
        attrs=None,
    ):
        """Инициализация компонента материнской платы.

        Args:
            db: Активная сессия SQLAlchemy.
            model_id: ID модели материнской платы (опционально).
            name: Название материнской платы.
            product_id: ID продукта в таблице Product (опционально).
            product: Опциональный объект Product (для оптимизации).
            attrs: Опциональный словарь атрибутов (для оптимизации).
        """
        super().__init__(db, model_id, name)
        self.product_id = product_id or (product.id if product else None)
        if product is not None:
            self._product = product
        elif self.product_id:
            self._product = db.query(Product).filter_by(id=self.product_id).first()
        else:
            self._product = None
        if attrs is not None:
            self._attrs = attrs
        else:
            self._attrs = self._load_attrs()

    def _load_attrs(self) -> dict:
        """Загрузить атрибуты продукта из базы данных.

        Returns:
            Словарь с именами и значениями атрибутов.
        """
        if not self._product:
            return {}
        pid = self._product.id
        attrs = self.db.query(AttributeValue).filter_by(product_id=pid).all()
        result = {}
        for av in attrs:
            if av.attribute is not None:
                result[av.attribute.name] = av.raw_value
        return result

    def get_score(self) -> float | None:
        """Возвращает скор материнской платы.

        Скор рассчитывается через calculate_motherboard_score и сохраняется в ModelScore.

        Returns:
            Скор в диапазоне [0, 100] или 0.0 если модель не найдена.
        """
        if self.model_id:
            return get_last_score(self.db, self.model_id)
        return 0.0

    def get_benefit(self) -> float:
        """Возвращает benefit (выгодность) материнской платы.

        Benefit = Score / Price. Рассчитывается автоматически при обновлении цен/скоров.

        Returns:
            Значение Benefit или 0.0.
        """
        benefit = get_last_benefit(self.db, self.product_id)
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        """Возвращает сокет материнской платы."""
        raw = self._attrs.get(ATTR_SOCKET)
        return raw.strip() if raw else ""

    def get_pcie_version(self) -> float:
        """Возвращает версию PCIe материнской платы."""
        raw = self._attrs.get(ATTR_MB_PCIE, "")
        if not raw:
            return 0.0
        match = re.search(r"(\d+\.?\d*)", raw)
        return float(match.group(1)) if match else 0.0

    def get_phase(self) -> int:
        """Возвращает количество фаз питания материнской платы."""
        raw = self._attrs.get(ATTR_MB_PHASES, "")
        if not raw:
            return 0
        numbers = re.findall(r"\d+", raw)
        return sum(int(n) for n in numbers) if numbers else 0

    def get_memory_type(self) -> str:
        """Возвращает тип поддерживаемой памяти (DDR4, DDR5, DDR4/DDR5)."""
        return self._attrs.get(ATTR_MB_MEMORY_TYPE, "").strip()

    def get_form_factor(self) -> str:
        """Возвращает форм-фактор материнской платы (ATX, mATX, ITX и т.д.)."""
        return self._attrs.get(ATTR_MB_FORM_FACTOR, "").strip().lower()

    def get_supported_ram_form_factors(self) -> list[str]:
        """Возвращает список поддерживаемых форм-факторов памяти (DIMM, SODIMM, UDIMM)."""
        # Use the specific attribute for RAM form factor support
        raw = self._attrs.get("Форм-фактор поддерживаемой памяти", "")
        if not raw:
            return []
        return [s.strip().upper() for s in raw.split(",") if s.strip()]
