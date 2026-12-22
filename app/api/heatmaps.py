"""API для тепловых карт совместимости компонентов."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal
from dnsight.core.models import Product, ProductType
from dnsight.services.compatibility import CompatibilityService
from dnsight.services.component_service import ComponentService
from dnsight.components.base import BaseComponent

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _check_pair_compat(comp_a: BaseComponent, comp_b: BaseComponent, cs: CompatibilityService):
    """Проверить совместимость пары компонентов."""
    try:
        violations = cs.check_pair(comp_a, comp_b)
        return {
            "compatible": len([v for v in violations if v.severity.value == "critical"]) == 0,
            "violations": [
                {
                    "rule_id": v.rule_id,
                    "severity": v.severity.value,
                    "message": v.message,
                    "suggestion": v.suggestion,
                }
                for v in violations
            ],
        }
    except Exception:
        return {"compatible": None, "violations": []}


@router.get("/{component_type}", response_model=list[dict[str, Any]])
def get_heatmap(
    component_type: str,
    db: Session = Depends(get_db),
):
    """Получить тепловую карту совместимости для типа компонента."""
    try:
        from dnsight.config.settings import ComponentType

        ctype = ComponentType(component_type)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Unknown component type: {component_type}")

    service = ComponentService(db)
    compatibility_service = CompatibilityService(db)

    # Получаем все продукты данного типа
    result = service.get_all_components_with_products(ctype)
    if not result:
        return []
    components_list, _ = result

    # Строим тепловую карту совместимости с другими типами
    heatmap = []
    for product, component in components_list:
        row = {
            "product_id": product.id,
            "product_name": product.name,
            "component_name": component.name,
            "compatibility": {},
        }

        # Проверяем совместимость с другими типами компонентов
        for other_type in ["CPU", "GPU", "Motherboard", "RAM", "PSU", "Storage", "Case", "Cooler"]:
            if other_type == component_type:
                continue
            try:
                other_ctype = ComponentType(other_type)
                other_result = service.get_all_components_with_products(other_ctype)
                if other_result:
                    other_product, other_component = other_result[0]
                    row["compatibility"][other_type] = _check_pair_compat(
                        component, other_component, compatibility_service
                    )
                else:
                    row["compatibility"][other_type] = {
                        "compatible": None,
                        "violations": [],
                    }
            except Exception:
                row["compatibility"][other_type] = {
                    "compatible": None,
                    "violations": [],
                }

        heatmap.append(row)

    return heatmap


@router.get("/matrix", response_model=dict[str, Any])
def get_heatmap_matrix(db: Session = Depends(get_db)):
    """Получить общую матрицу совместимости всех типов компонентов."""
    types = ["CPU", "GPU", "Motherboard", "RAM", "PSU", "Storage", "Case", "Cooler"]
    matrix = {}

    for t in types:
        matrix[t] = {}
        for other_t in types:
            if t == other_t:
                matrix[t][other_t] = {"compatible": None, "note": "same type"}
            else:
                matrix[t][other_t] = {"compatible": None, "note": "cross-type compatibility"}

    return matrix
