# build_assistant.py
"""
Страница ассистента подбора ПК — пошаговый интерфейс сборки.
"""
import streamlit as st
from sqlalchemy.orm import Session
from dnsight.services.component_service import ComponentService
from dnsight.assistants.build_assistant import BuildAssistant, BuildState, BuildStep, RECOMMENDED_STEPS
from dnsight.config.settings import ComponentType
from dashboard.utils import get_last_price


# Иконки для шагов
STEP_ICONS = {
    BuildStep.CPU: "",
    BuildStep.MOTHERBOARD: "",
    BuildStep.RAM: "",
    BuildStep.GPU: "",
    BuildStep.CASE: "",
    BuildStep.COOLER: "",
    BuildStep.PSU: "",
    BuildStep.STORAGE: "",
}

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
    state = assistant.get_state()
    current_step = state.current_step
    st.markdown('### Этапы сборки')
    cols = st.columns(len(RECOMMENDED_STEPS))
    for idx, step in enumerate(RECOMMENDED_STEPS):
        with cols[idx]:
            is_selected = state.is_component_selected(step.value)
            is_current = current_step == step
            if is_selected:
                st.markdown(f'**✓ {STEP_NAMES_RU[step]}**')
            elif is_current:
                st.markdown(f'**⏳ {STEP_NAMES_RU[step]}**')
            else:
                st.markdown(f'{idx + 1}. {STEP_NAMES_RU[step]}')


def render_selected_components(assistant, component_service):
    state = assistant.get_state()
    st.markdown('### Выбранные компоненты')
    if state.get_selected_count() == 0:
        st.info('Пока не выбрано ни одного компонента. Начните сборку.')
        return
    for step in RECOMMENDED_STEPS:
        product = state.get_selected(step.value)
        if product:
            component = component_service.get_product_component(product)
            price = get_last_price(component_service.db, product.id)
            specs = []
            if component:
                if hasattr(component, 'get_socket'):
                    socket = component.get_socket()
                    if socket: specs.append(f'Сокет: {socket}')
                if hasattr(component, 'get_tdp'):
                    tdp = component.get_tdp()
                    if tdp: specs.append(f'TDP: {tdp}W')
                if hasattr(component, 'get_memory_type'):
                    mem_type = component.get_memory_type()
                    if mem_type: specs.append(f'Память: {mem_type}')
                if hasattr(component, 'get_form_factor'):
                    ff = component.get_form_factor()
                    if ff: specs.append(f'Форм-фактор: {ff.upper()}')
                if hasattr(component, 'get_length'):
                    length = component.get_length()
                    if length: specs.append(f'Длина: {length} мм')
                if hasattr(component, 'get_power'):
                    power = component.get_power()
                    if power: specs.append(f'Потребление: {power}W')
                if hasattr(component, 'get_sockets'):
                    sockets = component.get_sockets()
                    if sockets: specs.append(f'Сокеты: {', '.join(sockets)}')
                if hasattr(component, 'get_height'):
                    height = component.get_height()
                    if height: specs.append(f'Высота: {height} мм')
                if hasattr(component, 'get_pcie_version'):
                    pcie = component.get_pcie_version()
                    if pcie: specs.append(f'PCIe: {pcie}')
            spec_str = ' • '.join(specs) if specs else '—'
            with st.container():
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    st.markdown(f'**{STEP_NAMES_RU[step]}:** {product.name}')
                    st.caption(spec_str)
                with col2:
                    st.markdown(f'**Цена:** {format_price(price)}')
                with col3:
                    if st.button('Убрать', key=f'remove_{step.value}', help='Убрать компонент'):
                        assistant.deselect_component(step.value)
                        st.rerun()


def render_selected_components(assistant, component_service):
    state = assistant.get_state()
    st.markdown('### Выбранные компоненты')
    if state.get_selected_count() == 0:
        st.info('Пока не выбрано ни одного компонента. Начните сборку.')
        return
    for step in RECOMMENDED_STEPS:
        product = state.get_selected(step.value)
        if product:
            component = component_service.get_product_component(product)
            price = get_last_price(component_service.db, product.id)
            specs = []
            if component:
                if hasattr(component, 'get_socket'):
                    socket = component.get_socket()
                    if socket: specs.append('Сокет: ' + socket)
                if hasattr(component, 'get_tdp'):
                    tdp = component.get_tdp()
                    if tdp: specs.append('TDP: ' + str(tdp) + 'W')
                if hasattr(component, 'get_memory_type'):
                    mem_type = component.get_memory_type()
                    if mem_type: specs.append('Память: ' + mem_type)
                if hasattr(component, 'get_form_factor'):
                    ff = component.get_form_factor()
                    if ff: specs.append('Форм-фактор: ' + ff.upper())
                if hasattr(component, 'get_length'):
                    length = component.get_length()
                    if length: specs.append('Длина: ' + str(length) + ' мм')
                if hasattr(component, 'get_power'):
                    power = component.get_power()
                    if power: specs.append('Потребление: ' + str(power) + 'W')
                if hasattr(component, 'get_sockets'):
                    sockets = component.get_sockets()
                    if sockets: specs.append('Сокеты: ' + ', '.join(sockets))
                if hasattr(component, 'get_height'):
                    height = component.get_height()
                    if height: specs.append('Высота: ' + str(height) + ' мм')
                if hasattr(component, 'get_pcie_version'):
                    pcie = component.get_pcie_version()
                    if pcie: specs.append('PCIe: ' + str(pcie))
            spec_str = ' • '.join(specs) if specs else '—'
            with st.container():
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    st.markdown('**' + STEP_ICONS[step] + ' ' + STEP_NAMES_RU[step] + ':** ' + product.name)
                    st.caption(spec_str)
                with col2:
                    st.markdown('**Цена:** ' + format_price(price))
                with col3:
                    if st.button('Убрать', key='remove_' + str(step.value), help='Убрать компонент'):
                        assistant.deselect_component(step.value)
                        st.rerun()


def render_current_step_options(assistant, component_service):
    state = assistant.get_state()
    current_step = state.current_step
    
    if not current_step:
        return
    
    st.markdown('### Шаг: ' + STEP_NAMES_RU[current_step])
    
    options = assistant.get_current_step_options_with_components()
    
    if not options:
        st.warning('Нет доступных вариантов для этого шага.')
        return
    
    rows = []
    for item in options:
        product = item[0]
        component = item[1]
        is_fallback = item[2] if len(item) > 2 else False
        price = get_last_price(component_service.db, product.id)
        benefit = component.get_benefit() if component else 0
        
        specs = {}
        if component:
            if hasattr(component, 'get_socket'):
                specs['socket'] = component.get_socket()
            if hasattr(component, 'get_tdp'):
                specs['tdp'] = component.get_tdp()
            if hasattr(component, 'get_memory_type'):
                specs['memory_type'] = component.get_memory_type()
            if hasattr(component, 'get_form_factor'):
                specs['form_factor'] = component.get_form_factor()
            if hasattr(component, 'get_length'):
                specs['length'] = component.get_length()
            if hasattr(component, 'get_power'):
                specs['power'] = component.get_power()
            if hasattr(component, 'get_sockets'):
                specs['sockets'] = component.get_sockets()
            if hasattr(component, 'get_height'):
                specs['height'] = component.get_height()
            if hasattr(component, 'get_pcie_version'):
                specs['pcie'] = component.get_pcie_version()
        
        rows.append({
            "product": product,
            "component": component,
            "price": price,
            "benefit": benefit,
            "specs": specs,
        })
    
    if current_step == BuildStep.GPU and state.is_component_selected(BuildStep.CPU.value):
        rows.sort(key=lambda x: assistant.get_combined_score(x["product"].id), reverse=True)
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
        has_conflict = len(critical) > 0
        
        spec_parts = []
        for key, value in specs.items():
            if value:
                if key == 'socket':
                    spec_parts.append('Сокет: ' + value)
                elif key == 'tdp':
                    spec_parts.append('TDP: ' + str(value) + 'W')
                elif key == 'memory_type':
                    spec_parts.append('Тип памяти: ' + value)
                elif key == 'form_factor':
                    spec_parts.append('ФФ: ' + value.upper())
                elif key == 'length':
                    spec_parts.append('Длина: ' + str(value) + 'мм')
                elif key == 'power':
                    spec_parts.append('Потребл.: ' + str(value) + 'W')
                elif key == 'sockets':
                    spec_parts.append('Сокеты: ' + ', '.join(value))
                elif key == 'height':
                    spec_parts.append('Высота: ' + str(value) + 'мм')
                elif key == 'pcie':
                    spec_parts.append('PCIe: ' + str(value))
        
        spec_str = ' • '.join(spec_parts) if spec_parts else '—'
        
        combined_str = ''
        optimal_str = ''
        if current_step == BuildStep.GPU and state.is_component_selected(BuildStep.CPU.value):
            combined = assistant.get_combined_score(product.id)
            combined_str = ' | Кривая: ' + f"{combined:.4f}"
            # Calculate optimal score separately
            cpu_prod = state.selected_components.get(BuildStep.CPU.value)
            if cpu_prod:
                cpu_comp = component_service.get_product_component(cpu_prod)
                if cpu_comp:
                    optimal = assistant.get_cpu_gpu_combined_score(cpu_comp, component)
                    # Extract optimal part from combined (combined = sqrt(benefit * optimal))
                    # optimal = combined^2 / benefit if benefit > 0
                    if benefit > 0:
                        optimal_score = (combined * combined) / benefit
                        optimal_str = ' | Оптимальность: ' + f"{optimal_score:.4f}"
        
        with st.container():
            if has_conflict:
                st.error('⚠️ Конфликт совместимости')
            elif is_fallback:
                st.warning('⚠️ Нет совместимых вариантов — показаны все (есть конфликты)')
            else:
                st.success('✅ Совместим')
            
            col1, col2, col3 = st.columns([4, 2, 1])
            with col1:
                st.markdown('**' + product.name + '**')
                st.caption(spec_str)
            with col2:
                st.markdown('**' + format_price(price) + '**')
                st.caption('Benefit: ' + f"{benefit:.4f}" + optimal_str + combined_str)
            with col3:
                if st.button('Выбрать', key='select_' + str(product.id), type='primary', use_container_width=True):
                    assistant.select_component(current_step.value, product.id)
                    st.rerun()


def render_violations(assistant):
    critical = assistant.get_critical_violations()
    warnings = assistant.get_warnings()
    
    if not critical and not warnings:
        return
    
    st.markdown('### Проблемы совместимости')
    
    if critical:
        st.markdown('**Критические ошибки (блокируют сборку):**')
        for v in critical:
            with st.container():
                st.error('🔴 **' + v.rule_id + '**: ' + v.message)
                if v.suggestion:
                    st.caption('💡 ' + v.suggestion)
    
    if warnings:
        st.markdown('**Предупреждения:**')
        for v in warnings:
            with st.container():
                st.warning('🟡 **' + v.rule_id + '**: ' + v.message)
                if v.suggestion:
                    st.caption('💡 ' + v.suggestion)


def render_build_summary(assistant, component_service):
    state = assistant.get_state()
    summary = assistant.get_build_summary()
    
    if not summary["is_complete"]:
        return
    
    st.markdown('---')
    st.markdown('## Итоговая сборка')
    
    if summary["critical_violations"] == 0:
        st.success('✅ Все проверки пройдены — сборка совместима!')
    else:
        st.error('❌ Найдено ' + str(summary['critical_violations']) + ' критических ошибок')
    
    import pandas as pd
    df_data = []
    for comp in summary["components"]:
        df_data.append({
            "Компонент": comp["type"],
            "Модель": comp["name"],
            "Цена": format_price(comp["price"]),
            "Benefit": f"{comp['benefit']:.4f}",
        })
    
    if df_data:
        df = pd.DataFrame(df_data)
        st.dataframe(df, width='stretch', hide_index=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric('Общая стоимость', format_price(summary["total_price"]))
    with col2:
        st.metric('TDP системы', str(summary['total_tdp']) + ' W')
    with col3:
        st.metric('Реком. БП', str(summary['recommended_psu_power']) + ' W')
    
    st.markdown('---')
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button('Сохранить сборку', type='primary', use_container_width=True):
            st.info('Функция сохранения будет реализована в следующем этапе')
    with col2:
        if st.button('Экспорт в CSV', use_container_width=True):
            st.info('Функция экспорта будет реализована в следующем этапе')
    with col3:
        if st.button('Начать заново', use_container_width=True):
            assistant.reset()
            st.rerun()


def render(db):
    st.markdown('<h2>Ассистент подбора ПК</h2>', unsafe_allow_html=True)
    
    if "build_assistant" not in st.session_state:
        component_service = ComponentService(db)
        st.session_state.build_assistant = BuildAssistant(db, component_service)
        # Don't start build yet - wait for user to choose first component
        st.session_state.build_started = False
    
    assistant = st.session_state.build_assistant
    component_service = ComponentService(db)
    
    # Check if build has started
    if not st.session_state.get('build_started', False):
        render_start_screen(assistant, component_service)
        return
    
    render_step_indicator(assistant)
    
    st.markdown('---')
    
    left_col, right_col = st.columns([2, 1])
    
    with left_col:
        render_selected_components(assistant, component_service)
        st.markdown('---')
        render_current_step_options(assistant, component_service)
    
    with right_col:
        render_violations(assistant)
        st.markdown('---')
        
        st.markdown('### Навигация')
        state = assistant.get_state()
        
        col1, col2 = st.columns(2)
        with col1:
            if state.current_step != RECOMMENDED_STEPS[0]:
                if st.button('Назад', width='stretch'):
                    assistant.go_to_previous_step()
                    st.rerun()
        with col2:
            if state.current_step != RECOMMENDED_STEPS[-1]:
                if st.button('Вперёд', width='stretch'):
                    assistant.go_to_next_step()
                    st.rerun()
        
        st.markdown('**Быстрый переход:**')
        for step in RECOMMENDED_STEPS:
            if st.button(STEP_ICONS[step] + ' ' + STEP_NAMES_RU[step], key='goto_' + str(step.value), width='stretch'):
                assistant.set_current_step(step)
                st.rerun()
        
        st.markdown('---')
        
        if st.button('Сбросить сборку', type='secondary', width='stretch'):
            assistant.reset()
            st.session_state.build_started = False
            st.rerun()
    
    render_build_summary(assistant, component_service)


def render_start_screen(assistant, component_service):
    """Рендерит начальный экран выбора первого компонента."""
    st.markdown('### С чего начнем сборку?')
    st.markdown('Выберите первый компонент, а мы подберем остальные под него:')
    
    # Все 8 типов компонентов
    component_types = [
        (BuildStep.CPU, 'Процессор', ''),
        (BuildStep.GPU, 'Видеокарта', ''),
        (BuildStep.MOTHERBOARD, 'Мат. плата', ''),
        (BuildStep.RAM, 'ОЗУ', ''),
        (BuildStep.CASE, 'Корпус', ''),
        (BuildStep.PSU, 'БП', ''),
        (BuildStep.COOLER, 'Кулер', ''),
        (BuildStep.STORAGE, 'Накопитель', ''),
    ]
    
    # Показываем по 4 в ряд
    for row_start in range(0, len(component_types), 4):
        row_types = component_types[row_start:row_start + 4]
        cols = st.columns(len(row_types))
        for idx, (step, name, icon) in enumerate(row_types):
            with cols[idx]:
                options = assistant.get_available_options(step.value)
                st.markdown(f'### {name}')
                st.caption(f'Доступно: {len(options)} вариантов')
                if st.button(f'Начать с {name}', key=f'start_{step.value}', use_container_width=True, type='primary'):
                    assistant.start_build_with(step.value)
                    st.session_state.build_started = True
                    st.rerun()
