import pandas as pd
import streamlit as st
from sqlalchemy.orm import Session

from dashboard.utils import get_last_benefit, get_last_price, get_last_score
from dnsight.config.attributes import ATTR_MODEL
from dnsight.core.models import AttributeValue, Model, Product, ProductType


def get_component_data(db: Session, component_type: str):
    type_obj = db.query(ProductType).filter_by(name=component_type).first()
    if not type_obj:
        return []
    products = db.query(Product).filter_by(type_id=type_obj.id).all()
    product_ids = [p.id for p in products]

    # Пакетная загрузка атрибутов (одним запросом)
    attrs = (
        db.query(AttributeValue)
        .filter(AttributeValue.product_id.in_(product_ids))
        .all()
    )
    attr_dict_by_product = {}
    for av in attrs:
        attr_dict_by_product.setdefault(av.product_id, {})[av.attribute.name] = (
            av.raw_value
        )

    # Пакетная загрузка моделей (одним запросом вместо N+1)
    model_ids = list({p.model_id for p in products if p.model_id})
    models = db.query(Model).filter(Model.id.in_(model_ids)).all() if model_ids else []
    model_dict = {m.id: m.name for m in models}

    data = []
    for prod in products:
        model_name = None
        if prod.model_id:
            model_name = model_dict.get(prod.model_id)
        if not model_name:
            model_name = attr_dict_by_product.get(prod.id, {}).get(ATTR_MODEL, "")
        if not model_name:
            model_name = prod.name

        score = get_last_score(db, prod.model_id) if prod.model_id else 0
        price = get_last_price(db, prod.id)
        if price is None:
            continue
        benefit = get_last_benefit(db, prod.id) or 0.0
        data.append(
            {
                "product_name": prod.name,
                "model_name": model_name,
                "score": score,
                "price": price,
                "benefit": benefit,
            }
        )
    return data


def render_table(component_data: list, component_type: str):
    if not component_data:
        st.info(f"Нет данных для {component_type}.")
        return
    df = pd.DataFrame(component_data)
    max_benefit = df["benefit"].max()
    df["benefit %"] = (
        (df["benefit"] / max_benefit * 100).round(1) if max_benefit > 0 else 0
    )
    df = df.sort_values(by="benefit", ascending=False)
    st.dataframe(df, use_container_width=True, hide_index=True)


def render(db: Session):
    st.markdown(
        "<h2><i class='fas fa-database'></i> Запросы к данным</h2>",
        unsafe_allow_html=True,
    )

    # Получаем все типы продуктов
    product_types = db.query(ProductType).order_by(ProductType.name).all()

    if not product_types:
        st.info("В базе данных нет типов продуктов.")
        return

    # Кнопка инвалидации кэша для всех типов
    col1, col2 = st.columns([3, 1])
    with col1:
        st.subheader("Данные по типам компонентов")
    with col2:
        if st.button("🔄 Обновить все данные", key="refresh_all_queries"):
            for pt in product_types:
                key = f"queries_data_{pt.name}"
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()

    # Создаём вкладки для каждого типа
    tabs = st.tabs([pt.name for pt in product_types])

    for tab, pt in zip(tabs, product_types):
        with tab:
            data_key = f"queries_data_{pt.name}"
            if data_key not in st.session_state:
                st.session_state[data_key] = get_component_data(db, pt.name)
            component_data = st.session_state[data_key]
            render_table(component_data, pt.name)

            # Кнопка инвалидации кэша для текущего типа
            if st.button("🔄 Обновить", key=f"refresh_{pt.name}"):
                if data_key in st.session_state:
                    del st.session_state[data_key]
                st.rerun()
