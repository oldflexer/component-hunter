import sys
from pathlib import Path
import time
import base64
import json
from datetime import timedelta

from dnsight.core.logging import get_logger
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from dnsight.core.database import init_db, get_db, get_setting_json, set_setting_json
from dnsight.parsers.dns import DNSParser
from dnsight.workers.saver import save_product_and_attributes
from dnsight.workers.update_passmark import update_passmark_scores
from dnsight.workers.recalc import recalculate_scores
from dnsight.config.settings import DNS_CATEGORIES, PASSMARK_CATEGORY_TO_TYPE
from dashboard.pages import summary, tables, diagnostics, forms, graphs, analytics, queries, selection, heatmaps, builds, settings
from dnsight.config.settings import CATEGORY_MAPPING as CATEGORY_TO_TYPE

# Импорт функций бэкапа
from scripts.backup_db import create_backup, safe_create_backup

def get_image_base64(path):
    with open(path, "rb") as f:
        data = f.read()
    return base64.b64encode(data).decode()

logo_base64 = get_image_base64("static/logo.png")

st.set_page_config(page_title="Component Hunter", layout="wide", page_icon="static/favicon.ico")

st.markdown("""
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
</style>
""", unsafe_allow_html=True)

st.markdown("""
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css">
""", unsafe_allow_html=True)

init_db()
db = get_db()

# Автоматический бэкап при запуске приложения
safe_create_backup()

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
        for idx_cat, cat_key in enumerate(categories, 1):
            type_name = CATEGORY_TO_TYPE[cat_key]
            if text_callback:
                text_callback(f"DNS: {cat_key} ({idx_cat}/{total_categories})")

            try:
                products = parser.parse_category(cat_key)
            except Exception as e:
                dashboard_logger.error(f"Ошибка парсинга {cat_key}: {e}")
                if text_callback:
                    text_callback(f"❌ Ошибка: {e}")
                continue

            processed_types.add(type_name)
            total_products = len(products)
            if text_callback:
                text_callback(f"Найдено {total_products} товаров в {cat_key}")

            for idx_prod, prod in enumerate(products, 1):
                try:
                    specs = parser.parse_product_details(prod['url'])
                    save_product_and_attributes(db, type_name, prod['name'], prod['url'], prod['price'], specs)
                except Exception as e:
                    dashboard_logger.error(f"Ошибка обработки {prod['name']}: {e}")
                    if text_callback:
                        text_callback(f"⚠️ Ошибка: {e}")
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

    except Exception as e:
        dashboard_logger.exception("Критическая ошибка в DNS")
        if text_callback:
            text_callback(f"❌ Критическая ошибка: {e}")
        raise
    finally:
        if parser:
            parser.close()
            dashboard_logger.info("Драйвер закрыт")
        else:
            dashboard_logger.warning("Парсер не был создан, закрытие пропущено")

    if text_callback:
        text_callback("✅ DNS завершён")
    dashboard_logger.info("Парсинг DNS завершён")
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
            text_callback("✅ PassMark обновлён")
    except Exception as e:
        if text_callback:
            text_callback(f"❌ Ошибка PassMark: {e}")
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
            text_callback("✅ Пересчёт завершён")
    except Exception as e:
        if text_callback:
            text_callback(f"❌ Ошибка пересчёта: {e}")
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
        status_text.text("✅ Полный цикл завершён!")
        st.success("✅ Полный цикл успешно выполнен!")
    except Exception as e:
        status_text.text(f"❌ Ошибка: {e}")
        st.error(f"❌ Ошибка: {e}")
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
    
    st.caption(f"🌐 DNS: {dns_count}/{dns_count} категорий" if dns_count == dns_total else f"🌐 DNS: {dns_count}/{dns_total} категорий")
    st.caption(f"📊 PassMark: {pm_count}/{pm_total} категорий")
    
    # Ссылка на страницу настроек
    if st.button("⚙️ Настроить категории", width='stretch', key="sidebar_settings_link"):
        st.session_state.selected_page = "Настройки"
        st.rerun()

    # Инициализация флагов подтверждения для деструктивных действий
    if "confirm_full_cycle" not in st.session_state:
        st.session_state.confirm_full_cycle = False
    if "confirm_dns_only" not in st.session_state:
        st.session_state.confirm_dns_only = False
    if "confirm_passmark_only" not in st.session_state:
        st.session_state.confirm_passmark_only = False
    if "confirm_recalc_only" not in st.session_state:
        st.session_state.confirm_recalc_only = False

    # Функция для отображения диалога подтверждения
    def show_confirm_dialog(action_name: str, action_key: str, callback):
        if st.session_state.get(action_key, False):
            st.warning(f"⚠️ Подтвердите запуск: **{action_name}**")
            col_yes, col_no = st.columns(2)
            with col_yes:
                if st.button("✅ Да, запустить", key=f"confirm_yes_{action_key}", width='stretch'):
                    st.session_state[action_key] = False
                    callback()
            with col_no:
                if st.button("❌ Отмена", key=f"confirm_no_{action_key}", width='stretch'):
                    st.session_state[action_key] = False
                    st.rerun()
            st.stop()

    # Проверка подтверждений перед рендерингом кнопок
    show_confirm_dialog("Полный цикл", "confirm_full_cycle", run_full_update)
    show_confirm_dialog("Только DNS", "confirm_dns_only", lambda: None)
    show_confirm_dialog("Только PassMark", "confirm_passmark_only", lambda: None)
    show_confirm_dialog("Расчёт баллов", "confirm_recalc_only", lambda: None)

    st.header("Управление")

    # Кнопка "Полный цикл"
    if st.button("🔄 Полный цикл", width='stretch', disabled=st.session_state.busy):
        st.session_state.confirm_full_cycle = True
        st.rerun()

    # Кнопка "Только DNS"
    if st.button("🔸 Только DNS", width='stretch', disabled=st.session_state.busy):
        st.session_state.confirm_dns_only = True
        st.rerun()
# Обработка подтверждения "Только DNS"
    if st.session_state.confirm_dns_only:
        st.warning("⚠️ Подтвердите запуск: **Только DNS**")
        col_yes, col_no = st.columns(2)
        with col_yes:
            if st.button("✅ Да, запустить", key="confirm_yes_dns_only", width='stretch'):
                st.session_state.confirm_dns_only = False
                progress_bar = st.progress(0)
                status_text = st.empty()
                status_text.text("Начинаем парсинг DNS...")
                try:
                    st.session_state.busy = True
                    run_dns_parsing(progress_bar=progress_bar, text_callback=status_text.text, categories=st.session_state.selected_categories)
                    progress_bar.progress(1.0)
                    status_text.text("✅ DNS завершён")
                    st.success("✅ Парсинг DNS завершён!")
                except Exception as e:
                    status_text.text(f"❌ Ошибка: {e}")
                    st.error(f"❌ Ошибка: {e}")
                finally:
                    st.session_state.busy = False
                    st.rerun()
        with col_no:
            if st.button("❌ Отмена", key="confirm_no_dns_only", width='stretch'):
                st.session_state.confirm_dns_only = False
                st.rerun()
        st.stop()

    # Кнопка "Только PassMark"
    if st.button("🔥 Только PassMark", width='stretch', disabled=st.session_state.busy):
        st.session_state.confirm_passmark_only = True
        st.rerun()

    # Обработка подтверждения "Только PassMark"
    if st.session_state.confirm_passmark_only:
        st.warning("⚠️ Подтвердите запуск: **Только PassMark**")
        col_yes, col_no = st.columns(2)
        with col_yes:
            if st.button("✅ Да, запустить", key="confirm_yes_passmark_only", width='stretch'):
                st.session_state.confirm_passmark_only = False
                progress_bar = st.progress(0)
                status_text = st.empty()
                status_text.text("Начинаем обновление PassMark...")
                try:
                    st.session_state.busy = True
                    run_passmark_update(update_cpu=True, update_gpu=True, text_callback=status_text.text)
                    progress_bar.progress(1.0)
                    status_text.text("✅ PassMark обновлён")
                    st.success("✅ PassMark обновлён!")
                except Exception as e:
                    status_text.text(f"❌ Ошибка: {e}")
                    st.error(f"❌ Ошибка: {e}")
                finally:
                    st.session_state.busy = False
                    st.rerun()
        with col_no:
            if st.button("❌ Отмена", key="confirm_no_passmark_only", width='stretch'):
                st.session_state.confirm_passmark_only = False
                st.rerun()
        st.stop()

    # Кнопка "Расчёт баллов"
    if st.button("🧮 Расчёт баллов", width='stretch', disabled=st.session_state.busy):
        st.session_state.confirm_recalc_only = True
        st.rerun()

    # Обработка подтверждения "Расчёт баллов"
    if st.session_state.confirm_recalc_only:
        st.warning("⚠️ Подтвердите запуск: **Расчёт баллов**")
        col_yes, col_no = st.columns(2)
        with col_yes:
            if st.button("✅ Да, запустить", key="confirm_yes_recalc_only", width='stretch'):
                st.session_state.confirm_recalc_only = False
                progress_bar = st.progress(0)
                status_text = st.empty()
                status_text.text("Начинаем пересчёт...")
                try:
                    st.session_state.busy = True
                    run_recalc_scores(progress_bar=progress_bar, text_callback=status_text.text)
                    progress_bar.progress(1.0)
                    status_text.text("✅ Пересчёт завершён!")
                    st.success("✅ Пересчёт баллов завершён!")
                except Exception as e:
                    status_text.text(f"❌ Ошибка: {e}")
                    st.error(f"❌ Ошибка: {e}")
                finally:
                    st.session_state.busy = False
                    st.rerun()
        with col_no:
            if st.button("❌ Отмена", key="confirm_no_recalc_only", width='stretch'):
                st.session_state.confirm_recalc_only = False
                st.rerun()
        st.stop()

    st.markdown("---")

    # Инициализация состояния выбранной страницы
    if "selected_page" not in st.session_state:
        st.session_state.selected_page = "Сводка"

    # Список страниц
    pages = ["Сводка", "Таблицы", "Диагностика", "Формы", "Графики",
             "Аналитика", "Запросы", "Подбор компонентов", "Тепловые карты", "ПК-подбор", "Настройки"]

    # Radio с синхронизацией с session_state
    selected = st.radio(
        "Выберите раздел",
        pages,
        index=pages.index(st.session_state.selected_page),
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
elif selected_page == "Настройки":
    settings.render(db)