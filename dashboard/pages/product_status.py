# product_status.py
"""
Страница управления статусом товаров (активен / неактивен).
Позволяет просматривать все товары с фильтрами и массово менять их статус.
"""

import pandas as pd
import streamlit as st
from sqlalchemy.orm import Session

from dashboard.utils import get_last_price
from dnsight.core.models import (
    AttributeValue,
    BenefitHistory,
    PriceHistory,
    Product,
    ProductType,
)


def render(db: Session):
    st.markdown(
        "<h2><i class='fas fa-toggle-on'></i> Статус товаров</h2>",
        unsafe_allow_html=True,
    )

    # --- Статистика по категориям ---
    st.subheader("Статистика по категориям")

    product_types = db.query(ProductType).order_by(ProductType.name).all()
    stats_rows = []
    for pt in product_types:
        total = db.query(Product).filter_by(type_id=pt.id).count()
        active = db.query(Product).filter_by(type_id=pt.id, is_active=True).count()
        inactive = total - active
        stats_rows.append(
            {
                "Категория": pt.name,
                "Всего": total,
                "Активных": active,
                "Неактивных": inactive,
            }
        )

    if stats_rows:
        df_stats = pd.DataFrame(stats_rows)
        st.dataframe(df_stats, width="stretch", hide_index=True)
    else:
        st.info("Нет категорий товаров.")

    st.markdown("---")

    # --- Фильтры ---
    st.subheader("Фильтры и массовые действия")

    col1, col2, col3 = st.columns(3)

    with col1:
        category_options = ["Все"] + [pt.name for pt in product_types]
        selected_category = st.selectbox(
            "Категория", category_options, key="ps_category"
        )

    with col2:
        status_options = ["Все", "Активные", "Неактивные"]
        selected_status = st.selectbox("Статус", status_options, key="ps_status")

    with col3:
        price_options = ["Все", "Есть цена", "Нет цены"]
        selected_price = st.selectbox("Цена", price_options, key="ps_price")

    # --- Загрузка товаров с фильтрацией ---
    query = db.query(Product)

    if selected_category != "Все":
        pt = db.query(ProductType).filter_by(name=selected_category).first()
        if pt:
            query = query.filter_by(type_id=pt.id)

    if selected_status == "Активные":
        query = query.filter_by(is_active=True)
    elif selected_status == "Неактивные":
        query = query.filter_by(is_active=False)

    product_ids_with_price = []
    if selected_price in ("Есть цена", "Нет цены"):
        product_ids_with_price = [
            row[0] for row in db.query(PriceHistory.product_id).distinct().all()
        ]
    if selected_price == "Есть цена":
        query = query.filter(Product.id.in_(product_ids_with_price))
    elif selected_price == "Нет цены":
        query = query.filter(~Product.id.in_(product_ids_with_price))

    products = query.all()

    if not products:
        st.info("Нет товаров, соответствующих фильтрам.")
        return

    st.caption(f"Найдено товаров: {len(products)}")

    # --- Таблица с чекбоксами ---
    rows = []
    for p in products:
        last_price = get_last_price(db, p.id)
        rows.append(
            {
                "": False,
                "ID": p.id,
                "Категория": p.product_type.name if p.product_type else "—",
                "Название": p.name,
                "Активен": p.is_active,
                "Цена (₽)": f"{last_price:.0f}" if last_price else "—",
                "URL": p.url,
            }
        )

    df = pd.DataFrame(rows)
    column_config = {
        "": st.column_config.CheckboxColumn(label="", width=30, default=False),
        "Активен": st.column_config.CheckboxColumn(
            label="Активен", width=100, disabled=True
        ),
    }

    edited_df = st.data_editor(
        df,
        column_config=column_config,
        width="stretch",
        hide_index=True,
        key="product_status_editor",
    )

    # --- Массовые действия ---
    st.markdown("---")
    st.subheader("Массовые действия")

    selected_mask = edited_df[""].astype(bool)
    selected_ids = edited_df.loc[selected_mask, "ID"].tolist()

    if selected_ids:
        st.warning(f"Выбрано товаров: {len(selected_ids)}")

        col_act1, col_act2, col_act3 = st.columns(3)

        with col_act1:
            if st.button("Активировать выбранные", key="ps_activate", width="stretch"):
                try:
                    db.query(Product).filter(Product.id.in_(selected_ids)).update(
                        {Product.is_active: True}, synchronize_session=False
                    )
                    db.commit()
                    db.expire_all()
                    st.success(f"Активировано {len(selected_ids)} товаров.")
                    st.rerun()
                except Exception as e:  # noqa: BLE001
                    db.rollback()
                    st.error(f"Ошибка активации: {type(e).__name__}: {e}")

        with col_act2:
            if st.button(
                "Деактивировать выбранные", key="ps_deactivate", width="stretch"
            ):
                try:
                    db.query(Product).filter(Product.id.in_(selected_ids)).update(
                        {Product.is_active: False}, synchronize_session=False
                    )
                    db.commit()
                    db.expire_all()
                    st.success(f"Деактивировано {len(selected_ids)} товаров.")
                    st.rerun()
                except Exception as e:  # noqa: BLE001
                    db.rollback()
                    st.error(f"Ошибка деактивации: {type(e).__name__}: {e}")

        with col_act3:
            if st.button("Удалить выбранные", key="ps_delete", width="stretch"):
                st.session_state["ps_delete_ids"] = selected_ids
                st.session_state["ps_show_confirm_delete"] = True

    # Подтверждение удаления
    if st.session_state.get("ps_show_confirm_delete", False):
        ids_to_delete = st.session_state.get("ps_delete_ids", [])
        if ids_to_delete:
            st.error(
                f"! Вы собираетесь удалить {len(ids_to_delete)} товаров. Это действие необратимо!"
            )
            col_del1, col_del2 = st.columns(2)
            with col_del1:
                if st.button(
                    "Да, удалить", key="ps_confirm_delete_yes", width="stretch"
                ):
                    try:
                        # Каскадное удаление связанных записей через ORM
                        db.query(BenefitHistory).filter(
                            BenefitHistory.product_id.in_(ids_to_delete)
                        ).delete(synchronize_session=False)
                        db.query(PriceHistory).filter(
                            PriceHistory.product_id.in_(ids_to_delete)
                        ).delete(synchronize_session=False)
                        db.query(AttributeValue).filter(
                            AttributeValue.product_id.in_(ids_to_delete)
                        ).delete(synchronize_session=False)
                        db.query(Product).filter(Product.id.in_(ids_to_delete)).delete(
                            synchronize_session=False
                        )
                        db.commit()
                        db.expire_all()
                        st.success(f"Удалено {len(ids_to_delete)} товаров.")
                        st.session_state["ps_show_confirm_delete"] = False
                        st.session_state["ps_delete_ids"] = []
                        st.rerun()
                    except Exception as e:  # noqa: BLE001
                        db.rollback()
                        st.error(f"Ошибка удаления: {type(e).__name__}: {e}")
            with col_del2:
                if st.button("Отмена", key="ps_confirm_delete_no", width="stretch"):
                    st.session_state["ps_show_confirm_delete"] = False
                    st.session_state["ps_delete_ids"] = []
                    st.rerun()

    # --- Быстрые действия по категории ---
    st.markdown("---")
    st.subheader("Быстрые действия по категории")

    if product_types:
        col_q1, col_q2, col_q3 = st.columns(3)

        with col_q1:
            quick_category = st.selectbox(
                "Выберите категорию",
                [pt.name for pt in product_types],
                key="ps_quick_category",
            )

        with col_q2:
            if st.button(
                "Сделать все активными", key="ps_quick_activate", width="stretch"
            ):
                pt = db.query(ProductType).filter_by(name=quick_category).first()
                if pt:
                    try:
                        count = (
                            db.query(Product)
                            .filter_by(type_id=pt.id)
                            .update(
                                {Product.is_active: True}, synchronize_session=False
                            )
                        )
                        db.commit()
                        db.expire_all()
                        st.success(
                            f"Активировано {count} товаров категории '{quick_category}'."
                        )
                        st.rerun()
                    except Exception as e:  # noqa: BLE001
                        db.rollback()
                        st.error(f"Ошибка: {type(e).__name__}: {e}")

        with col_q3:
            if st.button(
                "Сделать все неактивными", key="ps_quick_deactivate", width="stretch"
            ):
                pt = db.query(ProductType).filter_by(name=quick_category).first()
                if pt:
                    try:
                        count = (
                            db.query(Product)
                            .filter_by(type_id=pt.id)
                            .update(
                                {Product.is_active: False}, synchronize_session=False
                            )
                        )
                        db.commit()
                        db.expire_all()
                        st.success(
                            f"Деактивировано {count} товаров категории '{quick_category}'."
                        )
                        st.rerun()
                    except Exception as e:  # noqa: BLE001
                        db.rollback()
                        st.error(f"Ошибка: {type(e).__name__}: {e}")
