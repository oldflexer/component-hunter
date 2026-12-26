# component_service.py
from datetime import datetime, timedelta
import warnings

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from dnsight.components import COMPONENT_REGISTRY, get_component_class
from dnsight.config.attributes import ATTR_MODEL
from dnsight.config.settings import COMPONENT_PRICE_MAX_AGE_DAYS, ComponentType
from dnsight.core.metrics import get_last_price, get_last_score
from dnsight.core.models import (
    AttributeValue,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)

from dnsight.components.cooler import CoolerComponent
from dnsight.components.cpu import CPUComponent
from dnsight.components.gpu import GPUComponent
from dnsight.components.motherboard import MotherboardComponent
from dnsight.components.psu import PSUComponent
from dnsight.components.ram import RAMComponent
from dnsight.components.storage import StorageComponent


class ComponentService:
    """Сервис для получения компонентов ПК из базы данных."""

    def __init__(self, db: Session):
        """Инициализация сервиса с сессией базы данных.

        Args:
            db: Активная сессия SQLAlchemy.
        """
        self.db = db

    def get_type_id(self, type_name: ComponentType) -> int | None:
        """Получить ID типа продукта по имени типа.

        Args:
            type_name: Тип компонента (ComponentType).

        Returns:
            ID типа продукта или None, если тип не найден.
        """
        pt = self.db.query(ProductType).filter_by(name=type_name.value).first()
        return pt.id if pt else None

    def get_models_by_type(self, type_name: ComponentType) -> list[Model]:
        """Получить все модели заданного типа компонента.

        Args:
            type_name: Тип компонента (ComponentType).

        Returns:
            Список моделей типа.
        """
        type_id = self.get_type_id(type_name)
        if not type_id:
            return []
        return self.db.query(Model).filter_by(type_id=type_id).all()

    def get_products_by_type(self, type_name: ComponentType) -> list[Product]:
        """Получить все продукты заданного типа компонента.

        Args:
            type_name: Тип компонента (ComponentType).

        Returns:
            Список продуктов типа.
        """
        type_id = self.get_type_id(type_name)
        if not type_id:
            return []
        return self.db.query(Product).filter_by(type_id=type_id).all()

    def _get_latest_scores_for_models(self, model_ids: list[int]) -> dict[int, float]:
        """Получить последний скор для каждой модели одним SQL-запросом.

        Использует подзапрос с MAX(updated_at) вместо загрузки всех
        записей и фильтрации в Python.

        Args:
            model_ids: Список ID моделей.

        Returns:
            Словарь model_id -> последний скор.
        """
        if not model_ids:
            return {}
        # Подзапрос: для каждой модели находим максимальную updated_at
        latest_subq = (
            self.db.query(
                ModelScore.model_id,
                func.max(ModelScore.updated_at).label("max_updated"),
            )
            .filter(ModelScore.model_id.in_(model_ids))
            .group_by(ModelScore.model_id)
            .subquery()
        )
        # Основной запрос: выбираем скоры, соответствующие latest_subq
        scores_query = (
            self.db.query(ModelScore)
            .join(
                latest_subq,
                and_(
                    ModelScore.model_id == latest_subq.c.model_id,
                    ModelScore.updated_at == latest_subq.c.max_updated,
                ),
            )
            .all()
        )
        return {ms.model_id: ms.score for ms in scores_query}

    def _get_attributes_for_products(
        self, product_ids: list[int]
    ) -> dict[int, dict[str, str]]:
        """Получить все атрибуты для списка продуктов одним запросом.

        Args:
            product_ids: Список ID продуктов.

        Returns:
            Словарь product_id -> {attribute_name: raw_value}.
        """
        if not product_ids:
            return {}
        attrs_query = (
            self.db.query(AttributeValue)
            .filter(AttributeValue.product_id.in_(product_ids))
            .all()
        )
        attrs_by_product = {}
        for av in attrs_query:
            if av.attribute is not None:
                if av.product_id not in attrs_by_product:
                    attrs_by_product[av.product_id] = {}
                attrs_by_product[av.product_id][av.attribute.name] = av.raw_value
        return attrs_by_product

    def _get_models_by_ids(self, model_ids: list[int]) -> dict[int, Model]:
        """Получить модели по их ID одним запросом.

        Args:
            model_ids: Список ID моделей.

        Returns:
            Словарь model_id -> Model.
        """
        if not model_ids:
            return {}
        models = self.db.query(Model).filter(Model.id.in_(model_ids)).all()
        return {m.id: m for m in models}

    # Группы типов по способу конструирования компонента
    _MODEL_BASED_TYPES = {
        ComponentType.CPU,
        ComponentType.GPU,
        ComponentType.RAM,
        ComponentType.PSU,
        ComponentType.STORAGE,
    }
    _PRODUCT_BASED_TYPES = {
        ComponentType.MOTHERBOARD,
        ComponentType.CASE,
        ComponentType.COOLER,
    }

    def get_components(self, type_name: ComponentType) -> list:
        """Получить все компоненты заданного типа через единый реестр.

        Объединяет логику всех get_*_components в одном месте.
        Новые типы компонентов добавляются только в COMPONENT_REGISTRY —
        здесь править ничего не нужно.

        Args:
            type_name: Тип компонента (ComponentType).

        Returns:
            Список экземпляров компонентов соответствующего типа.
        """
        component_class = get_component_class(type_name)
        if component_class is None:
            return []

        if type_name in self._MODEL_BASED_TYPES:
            return self._get_model_based_components(type_name, component_class)
        if type_name in self._PRODUCT_BASED_TYPES:
            return self._get_product_based_components(type_name, component_class)
        return []

    def _get_model_based_components(
        self, type_name: ComponentType, component_class: type
    ) -> list:
        """Общая логика для компонентов, построен по model_id (CPU, GPU, RAM, PSU, STORAGE)."""
        models = self.get_models_by_type(type_name)
        if not models:
            return []
        model_ids = [int(m.id) for m in models]
        scores_by_model = self._get_latest_scores_for_models(model_ids)

        products = (
            self.db.query(Product)
            .filter(Product.model_id.in_(model_ids))
            .all()
        )
        product_by_model = {int(p.model_id): p for p in products}
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)

        components = []
        for model in models:
            score = scores_by_model.get(int(model.id))
            product = product_by_model.get(int(model.id))
            attrs = attrs_by_product.get(int(product.id), {}) if product else {}
            components.append(
                component_class(self.db, model.id, model.name, product=product, attrs=attrs)
            )
        return components

    def _get_product_based_components(
        self, type_name: ComponentType, component_class: type
    ) -> list:
        """Общая логика для компонентов, построенных по product_id (Motherboard, Case, Cooler)."""
        products = self.get_products_by_type(type_name)
        if not products:
            return []
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)
        model_ids = [p.model_id for p in products if p.model_id]
        models_by_id = self._get_models_by_ids(model_ids)

        components = []
        for prod in products:
            pid = int(prod.id) if prod.id is not None else -1
            attrs = attrs_by_product.get(pid, {})
            name = None
            if prod.model_id and prod.model_id in models_by_id:
                name = models_by_id[prod.model_id].name
            if not name:
                name = attrs.get(ATTR_MODEL, prod.name)
            components.append(
                component_class(
                    self.db,
                    prod.model_id,
                    name,
                    product_id=prod.id,
                    product=prod,
                    attrs=attrs,
                )
            )
        return components

    # --- Обёртки для обратной совместимости (делегируют get_components) ---
    # Deprecated: используйте get_components(ComponentType.X) вместо этих методов

    def get_cpu_components(self) -> list:
        warnings.warn(
            "get_cpu_components() is deprecated, use get_components(ComponentType.CPU) instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.get_components(ComponentType.CPU)

    def get_gpu_components(self) -> list:
        warnings.warn(
            "get_gpu_components() is deprecated, use get_components(ComponentType.GPU) instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.get_components(ComponentType.GPU)

    def get_mb_components(self) -> list:
        warnings.warn(
            "get_mb_components() is deprecated, use get_components(ComponentType.MOTHERBOARD) instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.get_components(ComponentType.MOTHERBOARD)

    def get_case_components(self) -> list:
        warnings.warn(
            "get_case_components() is deprecated, use get_components(ComponentType.CASE) instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.get_components(ComponentType.CASE)

    def get_ram_components(self) -> list:
        warnings.warn(
            "get_ram_components() is deprecated, use get_components(ComponentType.RAM) instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.get_components(ComponentType.RAM)

    def get_psu_components(self) -> list:
        warnings.warn(
            "get_psu_components() is deprecated, use get_components(ComponentType.PSU) instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.get_components(ComponentType.PSU)

    def get_storage_components(self) -> list:
        warnings.warn(
            "get_storage_components() is deprecated, use get_components(ComponentType.STORAGE) instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.get_components(ComponentType.STORAGE)

    def get_cooler_components(self) -> list:
        warnings.warn(
            "get_cooler_components() is deprecated, use get_components(ComponentType.COOLER) instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.get_components(ComponentType.COOLER)

    def get_product_component(self, product: Product):
        """Создать компонент соответствующего типа для продукта.

        Args:
            product: Объект продукта.

        Returns:
            Экземпляр компонента соответствующего типа или None, если тип не поддерживается.
        """
        type_id = product.type_id
        if not type_id:
            return None

        type_obj = self.db.query(ProductType).filter_by(id=type_id).first()
        if not type_obj:
            return None

        # Нормализовать имя типа из БД (строка) в ComponentType enum
        try:
            type_enum = ComponentType(type_obj.name)
        except ValueError:
            return None
        component_class = get_component_class(type_enum)
        if component_class is None:
            return None

        # Для типов с model_id - получаем модель напрямую
        if type_enum in self._MODEL_BASED_TYPES:
            if not product.model_id:
                return None
            model = self.db.query(Model).filter_by(id=product.model_id).first()
            if not model:
                return None
            score = get_last_score(self.db, model.id)
            if score is None:
                return None
            return component_class(self.db, model.id, model.name)

        # Для типов с product_id (атрибуты в AttributeValue)
        if type_enum in self._PRODUCT_BASED_TYPES:
            attrs = {
                av.attribute.name: av.raw_value
                for av in self.db.query(AttributeValue)
                .filter_by(product_id=product.id)
                .all()
                if av.attribute is not None
            }
            name = None
            if product.model_id:
                model = self.db.query(Model).filter_by(id=product.model_id).first()
                if model:
                    name = model.name
            if not name:
                name = attrs.get(ATTR_MODEL, product.name)
            return component_class(
                self.db,
                product.model_id,
                name,
                product_id=product.id,
                product=product,
                attrs=attrs,
            )

        return None

    def get_last_price(self, product_id: int):
        """Получить последнюю цену продукта.

        Args:
            product_id: ID продукта.

        Returns:
            Значение последней цены или None.
        """
        return get_last_price(self.db, product_id)

    def _has_recent_price(self, product_id: int) -> bool:
        """Проверить, есть ли у продукта цена, обновлённая не позднее COMPONENT_PRICE_MAX_AGE_DAYS дней назад.

        Args:
            product_id: ID продукта.

        Returns:
            True, если есть недавняя цена, иначе False.
        """
        cutoff_date = datetime.now() - timedelta(days=COMPONENT_PRICE_MAX_AGE_DAYS)
        latest_price = (
            self.db.query(PriceHistory)
            .filter(
                PriceHistory.product_id == product_id,
                PriceHistory.timestamp >= cutoff_date,
            )
            .order_by(PriceHistory.timestamp.desc())
            .first()
        )

        return latest_price is not None

    def _has_recent_prices(self, product_ids: list[int]) -> set[int]:
        """Получить множествe ID продуктов, у которых есть недавняя цена.

        Выполняет один SQL-запрос вместо N отдельных запросов.

        Args:
            product_ids: Список ID продуктов.

        Returns:
            Множество ID продуктов с недавней ценой.
        """
        if not product_ids:
            return set()
        cutoff_date = datetime.now() - timedelta(days=COMPONENT_PRICE_MAX_AGE_DAYS)
        recent = (
            self.db.query(PriceHistory.product_id)
            .filter(
                PriceHistory.product_id.in_(product_ids),
                PriceHistory.timestamp >= cutoff_date,
            )
            .distinct()
            .all()
        )
        return {pid for (pid,) in recent}

    def get_product_by_id(self, product_id: int):
        """Получить продукт по ID.

        Args:
            product_id: ID продукта.

        Returns:
            Объект Product или None, если продукт не найден.
        """
        return self.db.query(Product).filter_by(id=product_id).first()

    def get_all_components_with_products(
        self,
        component_type: ComponentType,
        limit: int | None = None,
        offset: int | None = None,
    ):
        """Получить список кортежей (product, component) для типа компонента.

        Для типов с model_id (CPU, GPU, RAM, PSU, STORAGE) используются модели.
        Для типов с product_id (MOTHERBOARD, CASE, COOLER) используются продукты.

        Выполняет пакетные SQL-запросы с joins, подзапросами и предзагрузкой,
        чтобы минимизировать число проходов по продуктам.

        Args:
            component_type: Тип компонента (ComponentType).
            limit: Максимальное количество результатов (для SQL-пагинации).
            offset: Смещение для пагинации.

        Returns:
            Кортеж (список кортежей (Product, компонент), total количество).
        """
        # Нормализовать вход: принимаем как ComponentType enum, так и строку
        if isinstance(component_type, str):
            try:
                component_type = ComponentType(component_type)
            except ValueError:
                return [], 0

        component_class = get_component_class(component_type)
        if component_class is None:
            return [], 0

        cutoff_date = datetime.now() - timedelta(days=COMPONENT_PRICE_MAX_AGE_DAYS)

        # Подзапрос: продукты с недавней ценой (scalar_subquery для SA)
        recent_price_subq = (
            select(PriceHistory.product_id)
            .where(PriceHistory.timestamp >= cutoff_date)
            .distinct()
            .scalar_subquery()
        )

        # Для типов с model_id (CPU, GPU, RAM, PSU, STORAGE) - используем модели
        if component_type in self._MODEL_BASED_TYPES:
            # Запрос 1: модели с типом (объединён get_type_id + get_models_by_type через join)
            models = (
                self.db.query(Model)
                .join(ProductType, Model.type_id == ProductType.id)
                .filter(ProductType.name == component_type.value)
                .order_by(Model.name)
                .all()
            )
            if not models:
                return [], 0

            model_ids = [int(m.id) for m in models]

            # Запрос 2: продукты для этих моделей с недавней ценой и активные
            products_query = (
                self.db.query(Product)
                .filter(Product.model_id.in_(model_ids))
                .filter(Product.is_active.is_(True))
                .filter(Product.id.in_(recent_price_subq))
                .order_by(Product.name)
            )

            total = products_query.count()

            if limit is not None:
                products = products_query.offset(offset or 0).limit(limit).all()
            else:
                products = products_query.all()

            product_by_model = {int(p.model_id): p for p in products}

            if not product_by_model:
                return [], 0

            product_ids = [p.id for p in products]

            # Запрос 3: атрибуты продуктов
            attrs_query = (
                self.db.query(AttributeValue)
                .filter(AttributeValue.product_id.in_(product_ids))
                .all()
            )
            attrs_by_product = {}
            for av in attrs_query:
                if av.attribute is not None:
                    attrs_by_product.setdefault(int(av.product_id), {})[
                        av.attribute.name
                    ] = av.raw_value

            # Запрос 4: последние скоры для моделей
            scores_by_model = self._get_latest_scores_for_models(model_ids)

            # Создать компоненты с предзагруженными атрибутами
            result = []
            for model in models:
                product = product_by_model.get(int(model.id))
                if not product:
                    continue

                attrs = attrs_by_product.get(int(product.id), {})
                comp = component_class(
                    self.db, model.id, model.name, product=product, attrs=attrs
                )
                result.append((product, comp))

            return result, total

        # Для типов с product_id (MOTHERBOARD, CASE, COOLER) - используем продукты
        # Запрос 1: продукты с типом (объединён get_type_id + get_products_by_type через join)
        products_query = (
            self.db.query(Product)
            .join(ProductType, Product.type_id == ProductType.id)
            .filter(ProductType.name == component_type.value)
            .filter(Product.is_active.is_(True))
            .filter(Product.id.in_(recent_price_subq))
            .order_by(Product.name)
        )

        total = products_query.count()

        if limit is not None:
            products = products_query.offset(offset or 0).limit(limit).all()
        else:
            products = products_query.all()

        if not products:
            return [], 0

        product_ids = [p.id for p in products]

        # Запрос 2: атрибуты продуктов
        attrs_query = (
            self.db.query(AttributeValue)
            .filter(AttributeValue.product_id.in_(product_ids))
            .all()
        )
        attrs_by_product = {}
        for av in attrs_query:
            if av.attribute is not None:
                attrs_by_product.setdefault(int(av.product_id), {})[
                    av.attribute.name
                ] = av.raw_value

        # Запрос 3: модели для продуктов, у которых есть model_id
        model_ids = [p.model_id for p in products if p.model_id]
        models = {}
        if model_ids:
            model_objs = self.db.query(Model).filter(Model.id.in_(model_ids)).all()
            models = {m.id: m for m in model_objs}

        result = []
        for product in products:
            attrs = attrs_by_product.get(int(product.id), {})
            model = models.get(product.model_id) if product.model_id else None
            name = model.name if model else attrs.get(ATTR_MODEL, product.name)
            comp = component_class(
                self.db,
                product.model_id,
                name,
                product_id=product.id,
                product=product,
                attrs=attrs,
            )
            result.append((product, comp))

        return result, total
