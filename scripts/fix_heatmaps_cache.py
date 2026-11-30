with open('dashboard/pages/heatmaps.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Добавить HEATMAP_CACHE_TTL после импортов
content = content.replace(
    'from dnsight.config.settings import GPU_TARGET_MULTIPLIER, CACHE_TTL, PHASE_TDP_RATIO, TDP_PHASE_RATIO\n',
    'from dnsight.config.settings import GPU_TARGET_MULTIPLIER, CACHE_TTL, PHASE_TDP_RATIO, TDP_PHASE_RATIO\n\n\n# TTL для тепловых карт — 24 часа (данные меняются редко, только при парсинге)\nHEATMAP_CACHE_TTL = 86400\n'
)

# 2. Добавить @st.cache_data на get_cpu_components
content = content.replace(
    'def get_cpu_components(db: Session):\n    service = ComponentService(db)\n    cpus = service.get_cpu_components()\n    cpus.sort(key=lambda cpu: cpu.get_score() if cpu.get_score() is not None else 0, reverse=True)\n    return cpus',
    '@st.cache_data(ttl=HEATMAP_CACHE_TTL, hash_funcs={Session: lambda _: None})\ndef get_cpu_components(db: Session):\n    service = ComponentService(db)\n    cpus = service.get_cpu_components()\n    cpus.sort(key=lambda cpu: cpu.get_score() if cpu.get_score() is not None else 0, reverse=True)\n    return cpus'
)

# 3. Добавить @st.cache_data на get_gpu_components
content = content.replace(
    'def get_gpu_components(db: Session):\n    service = ComponentService(db)\n    gpus = service.get_gpu_components()\n    gpus.sort(key=lambda gpu: gpu.get_score() if gpu.get_score() is not None else 0, reverse=True)\n    return gpus',
    '@st.cache_data(ttl=HEATMAP_CACHE_TTL, hash_funcs={Session: lambda _: None})\ndef get_gpu_components(db: Session):\n    service = ComponentService(db)\n    gpus = service.get_gpu_components()\n    gpus.sort(key=lambda gpu: gpu.get_score() if gpu.get_score() is not None else 0, reverse=True)\n    return gpus'
)

# 4. Добавить @st.cache_data на get_mb_components
content = content.replace(
    'def get_mb_components(db: Session):\n    service = ComponentService(db)\n    return service.get_mb_components()',
    '@st.cache_data(ttl=HEATMAP_CACHE_TTL, hash_funcs={Session: lambda _: None})\ndef get_mb_components(db: Session):\n    service = ComponentService(db)\n    return service.get_mb_components()'
)

# 5. Изменить TTL для compute_heatmap_* функций с CACHE_TTL на HEATMAP_CACHE_TTL
content = content.replace(
    '@st.cache_data(ttl=CACHE_TTL, hash_funcs={Session: lambda _: None})',
    '@st.cache_data(ttl=HEATMAP_CACHE_TTL, hash_funcs={Session: lambda _: None})'
)

with open('dashboard/pages/heatmaps.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')