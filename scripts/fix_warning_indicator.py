with open('dashboard/pages/build_assistant.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''        with st.container():
            if has_conflict:
                st.error("⚠️ Конфликт совместимости")
            elif row.get("is_fallback", False):
                st.warning("⚠️ Нет совместимых вариантов — показаны все (есть конфликты)")
            else:
                st.success("✅ Совместим")'''

new = '''        with st.container():
            if has_conflict:
                st.error("⚠️ Конфликт совместимости")
            elif row.get("is_fallback", False):
                st.warning("⚠️ Нет совместимых вариантов — показаны все (есть конфликты)")
            elif has_warning:
                st.warning("⚠️ Есть предупреждения совместимости")
            else:
                st.success("✅ Совместим")'''

if old in content:
    content = content.replace(old, new, 1)
    with open('dashboard/pages/build_assistant.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Done')
else:
    print('Pattern not found')