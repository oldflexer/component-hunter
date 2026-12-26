import sys
from pathlib import Path
import time
import base64
import json
from datetime import timedelta
import os
import mimetypes
# Streamlit serves static files via mimetypes.guess_type(); without registration
# .woff2/.woff/.ttf get application/octet-stream + nosniff, and the browser
# refuses to load the fonts (Font Awesome icons render as tofu squares).
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("font/woff", ".woff")
mimetypes.add_type("font/ttf", ".ttf")

from dnsight.core.logging import get_logger
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import logging
# Streamlit logs "missing ScriptRunContext" when @st.cache_data is called from
# worker threads (ThreadPoolExecutor). The warning is officially safe to ignore
# ("can be ignored when running in bare mode"), so silence only this logger.
# NOTE: must run AFTER importing streamlit, because streamlit resets logger levels on import.
logging.getLogger("streamlit.runtime.scriptrunner_utils.script_run_context").setLevel(logging.ERROR)
from dnsight.core.database import init_db, get_db, get_setting_json, set_setting_json
from dnsight.parsers.dns import DNSParser
from dnsight.workers.saver import save_product_and_attributes, mark_unseen_products_inactive
from dnsight.workers.update_passmark import update_passmark_scores
from dnsight.workers.recalc import recalculate_scores
from dnsight.config.settings import DNS_CATEGORIES, PASSMARK_CATEGORY_TO_TYPE, CATEGORY_MAPPING as CATEGORY_TO_TYPE
from dashboard.pages import summary, tables, diagnostics, forms, graphs, analytics, queries, selection, heatmaps, builds, build_assistant, settings, product_status, change_log

# Импорт функций бэкапа
from dnsight.core.backup import create_backup, safe_create_backup

def get_image_base64(path):
    with open(path, "rb") as f:
        data = f.read()
    return base64.b64encode(data).decode()

try:
    logo_base64 = get_image_base64("static/logo.png")
except FileNotFoundError:
    logo_base64 = ""
    st.warning("Файл static/logo.png не найден. Логотип не будет отображаться.")

st.set_page_config(page_title="Component Hunter", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="stylesheet" href="app/static/vendor/inter/inter.inline.css">
""", unsafe_allow_html=True)

# Загрузка внешнего CSS
with open("static/style.css", "r", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.markdown("""
<link rel="stylesheet" href="app/static/vendor/fontawesome/all.inline.css">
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
    dashboard_logger = get_logger("dashboard", "logs/dashboard.log", mode='a')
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
        if parser.ensure_driver() is None:
            dashboard_logger.error("Не удалось инициализировать драйвер Chrome. Парсинг DNS невозможен.")
            if text_callback:
                text_callback("[!] Chrome не найден. Установите Google Chrome для парсинга DNS.")
                text_callback("    Скачайте Chrome: https://www.google.com/chrome/")
            st.cache_data.clear()
            return set()
            # Clear seen products once before parsing all categories
            from dnsight.workers.saver import clear_seen_products
            clear_seen_products()

        for idx_cat, cat_key in enumerate(categories, 1):
            type_name = CATEGORY_TO_TYPE[cat_key]
            if text_callback:
                text_callback(f"DNS: {cat_key} ({idx_cat}/{total_categories})")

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
                    save_product_and_attributes(
                        db, type_name, prod['name'], prod['url'], prod['price'], specs,
                        image_url=prod.get('image_url'),
                    )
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

            # Mark unseen products as inactive for each parsed type
            for processed_type in processed_types:
                mark_unseen_products_inactive(db, processed_type)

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
        text_callback("DNS завершён")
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
            text_callback("PassMark обновлён")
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
        recalculate_scores(db, progress_bar=progress_bar, text_callback=text_callback)
        if text_callback:
            text_callback("Пересчёт завершён")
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
        status_text.text("Полный цикл завершён!")
        st.success("Полный цикл успешно выполнен!")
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

    # Инициализация состояния активной кнопки управления
    if "active_management_button" not in st.session_state:
        st.session_state.active_management_button = None

    # Кнопки управления в одну строку
    cols = st.columns(4)

    # Кнопка "ПЦ" (Полный цикл)
    is_full_cycle = st.session_state.active_management_button == "ПЦ"
    with cols[0]:
        if st.button("ПЦ", use_container_width=True, disabled=st.session_state.busy,
                     type="primary" if is_full_cycle else "secondary",
                     key="mgmt_full_cycle", help="Полный цикл"):
            st.session_state.active_management_button = "ПЦ"
            run_full_update()

    # Кнопка "DNS" (Только DNS)
    is_dns = st.session_state.active_management_button == "DNS"
    with cols[1]:
        if st.button("DNS", use_container_width=True, disabled=st.session_state.busy,
                     type="primary" if is_dns else "secondary",
                     key="mgmt_dns", help="Только DNS"):
            st.session_state.active_management_button = "DNS"
            progress_bar = st.progress(0)
            status_text = st.empty()
            status_text.text("Начинаем парсинг DNS...")
            try:
                st.session_state.busy = True
                run_dns_parsing(progress_bar=progress_bar, text_callback=status_text.text, categories=st.session_state.selected_categories)
                progress_bar.progress(1.0)
                status_text.text("DNS завершён")
                st.success("Парсинг DNS завершён!")
            except Exception as e:
                status_text.text(f"[!] Ошибка: {e}")
                st.error(f"[!] Ошибка: {e}")
            finally:
                st.session_state.busy = False
                st.rerun()

    # Кнопка "PM" (Только PassMark)
    is_passmark = st.session_state.active_management_button == "PM"
    with cols[2]:
        if st.button("PM", use_container_width=True, disabled=st.session_state.busy,
                     type="primary" if is_passmark else "secondary",
                     key="mgmt_passmark", help="Только PassMark"):
            st.session_state.active_management_button = "PM"
            progress_bar = st.progress(0)
            status_text = st.empty()
            status_text.text("Начинаем обновление PassMark...")
            try:
                st.session_state.busy = True
                run_passmark_update(update_cpu=True, update_gpu=True, text_callback=status_text.text)
                progress_bar.progress(1.0)
                status_text.text("PassMark обновлён")
                st.success("PassMark обновлён!")
            except Exception as e:
                status_text.text(f"[!] Ошибка: {e}")
                st.error(f"[!] Ошибка: {e}")
            finally:
                st.session_state.busy = False
                st.rerun()

    # Кнопка "РБ" (Расчёт баллов)
    is_recalc = st.session_state.active_management_button == "РБ"
    with cols[3]:
        if st.button("РБ", use_container_width=True, disabled=st.session_state.busy,
                     type="primary" if is_recalc else "secondary",
                     key="mgmt_recalc", help="Расчёт баллов"):
            st.session_state.active_management_button = "РБ"
            progress_bar = st.progress(0)
            status_text = st.empty()
            status_text.text("Начинаем пересчёт...")
            try:
                st.session_state.busy = True
                run_recalc_scores(progress_bar=progress_bar, text_callback=status_text.text)
                progress_bar.progress(1.0)
                status_text.text("Пересчёт завершён!")
                st.success("Пересчёт баллов завершён!")
            except Exception as e:
                status_text.text(f"[!] Ошибка: {e}")
                st.error(f"[!] Ошибка: {e}")
            finally:
                st.session_state.busy = False
                st.rerun()

    st.markdown("---")

    st.header("Разделы")

    # Инициализация состояния выбранной страницы
    if "selected_page" not in st.session_state:
        st.session_state.selected_page = "Сводка"

    # Список страниц с нумерацией и описаниями
    pages_config = [
        ("Сводка", "Общая статистика и сводка"),
        ("Таблицы", "Просмотр таблиц БД"),
        ("Диагностика", "Диагностика данных"),
        ("Формы", "Формы ввода данных"),
        ("Графики", "Графики и визуализация"),
        ("Аналитика", "Аналитические отчёты"),
        ("Запросы", "SQL запросы к БД"),
        ("Подбор компонентов", "Подбор комплектующих"),
        ("Тепловые карты", "Тепловые карты совместимости"),
        ("ПК-подбор", "Подбор конфигурации ПК"),
        ("Ассистент сборки", "Ассистент сборки ПК"),
        ("Настройки", "Настройки приложения"),
        ("Статус товаров", "Статус и управление товарами"),
        ("История изменений", "Аудит-лог изменений в БД"),
    ]

    # Навигация по разделам — стандартные кнопки Streamlit без скруглений
    page_names = [name for name, _ in pages_config]

    # Инициализация состояния выбранной страницы (только при первом запуске)
    if "selected_page" not in st.session_state:
        st.session_state.selected_page = "Сводка"

    st.markdown('<div class="section-nav">', unsafe_allow_html=True)
    for name in page_names:
        is_selected = st.session_state.selected_page == name
        if st.button(
            name,
            key=f"nav_{name}",
            use_container_width=True,
            type="primary" if is_selected else "secondary",
        ):
            st.session_state.selected_page = name
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------------------------------------
# Рендеринг выбранной страницы
# ------------------------------------------------------------------
selected_page = st.session_state.selected_page

try:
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
    elif selected_page == "История изменений":
        change_log.render(db)

    # Переинжектим CSS в конце, чтобы перебить стили Streamlit (Emotion CSS загружается позже)
    try:
        with open("static/style.css", "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning("Файл static/style.css не найден. Стили могут отображаться некорректно.")
finally:
    # Закрываем сессию БД в конце скрипта
    db.close()