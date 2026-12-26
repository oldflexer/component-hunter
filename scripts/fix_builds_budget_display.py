with open('dashboard/pages/builds.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''        st.subheader(f"Найдено {len(variants)} вариантов сборки")
        for i, variant in enumerate(variants, 1):
            with st.expander(
                f"Вариант {i} — стоимость {variant['total_price']:,.0f} ₽, "
                f"Benefit {variant['total_benefit']:.2f}, "
                f"остаток бюджета {variant['remaining_budget']:,.0f} ₽"
            ):
                for comp_type, comp in variant["components"].items():
                    price = comp.get("price") or 0
                    benefit = comp.get("benefit", 0) or 0
                    st.write(
                        f"**{comp_type}:** {comp['name']} — {price:,.0f} ₽ "
                        f"(Benefit {benefit:.2f})"
                    )'''

new = '''        st.subheader(f"Найдено {len(variants)} вариантов сборки")
        for i, variant in enumerate(variants, 1):
            with st.expander(
                f"Вариант {i} — стоимость {variant['total_price']:,.0f} ₽, "
                f"Benefit {variant['total_benefit']:.2f}, "
                f"TDP {variant['total_tdp']} Вт, "
                f"реком. БП {variant['recommended_psu_power']} Вт, "
                f"остаток {variant['remaining_budget']:,.0f} ₽"
            ):
                col1, col2 = st.columns(2)
                with col1:
                    st.write("**Комплектующие:**")
                    for comp_type, comp in variant["components"].items():
                        price = comp.get("price") or 0
                        benefit = comp.get("benefit", 0) or 0
                        st.write(
                            f"• **{comp_type}:** {comp['name']} — {price:,.0f} ₽ "
                            f"(Benefit {benefit:.2f})"
                        )
                with col2:
                    st.write("**Итоги сборки:**")
                    st.metric("Суммарная стоимость", f"{variant['total_price']:,.0f} ₽")
                    st.metric("Суммарный TDP", f"{variant['total_tdp']} Вт")
                    st.metric("Реком. мощность БП", f"{variant['recommended_psu_power']} Вт")
                    st.metric("Суммарный Benefit", f"{variant['total_benefit']:.2f}")
                    st.metric("Остаток бюджета", f"{variant['remaining_budget']:,.0f} ₽")

                if st.button(
                    f"🔧 Редактировать в ассистенте",
                    key=f"edit_build_{i}",
                    use_container_width=True,
                ):
                    st.session_state["build_from_budget"] = variant["components"]
                    st.switch_page("pages/build_assistant.py")'''

if old in content:
    content = content.replace(old, new, 1)
    with open('dashboard/pages/builds.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Done')
else:
    print('Pattern not found')
    # Покажем что есть
    import re
    match = re.search(r'st\.subheader\(f"Найдено.*?\)\n', content, re.DOTALL)
    if match:
        print(repr(match.group()[:300]))