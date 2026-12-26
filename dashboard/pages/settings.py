from datetime import datetime

import streamlit as st

from dnsight.config.settings import CATEGORY_MAPPING as CATEGORY_TO_TYPE
from dnsight.config.settings import DNS_CATEGORIES, PASSMARK_CATEGORY_TO_TYPE
from dnsight.core.backup import safe_create_backup
from dnsight.core.database import get_setting_json, set_setting_json  # noqa: F401, RUF100


def render(db):
    st.markdown(
        "<h2><i class='fas fa-cogs'></i> Настройки парсинга</h2>",
        unsafe_allow_html=True,
    )

    # --- Выбор категорий для парсинга DNS ---
    st.subheader("Категории для парсинга DNS")
    available_categories = [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES]

    # Загружаем текущие настройки
    current_dns = st.session_state.get(
        "selected_categories", [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES]
    )
    # Оставляем только категории, которые есть в доступных опциях
    current_dns = [c for c in current_dns if c in available_categories]

    col_sel1, col_sel2 = st.columns(2)
    with col_sel1:
        if st.button("Все", width="stretch", help="Выбрать все категории"):
            st.session_state.selected_categories = available_categories.copy()
            st.rerun()
    with col_sel2:
        if st.button("Ни одной", width="stretch", help="Снять выбор со всех категорий"):
            st.session_state.selected_categories = []
            st.rerun()

    selected_cats = st.multiselect(
        "Выберите категории для парсинга:",
        options=available_categories,
        default=current_dns,
        key="dns_category_multiselect",
        help="Категории, которые будут парситься при нажатии 'Только DNS' или 'Полный цикл'",
    )
    # Синхронизация с session_state и сохранение в БД
    if selected_cats != st.session_state.get("selected_categories", []):
        st.session_state.selected_categories = selected_cats
        from dnsight.core.database import set_setting_json

        set_setting_json("dns_selected_categories", selected_cats)

    st.caption(
        f"Выбрано: {len(st.session_state.get('selected_categories', []))} из {len(available_categories)}"
    )

    # --- Выбор категорий для PassMark ---
    st.subheader("Категории для обновления PassMark")
    available_passmark = list(PASSMARK_CATEGORY_TO_TYPE.keys())

    current_pm = st.session_state.get(
        "selected_passmark_categories", list(PASSMARK_CATEGORY_TO_TYPE.keys())
    )
    # Оставляем только категории, которые есть в доступных опциях
    current_pm = [c for c in current_pm if c in available_passmark]

    col_pm1, col_pm2 = st.columns(2)
    with col_pm1:
        if st.button(
            "Все", width="stretch", help="Выбрать все категории", key="pm_all"
        ):
            st.session_state.selected_passmark_categories = available_passmark.copy()
            st.rerun()
    with col_pm2:
        if st.button(
            "Ни одной",
            width="stretch",
            help="Снять выбор со всех категорий",
            key="pm_none",
        ):
            st.session_state.selected_passmark_categories = []
            st.rerun()

    selected_pm = st.multiselect(
        "Выберите категории для обновления PassMark:",
        options=available_passmark,
        default=current_pm,
        key="passmark_category_multiselect",
        help="Категории, которые будут обновляться при нажатии 'Только PassMark' или 'Полный цикл'",
    )
    # Синхронизация с session_state и сохранение в БД
    if selected_pm != st.session_state.get("selected_passmark_categories", []):
        st.session_state.selected_passmark_categories = selected_pm
        from dnsight.core.database import set_setting_json

        set_setting_json("passmark_selected_categories", selected_pm)

    st.caption(
        f"Выбрано: {len(st.session_state.get('selected_passmark_categories', []))} из {len(available_passmark)}"
    )

    # --- Ручной бэкап ---
    st.divider()
    st.subheader("Бэкап базы данных")
    if st.button("Создать бэкап сейчас", width="stretch"):
        with st.spinner("Создание бэкапа..."):
            success = safe_create_backup()
            if success:
                st.success("Бэкап успешно создан!")
            else:
                st.error("Ошибка при создании бэкапа (см. логи)")

    # Показать существующие бэкапы
    from pathlib import Path

    backup_dir = Path(__file__).resolve().parent.parent.parent / "backups"
    if backup_dir.exists():
        backups = sorted(
            backup_dir.glob("dnsight_*.db"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if backups:
            st.caption("Существующие бэкапы:")
            for b in backups:
                size_mb = b.stat().st_size / (1024 * 1024)
                mtime = datetime.fromtimestamp(b.stat().st_mtime).strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
                st.caption(f"• {b.name} — {size_mb:.1f} MB — {mtime}")
