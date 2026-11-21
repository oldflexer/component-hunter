import streamlit as st
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from concurrent.futures import ThreadPoolExecutor
import statistics
from dnsight.core.database import SessionLocal
from dnsight.core.models import ProductType, Product, PriceHistory, ModelScore, BenefitHistory
from dashboard.utils import get_last_benefit, get_last_score
from dnsight.config.settings import CACHE_TTL


# @st.cache_data(ttl=CACHE_TTL)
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
            ph = db.query(PriceHistory).filter_by(product_id=pid).order_by(PriceHistory.timestamp.desc()).first()
            if ph and ph.price:
                prices_today.append(ph.price)
        avg_price_now = sum(prices_today) / len(prices_today) if prices_today else 0.0
        median_price_now = statistics.median(prices_today) if prices_today else 0.0

        # цены days_ago дней назад
        cutoff = datetime.now() - timedelta(days=days_ago)
        prices_prev = []
        for pid in product_ids:
            ph = db.query(PriceHistory).filter(
                PriceHistory.product_id == pid,
                PriceHistory.timestamp <= cutoff
            ).order_by(PriceHistory.timestamp.desc()).first()
            if ph and ph.price:
                prices_prev.append(ph.price)
        avg_price_prev = sum(prices_prev) / len(prices_prev) if prices_prev else avg_price_now
        median_price_prev = statistics.median(prices_prev) if prices_prev else median_price_now

        # средний скор сегодня
        scores_now = []
        for prod in products:
            if prod.model_id:
                sc = get_last_score(db, prod.model_id)
                if sc:
                    scores_now.append(sc)
        avg_score_now = sum(scores_now) / len(scores_now) if scores_now else 0.0

        # средний скор days_ago назад
        scores_prev = []
        for prod in products:
            if prod.model_id:
                prev_score = db.query(ModelScore).filter(
                    ModelScore.model_id == prod.model_id,
                    ModelScore.updated_at <= cutoff
                ).order_by(ModelScore.updated_at.desc()).first()
                if prev_score and prev_score.score:
                    scores_prev.append(prev_score.score)
        avg_score_prev = sum(scores_prev) / len(scores_prev) if scores_prev else avg_score_now

        # средний benefit сегодня
        benefit_now = []
        for pid in product_ids:
            bh = db.query(BenefitHistory).filter_by(product_id=pid).order_by(BenefitHistory.timestamp.desc()).first()
            if bh and bh.benefit:
                benefit_now.append(bh.benefit)
        avg_benefit_now = sum(benefit_now) / len(benefit_now) if benefit_now else 0.0

        # средний benefit days_ago назад
        benefit_prev = []
        for pid in product_ids:
            bh = db.query(BenefitHistory).filter(
                BenefitHistory.product_id == pid,
                BenefitHistory.timestamp <= cutoff
            ).order_by(BenefitHistory.timestamp.desc()).first()
            if bh and bh.benefit:
                benefit_prev.append(bh.benefit)
        avg_benefit_prev = sum(benefit_prev) / len(benefit_prev) if benefit_prev else avg_benefit_now

        return {
            "price_now": avg_price_now,
            "price_prev": avg_price_prev,
            "median_price_now": median_price_now,
            "median_price_prev": median_price_prev,
            "score_now": avg_score_now,
            "score_prev": avg_score_prev,
            "benefit_now": avg_benefit_now,
            "benefit_prev": avg_benefit_prev,
            "product_count": len(products),
        }
    finally:
        db.close()


def render(db: Session):  # db используется только для получения типов, но можно не использовать
    st.markdown("<h2><i class='fas fa-chart-simple'></i> Общая сводка</h2>", unsafe_allow_html=True)

    # Получаем все типы продуктов
    product_types = db.query(ProductType).order_by(ProductType.name).all()
    
    # Проверяем, есть ли продукты для каждого типа
    component_types = []
    type_info = {}
    for pt in product_types:
        product_count = db.query(Product).filter_by(type_id=pt.id).count()
        type_info[pt.name] = {
            "product_count": product_count,
            "has_products": product_count > 0
        }
        if product_count > 0:
            component_types.append(pt.name)

    if not component_types:
        st.info("В базе данных есть типы продуктов, но пока нет ни одного продукта. Запустите парсинг DNS для заполнения базы.")
        return

    # Загружаем данные для всех типов параллельно
    with ThreadPoolExecutor() as executor:
        stats_futures = {ct: executor.submit(get_current_and_prev_avg, ct) for ct in component_types}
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

    cols = st.columns(len(component_types))
    for idx, ct in enumerate(component_types):
        with cols[idx]:
            st.markdown(f"<h3>{emojis.get(ct, '')} {ct}</h3>", unsafe_allow_html=True)
            stats_data = stats[ct]
            if stats_data:
                st.metric("Медианная цена (₽)", f"{stats_data['median_price_now']:.0f}",
                          delta=f"{stats_data['median_price_now'] - stats_data['median_price_prev']:.0f}",
                          delta_color="inverse")
                st.metric("Средний балл", f"{stats_data['score_now']:.0f}",
                          delta=f"{stats_data['score_now'] - stats_data['score_prev']:.0f}")
                st.metric("Средний Benefit", f"{stats_data['benefit_now']:.4f}",
                          delta=f"{stats_data['benefit_now'] - stats_data['benefit_prev']:.4f}")
                st.metric("Товаров (шт.)", stats_data['product_count'])
            else:
                st.info(f"Нет данных по {ct}")