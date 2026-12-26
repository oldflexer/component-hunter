"""API для управления статусом товаров."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal
from dnsight.core.models import Product

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[dict[str, Any]])
def get_product_statuses(db: Session = Depends(get_db)):
    """Получить статус всех товаров."""
    products = db.query(Product).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "is_active": p.is_active,
        }
        for p in products
    ]


@router.post("/{product_id}/status")
def update_product_status(
    product_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
):
    """Обновить статус товара."""
    product = db.query(Product).filter_by(id=product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    product.is_active = is_active
    db.commit()
    return {"id": product.id, "is_active": product.is_active}
