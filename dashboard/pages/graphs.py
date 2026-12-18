from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy.orm import Session

from dnsight.core.models import (
    BenefitHistory,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)


def plot_product_history(db: Session, component_type: str, selected_id: int):
    thirty_days_ago = datetime.now() - timedelta(days=30)

    product = db.query(Product).filter_by(id=selected_id).first()
    if not product:
        return

    prices = (
        db.query(PriceHistory)
        .filter(
            PriceHistory.product_id == selected_id,
            PriceHistory.timestamp >= thirty_days_ago,
        )
        .order_by(PriceHistory.timestamp)
        .all()
    )
    df_price = pd.DataFrame(
        [(p.timestamp, p.price) for p in prices], columns=["date", "price"]
    )

    scores = []
    if product.model_id:
        scores = (
            db.query(ModelScore)
            .filter(
                ModelScore.model_id == product.model_id,
                ModelScore.updated_at >= thirty_days_ago,
            )
            .order_by(ModelScore.updated_at)
            .all()
        )
    df_score = pd.DataFrame(
        [(s.updated_at, s.score) for s in scores], columns=["date", "score"]
    )

    benefits = (
        db.query(BenefitHistory)
        .filter(
            BenefitHistory.product_id == selected_id,
            BenefitHistory.timestamp >= thirty_days_ago,
        )
        .order_by(BenefitHistory.timestamp)
        .all()
    )
    df_benefit = pd.DataFrame(
        [(b.timestamp, b.benefit) for b in benefits], columns=["date", "benefit"]
    )

    # Для MB подпись скора другая
    score_title = (
        "PassMark Score (расчётный)"
        if component_type == "Motherboard"
        else "PassMark Score"
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        if not df_price.empty:
            fig = px.line(
                df_price, x="date", y="price", title="Цена", labels={"price": "₽"}
            )
            st.plotly_chart(fig, width="stretch", height=600)
        else:
            st.info("Нет данных о ценах за последние 30 дней")
    with col2:
        if not df_score.empty:
            fig = px.line(
                df_score,
                x="date",
                y="score",
                title=score_title,
                labels={"score": "баллы"},
            )
            st.plotly_chart(fig, width="stretch", height=600)
        else:
            st.info("Нет данных о скорах за последние 30 дней")
    with col3:
        if not df_benefit.empty:
            fig = px.line(
                df_benefit,
                x="date",
                y="benefit",
                title="Benefit",
                labels={"benefit": "Benefit"},
            )
            st.plotly_chart(fig, width="stretch", height=600)
        else:
            st.info("Нет данных о Benefit за последние 30 дней")


def render(db: Session):
    st.markdown(
        "<h2><i class='fas fa-chart-line'></i> Графики</h2>", unsafe_allow_html=True
    )

    product_types = db.query(ProductType).order_by(ProductType.name).all()
    types_with_products = [
        pt
        for pt in product_types
        if db.query(Product).filter_by(type_id=pt.id).first() is not None
    ]

    # Отфильтровываем только известные типы компонентов (исключаем артефакты типа TestType_*)
    CATEGORY_ORDER = [
        "CPU",
        "GPU",
        "Motherboard",
        "RAM",
        "Storage",
        "PSU",
        "Case",
        "Cooler",
    ]
    types_with_products = [
        pt for pt in types_with_products if pt.name in CATEGORY_ORDER
    ]

    if not types_with_products:
        st.info("Нет данных о типах продуктов в БД.")
        return

    tabs = st.tabs([pt.name for pt in types_with_products])
    for tab, pt in zip(tabs, types_with_products):
        with tab:
            products = db.query(Product).filter_by(type_id=pt.id).all()
            product_options = {p.name: p.id for p in products}
            selected_name = st.selectbox(
                f"Выберите {pt.name}",
                list(product_options.keys()),
                key=f"select_{pt.name}",
            )
            selected_id = product_options[selected_name]
            plot_product_history(db, pt.name, selected_id)
