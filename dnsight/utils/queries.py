"""Функции для запросов к базе данных — вынесены из dashboard/utils.py.

Эти функции не зависят от Streamlit и могут использоваться как в бэкенде FastAPI,
так и в любом другом коде проекта.
"""

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from dnsight.core.models import BenefitHistory, ModelScore, PriceHistory


def get_last_price(db: Session, product_id: int):
    """Получить последнюю цену продукта.

    Args:
        db: Активная сессия SQLAlchemy.
        product_id: ID продукта.

    Returns:
        Значение последней цены или None, если цена не найдена.
    """
    ph = (
        db.query(PriceHistory)
        .filter_by(product_id=product_id)
        .order_by(PriceHistory.timestamp.desc())
        .first()
    )
    return ph.price if ph else None


def get_last_score(db: Session, model_id: int):
    """Получить последний скор производительности для модели.

    Args:
        db: Активная сессия SQLAlchemy.
        model_id: ID модели.

    Returns:
        Значение скора или None, если скор не найден.
    """
    ms = (
        db.query(ModelScore)
        .filter_by(model_id=model_id)
        .order_by(ModelScore.updated_at.desc())
        .first()
    )
    return ms.score if ms else None


def get_last_benefit(db: Session, product_id: int):
    """Получить последний Benefit для продукта.

    Args:
        db: Активная сессия SQLAlchemy.
        product_id: ID продукта.

    Returns:
        Значение Benefit или None, если не найден.
    """
    bh = (
        db.query(BenefitHistory)
        .filter_by(product_id=product_id)
        .order_by(BenefitHistory.timestamp.desc())
        .first()
    )
    return bh.benefit if bh else None


def get_delta_ratio(db: Session, product_id: int, days: int = 7) -> float:
    """Вычислить соотношение текущего Benefit к Benefit days дней назад.

    Args:
        db: Активная сессия SQLAlchemy.
        product_id: ID продукта.
        days: Количество дней для сравнения (по умолчанию 7).

    Returns:
        Соотношение last_benefit / prev_benefit, или 1.0 если данных недостаточно.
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