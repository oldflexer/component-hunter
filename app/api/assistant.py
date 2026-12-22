"""API для ассистента подбора ПК."""

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dnsight.core.database import SessionLocal, set_setting, get_setting
from dnsight.assistants.build_assistant import BuildAssistant, BuildStep, RECOMMENDED_STEPS
from dnsight.core.models import Product
from dnsight.services.component_service import ComponentService
from dnsight.utils.queries import get_last_price

router = APIRouter()

# Состояние ассистента хранится в таблице Setting (ключ: assistant_state_{session_id}),
# чтобы не теряться при перезапуске сервера. В памяти keep только текущую сессию.
_assistant_states: dict[int, BuildAssistant] = {}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _assistant_setting_key(session_id: int) -> str:
    return f"assistant_state_{session_id}"


def _save_assistant_state(session_id: int, assistant: BuildAssistant) -> None:
    """Сохранить состояние ассистента в таблицу Setting."""
    state = assistant.get_state()
    data = {
        "current_step": state.current_step.value if state.current_step else None,
        "selected_components": {
            k.value: {"id": v.id, "name": v.name, "type_id": v.type_id}
            for k, v in state.selected_components.items()
        },
        "total_price": state.total_price,
        "total_tdp": state.total_tdp,
    }
    set_setting(_assistant_setting_key(session_id), json.dumps(data, ensure_ascii=False))


def _load_assistant_state(session_id: int, db: Session, service: ComponentService) -> BuildAssistant | None:
    """Загрузить состояние ассистента из таблицы Setting."""
    raw = get_setting(_assistant_setting_key(session_id))
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None

    assistant = BuildAssistant(db, service)
    assistant.start_build()

    if data.get("current_step"):
        try:
            assistant.state.current_step = BuildStep(data["current_step"])
        except ValueError:
            pass

    for ct_str, comp_data in data.get("selected_components", {}).items():
        from dnsight.config.settings import ComponentType
        try:
            ct = ComponentType(ct_str)
        except ValueError:
            continue
        product = db.query(Product).filter_by(id=comp_data["id"]).first()
        if product:
            assistant.state.selected_components[ct] = product

    assistant._recalculate_totals()
    return assistant


def _get_assistant(session_id: int, db: Session) -> BuildAssistant:
    if session_id in _assistant_states:
        return _assistant_states[session_id]

    service = ComponentService(db)
    assistant = _load_assistant_state(session_id, db, service)
    if assistant is None:
        assistant = BuildAssistant(db, service)
        assistant.start_build()

    _assistant_states[session_id] = assistant
    return assistant


@router.post("/start")
def start_build(
    session_id: int,
    first_component_type: str | None = None,
    db: Session = Depends(get_db),
):
    """Начать новую сборку."""
    assistant = _get_assistant(session_id, db)
    if first_component_type:
        try:
            step = BuildStep(first_component_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid component type: {first_component_type}")
        assistant.start_build_with(step.value)
    else:
        assistant.start_build()
    _save_assistant_state(session_id, assistant)
    return _assistant_state_to_dict(assistant)


@router.get("/state/{session_id}")
def get_state(session_id: int, db: Session = Depends(get_db)):
    """Получить текущее состояние сборки."""
    assistant = _get_assistant(session_id, db)
    return _assistant_state_to_dict(assistant)


@router.post("/select/{session_id}")
def select_component(
    session_id: int,
    component_type: str,
    product_id: int,
    db: Session = Depends(get_db),
):
    """Выбрать компонент для сборки."""
    assistant = _get_assistant(session_id, db)
    try:
        ctype = __import__("dnsight.config.settings", fromlist=["ComponentType"]).ComponentType(component_type)
    except (ValueError, ImportError):
        raise HTTPException(status_code=400, detail=f"Invalid component type: {component_type}")
    try:
        assistant.select_component(ctype, product_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    _save_assistant_state(session_id, assistant)
    return _assistant_state_to_dict(assistant)


@router.post("/deselect/{session_id}")
def deselect_component(
    session_id: int,
    component_type: str,
    db: Session = Depends(get_db),
):
    """Убрать компонент из сборки."""
    assistant = _get_assistant(session_id, db)
    try:
        ctype = __import__("dnsight.config.settings", fromlist=["ComponentType"]).ComponentType(component_type)
    except (ValueError, ImportError):
        raise HTTPException(status_code=400, detail=f"Invalid component type: {component_type}")
    assistant.deselect_component(ctype)
    _save_assistant_state(session_id, assistant)
    return _assistant_state_to_dict(assistant)


@router.post("/reset/{session_id}")
def reset_build(session_id: int, db: Session = Depends(get_db)):
    """Сбросить сборку."""
    assistant = _get_assistant(session_id, db)
    assistant.reset()
    _save_assistant_state(session_id, assistant)
    return _assistant_state_to_dict(assistant)


@router.get("/options/{session_id}/{component_type}")
def get_options(
    session_id: int,
    component_type: str,
    db: Session = Depends(get_db),
):
    """Получить доступные варианты для типа компонента."""
    assistant = _get_assistant(session_id, db)
    try:
        ctype = __import__("dnsight.config.settings", fromlist=["ComponentType"]).ComponentType(component_type)
    except (ValueError, ImportError):
        raise HTTPException(status_code=400, detail=f"Invalid component type: {component_type}")
    products = assistant.get_available_options(ctype)
    return [
        {
            "id": p.id,
            "name": p.name,
            "type_id": p.type_id,
            "model_id": p.model_id,
            "url": p.url,
            "image_url": p.image_url,
            "is_active": p.is_active,
            "price": get_last_price(db, p.id),
        }
        for p in products
    ]


@router.get("/summary/{session_id}")
def get_build_summary(session_id: int, db: Session = Depends(get_db)):
    """Получить сводку текущей сборки."""
    assistant = _get_assistant(session_id, db)
    summary = assistant.get_build_summary()
    return summary


@router.get("/steps")
def get_steps():
    """Получить рекомендуемый порядок шагов сборки."""
    return [step.value for step in RECOMMENDED_STEPS]


def _assistant_state_to_dict(assistant: BuildAssistant) -> dict[str, Any]:
    state = assistant.get_state()
    return {
        "current_step": state.current_step.value if state.current_step else None,
        "selected_components": {
            k.value: {"id": v.id, "name": v.name, "type_id": v.type_id}
            for k, v in state.selected_components.items()
        },
        "selected_count": state.get_selected_count(),
        "is_complete": state.is_complete(),
        "total_price": state.total_price,
        "total_tdp": state.total_tdp,
        "violations": [
            {
                "rule_id": v.rule_id,
                "severity": v.severity.value,
                "component_a": v.component_a,
                "component_b": v.component_b,
                "message": v.message,
                "suggestion": v.suggestion,
            }
            for v in state.violations
        ],
    }