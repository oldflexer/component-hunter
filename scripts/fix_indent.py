with open('dashboard/pages/build_assistant.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''        col1, col2, col3 = st.columns([4, 2, 1])
        with col1:
            st.markdown(indicator + ' **' + product.name + '**')
            st.caption(spec_str)
        with col2:
                st.markdown('**' + format_price(price) + '**')
                st.caption('Benefit: ' + f"{benefit:.4f}" + optimal_str + combined_str)
            with col3:
                if st.button('Выбрать', key='select_' + str(product.id), type='primary', use_container_width=True):
                    assistant.select_component(current_step.value, product.id)
                    st.rerun()'''

new = '''        col1, col2, col3 = st.columns([4, 2, 1])
        with col1:
            st.markdown(indicator + ' **' + product.name + '**')
            st.caption(spec_str)
        with col2:
            st.markdown('**' + format_price(price) + '**')
            st.caption('Benefit: ' + f"{benefit:.4f}" + optimal_str + combined_str)
        with col3:
            if st.button('Выбрать', key='select_' + str(product.id), type='primary', use_container_width=True):
                assistant.select_component(current_step.value, product.id)
                st.rerun()'''

if old in content:
    content = content.replace(old, new, 1)
    with open('dashboard/pages/build_assistant.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Done')
else:
    print('Pattern not found')