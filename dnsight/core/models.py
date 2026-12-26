from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class ProductType(Base):
    """Тип продукта (CPU, GPU, Motherboard, RAM, Case, Cooler, PSU, Storage)."""

    __tablename__ = "product_types"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(200))

    products = relationship("Product", back_populates="product_type")
    attributes = relationship("Attribute", back_populates="product_type")
    models = relationship("Model", back_populates="product_type")


class Model(Base):
    """Модель компонента (например, «Ryzen 5 5600», «RTX 3060»)."""

    __tablename__ = "models"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    type_id = Column(Integer, ForeignKey("product_types.id"), nullable=False)

    __table_args__ = (
        UniqueConstraint("name", "type_id", name="uq_model_name_type_id"),
    )

    product_type = relationship("ProductType", back_populates="models")
    scores = relationship(
        "ModelScore", back_populates="model", cascade="all, delete-orphan"
    )
    products = relationship("Product", back_populates="model")


class ModelScore(Base):
    """Балл производительности модели (из PassMark или расчётный)."""

    __tablename__ = "model_scores"
    id = Column(Integer, primary_key=True)
    model_id = Column(Integer, ForeignKey("models.id"), nullable=False)
    score = Column(Float, nullable=False)
    source = Column(String(50), default="passmark")
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        index=True,
    )

    model = relationship("Model", back_populates="scores")


class Product(Base):
    """Конкретный товар с ценой и характеристиками."""

    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    type_id = Column(Integer, ForeignKey("product_types.id"), nullable=False)
    model_id = Column(Integer, ForeignKey("models.id"), nullable=True, index=True)
    name = Column(String(200), nullable=False)
    url = Column(String(500), unique=True)  # dns_url
    image_url = Column(String(500), nullable=True)  # ссылка на изображение товара
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )
    is_active = Column(Boolean, default=True, index=True)
    last_seen_at = Column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )

    product_type = relationship("ProductType", back_populates="products")
    model = relationship("Model", back_populates="products")
    attribute_values = relationship(
        "AttributeValue", back_populates="product", cascade="all, delete-orphan"
    )
    price_history = relationship(
        "PriceHistory", back_populates="product", cascade="all, delete-orphan"
    )
    benefit_history = relationship(
        "BenefitHistory", back_populates="product", cascade="all, delete-orphan"
    )


class Attribute(Base):
    """Название характеристики продукта (например, «Сокет», «TDP»)."""

    __tablename__ = "attributes"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    type_id = Column(Integer, ForeignKey("product_types.id"), nullable=True)

    product_type = relationship("ProductType", back_populates="attributes")
    attribute_values = relationship(
        "AttributeValue", back_populates="attribute", cascade="all, delete-orphan"
    )


class AttributeValue(Base):
    """Значение характеристики для конкретного продукта."""

    __tablename__ = "attribute_values"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    attribute_id = Column(Integer, ForeignKey("attributes.id"), nullable=False)
    raw_value = Column(String(500), nullable=False)
    updated_at = Column(
        DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )

    product = relationship("Product", back_populates="attribute_values")
    attribute = relationship("Attribute", back_populates="attribute_values")


class PriceHistory(Base):
    """История цен продукта во времени."""

    __tablename__ = "price_history"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    price = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC), index=True)

    product = relationship("Product", back_populates="price_history")


class BenefitHistory(Base):
    """История расчёта Benefit продукта во времени."""

    __tablename__ = "benefit_history"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    benefit = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC), index=True)

    product = relationship("Product", back_populates="benefit_history")


class Setting(Base):
    """Настройка приложения (ключ-значение)."""

    __tablename__ = "settings"
    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=False)
    description = Column(String(255), nullable=True)


class SavedBuild(Base):
    """Сохранённая пользователем сборка ПК."""

    __tablename__ = "saved_builds"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    total_price = Column(Float, nullable=False, default=0)
    total_benefit = Column(Float, nullable=False, default=0)
    total_tdp = Column(Integer, nullable=False, default=0)
    recommended_psu_power = Column(Integer, nullable=False, default=0)
    components_json = Column(Text, nullable=False)  # JSON с компонентами сборки
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, onupdate=lambda: datetime.now(UTC))


class ChangeLog(Base):
    """Аудит-лог изменений в БД (кто/когда/что изменил)."""

    __tablename__ = "change_log"
    id = Column(Integer, primary_key=True, index=True)
    table_name = Column(String(50), nullable=False, index=True)
    record_id = Column(Integer, nullable=False, index=True)
    action = Column(String(10), nullable=False, index=True)  # INSERT, UPDATE, DELETE
    old_values = Column(Text, nullable=True)  # JSON со старыми значениями
    new_values = Column(Text, nullable=True)  # JSON с новыми значениями
    changed_at = Column(DateTime, default=lambda: datetime.now(UTC), index=True)
    changed_by = Column(String(100), nullable=True)  # кем изменено (для будущей системы пользователей)


class AssistantState(Base):
    """Состояние ассистента подбора ПК для сессии пользователя.

    Хранится в dedicated таблице, чтобы не теряться при перезапуске сервера
    и не использовать Setting таблицу (key-value) для структурированных данных.
    """

    __tablename__ = "assistant_states"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, nullable=False, unique=True, index=True)
    current_step = Column(String(50), nullable=True)
    selected_components = Column(Text, nullable=False)  # JSON: {component_type: product_id}
    total_price = Column(Float, nullable=False, default=0)
    total_tdp = Column(Integer, nullable=False, default=0)
    combined_scores = Column(Text, nullable=True)  # JSON: {product_id: score}
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))
