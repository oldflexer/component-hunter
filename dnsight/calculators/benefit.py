from datetime import UTC, datetime

from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..core.logging import get_logger
from ..core.metrics import get_last_price
from ..core.models import BenefitHistory, ModelScore, PriceHistory, Product

logger = get_logger("benefit", "logs/benefit.log", mode="a")


def get_current_score(product: Product, db: Session) -> float | None:
    """Получить последний скор производительности для продукта.

    Args:
        product: Объект продукта.
        db: Активная сессия SQLAlchemy.

    Returns:
        Значение скора или None, если скор не найден.
    """
    if product.model_id is None:
        return None
    score_record = (
        db.query(ModelScore)
        .filter_by(model_id=product.model_id)
        .order_by(desc(ModelScore.updated_at))
        .first()
    )
    return score_record.score if score_record else None  # pyright: ignore[reportReturnType]


def calculate_benefit(score: float, price: float) -> float:
    """Рассчитать метрику Benefit = Score / Price.

    Args:
        score: Скор производительности.
        price: Цена товара.

    Returns:
        Значение Benefit или 0.0, если цена <= 0 или скор равен 0.
    """
    if price > 0 and score:
        return score / price
    return 0.0


def update_benefit_for_product(product: Product, db: Session) -> None:
    """Обновить Benefit для продукта и сохранить в историю.

    Args:
        product: Объект продукта.
        db: Активная сессия SQLAlchemy.
    """
    score = get_current_score(product, db)
    if score is None:
        return
    price = get_last_price(db, product.id)
    if price is None:
        return
    benefit = calculate_benefit(score, price)
    benefit_history = BenefitHistory(
        product_id=product.id, benefit=benefit, timestamp=datetime.now(UTC)
    )
    db.add(benefit_history)
    db.commit()
    logger.info(f"Benefit для продукта {product.id}: {benefit}")
