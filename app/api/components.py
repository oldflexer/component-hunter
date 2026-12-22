"""API для работы с компонентами ПК."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from dnsight.config.settings import ComponentType
from dnsight.core.database import SessionLocal
from dnsight.core.models import ProductType
from dnsight.services.component_service import ComponentService
from dnsight.core.metrics import get_last_price
from dnsight.core.schemas import ComponentItem, ComponentListResponse

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/")
def list_component_types(db: Session = Depends(get_db)):
    """Получить список всех типов компонентов."""
    types = db.query(ProductType).order_by(ProductType.name).all()
    return [{"name": t.name, "id": t.id} for t in types]


@router.get("/{component_type}", response_model=ComponentListResponse)
def get_components(
    component_type: str,
    db: Session = Depends(get_db),
    limit: int | None = Query(None, ge=0, le=1000),
    offset: int | None = Query(None, ge=0),
) -> dict[str, Any]:
    """Получить все компоненты заданного типа с продуктами и атрибутами."""
    try:
        ctype = ComponentType(component_type)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Unknown component type: {component_type}")

    # Проверка наличия типа в таблице product_types
    pt = db.query(ProductType).filter_by(name=ctype.value).first()
    if not pt:
        raise HTTPException(status_code=404, detail=f"Component type '{component_type}' not found in database")

    service = ComponentService(db)
    items, total = service.get_all_components_with_products(ctype, limit=limit, offset=offset)

    if not items:
        return {"type": component_type, "components": [], "total": total}

    components = []
    for product, component in items:
        price = get_last_price(db, product.id)
        components.append(
            {
                "product_id": product.id,
                "product_name": product.name,
                "product_price": price,
                "product_url": product.url,
                "image_url": product.image_url,
                "is_active": product.is_active,
                "component_name": component.name,
                "score": component.get_score(),
                "benefit": component.get_benefit(),
                "socket": component.get_socket() if hasattr(component, "get_socket") else "",
                "pcie_version": component.get_pcie_version() if hasattr(component, "get_pcie_version") else 0.0,
                "attrs": component._attrs if hasattr(component, "_attrs") else {},
            }
        )
    return {"type": component_type, "components": components, "total": total}


@router.get("/{component_type}/{product_id}", response_model=ComponentItem)
def get_component_detail(
    component_type: str,
    product_id: int,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Получить детальную информацию о конкретном компоненте."""
    try:
        ctype = ComponentType(component_type)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Unknown component type: {component_type}")

    service = ComponentService(db)
    product = service.get_product_by_id(product_id)
    if not product or product.type_id != service.get_type_id(ctype):
        raise HTTPException(status_code=404, detail="Product not found")

    component = service.get_product_component(product)
    if not component:
        raise HTTPException(status_code=404, detail="Component not found")

    price = get_last_price(db, product.id)

    return {
        "product_id": product.id,
        "product_name": product.name,
        "product_price": price,
        "product_url": product.url,
        "image_url": product.image_url,
        "is_active": product.is_active,
        "component_name": component.name,
        "score": component.get_score(),
        "benefit": component.get_benefit(),
        "socket": component.get_socket() if hasattr(component, "get_socket") else "",
        "pcie_version": component.get_pcie_version() if hasattr(component, "get_pcie_version") else 0.0,
        "attrs": component._attrs if hasattr(component, "_attrs") else {},
    }