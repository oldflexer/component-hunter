# ram.py
"""
Модуль для работы с оперативной памятью (RAM).

RAMComponent предоставляет доступ к данным о памяти и её характеристикам.
Скор памяти рассчитывается через calculate_ram_score в saver.py на основе:
- Объёма памяти
- Частоты
- Таймингов (CL)
- Наличия ECC
- Наличия радиатора
- Количества каналов
"""
import re
from typing import Optional
from sqlalchemy.orm import Session
from .base import BaseComponent
from dnsight.core.models import Product, AttributeValue
from dashboard.utils import get_last_score, get_last_benefit
from dnsight.config.attributes import (
    ATTR_RAM_TOTAL,
    ATTR_RAM_MODULE,
    ATTR_RAM_ECC,
    ATTR_RAM_FREQ,
    ATTR_RAM_CAS,
    ATTR_RAM_HEATSINK,
    ATTR_RAM_CHANNELS,
)


class RAMComponent(BaseComponent):
    """
    Компонент оперативной памяти (RAM).

    Предоставляет доступ к характеристикам памяти и вычисляет benefit.
    Скор хранится в БД и рассчитывается через calculate_ram_score.

    Attributes:
        db: Сессия SQLAlchemy
        model_id: ID модели
        name: Название продукта
    """

    def __init__(self, db: Session, model_id: int, name: str):
        """
        Инициализация компонента памяти.

        Args:
            db: Сессия базы данных
            model_id: ID модели в таблице Model
            name: Название продукта
        """
        super().__init__(db, model_id, name)
        self._product = db.query(Product).filter_by(model_id=model_id).first()
        self._attrs = self._load_attrs()

    def _load_attrs(self) -> dict:
        """Загружает атрибуты продукта из БД."""
        if not self._product:
            return {}
        attrs = self.db.query(AttributeValue).filter_by(product_id=self._product.id).all()
        result = {}
        for av in attrs:
            if av.attribute is not None:
                result[av.attribute.name] = av.raw_value
        return result

    def get_score(self) -> Optional[float]:
        """
        Возвращает скор памяти.

        Скор рассчитывается через calculate_ram_score и сохраняется в ModelScore.

        Returns:
            Скор в диапазоне [0, 100] или 0.0 если модель не найдена
        """
        return get_last_score(self.db, self.model_id)

    def get_benefit(self) -> float:
        """
        Возвращает benefit (выгодность) памяти.

        Benefit = Score / Price. Рассчитывается автоматически при обновлении цен/скоров.

        Returns:
            Benefit значение или 0.0
        """
        benefit = get_last_benefit(self.db, self._product.id) if self._product else None
        return benefit if benefit is not None else 0.0

    def get_socket(self) -> str:
        """Память не имеет сокета."""
        return ""

    def get_pcie_version(self) -> float:
        """Память не имеет PCIe версии."""
        return 0.0

    def get_capacity(self) -> int:
        """
        Возвращает суммарный объём памяти всего комплекта в ГБ.

        Returns:
            Объём в ГБ или 0 если не указан
        """
        raw = self._attrs.get(ATTR_RAM_TOTAL, "")
        if not raw:
            return 0
        match = re.search(r'(\d+)', raw)
        return int(match.group(1)) if match else 0

    def get_module_capacity(self) -> int:
        """
        Возвращает объём одного модуля памяти в ГБ.

        Returns:
            Объём в ГБ или 0 если не указан
        """
        raw = self._attrs.get(ATTR_RAM_MODULE, "")
        if not raw:
            return 0
        match = re.search(r'(\d+)', raw)
        return int(match.group(1)) if match else 0

    def get_freq(self) -> int:
        """
        Возвращает тактовую частоту памяти в МГц.

        Returns:
            Частота в МГц или 0 если не указана
        """
        raw = self._attrs.get(ATTR_RAM_FREQ, "")
        if not raw:
            return 0
        match = re.search(r'(\d+)', raw)
        return int(match.group(1)) if match else 0

    def get_cl(self) -> int:
        """
        Возвращает CAS Latency (CL).

        Returns:
            CL или 0 если не указан
        """
        raw = self._attrs.get(ATTR_RAM_CAS, "")
        if not raw:
            return 0
        match = re.search(r'(\d+)', raw)
        return int(match.group(1)) if match else 0

    def get_ecc(self) -> str:
        """
        Возвращает наличие ECC.

        Returns:
            Значение атрибута (например: 'нет', 'есть') или пустая строка
        """
        return self._attrs.get(ATTR_RAM_ECC, "").strip().lower()

    def get_heatsink(self) -> str:
        """
        Возвращает наличие радиатора.

        Returns:
            Значение атрибута (например: 'есть', 'нет') или пустая строка
        """
        return self._attrs.get(ATTR_RAM_HEATSINK, "").strip().lower()

    def get_channels(self) -> int:
        """
        Возвращает количество каналов памяти.

        Returns:
            Количество каналов или 0 если не указано
        """
        raw = self._attrs.get(ATTR_RAM_CHANNELS, "")
        if not raw:
            return 0
        match = re.search(r'(\d+)', raw)
        return int(match.group(1)) if match else 0