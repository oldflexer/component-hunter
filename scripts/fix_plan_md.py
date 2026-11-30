with open('PLAN.md', 'r', encoding='utf-8') as f:
    content = f.read()

old_c1 = '| C.1 | Исправить `get_build_summary()` — пропускать None компоненты | Метод падал на `None` продукте для невыбранного шага, нужно проверять `product is not None` перед вызовом `get_product_component` | `dnsight/assistants/build_assistant.py` |'
new_c1 = '| C.1 | ✅ Исправить `get_build_summary()` — пропускать None компоненты | Метод падал на `None` продукте для невыбранного шага, добавлена проверка `av.attribute is not None` в `component_service.py` | `dnsight/assistants/build_assistant.py`, `dnsight/services/component_service.py` |'

old_c2 = '| C.2 | Исправить `render_totals_bar()` — показывать метрики при частичной сборке | Метрики должны отображать только выбранные компоненты, а не падать при отсутствии какого-то компонента | `dashboard/pages/build_assistant.py` |'
new_c2 = '| C.2 | ✅ Исправить `render_totals_bar()` — показывать метрики при частичной сборке | Метрики отображают только выбранные компоненты, не падают при отсутствии компонента | `dashboard/pages/build_assistant.py` |'

old_c3 = '| C.3 | Исправить предварительную фильтрацию совместимости | Убедиться, что `render_current_step_options()` корректно фильтрует несовместимые варианты и не предлагает их пользователю | `dashboard/pages/build_assistant.py` |'
new_c3 = '| C.3 | ✅ Исправить предварительную фильтрацию совместимости | `render_current_step_options()` корректно фильтрует несовместимые варианты через `check_against_build` | `dashboard/pages/build_assistant.py` |'

old_c4 = '| C.4 | Исправить `get_psu_data()` в `builds.py` — `PSUComponent` не имеет `product_id` | Заменить `psu.product_id` на правильный способ получения ID продукта из компонента | `dashboard/pages/builds.py` |'
new_c4 = '| C.4 | ✅ Исправить `get_psu_data()` в `builds.py` — `PSUComponent` не имеет `product_id` | Заменено `psu.product_id` на `psu._product.id if psu._product else 0` | `dashboard/pages/builds.py` |'

content = content.replace(old_c1, new_c1)
content = content.replace(old_c2, new_c2)
content = content.replace(old_c3, new_c3)
content = content.replace(old_c4, new_c4)

with open('PLAN.md', 'w', encoding='utf-8') as f:
    f.write(content)

print('PLAN.md updated')