# storage.py
"""
Модуль для работы с накопителями (Storage).

StorageComponent предоставляет доступ к данным о накопителе и его характеристикам.
Скор накопителя рассчитывается через calculate_storage_score в saver.py на основе:
- Объёма
- Интерфейса (NVMe, SATA, PCIe версия)
- Скорости чтения/записи
- Ресурса записи (TBW)
- DWPD
- Гарантии
"""

import re

from sqlalchemy.orm import Session

from dnsight.utils.queries import get_last_benefit, get_last_score
from dnsight.config.attributes import (
    ATTR_STORAGE_CAPACITY,
    ATTR_STORAGE_DWPD,
    ATTR_STORAGE_INTERFACE,
    ATTR_STORAGE_READ,
    ATTR_STORAGE_TBW,
    ATTR_STORAGE_WARRANTY,
    ATTR_STORAGE_WARRANTY_ALT,
    ATTR_STORAGE_WARRANTY_ALT2,
    ATTR_STORAGE_WRITE,
)
from dnsight.config.settings import TB_TO_GB_MULTIPLIER
from dnsight.core.models import AttributeValue, Product

from .base import BaseComponent


class StorageComponent(BaseComponent):
    """
    Компонент накопителя (Storage).

    Предоставляет доступ к характеристикам накопителя и вычисляет benefit.
    Скор хранится в БД и рассчитывается через calculate_storage_score.

    Attributes:
        db: Сессия SQLAlchemy
        model_id: ID модели
        name: Название продукта
    """

    def __init__(self, db: Session, model_id: int, name: str, product=None, attrs=None):
        """
        Инициализация компонента накопителя.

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
        Возвращает скор накопителя.

        Скор рассчитывается через calculate_storage_score и сохраняется в ModelScore.

        Returns:
            Скор в диапазоне [0, 100] или 0.0 если модель не найдена
        """
        return get_last_score(self.db, self.model_id)

    def get_benefit(self) -> float:
        """
        Возвращает benefit (выгодность) накопителя.

        Benefit = Score / Price. Рассчитывается автоматически при обновлении цен/скоров.

        Returns:
            Benefit значение или 0.0
        """
        benefit = get_last_benefit(self.db, self._product.id) if self._product else None
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        """Накопители не имеют сокета."""
        return ""

    def get_pcie_version(self) -> float:
        """Накопители не имеют PCIe версии (интерфейс хранится отдельно)."""
        return 0.0

    def get_capacity(self) -> int:
        """
        Возвращает объём накопителя в ГБ.

        Returns:
            Объём в ГБ или 0 если не указан
        """
        raw = self._attrs.get(ATTR_STORAGE_CAPACITY, "")
        if not raw:
            return 0
        match = re.search(r"(\d+(?:\.\d+)?)", raw.replace(",", "."))
        if not match:
            return 0
        value = float(match.group(1))
        raw_lower = raw.lower()
        if "tb" in raw_lower:
            return int(value * TB_TO_GB_MULTIPLIER)
        return int(value)

    def get_interface(self) -> str:
        """
        Возвращает интерфейс накопителя.

        Returns:
            Значение атрибута (например: 'NVMe', 'SATA', 'PCIe 4.0') или пустая строка
        """
        return self._attrs.get(ATTR_STORAGE_INTERFACE, "").strip()

    def get_read_speed(self) -> int:
        """
        Возвращает максимальную скорость последовательного чтения в МБ/с.

        Returns:
            Скорость в МБ/с или 0 если не указана
        """
        raw = self._attrs.get(ATTR_STORAGE_READ, "")
        if not raw:
            return 0
        match = re.search(r"(\d+(?:\.\d+)?)", raw.replace(",", "."))
        if not match:
            return 0
        value = float(match.group(1))
        raw_lower = raw.lower()
        if "gb" in raw_lower or "гб" in raw_lower:
            return int(value * TB_TO_GB_MULTIPLIER)
        return int(value)

    def get_write_speed(self) -> int:
        """
        Возвращает максимальную скорость последовательной записи в МБ/с.

        Returns:
            Скорость в МБ/с или 0 если не указана
        """
        raw = self._attrs.get(ATTR_STORAGE_WRITE, "")
        if not raw:
            return 0
        match = re.search(r"(\d+(?:\.\d+)?)", raw.replace(",", "."))
        if not match:
            return 0
        value = float(match.group(1))
        raw_lower = raw.lower()
        if "gb" in raw_lower or "гб" in raw_lower:
            return int(value * TB_TO_GB_MULTIPLIER)
        return int(value)

    def get_tbw(self) -> int:
        """
        Возвращает ресурс записи (TBW) в ТБ.

        Returns:
            TBW в ТБ или 0 если не указан
        """
        raw = self._attrs.get(ATTR_STORAGE_TBW, "")
        if not raw:
            return 0
        match = re.search(r"(\d+(?:\.\d+)?)", raw.replace(",", "."))
        if not match:
            return 0
        value = float(match.group(1))
        raw_lower = raw.lower()
        if "pb" in raw_lower:
            return int(value * TB_TO_GB_MULTIPLIER)
        return int(value)

    def get_dwpd(self) -> float:
        """
        Возвращает DWPD (Drive Writes Per Day).

        Returns:
            DWPD или 0.0 если не указан
        """
        raw = self._attrs.get(ATTR_STORAGE_DWPD, "")
        if not raw:
            return 0.0
        match = re.search(r"(\d+(?:\.\d+)?)", raw.replace(",", "."))
        return float(match.group(1)) if match else 0.0

    def get_warranty(self) -> str:
        """
        Возвращает гарантию.

        Returns:
            Значение атрибута гарантии или пустая строка
        """
        for attr in [
            ATTR_STORAGE_WARRANTY,
            ATTR_STORAGE_WARRANTY_ALT,
            ATTR_STORAGE_WARRANTY_ALT2,
        ]:
            val = self._attrs.get(attr, "").strip()
            if val:
                return val
        return ""
