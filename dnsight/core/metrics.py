"""Метрики последней цены, скора и benefit для компонентов.

Выделены из dashboard.utils, чтобы бизнес-логика в dnsight/ не зависела
от Streamlit-слоя (впоследствии упростит миграцию на FastAPI).
"""

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import BenefitHistory, ModelScore, PriceHistory


def get_last_price(db: Session, product_id: int):
    """Вернуть последнюю цену продукта.

    Args:
        db: Активная сессия SQLAlchemy.
        product_id: ID продукта.

    Returns:
        Значение последней цены или None.
    """
    ph = (
        db.query(PriceHistory)
        .filter_by(product_id=product_id)
        .order_by(PriceHistory.timestamp.desc(), PriceHistory.id.desc())
        .first()
    )
    return ph.price if ph else None


def get_last_score(db: Session, model_id: int):
    """Вернуть последний скор модели.

    Args:
        db: Активная сессия SQLAlchemy.
        model_id: ID модели.

    Returns:
        Значение последнего скора или None.
    """
    ms = (
        db.query(ModelScore)
        .filter_by(model_id=model_id)
        .order_by(ModelScore.updated_at.desc(), ModelScore.id.desc())
        .first()
    )
    return ms.score if ms else None


def get_last_benefit(db: Session, product_id: int):
    """Вернуть последний benefit продукта.

    Args:
        db: Активная сессия SQLAlchemy.
        product_id: ID продукта.

    Returns:
        Значение последнего benefit или None.
    """
    bh = (
        db.query(BenefitHistory)
        .filter_by(product_id=product_id)
        .order_by(BenefitHistory.timestamp.desc(), BenefitHistory.id.desc())
        .first()
    )
    return bh.benefit if bh else None


def get_delta_ratio(db: Session, product_id: int, days: int = 7) -> float:
    """Отношение последнего benefit к benefit, 이르шему не более чем на ``days`` дней назад.

    Args:
        db: Активная сессия SQLAlchemy.
        product_id: ID продукта.
        days: Глубина окна в днях.

    Returns:
        Коэффициент изменения benefit (1.0 если недостаточно данных).
    """
    now = datetime.now()
    cutoff = now - timedelta(days=days)
    last = (
        db.query(BenefitHistory)
        .filter_by(product_id=product_id)
        .order_by(BenefitHistory.timestamp.desc())
        .first()
    )
    if not last or last.benefit == 0:
        return 1.0
    prev = (
        db.query(BenefitHistory)
        .filter(
            BenefitHistory.product_id == product_id,
            BenefitHistory.timestamp <= cutoff,
        )
        .order_by(BenefitHistory.timestamp.desc())
        .first()
    )
    if not prev or prev.benefit == 0:
        return 1.0
    return last.benefit / prev.benefit
