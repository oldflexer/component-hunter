"""API для запросов к данным компонентов."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal
from dnsight.core.models import AttributeValue, Model, Product, ProductType
from dnsight.core.metrics import get_last_benefit, get_last_price, get_last_score
from dnsight.config.attributes import ATTR_MODEL

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[dict[str, str]])
def list_component_types(db: Session = Depends(get_db)):
    """Получить список всех типов компонентов."""
    types = db.query(ProductType).order_by(ProductType.name).all()
    return [{"name": t.name} for t in types]


@router.get("/{component_type}", response_model=list[dict[str, Any]])
def get_component_data(
    component_type: str,
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """Получить данные компонентов заданного типа (аналог страницы 'Запросы')."""
    type_obj = db.query(ProductType).filter_by(name=component_type).first()
    if not type_obj:
        raise HTTPException(status_code=404, detail=f"Component type {component_type} not found")

    products = db.query(Product).filter_by(type_id=type_obj.id).all()
    if not products:
        return []

    product_ids = [p.id for p in products]

    # Пакетная загрузка атрибутов
    attrs = db.query(AttributeValue).filter(AttributeValue.product_id.in_(product_ids)).all()
    attr_dict_by_product: dict[int, dict[str, str]] = {}
    for av in attrs:
        attr_dict_by_product.setdefault(av.product_id, {})[av.attribute.name] = av.raw_value

    # Пакетная загрузка моделей
    model_ids = list({p.model_id for p in products if p.model_id})
    models = db.query(Model).filter(Model.id.in_(model_ids)).all() if model_ids else []
    model_dict = {m.id: m.name for m in models}

    data = []
    for prod in products:
        model_name = None
        if prod.model_id:
            model_name = model_dict.get(prod.model_id)
        if not model_name:
            model_name = attr_dict_by_product.get(prod.id, {}).get(ATTR_MODEL, "")
        if not model_name:
            model_name = prod.name

        score = get_last_score(db, prod.model_id) if prod.model_id else 0
        price = get_last_price(db, prod.id)
        if price is None:
            continue
        benefit = get_last_benefit(db, prod.id) or 0.0
        data.append(
            {
                "product_name": prod.name,
                "model_name": model_name,
                "score": score,
                "price": price,
                "benefit": benefit,
            }
        )
    return data