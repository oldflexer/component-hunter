# case.py
"""
Модуль для работы с корпусами (Case).

CaseComponent предоставляет доступ к данным о корпусе и его характеристикам.
Скор корпуса рассчитывается через calculate_case_score в saver.py на основе:
- Форм-фактора (ATX, mATX, ITX и т.д.)
- Максимальной длины видеокарты
- Максимальной высоты кулера CPU
- Количества вентиляторов
"""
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
    ATTR_CASE_SUPPORTED_FF,
)


class CaseComponent(BaseComponent):
    """
    Компонент корпуса (Case).
    
    Предоставляет доступ к характеристикам корпуса и вычисляет benefit.
    Скор хранится в БД и рассчитывается через calculate_case_score.
    
    Attributes:
        db: Сессия SQLAlchemy
        product_id: ID продукта в БД
        model_id: ID модели (опционально)
        name: Название продукта
    """
    
    def __init__(self, db: Session, model_id: Optional[int] = None, name: str = "", product_id: Optional[int] = None, product=None, attrs=None):
        """
        Инициализация компонента корпуса.
        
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
        Возвращает скор корпуса.
        
        Скор рассчитывается через calculate_case_score и сохраняется в ModelScore.
        
        Returns:
            Скор в диапазоне [0, 100] или 0.0 если модель не найдена
        """
        if self.model_id:
            return get_last_score(self.db, self.model_id)
        return 0.0

    def get_benefit(self) -> float:
        """
        Возвращает benefit (выгодность) корпуса.
        
        Benefit = Score / Price. Рассчитывается автоматически при обновлении цен/скоров.
        
        Returns:
            Benefit значение или 0.0
        """
        benefit = get_last_benefit(self.db, self.product_id)
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        """Корпуса не имеют сокета."""
        return ""

    def get_pcie_version(self) -> float:
        """Корпуса не имеют PCIe версии."""
        return 0.0

    def get_form_factor(self) -> str:
        """
        Возвращает форм-фактор корпуса.
        
        Returns:
            Форм-фактор (например: 'atx', 'matx', 'itx', 'e-atx')
        """
        return self._attrs.get(ATTR_CASE_FORM_FACTOR, "").strip().lower()

    def get_gpu_length_max(self) -> int:
        """
        Возвращает максимальную длину видеокарты в мм.
        
        Returns:
            Длина в мм или 0 если не указана
        """
        raw = self._attrs.get(ATTR_CASE_GPU_LENGTH, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_cooler_height_max(self) -> int:
        """
        Возвращает максимальную высоту кулера CPU в мм.
        
        Returns:
            Высота в мм или 0 если не указана
        """
        raw = self._attrs.get(ATTR_CASE_CPU_COOLER_HEIGHT, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_fans_count(self) -> int:
        """
        Возвращает количество вентиляторов в комплекте.
        
        Returns:
            Количество вентиляторов или 0
        """
        raw = self._attrs.get(ATTR_CASE_FANS, "")
        if not raw:
            return 0
        match = re.search(r'\d+', raw)
        return int(match.group()) if match else 0

    def get_supported_form_factors(self) -> list[str]:
        """Возвращает список поддерживаемых форм-факторов плат."""
        raw = self._attrs.get(ATTR_CASE_SUPPORTED_FF, "")
        if not raw:
            return []
        return [s.strip().lower() for s in raw.split(",") if s.strip()]
