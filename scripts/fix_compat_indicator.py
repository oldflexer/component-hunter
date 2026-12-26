with open('dashboard/pages/build_assistant.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''        with st.container():
            if has_conflict:
                st.error("⚠️ Конфликт совместимости")
            elif row.get("is_fallback", False):
                st.warning("⚠️ Нет совместимых вариантов — показаны все (есть конфликты)")
            elif has_warning:
                st.warning("⚠️ Есть предупреждения совместимости")
            else:
                st.success("✅ Совместим")

            col1, col2, col3 = st.columns([4, 2, 1])
            with col1:
                st.markdown('**' + product.name + '**')'''

new = '''        # B.2.6: Визуальный индикатор совместимости рядом с компонентом
        if has_conflict:
            indicator = '❌'
        elif row.get("is_fallback", False):
            indicator = '⚠️'
        elif has_warning:
            indicator = '⚠️'
        else:
            indicator = '✅'

        col1, col2, col3 = st.columns([4, 2, 1])
        with col1:
            st.markdown(indicator + ' **' + product.name + '**')'''

if old in content:
    content = content.replace(old, new, 1)
    with open('dashboard/pages/build_assistant.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Done')
else:
    print('Pattern not found')