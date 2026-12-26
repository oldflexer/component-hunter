# component_service.py
from datetime import datetime, timedelta

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from dashboard.utils import (
    get_last_price,
    get_last_score,
)
from dnsight.components.case import CaseComponent
from dnsight.components.cooler import CoolerComponent
from dnsight.components.cpu import CPUComponent
from dnsight.components.gpu import GPUComponent
from dnsight.components.motherboard import MotherboardComponent
from dnsight.components.psu import PSUComponent
from dnsight.components.ram import RAMComponent
from dnsight.components.storage import StorageComponent
from dnsight.config.attributes import ATTR_MODEL
from dnsight.config.settings import COMPONENT_PRICE_MAX_AGE_DAYS, ComponentType
from dnsight.core.models import (
    AttributeValue,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)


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

    def get_cpu_components(self) -> list[CPUComponent]:
        """Получить все компоненты процессоров с доступными скорами.

        Returns:
            Список объектов CPUComponent.
        """
        models = self.get_models_by_type(ComponentType.CPU)
        if not models:
            return []
        model_ids = [m.id for m in models]
        scores_by_model = self._get_latest_scores_for_models(model_ids)

        # Предзагружаем продукты и атрибуты одним запросом каждый
        products = (
            self.db.query(Product).filter(Product.model_id.in_(model_ids)).all()
        )
        product_by_model = {p.model_id: p for p in products}
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)

        components = []
        for model in models:
            score = scores_by_model.get(model.id)
            if score is None:
                continue
            product = product_by_model.get(model.id)
            attrs = attrs_by_product.get(product.id, {}) if product else {}
            components.append(
                CPUComponent(self.db, model.id, model.name, product=product, attrs=attrs)
            )
        return components

    def get_gpu_components(self) -> list[GPUComponent]:
        """Получить все компоненты видеокарт с доступными скорами.

        Returns:
            Список объектов GPUComponent.
        """
        models = self.get_models_by_type(ComponentType.GPU)
        if not models:
            return []
        model_ids = [m.id for m in models]
        scores_by_model = self._get_latest_scores_for_models(model_ids)

        products = (
            self.db.query(Product).filter(Product.model_id.in_(model_ids)).all()
        )
        product_by_model = {p.model_id: p for p in products}
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)

        components = []
        for model in models:
            score = scores_by_model.get(model.id)
            if score is None:
                continue
            product = product_by_model.get(model.id)
            attrs = attrs_by_product.get(product.id, {}) if product else {}
            components.append(
                GPUComponent(self.db, model.id, model.name, product=product, attrs=attrs)
            )
        return components

    def get_mb_components(self) -> list[MotherboardComponent]:
        """Получить все компоненты материнских плат с доступными скорами.

        Returns:
            Список объектов MotherboardComponent.
        """
        products = self.get_products_by_type(ComponentType.MOTHERBOARD)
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
                MotherboardComponent(
                    self.db,
                    prod.model_id,
                    name,
                    product_id=prod.id,
                    product=prod,
                    attrs=attrs,
                )
            )
        return components

    def get_case_components(self) -> list[CaseComponent]:
        """Получить все компоненты корпусов с доступными скорами.

        Returns:
            Список объектов CaseComponent.
        """
        products = self.get_products_by_type(ComponentType.CASE)
        if not products:
            return []
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)
        model_ids = [p.model_id for p in products if p.model_id]
        models_by_id = self._get_models_by_ids(model_ids)
        scores_by_model = self._get_latest_scores_for_models(model_ids)
        components = []
        for prod in products:
            score = scores_by_model.get(prod.model_id) if prod.model_id else None
            if score is not None:
                pid = int(prod.id) if prod.id is not None else -1
                attrs = attrs_by_product.get(pid, {})
                name = None
                if prod.model_id and prod.model_id in models_by_id:
                    name = models_by_id[prod.model_id].name
                if not name:
                    name = attrs.get(ATTR_MODEL, prod.name)
                components.append(
                    CaseComponent(
                        self.db,
                        prod.model_id,
                        name,
                        product_id=prod.id,
                        product=prod,
                        attrs=attrs,
                    )
                )
        return components

    def get_ram_components(self) -> list[RAMComponent]:
        """Получить все компоненты оперативной памяти с доступными скорами.

        Returns:
            Список объектов RAMComponent.
        """
        models = self.get_models_by_type(ComponentType.RAM)
        if not models:
            return []
        model_ids = [m.id for m in models]
        scores_by_model = self._get_latest_scores_for_models(model_ids)

        products = (
            self.db.query(Product).filter(Product.model_id.in_(model_ids)).all()
        )
        product_by_model = {p.model_id: p for p in products}
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)

        components = []
        for model in models:
            score = scores_by_model.get(model.id)
            if score is None:
                continue
            product = product_by_model.get(model.id)
            attrs = attrs_by_product.get(product.id, {}) if product else {}
            components.append(
                RAMComponent(self.db, model.id, model.name, product=product, attrs=attrs)
            )
        return components

    def get_psu_components(self) -> list[PSUComponent]:
        """Получить все компоненты блоков питания с доступными скорами.

        Returns:
            Список объектов PSUComponent.
        """
        models = self.get_models_by_type(ComponentType.PSU)
        if not models:
            return []
        model_ids = [m.id for m in models]
        scores_by_model = self._get_latest_scores_for_models(model_ids)

        products = (
            self.db.query(Product).filter(Product.model_id.in_(model_ids)).all()
        )
        product_by_model = {p.model_id: p for p in products}
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)

        components = []
        for model in models:
            score = scores_by_model.get(model.id)
            if score is None:
                continue
            product = product_by_model.get(model.id)
            attrs = attrs_by_product.get(product.id, {}) if product else {}
            components.append(
                PSUComponent(self.db, model.id, model.name, product=product, attrs=attrs)
            )
        return components

    def get_storage_components(self) -> list[StorageComponent]:
        """Получить все компоненты накопителей с доступными скорами.

        Returns:
            Список объектов StorageComponent.
        """
        models = self.get_models_by_type(ComponentType.STORAGE)
        if not models:
            return []
        model_ids = [m.id for m in models]
        scores_by_model = self._get_latest_scores_for_models(model_ids)

        products = (
            self.db.query(Product).filter(Product.model_id.in_(model_ids)).all()
        )
        product_by_model = {p.model_id: p for p in products}
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)

        components = []
        for model in models:
            score = scores_by_model.get(model.id)
            if score is None:
                continue
            product = product_by_model.get(model.id)
            attrs = attrs_by_product.get(product.id, {}) if product else {}
            components.append(
                StorageComponent(self.db, model.id, model.name, product=product, attrs=attrs)
            )
        return components

    def get_cooler_components(self) -> list[CoolerComponent]:
        """Получить все компоненты кулеров с доступными скорами.

        Returns:
            Список объектов CoolerComponent.
        """
        products = self.get_products_by_type(ComponentType.COOLER)
        if not products:
            return []
        product_ids = [p.id for p in products]
        attrs_by_product = self._get_attributes_for_products(product_ids)
        model_ids = [p.model_id for p in products if p.model_id]
        models_by_id = self._get_models_by_ids(model_ids)
        scores_by_model = self._get_latest_scores_for_models(model_ids)
        components = []
        for prod in products:
            score = scores_by_model.get(prod.model_id) if prod.model_id else None
            if score is not None:
                pid = int(prod.id) if prod.id is not None else -1
                attrs = attrs_by_product.get(pid, {})
                name = None
                if prod.model_id and prod.model_id in models_by_id:
                    name = models_by_id[prod.model_id].name
                if not name:
                    name = attrs.get(ATTR_MODEL, prod.name)
                components.append(
                    CoolerComponent(
                        self.db,
                        prod.model_id,
                        name,
                        product_id=prod.id,
                        product=prod,
                        attrs=attrs,
                    )
                )
        return components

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

        type_name = type_obj.name

        # Для типов с model_id - получаем модель напрямую
        if type_name in [
            ComponentType.CPU,
            ComponentType.GPU,
            ComponentType.RAM,
            ComponentType.PSU,
            ComponentType.STORAGE,
        ]:
            if not product.model_id:
                return None
            model = self.db.query(Model).filter_by(id=product.model_id).first()
            if not model:
                return None
            score = get_last_score(self.db, model.id)
            if score is None:
                return None

            if type_name == ComponentType.CPU:
                return CPUComponent(self.db, model.id, model.name)
            elif type_name == ComponentType.GPU:
                return GPUComponent(self.db, model.id, model.name)
            elif type_name == ComponentType.RAM:
                return RAMComponent(self.db, model.id, model.name)
            elif type_name == ComponentType.PSU:
                return PSUComponent(self.db, model.id, model.name)
            elif type_name == ComponentType.STORAGE:
                return StorageComponent(self.db, model.id, model.name)

        # Для типов с product_id (атрибуты в AttributeValue)
        elif type_name in [
            ComponentType.MOTHERBOARD,
            ComponentType.CASE,
            ComponentType.COOLER,
        ]:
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

            if type_name == ComponentType.MOTHERBOARD:
                return MotherboardComponent(
                    self.db,
                    product.model_id,
                    name,
                    product_id=product.id,
                    product=product,
                    attrs=attrs,
                )
            elif type_name == ComponentType.CASE:
                return CaseComponent(
                    self.db,
                    product.model_id,
                    name,
                    product_id=product.id,
                    product=product,
                    attrs=attrs,
                )
            elif type_name == ComponentType.COOLER:
                return CoolerComponent(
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

    def get_all_components_with_products(self, component_type: ComponentType):
        """Получить список кортежей (product, component) для типа компонента.

        Для типов с model_id (CPU, GPU, RAM, PSU, STORAGE) используются модели.
        Для типов с product_id (MOTHERBOARD, CASE, COOLER) используются продукты.

        Args:
            component_type: Тип компонента (ComponentType).

        Returns:
            Список кортежей (Product, компонент).
        """
        # Для типов с model_id (CPU, GPU, RAM, PSU, STORAGE) - используем модели
        if component_type in [
            ComponentType.CPU,
            ComponentType.GPU,
            ComponentType.RAM,
            ComponentType.PSU,
            ComponentType.STORAGE,
        ]:
            models = self.get_models_by_type(component_type)
            if not models:
                return []

            model_ids = [m.id for m in models]

            # Получить все продукты для этих моделей одним запросом
            products = (
                self.db.query(Product).filter(Product.model_id.in_(model_ids)).all()
            )
            product_by_model = {p.model_id: p for p in products}

            # Получить все атрибуты для этих продуктов одним запросом
            product_ids = [p.id for p in products]
            if not product_ids:
                return []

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

            # Получить все скоры для моделей одним запросом (используем оптимизированный метод)
            scores_by_model = self._get_latest_scores_for_models(model_ids)

            # Получить продукты с недавней ценой одним запросом
            recent_product_ids = self._has_recent_prices(product_ids)

            # Создать компоненты с предзагруженными атрибутами
            result = []
            for model in models:
                product = product_by_model.get(model.id)
                if not product:
                    continue

                score_obj = scores_by_model.get(model.id)
                if not score_obj:
                    continue

                # Проверить, есть ли у продукта недавняя цена (из пакетного результата)
                if product.id not in recent_product_ids:
                    continue

                # Проверить, что продукт активен
                if not product.is_active:
                    continue

                attrs = attrs_by_product.get(product.id, {})

                if component_type == ComponentType.CPU:
                    comp = CPUComponent(
                        self.db, model.id, model.name, product=product, attrs=attrs
                    )
                    result.append((product, comp))
                elif component_type == ComponentType.GPU:
                    comp = GPUComponent(
                        self.db, model.id, model.name, product=product, attrs=attrs
                    )
                    result.append((product, comp))
                elif component_type == ComponentType.RAM:
                    comp = RAMComponent(
                        self.db, model.id, model.name, product=product, attrs=attrs
                    )
                    result.append((product, comp))
                elif component_type == ComponentType.PSU:
                    comp = PSUComponent(
                        self.db, model.id, model.name, product=product, attrs=attrs
                    )
                    result.append((product, comp))
                elif component_type == ComponentType.STORAGE:
                    comp = StorageComponent(
                        self.db, model.id, model.name, product=product, attrs=attrs
                    )
                    result.append((product, comp))

            return result

        # Для типов с product_id (MOTHERBOARD, CASE, COOLER) - используем продукты
        elif component_type in [
            ComponentType.MOTHERBOARD,
            ComponentType.CASE,
            ComponentType.COOLER,
        ]:
            products = self.get_products_by_type(component_type)
            if not products:
                return []

            product_ids = [p.id for p in products]

            # Получить все атрибуты для этих продуктов одним запросом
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

            # Получить модели для продуктов, у которых есть model_id
            model_ids = [p.model_id for p in products if p.model_id]
            models = {}
            if model_ids:
                model_objs = self.db.query(Model).filter(Model.id.in_(model_ids)).all()
                models = {m.id: m for m in model_objs}

            # Получить продукты с недавней ценой одним запросом
            recent_product_ids = self._has_recent_prices(product_ids)

            result = []
            for product in products:
                # Проверить, есть ли у продукта недавняя цена (из пакетного результата)
                if product.id not in recent_product_ids:
                    continue

                # Проверить, что продукт активен
                if not product.is_active:
                    continue

                attrs = attrs_by_product.get(product.id, {})
                model = models.get(product.model_id) if product.model_id else None
                name = model.name if model else attrs.get(ATTR_MODEL, product.name)

                if component_type == ComponentType.MOTHERBOARD:
                    comp = MotherboardComponent(
                        self.db,
                        product.model_id,
                        name,
                        product_id=product.id,
                        product=product,
                        attrs=attrs,
                    )
                    result.append((product, comp))
                elif component_type == ComponentType.CASE:
                    comp = CaseComponent(
                        self.db,
                        product.model_id,
                        name,
                        product_id=product.id,
                        product=product,
                        attrs=attrs,
                    )
                    result.append((product, comp))
                elif component_type == ComponentType.COOLER:
                    comp = CoolerComponent(
                        self.db,
                        product.model_id,
                        name,
                        product_id=product.id,
                        product=product,
                        attrs=attrs,
                    )
                    result.append((product, comp))

            return result

        return []
