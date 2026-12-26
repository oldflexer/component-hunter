import pandas as pd
import streamlit as st
from sqlalchemy.orm import Session

from dashboard.utils import render_delete_confirmation
from dnsight.core.database import SessionLocal
from dnsight.core.models import (
    Attribute,
    AttributeValue,
    BenefitHistory,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)


def get_table_data(
    table_name: str, limit: int | None = None, offset: int | None = None
):
    """Загружает данные таблицы с поддержкой пагинации на уровне SQL.

    Args:
        table_name: Имя таблицы для загрузки.
        limit: Максимальное количество строк (None = все).
        offset: Смещение для пропуска строк (None = с начала).

    Returns:
        Список словарей с данными строк.
    """
    db = SessionLocal()
    try:
        model_map = {
            "product_types": ProductType,
            "models": Model,
            "model_scores": ModelScore,
            "products": Product,
            "attributes": Attribute,
            "attribute_values": AttributeValue,
            "price_history": PriceHistory,
            "benefit_history": BenefitHistory,
        }
        model = model_map.get(table_name)
        if model is None:
            return []
        query = db.query(model)
        if offset:
            query = query.offset(offset)
        if limit:
            query = query.limit(limit)
        rows = query.all()
        return [
            {c.name: getattr(r, c.name) for c in model.__table__.columns} for r in rows
        ]
    finally:
        db.close()


def get_table_count(table_name: str) -> int:
    """Возвращает общее количество строк в таблице."""
    db = SessionLocal()
    try:
        model_map = {
            "product_types": ProductType,
            "models": Model,
            "model_scores": ModelScore,
            "products": Product,
            "attributes": Attribute,
            "attribute_values": AttributeValue,
            "price_history": PriceHistory,
            "benefit_history": BenefitHistory,
        }
        model = model_map.get(table_name)
        if model is None:
            return 0
        return db.query(model).count()
    finally:
        db.close()


def parse_id_input(id_input: str) -> list:
    """Преобразует строку вида '1,3-5,7' в список целых чисел [1,3,4,5,7]."""
    ids = set()
    parts = id_input.replace(" ", "").split(",")
    for part in parts:
        if not part:
            continue
        if "-" in part:
            start, end = part.split("-")
            if start.isdigit() and end.isdigit():
                ids.update(range(int(start), int(end) + 1))
        else:
            if part.isdigit():
                ids.add(int(part))
    return sorted(ids)


def render_table_with_data_editor(
    db: Session,
    table_name: str,
    id_column: str,
    display_columns: list,
    column_names: list | None = None,
):
    """Отображает таблицу с данными с поддержкой пагинации.

    Args:
        db: Активная сессия SQLAlchemy.
        table_name: Имя таблицы для отображения.
        id_column: Название столбца с идентификатором.
        display_columns: Список столбцов для отображения.
        column_names: Опциональные имена столбцов для отображения.
    """
    # Инициализация состояния пагинации для таблицы
    page_key = f"page_{table_name}"
    page_size_key = f"page_size_{table_name}"
    if page_key not in st.session_state:
        st.session_state[page_key] = 1
    if page_size_key not in st.session_state:
        st.session_state[page_size_key] = 25

    page = st.session_state[page_key]
    page_size = st.session_state[page_size_key]

    # Получаем общее количество строк
    total_count = get_table_count(table_name)
    total_pages = max(1, (total_count + page_size - 1) // page_size)

    # Корректировка страницы если она вышла за границы
    if page > total_pages:
        st.session_state[page_key] = total_pages
        page = total_pages

    # Загружаем только текущую страницу из БД
    start = (page - 1) * page_size
    data = get_table_data(table_name, limit=page_size, offset=start)

    if not data and total_count > 0:
        st.info(f"На странице {page} нет данных. Переход на последнюю страницу.")
        st.session_state[page_key] = total_pages
        st.rerun()

    if not data:
        st.info(f"Нет данных в таблице {table_name}.")
        return

    rows = []
    for row_dict in data:
        row = {}
        for col in display_columns:
            if isinstance(col, str):
                val = row_dict.get(col)
            else:
                val = col
            row[col if isinstance(col, str) else str(col)] = val
        rows.append(row)

    df = pd.DataFrame(rows)
    if column_names:
        df.columns = column_names

    delete_col = "Удалить?"
    df.insert(0, delete_col, False)

    column_config = {
        delete_col: st.column_config.CheckboxColumn(label="", width=30, default=False),
    }

    edited_df = st.data_editor(
        df,
        column_config=column_config,
        width="stretch",
        hide_index=True,
        key=f"data_editor_{table_name}_p{page}",
    )

    # Кнопка для удаления отмеченных чекбоксами
    id_col_name = df.columns[1] if len(df.columns) > 1 else "id"
    if st.button("Удалить отмеченные", key=f"del_selected_{table_name}"):
        to_delete_mask = edited_df[delete_col].astype(bool)
        if to_delete_mask.any():
            ids_to_delete = edited_df.loc[to_delete_mask, id_col_name].tolist()
            st.session_state[f"to_delete_{table_name}"] = ids_to_delete
            st.session_state[f"show_confirm_{table_name}"] = True
        else:
            st.info("Нет выбранных записей.")

    if st.session_state.get(f"show_confirm_{table_name}", False):
        ids_to_delete = st.session_state.get(f"to_delete_{table_name}", [])
        if ids_to_delete:
            st.warning(
                f"Вы собираетесь удалить {len(ids_to_delete)} записей из таблицы {table_name}. Это действие необратимо!"
            )
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Да, удалить", key=f"confirm_yes_{table_name}"):
                    # Определяем связанные таблицы для каскадного удаления
                    related_tables = {}
                    if table_name == "products":
                        related_tables = {
                            "benefit_history": "product_id IN ({ids})",
                            "price_history": "product_id IN ({ids})",
                            "attribute_values": "product_id IN ({ids})",
                        }
                    elif table_name == "models":
                        related_tables = {
                            "model_scores": "model_id IN ({ids})",
                            "benefit_history": "product_id IN (SELECT id FROM products WHERE model_id IN ({ids}))",
                            "price_history": "product_id IN (SELECT id FROM products WHERE model_id IN ({ids}))",
                            "attribute_values": "product_id IN (SELECT id FROM products WHERE model_id IN ({ids}))",
                            "products": "model_id IN ({ids})",
                        }
                    elif table_name == "product_types":
                        related_tables = {
                            "model_scores": "model_id IN (SELECT id FROM models WHERE type_id IN ({ids}))",
                            "benefit_history": "product_id IN (SELECT id FROM products WHERE type_id IN ({ids}))",
                            "price_history": "product_id IN (SELECT id FROM products WHERE type_id IN ({ids}))",
                            "attribute_values": "product_id IN (SELECT id FROM products WHERE type_id IN ({ids}))",
                            "products": "type_id IN ({ids})",
                            "models": "type_id IN ({ids})",
                            "attribute_values": "attribute_id IN (SELECT id FROM attributes WHERE type_id IN ({ids}))",  # noqa: F601
                            "attributes": "type_id IN ({ids})",
                        }
                    elif table_name == "attributes":
                        related_tables = {
                            "attribute_values": "attribute_id IN ({ids})",
                        }
                    render_delete_confirmation(
                        db=db,
                        ids_to_delete=ids_to_delete,
                        table_name=table_name,
                        id_column=id_col_name,
                        related_tables=related_tables if related_tables else None,
                    )
                    st.session_state[f"show_confirm_{table_name}"] = False
                    st.session_state[f"to_delete_{table_name}"] = []
                    st.rerun()
            with col2:
                if st.button("Отмена", key=f"confirm_no_{table_name}"):
                    st.session_state[f"show_confirm_{table_name}"] = False
                    st.session_state[f"to_delete_{table_name}"] = []
                    st.rerun()

    # ---- Удаление по ID (диапазон) ----
    st.markdown("---")
    st.subheader("Удаление по ID")
    id_input = st.text_input(
        "Введите ID (например: 1,3-5,7 или 10-20)", key=f"id_input_{table_name}"
    )
    if st.button("Удалить по ID", key=f"del_by_ids_{table_name}"):
        if id_input:
            ids_to_delete = parse_id_input(id_input)
            if not ids_to_delete:
                st.warning(
                    "Не удалось распознать ID. Используйте форматы: 1,2,3  или 1-5  или 1-5,7,9-12"
                )
            else:
                st.session_state[f"ids_to_delete_{table_name}"] = ids_to_delete
                st.session_state[f"show_confirm_ids_{table_name}"] = True
        else:
            st.info("Введите ID для удаления.")

    # Подтверждение удаления по ID
    if st.session_state.get(f"show_confirm_ids_{table_name}", False):
        ids_to_delete = st.session_state.get(f"ids_to_delete_{table_name}", [])
        if ids_to_delete:
            st.warning(
                f"Вы собираетесь удалить {len(ids_to_delete)} записей из таблицы {table_name}. Это действие необратимо!"
            )
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Да, удалить", key=f"confirm_ids_yes_{table_name}"):
                    # Определяем связанные таблицы для каскадного удаления
                    related_tables = {}
                    if table_name == "products":
                        related_tables = {
                            "benefit_history": "product_id IN ({ids})",
                            "price_history": "product_id IN ({ids})",
                            "attribute_values": "product_id IN ({ids})",
                        }
                    elif table_name == "models":
                        related_tables = {
                            "model_scores": "model_id IN ({ids})",
                            "benefit_history": "product_id IN (SELECT id FROM products WHERE model_id IN ({ids}))",
                            "price_history": "product_id IN (SELECT id FROM products WHERE model_id IN ({ids}))",
                            "attribute_values": "product_id IN (SELECT id FROM products WHERE model_id IN ({ids}))",
                            "products": "model_id IN ({ids})",
                        }
                    elif table_name == "product_types":
                        related_tables = {
                            "model_scores": "model_id IN (SELECT id FROM models WHERE type_id IN ({ids}))",
                            "benefit_history": "product_id IN (SELECT id FROM products WHERE type_id IN ({ids}))",
                            "price_history": "product_id IN (SELECT id FROM products WHERE type_id IN ({ids}))",
                            "attribute_values": "product_id IN (SELECT id FROM products WHERE type_id IN ({ids}))",
                            "products": "type_id IN ({ids})",
                            "models": "type_id IN ({ids})",
                            "attribute_values": "attribute_id IN (SELECT id FROM attributes WHERE type_id IN ({ids}))",  # noqa: F601
                            "attributes": "type_id IN ({ids})",
                        }
                    elif table_name == "attributes":
                        related_tables = {
                            "attribute_values": "attribute_id IN ({ids})",
                        }
                    render_delete_confirmation(
                        db=db,
                        ids_to_delete=ids_to_delete,
                        table_name=table_name,
                        id_column=id_col_name,
                        related_tables=related_tables if related_tables else None,
                    )
                    st.session_state[f"show_confirm_ids_{table_name}"] = False
                    st.session_state[f"ids_to_delete_{table_name}"] = []
                    st.rerun()
            with col2:
                if st.button("Отмена", key=f"confirm_ids_no_{table_name}"):
                    st.session_state[f"show_confirm_ids_{table_name}"] = False
                    st.session_state[f"ids_to_delete_{table_name}"] = []
                    st.rerun()

    # ---- Экспорт в CSV и Excel ----
    st.markdown("---")
    col_csv, col_xlsx = st.columns(2)
    from datetime import datetime

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename_base = f"tables_{table_name}_{timestamp}"

    with col_csv:
        csv = df.to_csv(index=False, encoding="utf-8-sig")
        st.download_button(
            label="Скачать CSV (текущая страница)",
            data=csv,
            file_name=f"{filename_base}.csv",
            mime="text/csv",
            key=f"download_csv_{table_name}_p{page}",
            use_container_width=True,
        )

    with col_xlsx:
        try:
            import io

            buffer = io.BytesIO()
            df.to_excel(buffer, index=False, engine="openpyxl")
            buffer.seek(0)
            st.download_button(
                label="Скачать Excel (текущая страница)",
                data=buffer,
                file_name=f"{filename_base}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"download_xlsx_{table_name}_p{page}",
                use_container_width=True,
            )
        except ImportError:
            st.error("Библиотека openpyxl не установлена. Экспорт в Excel недоступен.")

    # ---- Пагинация ----
    st.markdown("---")
    col_info, col_nav = st.columns([3, 2])
    with col_info:
        st.caption(
            f"Страница **{page}** из **{total_pages}** · Всего записей: **{total_count}**"
        )
    with col_nav:
        col_prev, col_size, col_next = st.columns([1, 2, 1])
        with col_prev:
            if st.button(
                "◀ Назад", key=f"prev_{table_name}_p{page}", disabled=(page <= 1)
            ):
                st.session_state[page_key] = page - 1
                st.rerun()
        with col_size:
            new_size = st.selectbox(
                "Размер страницы",
                options=[10, 25, 50, 100],
                index=[10, 25, 50, 100].index(page_size)
                if page_size in [10, 25, 50, 100]
                else 1,
                key=f"page_size_select_{table_name}_p{page}",
                label_visibility="collapsed",
            )
            if new_size != page_size:
                st.session_state[page_size_key] = new_size
                st.session_state[page_key] = 1
                st.rerun()
        with col_next:
            if st.button(
                "Вперёд ▶",
                key=f"next_{table_name}_p{page}",
                disabled=(page >= total_pages),
            ):
                st.session_state[page_key] = page + 1
                st.rerun()


def render(db: Session):
    st.markdown("<h2><i class='fas fa-table'></i> Таблицы</h2>", unsafe_allow_html=True)

    tab_names = [
        "product_types",
        "models",
        "model_scores",
        "products",
        "attributes",
        "attribute_values",
        "price_history",
        "benefit_history",
    ]

    if "tables_active_tab" not in st.session_state:
        st.session_state.tables_active_tab = 0

    selected = st.radio(
        "Таблица",
        options=range(len(tab_names)),
        format_func=lambda i: tab_names[i],
        index=st.session_state.tables_active_tab,
        key="tables_tab_selector",
        horizontal=True,
    )

    if selected != st.session_state.tables_active_tab:
        st.session_state.tables_active_tab = selected
        st.rerun()

    # Ленивая загрузка: только активная таблица загружает данные из БД
    name = tab_names[selected]
    if name == "product_types":
        render_table_with_data_editor(
            db,
            "product_types",
            "id",
            ["id", "name", "description"],
            ["id", "name", "description"],
        )
    elif name == "models":
        render_table_with_data_editor(
            db, "models", "id", ["id", "name", "type_id"], ["id", "name", "type_id"]
        )
    elif name == "model_scores":
        render_table_with_data_editor(
            db,
            "model_scores",
            "id",
            ["id", "model_id", "score", "source", "updated_at"],
            ["id", "model_id", "score", "source", "updated_at"],
        )
    elif name == "products":
        render_table_with_data_editor(
            db,
            "products",
            "id",
            ["id", "type_id", "model_id", "name", "url", "created_at", "updated_at"],
            ["id", "type_id", "model_id", "name", "url", "created_at", "updated_at"],
        )
    elif name == "attributes":
        render_table_with_data_editor(
            db, "attributes", "id", ["id", "name", "type_id"], ["id", "name", "type_id"]
        )
    elif name == "attribute_values":
        render_table_with_data_editor(
            db,
            "attribute_values",
            "id",
            ["id", "product_id", "attribute_id", "raw_value", "updated_at"],
            ["id", "product_id", "attribute_id", "raw_value", "updated_at"],
        )
    elif name == "price_history":
        render_table_with_data_editor(
            db,
            "price_history",
            "id",
            ["id", "product_id", "price", "timestamp"],
            ["id", "product_id", "price", "timestamp"],
        )
    elif name == "benefit_history":
        render_table_with_data_editor(
            db,
            "benefit_history",
            "id",
            ["id", "product_id", "benefit", "timestamp"],
            ["id", "product_id", "benefit", "timestamp"],
        )
