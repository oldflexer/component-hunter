from datetime import datetime, timedelta

import pandas as pd
import streamlit as st
from sqlalchemy import text
from sqlalchemy.orm import Session

from dnsight.core.models import BenefitHistory, ModelScore, PriceHistory


def get_last_price(db: Session, product_id: int):
    ph = (
        db.query(PriceHistory)
        .filter_by(product_id=product_id)
        .order_by(PriceHistory.timestamp.desc())
        .first()
    )
    return ph.price if ph else None


def get_last_score(db: Session, model_id: int):
    ms = (
        db.query(ModelScore)
        .filter_by(model_id=model_id)
        .order_by(ModelScore.updated_at.desc())
        .first()
    )
    return ms.score if ms else None


def get_last_benefit(db: Session, product_id: int):
    bh = (
        db.query(BenefitHistory)
        .filter_by(product_id=product_id)
        .order_by(BenefitHistory.timestamp.desc())
        .first()
    )
    return bh.benefit if bh else None


def get_delta_ratio(db: Session, product_id: int, days: int = 7) -> float:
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
            BenefitHistory.product_id == product_id, BenefitHistory.timestamp <= cutoff
        )
        .order_by(BenefitHistory.timestamp.desc())
        .first()
    )
    if not prev or prev.benefit == 0:
        return 1.0
    return last.benefit / prev.benefit


def render_delete_confirmation(
    db: Session,
    ids_to_delete: list[int],
    table_name: str,
    id_column: str = "id",
    success_message: str = "Удалено {count} записей.",
    related_tables: dict[str, str] | None = None,
) -> bool:
    """Универсальное удаление записей с подтверждением и каскадной очисткой.

    Args:
        db: Активная сессия SQLAlchemy.
        ids_to_delete: Список ID для удаления.
        table_name: Имя таблицы.
        id_column: Имя столбца с ID (по умолчанию 'id').
        success_message: Сообщение об успехе (поддерживает {count}).
        related_tables: Словарь {таблица: условие WHERE} для каскадного удаления связанных записей.

    Returns:
        True если удаление прошло успешно, False в противном случае.
    """
    if not ids_to_delete:
        return False
    try:
        ids_str = ",".join(str(id_) for id_ in ids_to_delete)
        if related_tables:
            for rel_table, rel_condition in related_tables.items():
                db.execute(
                    text(
                        f"DELETE FROM {rel_table} WHERE {rel_condition.format(ids=ids_str)}"
                    )
                )
        db.execute(text(f"DELETE FROM {table_name} WHERE {id_column} IN ({ids_str})"))
        db.commit()
        db.expire_all()
        st.success(success_message.format(count=len(ids_to_delete)))
        return True
    except Exception as e:  # noqa: BLE001
        db.rollback()
        st.error(f"Ошибка удаления: {type(e).__name__}: {e}")
        return False


def safe_image(image_url: str | None, width: int = 100, caption: str | None = None):
    """Безопасное отображение изображения с обработкой битых URL.

    Если URL невалиден, изображение недоступно или произошла ошибка загрузки,
    показывает текстовое сообщение вместо сломанного изображения.

    Args:
        image_url: URL изображения или None.
        width: Ширина изображения в пикселях.
        caption: Подпись к изображению.
    """
    if not image_url:
        if caption:
            st.caption(f"{caption} — изображение не найдено")
        return
    from urllib.parse import urlparse

    try:
        parsed = urlparse(image_url)
        if not parsed.scheme or not parsed.netloc:
            if caption:
                st.caption(f"{caption} — некорректный URL изображения")
            return
        # Проверяем доступность изображения через HEAD-запрос
        import urllib.request

        req = urllib.request.Request(image_url, method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                if resp.status >= 400:
                    if caption:
                        st.caption(
                            f"{caption} — изображение недоступно (HTTP {resp.status})"
                        )
                    return
        except urllib.error.HTTPError as e:
            if caption:
                st.caption(f"{caption} — изображение недоступно (HTTP {e.code})")
            return
        except urllib.error.URLError:
            if caption:
                st.caption(f"{caption} — изображение недоступно (ошибка сети)")
            return
        except Exception:  # noqa: BLE001, S110
            # Если HEAD не поддерживается сервером, пробуем отрендерить изображение
            pass
        st.image(image_url, width=width, caption=caption)
    except Exception:  # noqa: BLE001
        if caption:
            st.caption(f"{caption} — ошибка загрузки изображения")


def normalize_matrix(matrix):
    flat = []
    for row in matrix:
        for val in row:
            if val is not None and val != float("inf") and not pd.isna(val):
                flat.append(val)
    if not flat:
        return [[0.5] * len(matrix[0]) for _ in range(len(matrix))]
    min_val = min(flat)
    max_val = max(flat)
    if max_val == min_val:
        return [[0.5] * len(row) for row in matrix]
    norm = []
    for row in matrix:
        norm_row = []
        for val in row:
            if val is None or val == float("inf") or pd.isna(val):
                norm_row.append(None)
            else:
                norm_row.append((val - min_val) / (max_val - min_val))
        norm.append(norm_row)
    return norm
