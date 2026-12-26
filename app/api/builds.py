"""API для работы со сборками ПК."""

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal, log_change
from dnsight.core.models import SavedBuild
from dnsight.core.schemas import BuildCreate, SavedBuildResponse, BuildExport
from dnsight.services.component_service import ComponentService

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[SavedBuildResponse])
def list_builds(db: Session = Depends(get_db)):
    """Получить список всех сохраненных сборок."""
    builds = db.query(SavedBuild).order_by(SavedBuild.created_at.desc()).all()
    return [
        {
            "id": b.id,
            "name": b.name,
            "total_price": b.total_price,
            "total_benefit": b.total_benefit,
            "total_tdp": b.total_tdp,
            "recommended_psu_power": b.recommended_psu_power,
            "created_at": str(b.created_at) if b.created_at else None,
        }
        for b in builds
    ]


@router.post("/")
def create_build(
    build: BuildCreate,
    db: Session = Depends(get_db),
):
    """Создать новую сохраненную сборку."""
    existing = db.query(SavedBuild).filter_by(name=build.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Build with this name already exists")

    new_build = SavedBuild(
        name=build.name,
        total_price=build.total_price,
        total_benefit=build.total_benefit,
        total_tdp=build.total_tdp,
        recommended_psu_power=build.recommended_psu_power,
        components_json=json.dumps(build.components_json, ensure_ascii=False),
    )
    db.add(new_build)
    db.flush()
    log_change(
        db,
        table_name="saved_builds",
        record_id=new_build.id,
        action="INSERT",
        new_values={
            "name": build.name,
            "total_price": build.total_price,
            "total_benefit": build.total_benefit,
            "total_tdp": build.total_tdp,
            "recommended_psu_power": build.recommended_psu_power,
        },
    )
    db.commit()
    return {"id": new_build.id, "name": new_build.name, "message": "Build created"}


@router.get("/{build_id}", response_model=SavedBuildResponse)
def get_build(build_id: int, db: Session = Depends(get_db)):
    """Получить детали сборки по ID."""
    build = db.query(SavedBuild).filter_by(id=build_id).first()
    if not build:
        raise HTTPException(status_code=404, detail="Build not found")
    components = json.loads(build.components_json) if build.components_json else {}
    return {
        "id": build.id,
        "name": build.name,
        "total_price": build.total_price,
        "total_benefit": build.total_benefit,
        "total_tdp": build.total_tdp,
        "recommended_psu_power": build.recommended_psu_power,
        "created_at": str(build.created_at) if build.created_at else None,
        "components": components,
    }


@router.delete("/{build_id}")
def delete_build(build_id: int, db: Session = Depends(get_db)):
    """Удалить сохраненную сборку."""
    build = db.query(SavedBuild).filter_by(id=build_id).first()
    if not build:
        raise HTTPException(status_code=404, detail="Build not found")
    build_name = build.name
    db.delete(build)
    log_change(
        db,
        table_name="saved_builds",
        record_id=build_id,
        action="DELETE",
        old_values={"name": build_name},
    )
    db.commit()
    return {"message": f"Build '{build_name}' deleted"}


@router.get("/{build_id}/export", response_model=BuildExport)
def export_build(build_id: int, db: Session = Depends(get_db)):
    """Экспорт сборки в JSON."""
    build = db.query(SavedBuild).filter_by(id=build_id).first()
    if not build:
        raise HTTPException(status_code=404, detail="Build not found")
    components = json.loads(build.components_json) if build.components_json else {}
    export_data = {
        "name": build.name,
        "total_price": build.total_price,
        "total_benefit": build.total_benefit,
        "total_tdp": build.total_tdp,
        "recommended_psu_power": build.recommended_psu_power,
        "created_at": str(build.created_at) if build.created_at else None,
        "components": components,
    }
    return export_data