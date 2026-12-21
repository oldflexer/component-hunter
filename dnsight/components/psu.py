# psu.py
"""
Модуль для работы с блоками питания (PSU).

PSUComponent предоставляет доступ к данным о БП и его характеристикам.
Скор БП рассчитывается через calculate_psu_score в saver.py на основе:
- Мощности (номинал)
- Сертификата 80 PLUS
- Типа кабелей (модульность)
- Сливинга проводов
- Защит
"""

import re

from sqlalchemy.orm import Session

from dnsight.utils.queries import get_last_benefit, get_last_score
from dnsight.config.attributes import (
    ATTR_PSU_CABLES,
    ATTR_PSU_CERT,
    ATTR_PSU_POWER,
    ATTR_PSU_PROTECTIONS,
    ATTR_PSU_SLEEVING,
)
from dnsight.core.models import AttributeValue, Product

from .base import BaseComponent


class PSUComponent(BaseComponent):
    """
    Компонент блока питания (PSU).

    Предоставляет доступ к характеристикам БП и вычисляет benefit.
    Скор хранится в БД и рассчитывается через calculate_psu_score.

    Attributes:
        db: Сессия SQLAlchemy
        model_id: ID модели
        name: Название продукта
    """

    def __init__(self, db: Session, model_id: int, name: str, product=None, attrs=None):
        """
        Инициализация компонента блока питания.

        Args:
            db: Сессия базы данных
            model_id: ID модели в таблице Model
            name: Название продукта
            product: Опциональный объект Product (для оптимизации)
            attrs: Опциональный словарь атрибутов (для оптимизации)
        """
        super().__init__(db, model_id, name)
        if product is not None:
            self._product = product
        else:
            self._product = db.query(Product).filter_by(model_id=model_id).first()
        if attrs is not None:
            self._attrs = attrs
        else:
            self._attrs = self._load_attrs()

    def _load_attrs(self) -> dict:
        """Загружает атрибуты продукта из БД."""
        if not self._product:
            return {}
        attrs = (
            self.db.query(AttributeValue).filter_by(product_id=self._product.id).all()
        )
        result = {}
        for av in attrs:
            if av.attribute is not None:
                result[av.attribute.name] = av.raw_value
        return result

    def get_score(self) -> float | None:
        """
        Возвращает скор блока питания.

        Скор рассчитывается через calculate_psu_score и сохраняется в ModelScore.

        Returns:
            Скор в диапазоне [0, 100] или 0.0 если модель не найдена
        """
        return get_last_score(self.db, self.model_id)

    def get_benefit(self) -> float:
        """
        Возвращает benefit (выгодность) блока питания.

        Benefit = Score / Price. Рассчитывается автоматически при обновлении цен/скоров.

        Returns:
            Benefit значение или 0.0
        """
        benefit = get_last_benefit(self.db, self._product.id) if self._product else None
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        """Блоки питания не имеют сокета."""
        return ""

    def get_pcie_version(self) -> float:
        """Блоки питания не имеют PCIe версии."""
        return 0.0

    def get_power(self) -> int:
        """
        Возвращает номинальную мощность БП в Ваттах.

        Returns:
            Мощность в Ваттах или 0 если не указана
        """
        raw = self._attrs.get(ATTR_PSU_POWER, "")
        if not raw:
            return 0
        match = re.search(r"(\d+)", raw)
        return int(match.group(1)) if match else 0

    def get_cert(self) -> str:
        """
        Возвращает сертификат 80 PLUS.

        Returns:
            Значение атрибута (например: 'Gold', 'Bronze', 'Standard') или пустая строка
        """
        return self._attrs.get(ATTR_PSU_CERT, "").strip()

    def get_cables(self) -> str:
        """
        Возвращает тип кабелей (модульность).

        Returns:
            Значение атрибута (например: 'Full Modular', 'Semi Modular', 'нет') или пустая строка
        """
        return self._attrs.get(ATTR_PSU_CABLES, "").strip()

    def get_sleeving(self) -> str:
        """
        Возвращает тип оплетки проводов.

        Returns:
            Значение атрибута или пустая строка
        """
        return self._attrs.get(ATTR_PSU_SLEEVING, "").strip()

    def get_protections(self) -> str:
        """
        Возвращает технологии защиты.

        Returns:
            Значение атрибута или пустая строка
        """
        return self._attrs.get(ATTR_PSU_PROTECTIONS, "").strip()
