"""
Страница просмотра аудит-лога изменений (Эпик 12.4).
Отображает историю изменений в БД: кто, когда, что изменил.
"""

import json
from datetime import UTC, datetime

import pandas as pd
import streamlit as st
from sqlalchemy.orm import Session

from dnsight.core.models import ChangeLog


def _format_action(action: str) -> str:
    """Человекочитаемое название действия."""
    return {
        "INSERT": "Создание",
        "UPDATE": "Изменение",
        "DELETE": "Удаление",
    }.get(action, action)


def render(db: Session):
    st.markdown(
        "<h2><i class='fas fa-history'></i> История изменений</h2>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "Аудит-лог изменений в базе данных: создание, изменение и удаление записей."
    )

    # Фильтры
    col1, col2, col3 = st.columns(3)

    with col1:
        tables = db.query(ChangeLog.table_name).distinct().all()
        table_options = ["Все"] + sorted([t[0] for t in tables])
        selected_table = st.selectbox(
            "Таблица", options=table_options, key="cl_table"
        )

    with col2:
        actions = db.query(ChangeLog.action).distinct().all()
        action_options = ["Все"] + sorted([a[0] for a in actions])
        selected_action = st.selectbox(
            "Действие", options=action_options, key="cl_action"
        )

    with col3:
        limit_options = [50, 100, 200, 500]
        selected_limit = st.selectbox(
            "Записей на странице", options=limit_options, key="cl_limit", index=1
        )

    # Запрос с фильтрами
    query = db.query(ChangeLog).order_by(ChangeLog.changed_at.desc())

    if selected_table != "Все":
        query = query.filter_by(table_name=selected_table)

    if selected_action != "Все":
        query = query.filter_by(action=selected_action)

    logs = query.limit(selected_limit).all()

    if not logs:
        st.info("Нет записей в аудит-логе.")
        return

    st.caption(f"Показано записей: {len(logs)}")

    # Таблица логов
    rows = []
    for log in logs:
        try:
            old_vals = json.loads(log.old_values) if log.old_values else {}
        except (json.JSONDecodeError, TypeError):
            old_vals = {}
        try:
            new_vals = json.loads(log.new_values) if log.new_values else {}
        except (json.JSONDecodeError, TypeError):
            new_vals = {}

        # Краткое описание изменения
        if log.action == "INSERT":
            changed_fields = ", ".join(new_vals.keys()) if new_vals else "—"
            description = f"Создана запись: {changed_fields}"
        elif log.action == "DELETE":
            changed_fields = ", ".join(old_vals.keys()) if old_vals else "—"
            description = f"Удалена запись: {changed_fields}"
        else:
            changed_fields = ", ".join(new_vals.keys()) if new_vals else "—"
            description = f"Изменены поля: {changed_fields}"

        rows.append(
            {
                "Время": log.changed_at.strftime("%d.%m.%Y %H:%M:%S")
                if log.changed_at
                else "—",
                "Таблица": log.table_name,
                "ID записи": log.record_id,
                "Действие": _format_action(log.action),
                "Изменения": description,
            }
        )

    df = pd.DataFrame(rows)
    st.dataframe(df, width="stretch", hide_index=True)

    # Детали выбранной записи
    st.markdown("---")
    st.subheader("Детали изменения")

    log_ids = [str(l.id) for l in logs]
    selected_log_id = st.selectbox(
        "Выберите запись для просмотра деталей",
        options=["—"] + log_ids,
        key="cl_detail",
    )

    if selected_log_id != "—":
        log = db.query(ChangeLog).filter_by(id=int(selected_log_id)).first()
        if log:
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Таблица:** {log.table_name}")
                st.write(f"**ID записи:** {log.record_id}")
                st.write(f"**Действие:** {_format_action(log.action)}")
                st.write(f"**Время:** {log.changed_at}")
                st.write(f"**Кем изменено:** {log.changed_by or '—'}")

            with col2:
                st.write("**Старые значения:**")
                if log.old_values:
                    old_vals = json.loads(log.old_values)
                    for k, v in old_vals.items():
                        st.write(f"• {k}: {v}")
                else:
                    st.write("—")

                st.write("**Новые значения:**")
                if log.new_values:
                    new_vals = json.loads(log.new_values)
                    for k, v in new_vals.items():
                        st.write(f"• {k}: {v}")
                else:
                    st.write("—")