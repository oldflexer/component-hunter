# cooler.py
"""
Модуль для работы с системами охлаждения (Cooler).

CoolerComponent предоставляет доступ к данным о кулере и его характеристикам.
Скор кулера рассчитывается через calculate_cooler_score в saver.py на основе:
- TDP обработки (тепловыделение, которое может отвести кулер)
- Типа охлаждения (воздушное, жидкостное/AIO)
- Уровня шума (дБА)
"""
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
    ATTR_COOLER_SOCKET,
    ATTR_COOLER_HEIGHT,
)


class CoolerComponent(BaseComponent):
    """
    Компонент системы охлаждения (Cooler).
    
    Предоставляет доступ к характеристикам кулера и вычисляет benefit.
    Скор хранится в БД и рассчитывается через calculate_cooler_score.
    
    Attributes:
        db: Сессия SQLAlchemy
        product_id: ID продукта в БД
        model_id: ID модели (опционально)
        name: Название продукта
    """
    
    def __init__(self, db: Session, model_id: Optional[int] = None, name: str = "", product_id: Optional[int] = None, product=None, attrs=None):
        """
        Инициализация компонента кулера.
        
        Args:
            db: Сессия базы данных
            model_id: ID модели (опционально)
            name: Название продукта
            product_id: ID продукта в таблице Product (опционально)
            product: Опциональный объект Product (для оптимизации)
            attrs: Опциональный словарь атрибутов (для оптимизации)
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
        """Загружает атрибуты продукта из БД."""
        if not self._product:
            return {}
        pid = self._product.id
        attrs = self.db.query(AttributeValue).filter_by(product_id=pid).all()
        result = {}
        for av in attrs:
            if av.attribute is not None:
                result[av.attribute.name] = av.raw_value
        return result

    def get_score(self) -> Optional[float]:
        """
        Возвращает скор кулера.
        
        Скор рассчитывается через calculate_cooler_score и сохраняется в ModelScore.
        
        Returns:
            Скор в диапазоне [0, 100] или 0.0 если модель не найдена
        """
        if self.model_id:
            return get_last_score(self.db, self.model_id)
        return 0.0

    def get_benefit(self) -> float:
        """
        Возвращает benefit (выгодность) кулера.
        
        Benefit = Score / Price. Рассчитывается автоматически при обновлении цен/скоров.
        
        Returns:
            Benefit значение или 0.0
        """
        benefit = get_last_benefit(self.db, self.product_id)
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        """Кулеры не имеют сокета (возвращается пустая строка)."""
        return ""

    def get_pcie_version(self) -> float:
        """Кулеры не имеют PCIe версии."""
        return 0.0

    def get_tdp(self) -> int:
        """
        Возвращает TDP обработки кулера в Ваттах.
        
        Returns:
            TDP в Ваттах или 0 если не указан
        """
        raw = self._attrs.get(ATTR_COOLER_TDP, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_type(self) -> str:
        """
        Возвращает тип охлаждения.
        
        Returns:
            Тип охлаждения (например: 'воздушное', 'жидкостное', 'aio')
        """
        return self._attrs.get(ATTR_COOLER_TYPE, "").strip().lower()

    def get_noise(self) -> int:
        """
        Возвращает уровень шума в дБА.
        
        Returns:
            Уровень шума в дБА или 0 если не указан
        """
        raw = self._attrs.get(ATTR_COOLER_NOISE, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_sockets(self) -> list[str]:
        """Возвращает список поддерживаемых сокетов."""
        raw = self._attrs.get(ATTR_COOLER_SOCKET, "")
        if not raw:
            return []
        return [s.strip() for s in raw.split(",") if s.strip()]

    def get_height(self) -> int:
        """Возвращает высоту кулера в мм."""
        raw = self._attrs.get(ATTR_COOLER_HEIGHT, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0
