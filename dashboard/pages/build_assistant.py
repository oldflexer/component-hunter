# build_assistant.py
"""
Страница ассистента подбора ПК — пошаговый интерфейс сборки.
"""

import hashlib
import json

import pandas as pd
import streamlit as st

from dashboard.utils import get_last_price, safe_image
from dashboard.pages.builds import save_build
from dnsight.assistants.build_assistant import (
    RECOMMENDED_STEPS,
    BuildAssistant,
    BuildStep,
)
from dnsight.services.component_service import ComponentService

# Имена шагов по-русски
STEP_NAMES_RU = {
    BuildStep.CPU: "Процессор",
    BuildStep.MOTHERBOARD: "Мат. плата",
    BuildStep.RAM: "ОЗУ",
    BuildStep.GPU: "Видеокарта",
    BuildStep.CASE: "Корпус",
    BuildStep.COOLER: "Кулер",
    BuildStep.PSU: "БП",
    BuildStep.STORAGE: "Накопитель",
}


def format_price(price):
    if price is None or price == 0:
        return "—"
    return f"{price:,.0f} ₽".replace(",", " ")


def format_tdp(tdp):
    if tdp is None or tdp == 0:
        return "—"
    return f"{tdp} W"


def render_step_indicator(assistant):
    """Индикатор этапов сборки в виде кнопок быстрого перехода (вверху страницы)."""
    state = assistant.get_state()
    current_step = state.current_step

    st.subheader("Этапы сборки")

    # Показываем этапы в 2 ряда по 4 кнопки
    for row_start in range(0, len(RECOMMENDED_STEPS), 4):
        row_steps = RECOMMENDED_STEPS[row_start : row_start + 4]
        cols = st.columns(len(row_steps))
        for idx, step in enumerate(row_steps):
            with cols[idx]:
                is_selected = state.is_component_selected(step.value)
                is_current = current_step == step

                if is_selected:
                    label = "" + STEP_NAMES_RU[step]
                    button_type = "secondary"
                elif is_current:
                    label = "" + STEP_NAMES_RU[step]
                    button_type = "primary"
                else:
                    label = STEP_NAMES_RU[step]
                    button_type = "secondary"

                if (
                    st.button(
                        label,
                        key=f"step_{step.value}",
                        use_container_width=True,
                        type=button_type,
                    )
                    and not is_selected
                ):
                    assistant.set_current_step(step)
                    st.session_state.build_assistant_state = assistant.state
                    st.rerun()


def render_totals_bar(assistant, component_service):
    """Показывает итоговую стоимость и TDP всегда на виду, а не только в конце."""
    summary = assistant.get_build_summary()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Общая стоимость", format_price(summary["total_price"]))
    with col2:
        st.metric("TDP системы", format_tdp(summary["total_tdp"]))
    with col3:
        st.metric("Реком. БП", f"{summary['recommended_psu_power']} W")


def render_selected_components(assistant, component_service):
    state = assistant.get_state()
    st.subheader("Выбранные компоненты")
    if state.get_selected_count() == 0:
        st.info("Пока не выбрано ни одного компонента. Начните сборку.")
        return
    for step in RECOMMENDED_STEPS:
        product = state.get_selected(step.value)
        if product:
            component = component_service.get_product_component(product)
            price = get_last_price(component_service.db, product.id)
            specs = []
            if component:
                if hasattr(component, "get_socket"):
                    socket = component.get_socket()
                    if socket:
                        specs.append(f"Сокет: {socket}")
                if hasattr(component, "get_tdp"):
                    tdp = component.get_tdp()
                    if tdp:
                        specs.append(f"TDP: {tdp}W")
                if hasattr(component, "get_memory_type"):
                    mem_type = component.get_memory_type()
                    if mem_type:
                        specs.append(f"Память: {mem_type}")
                if hasattr(component, "get_form_factor"):
                    ff = component.get_form_factor()
                    if ff:
                        specs.append(f"Форм-фактор: {ff.upper()}")
                if hasattr(component, "get_length"):
                    length = component.get_length()
                    if length:
                        specs.append(f"Длина: {length} мм")
                if hasattr(component, "get_power"):
                    power = component.get_power()
                    if power:
                        specs.append(f"Потребление: {power}W")
                if hasattr(component, "get_sockets"):
                    sockets = component.get_sockets()
                    if sockets:
                        specs.append(f"Сокеты: {', '.join(sockets)}")
                if hasattr(component, "get_height"):
                    height = component.get_height()
                    if height:
                        specs.append(f"Высота: {height} мм")
                if hasattr(component, "get_pcie_version"):
                    pcie = component.get_pcie_version()
                    if pcie:
                        specs.append(f"PCIe: {pcie}")
            spec_str = " • ".join(specs) if specs else "—"
            benefit = component.get_benefit() if component else 0
            benefit_str = f"{benefit:.4f}" if benefit > 0 else "—"
            safe_image(product.image_url, width=100, caption=product.name)
            st.markdown(
                f"""
                <div class=\"component-card selected\">
                    <div class=\"name\">{STEP_NAMES_RU[step]}: {product.name}</div>
                    <div class=\"specs\">{spec_str}</div>
                    <div class=\"price\">{format_price(price)}</div>
                    <div class=\"benefit\">Benefit: {benefit_str}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Убрать", key=f"remove_{step.value}", help="Убрать компонент"):
                assistant.deselect_component(step.value)
                st.session_state.build_assistant_state = assistant.state
                st.rerun()


def render_current_step_options(assistant, component_service):
    state = assistant.get_state()
    current_step = state.current_step

    if not current_step:
        return

    st.subheader(f"Шаг: {STEP_NAMES_RU[current_step]}")

    options = assistant.get_current_step_options_with_components()

    if not options:
        st.warning("Нет доступных вариантов для этого шага.")
        return

    # --- B.2.1: Предварительная фильтрация по совместимости с уже выбранными компонентами ---
    selected_components = list(state.selected_components.values())
    compatible_options = []
    for item in options:
        product = item[0]
        component = item[1]
        violations = assistant.compatibility_service.check_against_build(
            component, selected_components
        )
        critical = [v for v in violations if v.severity.value == "critical"]
        if not critical:
            compatible_options.append(item)

    # Если после фильтрации не осталось вариантов, показываем все с предупреждением
    if not compatible_options and options:
        st.warning(
            "! Нет полностью совместимых вариантов — показаны все (есть конфликты)"
        )
        compatible_options = options

    rows = []
    for item in compatible_options:
        product = item[0]
        component = item[1]
        is_fallback = item[2] if len(item) > 2 else False
        price = get_last_price(component_service.db, product.id)
        benefit = component.get_benefit() if component else 0

        specs = {}
        if component:
            if hasattr(component, "get_socket"):
                specs["socket"] = component.get_socket()
            if hasattr(component, "get_tdp"):
                specs["tdp"] = component.get_tdp()
            if hasattr(component, "get_memory_type"):
                specs["memory_type"] = component.get_memory_type()
            if hasattr(component, "get_form_factor"):
                specs["form_factor"] = component.get_form_factor()
            if hasattr(component, "get_length"):
                specs["length"] = component.get_length()
            if hasattr(component, "get_power"):
                specs["power"] = component.get_power()
            if hasattr(component, "get_sockets"):
                specs["sockets"] = component.get_sockets()
            if hasattr(component, "get_height"):
                specs["height"] = component.get_height()
            if hasattr(component, "get_pcie_version"):
                specs["pcie"] = component.get_pcie_version()

        rows.append(
            {
                "product": product,
                "component": component,
                "price": price,
                "benefit": benefit,
                "specs": specs,
                "is_fallback": is_fallback,
            }
        )

    # Сортировка: CPU/GPU по тепловой карте если пара выбрана, иначе по benefit
    if current_step == BuildStep.GPU and state.is_component_selected(
        BuildStep.CPU.value
    ):
        rows.sort(
            key=lambda x: assistant.get_combined_score(x["product"].id), reverse=True
        )
    elif current_step == BuildStep.CPU and state.is_component_selected(
        BuildStep.GPU.value
    ):
        # Для CPU шага с выбранной GPU — сортируем по комбинированному скору (симметрично)
        gpu_prod = state.selected_components.get(BuildStep.GPU.value)
        if gpu_prod:
            gpu_comp = component_service.get_product_component(gpu_prod)
            for row in rows:
                cpu_comp = row["component"]
                row["_combined"] = assistant.get_cpu_gpu_combined_score(
                    cpu_comp, gpu_comp
                )
            rows.sort(key=lambda x: x.get("_combined", 0), reverse=True)
    else:
        rows.sort(key=lambda x: x["benefit"], reverse=True)

    for row in rows:
        product = row["product"]
        component = row["component"]
        price = row["price"]
        benefit = row["benefit"]
        specs = row["specs"]

        violations = assistant.compatibility_service.check_against_build(
            component, list(state.selected_components.values())
        )
        critical = [v for v in violations if v.severity.value == "critical"]
        warnings = [v for v in violations if v.severity.value == "warning"]
        has_conflict = len(critical) > 0
        has_warning = len(warnings) > 0

        spec_parts = []
        for key, value in specs.items():
            if value:
                if key == "socket":
                    spec_parts.append("Сокет: " + value)
                elif key == "tdp":
                    spec_parts.append("TDP: " + str(value) + "W")
                elif key == "memory_type":
                    spec_parts.append("Тип памяти: " + value)
                elif key == "form_factor":
                    spec_parts.append("ФФ: " + value.upper())
                elif key == "length":
                    spec_parts.append("Длина: " + str(value) + "мм")
                elif key == "power":
                    spec_parts.append("Потребл.: " + str(value) + "W")
                elif key == "sockets":
                    spec_parts.append("Сокеты: " + ", ".join(value))
                elif key == "height":
                    spec_parts.append("Высота: " + str(value) + "мм")
                elif key == "pcie":
                    spec_parts.append("PCIe: " + str(value))

        spec_str = " • ".join(spec_parts) if spec_parts else "—"

        combined_str = ""
        optimal_str = ""
        if current_step == BuildStep.GPU and state.is_component_selected(
            BuildStep.CPU.value
        ):
            combined = assistant.get_combined_score(product.id)
            combined_str = " | Кривая: " + f"{combined:.4f}"
            cpu_prod = state.selected_components.get(BuildStep.CPU.value)
            if cpu_prod:
                cpu_comp = component_service.get_product_component(cpu_prod)
                if cpu_comp and benefit > 0:
                    optimal_score = (combined * combined) / benefit
                    optimal_str = " | Оптимальность: " + f"{optimal_score:.4f}"
        elif current_step == BuildStep.CPU and state.is_component_selected(
            BuildStep.GPU.value
        ):
            combined = row.get("_combined", 0)
            combined_str = " | Кривая: " + f"{combined:.4f}"

        # B.2.6: Визуальный индикатор совместимости рядом с компонентом
        if has_conflict:
            indicator = "X"
            indicator_class = "conflict"
        elif row.get("is_fallback", False):
            indicator = "!"
            indicator_class = "fallback"
        elif has_warning:
            indicator = "!"
            indicator_class = "warn"
        else:
            indicator = ""
            indicator_class = "ok"

        benefit_str = f"{benefit:.4f}" if benefit > 0 else "—"
        price_str = format_price(price)

        safe_image(product.image_url, width=80, caption=product.name)
        st.markdown(
            f"""
            <div class=\"component-card\">
                <div class=\"indicator {indicator_class}\">{indicator}</div>
                <div class=\"name\">{product.name}</div>
                <div class=\"specs\">{spec_str}</div>
                <div class=\"price\">{price_str}</div>
                <div class=\"benefit\">Benefit: {benefit_str}{combined_str}{optimal_str}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(
            "Выбрать",
            key="select_" + str(product.id),
            type="primary",
            use_container_width=True,
        ):
            assistant.select_component(current_step.value, product.id)
            st.session_state.build_assistant_state = assistant.state
            st.rerun()


def render_violations(assistant):
    state = assistant.get_state()
    critical = assistant.get_critical_violations()
    warnings = assistant.get_warnings()

    if not critical and not warnings:
        return

    st.subheader("Проблемы совместимости")

    if critical:
        st.markdown("**Критические ошибки (блокируют сборку):**")
        for v in critical:
            with st.container():
                st.error("[!] **" + v.rule_id + "**: " + v.message)
                if v.suggestion:
                    st.caption("[!] " + v.suggestion)

                # B.2.7: Автозамена несовместимого компонента
                # Определяем какой тип компонента нужно заменить
                component_type_to_replace = None
                if "CPU" in v.component_a:
                    component_type_to_replace = BuildStep.CPU
                elif "GPU" in v.component_a:
                    component_type_to_replace = BuildStep.GPU
                elif "MB" in v.component_a or "Motherboard" in v.component_a:
                    component_type_to_replace = BuildStep.MOTHERBOARD
                elif "RAM" in v.component_a:
                    component_type_to_replace = BuildStep.RAM
                elif "Case" in v.component_a:
                    component_type_to_replace = BuildStep.CASE
                elif "Cooler" in v.component_a:
                    component_type_to_replace = BuildStep.COOLER
                elif "PSU" in v.component_a:
                    component_type_to_replace = BuildStep.PSU
                elif "Storage" in v.component_a:
                    component_type_to_replace = BuildStep.STORAGE

                if component_type_to_replace:
                    # Находим лучший совместимый аналог
                    options = assistant.get_available_options(
                        component_type_to_replace.value
                    )
                    selected_components = list(state.selected_components.values())
                    compatible = []
                    for opt in options:
                        comp_v = assistant.compatibility_service.check_against_build(
                            opt, selected_components
                        )
                        crit = [x for x in comp_v if x.severity.value == "critical"]
                        if not crit:
                            compatible.append(opt)

                    if compatible:
                        # Берем лучший по benefit
                        best = max(
                            compatible,
                            key=lambda c: c.get_benefit() if c.get_benefit() else 0,
                        )
                        _key_suffix = hashlib.md5(v.message.encode()).hexdigest()[:8]
                        if st.button(
                            "[->] Заменить на совместимый: " + best.name,
                            key="replace_" + v.rule_id + "_" + _key_suffix,
                            use_container_width=True,
                        ):
                            # Удаляем текущий компонент этого типа
                            current = state.get_selected(
                                component_type_to_replace.value
                            )
                            if current:
                                assistant.deselect_component(
                                    component_type_to_replace.value
                                )
                            # Выбираем новый
                            assistant.select_component(
                                component_type_to_replace.value, best.id
                            )
                            st.session_state.build_assistant_state = assistant.state
                            st.rerun()

    if warnings:
        st.markdown("**Предупреждения:**")
        for v in warnings:
            with st.container():
                st.warning("! **" + v.rule_id + "**: " + v.message)
                if v.suggestion:
                    st.caption("[!] " + v.suggestion)


def render_build_summary(assistant, component_service):
    summary = assistant.get_build_summary()
    db = component_service.db

    if not summary["is_complete"]:
        return

    st.markdown("---")
    st.subheader("Итоговая сборка")

    if summary["critical_violations"] == 0:
        st.success("Все проверки пройдены — сборка совместима!")
    else:
        st.error(
            "Найдено " + str(summary["critical_violations"]) + " критических ошибок"
        )

    df_data = []
    for comp in summary["components"]:
        df_data.append(
            {
                "Компонент": comp["type"],
                "Модель": comp["name"],
                "Изображение": comp.get("image_url"),
                "Цена": format_price(comp["price"]),
                "Benefit": f"{comp['benefit']:.4f}",
            }
        )

    if df_data:
        df = pd.DataFrame(df_data)
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Изображение": st.column_config.ImageColumn(
                    "Изображение", width="small"
                ),
            },
        )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Общая стоимость", format_price(summary["total_price"]))
    with col2:
        st.metric("TDP системы", str(summary["total_tdp"]) + " W")
    with col3:
        st.metric("Реком. БП", str(summary["recommended_psu_power"]) + " W")

    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Сохранить сборку", type="primary", use_container_width=True):
            if not summary["is_complete"]:
                st.warning("Сборка неполная — выберите все компоненты перед сохранением.")
            else:
                st.session_state["show_save_input"] = True

        # Показываем поле ввода и кнопку подтверждения при показе режима сохранения
        if st.session_state.get("show_save_input", False):
            default_name = f"Сборка ({summary['total_price']:,.0f} ₽)"
            save_name = st.text_input(
                "Название сборки",
                value=default_name,
                key="save_assistant_build_name",
            )
            if st.button("Подтвердить сохранение", key="confirm_save_assistant_build"):
                components_serializable = {}
                for comp in summary["components"]:
                    comp_type = comp["type"]
                    components_serializable[comp_type] = {
                        "name": comp["name"],
                        "price": comp.get("price", 0),
                        "benefit": comp.get("benefit", 0),
                        "score": 0,
                        "image_url": comp.get("image_url"),
                    }
                variant = {
                    "total_price": summary["total_price"],
                    "total_benefit": sum(c.get("benefit", 0) for c in summary["components"]),
                    "total_tdp": summary["total_tdp"],
                    "recommended_psu_power": summary["recommended_psu_power"],
                    "components": components_serializable,
                }
                save_build(db, save_name, variant)
                st.success(f"Сборка '{save_name}' сохранена!")
                st.session_state["show_save_input"] = False
                st.rerun()
    with col2:
        if st.button("Экспорт в CSV", use_container_width=True):
            if not summary["is_complete"]:
                st.warning("Сборка неполная — выберите все компоненты перед экспортом.")
            else:
                df_data = []
                for comp in summary["components"]:
                    df_data.append(
                        {
                            "Тип": comp["type"],
                            "Модель": comp["name"],
                            "Цена (₽)": comp.get("price", 0),
                            "Benefit": comp.get("benefit", 0),
                        }
                    )
                df = pd.DataFrame(df_data)
                if not df.empty:
                    df.loc[len(df)] = {
                        "Тип": "ИТОГО",
                        "Модель": "",
                        "Цена (₽)": summary["total_price"],
                        "Benefit": sum(c.get("benefit", 0) for c in summary["components"]),
                    }
                csv = df.to_csv(index=False, encoding="utf-8-sig")
                st.download_button(
                    label="Скачать CSV",
                    data=csv,
                    file_name=f"build_{summary['total_price']:,.0f}_rub.csv",
                    mime="text/csv",
                    key="download_assistant_build_csv",
                )
    with col3:
        if st.button("Начать заново", use_container_width=True):
            assistant.reset()
            st.session_state["build_assistant_state"] = assistant.state
            st.session_state["show_save_input"] = False
            st.rerun()


def render(db):
    st.title("Ассистент подбора ПК")

    # Всегда создаём новый BuildAssistant с текущей сессией БД,
    # но восстанавливаем состояние из session_state
    component_service = ComponentService(db)
    if "build_assistant_state" not in st.session_state:
        st.session_state["build_assistant_state"] = BuildAssistant(
            db, component_service
        ).get_state()
        st.session_state["build_started"] = False
        st.session_state["show_save_input"] = False

    assistant = BuildAssistant(db, component_service)
    assistant.state = st.session_state.build_assistant_state

    # Check if build has started
    if not st.session_state.get("build_started", False):
        render_start_screen(assistant, component_service)
        return

    # Итоговая стоимость всегда на виду (требование 4)
    render_totals_bar(assistant, component_service)
    st.markdown("---")

    # Этапы сборки как кнопки быстрого перехода вверху (требование 3)
    render_step_indicator(assistant)
    st.markdown("---")

    left_col, right_col = st.columns([2, 1])

    with left_col:
        render_selected_components(assistant, component_service)
        st.markdown("---")
        render_current_step_options(assistant, component_service)

    with right_col:
        render_violations(assistant)
        st.markdown("---")

        st.subheader("Навигация")
        state = assistant.get_state()

        col1, col2 = st.columns(2)
        with col1:
            if state.current_step != RECOMMENDED_STEPS[0] and st.button(
                "Назад", use_container_width=True
            ):
                assistant.go_to_previous_step()
                st.session_state.build_assistant_state = assistant.state
                st.rerun()
        with col2:
            if state.current_step != RECOMMENDED_STEPS[-1] and st.button(
                "Вперёд", use_container_width=True
            ):
                assistant.go_to_next_step()
                st.session_state.build_assistant_state = assistant.state
                st.rerun()

        st.markdown("---")

        if st.button("Сбросить сборку", type="secondary", use_container_width=True):
            assistant.reset()
            st.session_state.build_assistant_state = assistant.state
            st.session_state.build_started = False
            st.rerun()

    render_build_summary(assistant, component_service)


def render_start_screen(assistant, component_service):
    """Рендерит начальный экран выбора первого компонента."""
    st.subheader("С чего начнем сборку?")
    st.markdown("Выберите первый компонент, а мы подберем остальные под него:")

    # Все 8 типов компонентов
    component_types = [
        (BuildStep.CPU, "Процессор"),
        (BuildStep.GPU, "Видеокарта"),
        (BuildStep.MOTHERBOARD, "Мат. плата"),
        (BuildStep.RAM, "ОЗУ"),
        (BuildStep.CASE, "Корпус"),
        (BuildStep.PSU, "БП"),
        (BuildStep.COOLER, "Кулер"),
        (BuildStep.STORAGE, "Накопитель"),
    ]

    # Собираем опции для выпадающего списка с количеством вариантов
    options_labels = []
    options_steps = []
    for step, name in component_types:
        count = len(assistant.get_available_options(step.value))
        options_labels.append(f"{name} ({count} вариантов)")
        options_steps.append(step)

    selected_label = st.selectbox("Первый компонент", options_labels)
    selected_idx = options_labels.index(selected_label)
    selected_step = options_steps[selected_idx]

    if st.button("Начать сборку", use_container_width=True, type="primary"):
        assistant.start_build_with(selected_step.value)
        st.session_state.build_assistant_state = assistant.state
        st.session_state.build_started = True
        st.rerun()
