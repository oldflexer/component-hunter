with open('dashboard/pages/builds.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Добавить параметр optimization_criterion в вызов select_builds_by_budget
content = content.replace(
    '''        variants = select_builds_by_budget(
            cpu_data, gpu_data, mb_data, ram_data, case_data, cooler_data, psu_data, storage_data,
            budget, num_variants,
        )''',
    '''        variants = select_builds_by_budget(
            cpu_data, gpu_data, mb_data, ram_data, case_data, cooler_data, psu_data, storage_data,
            budget, num_variants, optimization_criterion=optimization_criterion,
        )'''
)

# 2. Добавить выбор критерия в UI (после num_variants)
content = content.replace(
    '''    with col2:
        num_variants = st.number_input(
            "Количество вариантов",
            min_value=1,
            max_value=10,
            value=3,
            step=1,
            key="num_variants",
        )''',
    '''    with col2:
        num_variants = st.number_input(
            "Количество вариантов",
            min_value=1,
            max_value=10,
            value=3,
            step=1,
            key="num_variants",
        )
        optimization_criterion = st.selectbox(
            "Критерий подбора",
            options=["benefit", "performance", "balanced"],
            format_func=lambda x: {"benefit": "Выгода (Benefit)", "performance": "Производительность", "balanced": "Сбалансировано"}[x],
            key="optimization_criterion",
        )'''
)

with open('dashboard/pages/builds.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')