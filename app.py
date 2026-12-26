import sys
from pathlib import Path
import time
import base64
import json
from datetime import timedelta
import os

from dnsight.core.logging import get_logger
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from dnsight.core.database import init_db, get_db, get_setting_json, set_setting_json
from dnsight.parsers.dns import DNSParser
from dnsight.workers.saver import save_product_and_attributes, mark_unseen_products_inactive
from dnsight.workers.update_passmark import update_passmark_scores
from dnsight.workers.recalc import recalculate_scores
from dnsight.config.settings import DNS_CATEGORIES, PASSMARK_CATEGORY_TO_TYPE, CATEGORY_MAPPING as CATEGORY_TO_TYPE
from dashboard.pages import summary, tables, diagnostics, forms, graphs, analytics, queries, selection, heatmaps, builds, build_assistant, settings, product_status

# Импорт функций бэкапа
from scripts.backup_db import create_backup, safe_create_backup

def get_image_base64(path):
    with open(path, "rb") as f:
        data = f.read()
    return base64.b64encode(data).decode()

logo_base64 = get_image_base64("static/logo.png")

st.set_page_config(page_title="Component Hunter", layout="wide", page_icon="static/favicon.ico", initial_sidebar_state="expanded")

st.markdown("""
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
    [data-testid="stSidebarHeader"] {
        display: none !important;
    }
    [data-testid="stSidebarUserContent"] {
        padding-top: 10px !important;
    }
    [class*="en7m6i63"] {
        display: none !important;
    }
    [data-testid="stMainBlockContainer"] {
        padding-top: 16px !important;
    }
    /* Темная тема - цифровой зеленый акцент */
    .stApp {
        background-color: #0a0a0a;
        color: #e0e0e0;
    }
    .stSidebar {
        background-color: #121212;
        border-right: 1px solid #2a2a2a;
    }
    .stSidebar .stSelectbox > div > div {
        background-color: #1a1a1a;
        color: #e0e0e0;
        border: 1px solid #2a2a2a;
    }
    .stButton > button {
        background-color: #1a1a1a;
        color: #e0e0e0;
        border: 1px solid #2a2a2a;
        border-radius: 4px;
    }
    .stButton > button:hover {
        background-color: #222222;
        border-color: #00ff41;
        color: #00ff41;
    }
    .stButton > button[kind="primary"] {
        background-color: #00ff41;
        color: #0a0a0a;
        border: none;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #00cc33;
    }
    .stTextInput > div > div > input {
        background-color: #1a1a1a;
        color: #e0e0e0;
        border: 1px solid #2a2a2a;
        border-radius: 4px;
    }
    .stSelectbox > div > div {
        background-color: #1a1a1a;
        color: #e0e0e0;
        border: 1px solid #2a2a2a;
    }
    .stNumberInput > div > div > input {
        background-color: #1a1a1a;
        color: #e0e0e0;
        border: 1px solid #2a2a2a;
    }
    .stDataFrame {
        background-color: #121212;
    }
    .stDataFrame table {
        background-color: #121212;
        color: #e0e0e0;
    }
    .stDataFrame th {
        background-color: #1a1a1a;
        color: #e0e0e0;
        border-bottom: 1px solid #2a2a2a;
    }
    .stDataFrame td {
        background-color: #121212;
        color: #e0e0e0;
        border-bottom: 1px solid #1f1f1f;
    }
    .stMetric {
        background-color: #121212;
        border: 1px solid #2a2a2a;
        border-radius: 4px;
        padding: 12px;
    }
    .stMetric > div {
        color: #e0e0e0;
    }
    .stMetric [data-testid="stMetricValue"] {
        color: #00ff41;
        font-size: 1.5rem;
    }
    .stExpander {
        background-color: #121212;
        border: 1px solid #2a2a2a;
        border-radius: 4px;
    }
    .stExpander > div > div {
        background-color: #121212;
        color: #e0e0e0;
    }
    .stTabs [data-baseweb="tab-list"] {
        background-color: #121212;
        border-bottom: 1px solid #2a2a2a;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #888888;
        border-bottom: 2px solid transparent;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        color: #00ff41;
        border-bottom: 2px solid #00ff41;
    }
    .stAlert {
        background-color: #1a1a1a;
        border: 1px solid #2a2a2a;
        border-radius: 4px;
    }
    .stSuccess {
        background-color: rgba(16, 185, 129, 0.1);
        border: 1px solid #10b981;
        color: #e0e0e0;
    }
    .stError {
        background-color: rgba(239, 68, 68, 0.1);
        border: 1px solid #ef4444;
        color: #e0e0e0;
    }
    .stWarning {
        background-color: rgba(245, 158, 11, 0.1);
        border: 1px solid #f59e0b;
        color: #e0e0e0;
    }
    .stInfo {
        background-color: rgba(6, 182, 212, 0.1);
        border: 1px solid #06b6d4;
        color: #e0e0e0;
    }
    h1, h2, h3, h4, h5, h6 {
        color: #e0e0e0;
    }
    .stMarkdown {
        color: #e0e0e0;
    }
    .stCaption {
        color: #888888;
    }
    /* Типографика - шрифт Inter */
    html, body, [class*="st"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        font-weight: 600;
        letter-spacing: -0.02em;
    }
    .stMarkdown, .stText, .stCaption {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    .stButton > button {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        font-weight: 500;
    }
    .stSelectbox > div > div {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    .stTextInput > div > div > input {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    /* Анимации и переходы */
    .stButton > button {
        transition: all 0.2s ease;
    }
    .stSelectbox > div > div {
        transition: all 0.2s ease;
    }
    .component-card {
        transition: all 0.2s ease;
    }
    .stMetric {
        transition: all 0.2s ease;
    }
    .stExpander {
        transition: all 0.2s ease;
    }
    .stTabs [data-baseweb="tab"] {
        transition: all 0.2s ease;
    }
    /* Плавное появление элементов */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(4px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .stContainer, .stMarkdown, .stDataFrame {
        animation: fadeIn 0.3s ease forwards;
    }
    /* Мультиселект-теги - цифровой зеленый вместо оранжевого */
    .stMultiSelect [data-baseweb="tag"] {
        background-color: #00ff41 !important;
        color: #0a0a0a !important;
        border: none !important;
    }
    .stMultiSelect [data-baseweb="tag"]:hover {
        background-color: #00cc33 !important;
    }
    /* Переключатель toggle - цифровой зеленый вместо оранжевого */
    .stSwitch [data-baseweb="switch"] > div[data-checked="true"] {
        background-color: #00ff41 !important;
    }
    .stSwitch [data-baseweb="switch"] > div[data-checked="true"] + div {
        background-color: #00ff41 !important;
    }
    /* Радио-кнопки - цифровой зеленый вместо оранжевого */
    .stRadio [data-baseweb="radio"] > div[data-checked="true"] > div:first-child {
        background-color: #00ff41 !important;
        border-color: #00ff41 !important;
    }
    .stRadio input[type="radio"]:checked + div {
        background-color: #00ff41 !important;
        border-color: #00ff41 !important;
    }
    .stRadio div[data-checked="true"] > div:first-child {
        background-color: #00ff41 !important;
        border-color: #00ff41 !important;
    }
    /* Убрать фон за текстом выбранного раздела */
    .stRadio [data-baseweb="radio"] > div[data-checked="true"] {
        background-color: transparent !important;
    }
    /* Вкладки - цифровое зеленое подчеркивание вместо оранжевого */
    .stTabs [data-baseweb="tab-list"] {
        border-bottom: none !important;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        border-bottom: 2px solid #00ff41 !important;
        color: #00ff41 !important;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
    /* Минималистичные карточки компонентов */
    .component-card {
        background-color: #121212;
        border: 1px solid #2a2a2a;
        border-radius: 6px;
        padding: 12px;
        margin-bottom: 8px;
        transition: all 0.2s ease;
    }
    .component-card:hover {
        border-color: #00ff41;
        background-color: #161616;
    }
    .component-card.selected {
        border-color: #00ff41;
        background-color: #1a1a1a;
        box-shadow: 0 0 12px rgba(0, 255, 65, 0.15);
    }
    .component-card .name {
        color: #e0e0e0;
        font-weight: 600;
        font-size: 0.95rem;
        margin-bottom: 4px;
    }
    .component-card .specs {
        color: #888888;
        font-size: 0.8rem;
        margin-bottom: 6px;
    }
    .component-card .price {
        color: #00ff41;
        font-weight: 700;
        font-size: 1rem;
    }
    .component-card .benefit {
        color: #888888;
        font-size: 0.8rem;
    }
    .component-card .indicator {
        font-size: 0.75rem;
        font-weight: 700;
        margin-bottom: 4px;
    }
    .component-card .indicator.ok { color: #10b981; }
    .component-card .indicator.warn { color: #f59e0b; }
    .component-card .indicator.conflict { color: #ef4444; }
    .component-card .indicator.fallback { color: #f59e0b; }
    /* Адаптивность для мобильных устройств */
    @media (max-width: 768px) {
        .stSidebar {
            width: 280px !important;
        }
        .stDataFrame {
            font-size: 0.8rem;
        }
        .stButton > button {
            width: 100%;
            margin-bottom: 4px;
        }
        .stColumns > div {
            width: 100% !important;
            flex: 1 1 100% !important;
        }
        .component-card {
            padding: 10px;
        }
        .stMetric {
            padding: 8px;
        }
        .stMetric [data-testid="stMetricValue"] {
            font-size: 1.2rem;
        }
    }
    @media (max-width: 480px) {
        .stSidebar {
            width: 240px !important;
        }
        .stDataFrame {
            font-size: 0.7rem;
        }
        .stMetric [data-testid="stMetricValue"] {
            font-size: 1rem;
        }
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css">
""", unsafe_allow_html=True)

init_db()
db = get_db()

# Инициализация состояния блокировки
if "busy" not in st.session_state:
    st.session_state.busy = False

# Инициализация состояния выбранных категорий для парсинга DNS (загрузка из БД)
if "selected_categories" not in st.session_state:
    st.session_state.selected_categories = get_setting_json("dns_selected_categories", 
                                                            [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES])

# Инициализация состояния выбранных категорий для PassMark (загрузка из БД)
if "selected_passmark_categories" not in st.session_state:
    st.session_state.selected_passmark_categories = get_setting_json("passmark_selected_categories",
                                                                      ["cpu", "gpu"])

# ------------------------------------------------------------------
# Функции с поддержкой прогресс-бара
# ------------------------------------------------------------------

def run_dns_parsing(progress_bar=None, text_callback=None, categories=None) -> set:
    """Парсинг DNS с обновлением прогресса."""
    # Бэкап перед парсингом
    safe_create_backup(text_callback)

    parser = None
    dashboard_logger = get_logger("dashboard", "logs/dashboard.log", mode='w')
    processed_types = set()

    if categories is None:
        categories = st.session_state.selected_categories
    
    total_categories = len(categories)

    if text_callback:
        text_callback(f"Всего категорий: {total_categories}")

    start_time = time.time()
    total_products_processed = 0

    try:
        parser = DNSParser(headless=False)
        if parser.driver is None:
            dashboard_logger.error("Не удалось инициализировать драйвер Chrome. Парсинг DNS невозможен.")
            if text_callback:
                text_callback("[!] Chrome не найден. Установите Google Chrome для парсинга DNS.")
            st.cache_data.clear()
            return set()
        for idx_cat, cat_key in enumerate(categories, 1):
            type_name = CATEGORY_TO_TYPE[cat_key]
            if text_callback:
                text_callback(f"DNS: {cat_key} ({idx_cat}/{total_categories})")

            # Clear seen products for this category
            from dnsight.workers.saver import clear_seen_products
            clear_seen_products()

            try:
                products = parser.parse_category(cat_key)
            except Exception as e:
                dashboard_logger.error(f"Ошибка парсинга {cat_key}: {e}")
                if text_callback:
                    text_callback(f"[!] Ошибка: {e}")
                continue

            processed_types.add(type_name)
            total_products = len(products)
            if text_callback:
                text_callback(f"Найдено {total_products} товаров в {cat_key}")

            for idx_prod, prod in enumerate(products, 1):
                try:
                    specs = parser.parse_product_details(prod['url'])
                    save_product_and_attributes(db, type_name, prod['name'], prod['url'], prod['price'], specs)
                except ValueError as ve:
                    dashboard_logger.warning(f"Пропуск продукта {prod.get('name', 'unknown')}: {ve}")
                    if text_callback:
                        text_callback(f"! Пропуск: {prod.get('name', 'unknown')[:50]} — {ve}")
                    continue
                except Exception as e:
                    dashboard_logger.error(f"Ошибка обработки {prod.get('name', 'unknown')}: {e}")
                    if text_callback:
                        text_callback(f"! Ошибка: {prod.get('name', 'unknown')[:50]} — {e}")
                    continue

                total_products_processed += 1
                elapsed_total = time.time() - start_time
                avg_time_per_item = elapsed_total / total_products_processed if total_products_processed > 0 else 0
                remaining_in_category = total_products - idx_prod
                eta_seconds = avg_time_per_item * remaining_in_category
                eta_str = str(timedelta(seconds=int(eta_seconds))) if eta_seconds > 0 else "< 1 сек"

                category_progress = idx_prod / total_products
                overall_progress = (idx_cat - 1 + category_progress) / total_categories
                overall_progress = min(overall_progress, 1.0)

                if progress_bar:
                    progress_bar.progress(overall_progress)
                if text_callback:
                    text_callback(f"Обработано {total_products_processed} товаров, осталось ~{remaining_in_category} в категории, ETA: {eta_str}")

                time.sleep(0.1)

            # Mark unseen products as inactive for this category
            mark_unseen_products_inactive(db, type_name)

    except Exception as e:
        dashboard_logger.exception("Критическая ошибка в DNS")
        if text_callback:
            text_callback(f"[!] Критическая ошибка: {e}")
        raise
    finally:
        if parser:
            parser.close()
            dashboard_logger.info("Драйвер закрыт")
        else:
            dashboard_logger.warning("Парсер не был создан, закрытие пропущено")

    if text_callback:
        text_callback("[OK] DNS завершён")
    dashboard_logger.info("Парсинг DNS завершён")
    st.cache_data.clear()
    return processed_types

def run_passmark_update(update_cpu=True, update_gpu=True, progress_bar=None, text_callback=None):
    """Обновление PassMark с прогрессом."""
    # Бэкап перед обновлением PassMark
    safe_create_backup(text_callback)

    if not update_cpu and not update_gpu:
        if text_callback:
            text_callback("PassMark пропущен (нет CPU/GPU)")
        return
    if text_callback:
        text_callback("Обновление PassMark...")
    try:
        update_passmark_scores(headless=False, update_cpu=update_cpu, update_gpu=update_gpu)
        if text_callback:
            text_callback("[OK] PassMark обновлён")
        st.cache_data.clear()
    except Exception as e:
        if text_callback:
            text_callback(f"[!] Ошибка PassMark: {e}")
        raise

def run_recalc_scores(progress_bar=None, text_callback=None):
    """Пересчёт баллов с прогрессом."""
    # Бэкап перед пересчётом
    safe_create_backup(text_callback)

    if text_callback:
        text_callback("Пересчёт баллов...")
    try:
        recalculate_scores(progress_bar=progress_bar, text_callback=text_callback)
        if text_callback:
            text_callback("[OK] Пересчёт завершён")
        st.cache_data.clear()
    except Exception as e:
        if text_callback:
            text_callback(f"[!] Ошибка пересчёта: {e}")
        raise

def run_full_update():
    """Полный цикл с единым прогресс-баром."""
    progress_bar = st.progress(0)
    status_text = st.empty()
    status_text.text("Начинаем полный цикл...")

    try:
        st.session_state.busy = True

        # Этап 1: DNS
        status_text.text("Запуск DNS...")
        processed = run_dns_parsing(progress_bar=progress_bar, text_callback=status_text.text, categories=st.session_state.selected_categories)

        # Этап 2: PassMark (если есть CPU/GPU)
        update_cpu = "CPU" in processed
        update_gpu = "GPU" in processed
        if update_cpu or update_gpu:
            status_text.text("Запуск PassMark...")
            run_passmark_update(update_cpu=update_cpu, update_gpu=update_gpu, text_callback=status_text.text)
        else:
            status_text.text("PassMark пропущен (нет CPU/GPU)")

        # Этап 3: Пересчёт
        status_text.text("Запуск пересчёта баллов...")
        run_recalc_scores(progress_bar=progress_bar, text_callback=status_text.text)

        progress_bar.progress(1.0)
        status_text.text("[OK] Полный цикл завершён!")
        st.success("[OK] Полный цикл успешно выполнен!")
    except Exception as e:
        status_text.text(f"[!] Ошибка: {e}")
        st.error(f"[!] Ошибка: {e}")
    finally:
        st.session_state.busy = False
        st.rerun()

# ------------------------------------------------------------------
# Боковая панель
# ------------------------------------------------------------------
with st.sidebar:
    st.markdown(f"""
    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 20px;">
        <img src="data:image/png;base64,{logo_base64}" width="100" style="vertical-align: middle;">
        <h1 style="margin: 0; vertical-align: middle; font-size: 2rem;">Component Hunter</h1>
    </div>
    """, unsafe_allow_html=True)

    # Индикатор выбранных категорий
    dns_count = len(st.session_state.get("selected_categories", []))
    dns_total = len([k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES])
    pm_count = len(st.session_state.get("selected_passmark_categories", []))
    pm_total = len(list(PASSMARK_CATEGORY_TO_TYPE.keys()))
    
    st.caption("DNS: " + str(dns_count) + "/" + str(dns_total) + " категорий" if dns_count == dns_total else "DNS: " + str(dns_count) + "/" + str(dns_total) + " категорий")
    st.caption("PassMark: " + str(pm_count) + "/" + str(pm_total) + " категорий")

    st.header("Управление")

    # Кнопка "Полный цикл"
    if st.button("Полный цикл", width='stretch', disabled=st.session_state.busy):
        run_full_update()

    # Кнопка "Только DNS"
    if st.button("Только DNS", width='stretch', disabled=st.session_state.busy):
        progress_bar = st.progress(0)
        status_text = st.empty()
        status_text.text("Начинаем парсинг DNS...")
        try:
            st.session_state.busy = True
            run_dns_parsing(progress_bar=progress_bar, text_callback=status_text.text, categories=st.session_state.selected_categories)
            progress_bar.progress(1.0)
            status_text.text("[OK] DNS завершён")
            st.success("[OK] Парсинг DNS завершён!")
        except Exception as e:
            status_text.text(f"[!] Ошибка: {e}")
            st.error(f"[!] Ошибка: {e}")
        finally:
            st.session_state.busy = False
            st.rerun()

    # Кнопка "Только PassMark"
    if st.button("Только PassMark", width='stretch', disabled=st.session_state.busy):
        progress_bar = st.progress(0)
        status_text = st.empty()
        status_text.text("Начинаем обновление PassMark...")
        try:
            st.session_state.busy = True
            run_passmark_update(update_cpu=True, update_gpu=True, text_callback=status_text.text)
            progress_bar.progress(1.0)
            status_text.text("[OK] PassMark обновлён")
            st.success("[OK] PassMark обновлён!")
        except Exception as e:
            status_text.text(f"[!] Ошибка: {e}")
            st.error(f"[!] Ошибка: {e}")
        finally:
            st.session_state.busy = False
            st.rerun()

    # Кнопка "Расчёт баллов"
    if st.button("Расчёт баллов", width='stretch', disabled=st.session_state.busy):
        progress_bar = st.progress(0)
        status_text = st.empty()
        status_text.text("Начинаем пересчёт...")
        try:
            st.session_state.busy = True
            run_recalc_scores(progress_bar=progress_bar, text_callback=status_text.text)
            progress_bar.progress(1.0)
            status_text.text("[OK] Пересчёт завершён!")
            st.success("[OK] Пересчёт баллов завершён!")
        except Exception as e:
            status_text.text(f"[!] Ошибка: {e}")
            st.error(f"[!] Ошибка: {e}")
        finally:
            st.session_state.busy = False
            st.rerun()

    st.markdown("---")

    # Инициализация состояния выбранной страницы
    if "selected_page" not in st.session_state:
        st.session_state.selected_page = "Сводка"

    # Список страниц
    pages = ["Сводка", "Таблицы", "Диагностика", "Формы", "Графики",
             "Аналитика", "Запросы", "Подбор компонентов", "Тепловые карты", "ПК-подбор", "Ассистент сборки", "Настройки", "Статус товаров"]

    # Быстрый поиск по страницам
    page_search = st.text_input("Поиск раздела", placeholder="Начните вводить название...", key="page_search")
    if page_search:
        filtered_pages = [p for p in pages if page_search.lower() in p.lower()]
    else:
        filtered_pages = pages

    # Radio с синхронизацией с session_state
    selected = st.radio(
        "Выберите раздел",
        filtered_pages,
        index=0 if st.session_state.selected_page not in filtered_pages else filtered_pages.index(st.session_state.selected_page),
        key="selected_page_radio"
    )
    # Обновляем session_state при изменении
    st.session_state.selected_page = selected

# ------------------------------------------------------------------
# Рендеринг выбранной страницы
# ------------------------------------------------------------------
selected_page = st.session_state.selected_page

if selected_page == "Сводка":
    summary.render(db)
elif selected_page == "Таблицы":
    tables.render(db)
elif selected_page == "Диагностика":
    diagnostics.render(db)
elif selected_page == "Формы":
    forms.render(db)
elif selected_page == "Графики":
    graphs.render(db)
elif selected_page == "Аналитика":
    analytics.render(db)
elif selected_page == "Запросы":
    queries.render(db)
elif selected_page == "Подбор компонентов":
    selection.render(db)
elif selected_page == "Тепловые карты":
    heatmaps.render(db)
elif selected_page == "ПК-подбор":
    builds.render(db)
elif selected_page == "Ассистент сборки":
    build_assistant.render(db)
elif selected_page == "Настройки":
    settings.render(db)
elif selected_page == "Статус товаров":
    product_status.render(db)

# Закрываем сессию БД в конце скрипта
db.close()