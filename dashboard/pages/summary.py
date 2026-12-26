import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import streamlit as st
from sqlalchemy.orm import Session

from dashboard.utils import get_last_score
from dnsight.core.database import SessionLocal
from dnsight.core.models import (
    BenefitHistory,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)


def get_current_and_prev_avg(component_type: str, days_ago: int = 7):
    db = SessionLocal()
    try:
        type_obj = db.query(ProductType).filter_by(name=component_type).first()
        if not type_obj:
            return None
        products = db.query(Product).filter_by(type_id=type_obj.id).all()
        product_ids = [p.id for p in products]

        # цены сегодня
        prices_today = []
        for pid in product_ids:
            ph = (
                db.query(PriceHistory)
                .filter_by(product_id=pid)
                .order_by(PriceHistory.timestamp.desc())
                .first()
            )
            if ph and ph.price:
                prices_today.append(ph.price)
        avg_price_now = sum(prices_today) / len(prices_today) if prices_today else 0.0
        median_price_now = statistics.median(prices_today) if prices_today else 0.0

        # цены days_ago дней назад
        cutoff = datetime.now() - timedelta(days=days_ago)
        prices_prev = []
        for pid in product_ids:
            ph = (
                db.query(PriceHistory)
                .filter(
                    PriceHistory.product_id == pid, PriceHistory.timestamp <= cutoff
                )
                .order_by(PriceHistory.timestamp.desc())
                .first()
            )
            if ph and ph.price:
                prices_prev.append(ph.price)
        avg_price_prev = (
            sum(prices_prev) / len(prices_prev) if prices_prev else avg_price_now
        )
        median_price_prev = (
            statistics.median(prices_prev) if prices_prev else median_price_now
        )
        # средний скор сегодня
        scores_now = []
        for prod in products:
            if prod.model_id:
                sc = get_last_score(db, prod.model_id)
                if sc:
                    scores_now.append(sc)
        avg_score_now = sum(scores_now) / len(scores_now) if scores_now else 0.0
        median_score_now = statistics.median(scores_now) if scores_now else 0.0
        # средний скор days_ago назад
        scores_prev = []
        for prod in products:
            if prod.model_id:
                prev_score = (
                    db.query(ModelScore)
                    .filter(
                        ModelScore.model_id == prod.model_id,
                        ModelScore.updated_at <= cutoff,
                    )
                    .order_by(ModelScore.updated_at.desc())
                    .first()
                )
                if prev_score and prev_score.score:
                    scores_prev.append(prev_score.score)
        avg_score_prev = (
            sum(scores_prev) / len(scores_prev) if scores_prev else avg_score_now
        )
        median_score_prev = (
            statistics.median(scores_prev) if scores_prev else median_score_now
        )
        # средний benefit сегодня
        benefit_now = []
        for pid in product_ids:
            bh = (
                db.query(BenefitHistory)
                .filter_by(product_id=pid)
                .order_by(BenefitHistory.timestamp.desc())
                .first()
            )
            if bh and bh.benefit:
                benefit_now.append(bh.benefit)
        avg_benefit_now = sum(benefit_now) / len(benefit_now) if benefit_now else 0.0
        median_benefit_now = statistics.median(benefit_now) if benefit_now else 0.0
        # средний benefit days_ago назад
        benefit_prev = []
        for pid in product_ids:
            bh = (
                db.query(BenefitHistory)
                .filter(
                    BenefitHistory.product_id == pid, BenefitHistory.timestamp <= cutoff
                )
                .order_by(BenefitHistory.timestamp.desc())
                .first()
            )
            if bh and bh.benefit:
                benefit_prev.append(bh.benefit)
        avg_benefit_prev = (
            sum(benefit_prev) / len(benefit_prev) if benefit_prev else avg_benefit_now
        )
        median_benefit_prev = (
            statistics.median(benefit_prev) if benefit_prev else median_benefit_now
        )
        return {
            "price_now": avg_price_now,
            "price_prev": avg_price_prev,
            "median_price_now": median_price_now,
            "median_price_prev": median_price_prev,
            "score_now": avg_score_now,
            "score_prev": avg_score_prev,
            "median_score_now": median_score_now,
            "median_score_prev": median_score_prev,
            "benefit_now": avg_benefit_now,
            "benefit_prev": avg_benefit_prev,
            "median_benefit_now": median_benefit_now,
            "median_benefit_prev": median_benefit_prev,
            "product_count": len(products),
        }
    finally:
        db.close()


def render(
    db: Session,
):  # db используется только для получения типов, но можно не использовать
    st.markdown(
        "<h2><i class='fas fa-chart-simple'></i> Общая сводка</h2>",
        unsafe_allow_html=True,
    )

    # Получаем все типы продуктов
    product_types = db.query(ProductType).order_by(ProductType.name).all()

    # Проверяем, есть ли продукты для каждого типа
    component_types = []
    type_info = {}
    for pt in product_types:
        product_count = db.query(Product).filter_by(type_id=pt.id).count()
        type_info[pt.name] = {
            "product_count": product_count,
            "has_products": product_count > 0,
        }
        if product_count > 0:
            component_types.append(pt.name)

    if not component_types:
        st.info(
            "В базе данных есть типы продуктов, но пока нет ни одного продукта. Запустите парсинг DNS для заполнения базы."
        )
        return

    # Загружаем данные для всех типов параллельно
    with ThreadPoolExecutor() as executor:
        stats_futures = {
            ct: executor.submit(get_current_and_prev_avg, ct) for ct in component_types
        }
        stats = {ct: stats_futures[ct].result() for ct in component_types}

    # Определяем эмодзи для каждого типа (можно динамически, но пока оставим)
    emojis = {
        "CPU": '<i class="fas fa-microchip"></i>',
        "GPU": '<i class="fas fa-vr-cardboard"></i>',
        "Motherboard": '<i class="fas fa-border-all"></i>',
        "RAM": '<i class="fas fa-memory"></i>',
        "Storage": '<i class="fas fa-hdd"></i>',
        "Cooler": '<i class="fas fa-fan"></i>',
        "PSU": '<i class="fas fa-plug"></i>',
        "Case": '<i class="fas fa-desktop"></i>',
    }

    # Пользовательский порядок категорий для отображения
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

    # Отфильтровываем только известные типы компонентов (исключаем артефакты типа TestType_*)
    component_types = [ct for ct in component_types if ct in CATEGORY_ORDER]

    # Сортируем категории по пользовательскому порядку
    order_map = {name: i for i, name in enumerate(CATEGORY_ORDER)}
    component_types.sort(key=lambda x: order_map.get(x, 999))

    if not component_types:
        st.info("В базе данных нет известных типов компонентов с продуктами.")
        return
    mid = (len(component_types) + 1) // 2
    row1 = component_types[:mid]
    row2 = component_types[mid:]

    # Первый ряд — кликабельные карточки
    cols1 = st.columns(len(row1))
    for idx, ct in enumerate(row1):
        with cols1[idx]:
            with st.container(key=f"card_{ct}"):
                stats_data = stats[ct]
                if stats_data:
                    price_now = stats_data.get("median_price_now", 0)
                    price_prev = stats_data.get("median_price_prev", 0)
                    score_now = stats_data.get("median_score_now", 0)
                    score_prev = stats_data.get("median_score_prev", 0)
                    benefit_now = stats_data.get("median_benefit_now", 0)
                    benefit_prev = stats_data.get("median_benefit_prev", 0)
                    count = stats_data.get("product_count", 0)
                    price_delta = price_now - price_prev
                    score_delta = score_now - score_prev
                    benefit_delta = benefit_now - benefit_prev
                    price_color = "#ff4444" if price_delta > 0 else "#00cc88"
                    score_color = "#00cc88" if score_delta >= 0 else "#ff4444"
                    benefit_color = "#00cc88" if benefit_delta >= 0 else "#ff4444"
                    st.markdown(
                        f"""
                    <div class="card-body">
                    <h3 style="margin-top: 0;">{emojis.get(ct, "")} {ct}</h3>
                    <div style="display: flex; flex-direction: column; gap: 6px;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-size: 0.85rem; opacity: 0.7;">Медианная цена (₽)</span>
                            <span style="font-size: 1.5rem; font-weight: bold;">{round(price_now):.0f}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; color: {price_color};">
                            <span>Δ {round(price_delta):+.0f}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-size: 0.85rem; opacity: 0.7;">Медианный балл</span>
                            <span style="font-size: 1.5rem; font-weight: bold;">{round(score_now):.0f}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; color: {score_color};">
                            <span>Δ {round(score_delta):+.0f}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-size: 0.85rem; opacity: 0.7;">Медианный Benefit</span>
                            <span style="font-size: 1.5rem; font-weight: bold;">{benefit_now:.4f}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; color: {benefit_color};">
                            <span>Δ {benefit_delta:+.4f}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.1);">
                            <span style="font-size: 0.85rem; opacity: 0.7;">Товаров (шт.)</span>
                            <span style="font-size: 1.5rem; font-weight: bold;">{count}</span>
                        </div>
                    </div>
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                    <div class="card-body">
                    <h3 style="margin-top: 0;">{emojis.get(ct, "")} {ct}</h3>
                    <p style="opacity: 0.7;">Нет данных</p>
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )
                if st.button(
                    "Открыть в запросах →",
                    key=f"nav_to_queries_{ct}",
                    use_container_width=True,
                ):
                    st.session_state.selected_page = "Запросы"
                    st.session_state.active_queries_tab = ct
                    st.rerun()

    # Второй ряд — кликабельные карточки
    if row2:
        cols2 = st.columns(len(row2))
        for idx, ct in enumerate(row2):
            with cols2[idx]:
                with st.container(key=f"card_{ct}"):
                    stats_data = stats[ct]
                    if stats_data:
                        price_now = stats_data.get("median_price_now", 0)
                        price_prev = stats_data.get("median_price_prev", 0)
                        score_now = stats_data.get("median_score_now", 0)
                        score_prev = stats_data.get("median_score_prev", 0)
                        benefit_now = stats_data.get("median_benefit_now", 0)
                        benefit_prev = stats_data.get("median_benefit_prev", 0)
                        count = stats_data.get("product_count", 0)
                        price_delta = price_now - price_prev
                        score_delta = score_now - score_prev
                        benefit_delta = benefit_now - benefit_prev
                        price_color = "#ff4444" if price_delta > 0 else "#00cc88"
                        score_color = "#00cc88" if score_delta >= 0 else "#ff4444"
                        benefit_color = "#00cc88" if benefit_delta >= 0 else "#ff4444"
                        st.markdown(
                            f"""
                        <div class="card-body">
                        <h3 style="margin-top: 0;">{emojis.get(ct, "")} {ct}</h3>
                        <div style="display: flex; flex-direction: column; gap: 6px;">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <span style="font-size: 0.85rem; opacity: 0.7;">Медианная цена (₽)</span>
                                <span style="font-size: 1.5rem; font-weight: bold;">{round(price_now):.0f}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; color: {price_color};">
                                <span>Δ {round(price_delta):+.0f}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <span style="font-size: 0.85rem; opacity: 0.7;">Медианный балл</span>
                                <span style="font-size: 1.5rem; font-weight: bold;">{round(score_now):.0f}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; color: {score_color};">
                                <span>Δ {round(score_delta):+.0f}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <span style="font-size: 0.85rem; opacity: 0.7;">Медианный Benefit</span>
                                <span style="font-size: 1.5rem; font-weight: bold;">{benefit_now:.4f}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; color: {benefit_color};">
                                <span>Δ {benefit_delta:+.4f}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.1);">
                                <span style="font-size: 0.85rem; opacity: 0.7;">Товаров (шт.)</span>
                                <span style="font-size: 1.5rem; font-weight: bold;">{count}</span>
                            </div>
                        </div>
                        </div>
                        """,
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"""
                        <div class="card-body">
                        <h3 style="margin-top: 0;">{emojis.get(ct, "")} {ct}</h3>
                        <p style="opacity: 0.7;">Нет данных</p>
                        </div>
                        """,
                            unsafe_allow_html=True,
                        )
                    if st.button(
                        "Открыть в запросах →",
                        key=f"nav_to_queries_{ct}",
                        use_container_width=True,
                    ):
                        st.session_state.selected_page = "Запросы"
                        st.session_state.active_queries_tab = ct
                        st.rerun()
