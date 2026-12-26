# colors.py — Цветовая палитра Component Hunter (DNSight)
# Дизайн-принципы: темная тема по умолчанию, цифровой зеленый акцент,
# минимализм, отказ от эмодзи, современный трендовый интерфейс.

# --- Фоновые цвета ---
COLOR_BACKGROUND = "#0a0a0a"      # Основной фон (самый темный)
COLOR_SURFACE = "#121212"         # Поверхности карточек, панелей
COLOR_SURFACE_ELEVATED = "#1a1a1a" # Возведенные поверхности (с тенью)
COLOR_SURFACE_HOVER = "#222222"   # Наведение на поверхность

# --- Текстовые цвета ---
COLOR_TEXT_PRIMARY = "#e0e0e0"    # Основной текст
COLOR_TEXT_SECONDARY = "#888888"  # Вторичный текст (подсказки, мета-информация)
COLOR_TEXT_DISABLED = "#555555"   # Заблокированный текст

# --- Акцентные цвета ---
COLOR_ACCENT_PRIMARY = "#00d94d"  # Цифровой зеленый — главный акцент (менее едкий)
COLOR_ACCENT_PRIMARY_DIM = "#00a83e" # Приглушенный цифровой зеленый
COLOR_ACCENT_SECONDARY = "#06b6d4"   # Электрический циан (вторичный акцент)
COLOR_ACCENT_SUCCESS = "#10b981"     # Изумрудный (успех, хорошо)
COLOR_ACCENT_WARNING = "#f59e0b"     # Янтарный (предупреждение)
COLOR_ACCENT_ERROR = "#ef4444"       # Красный (ошибка, критическое)

# --- Границы и разделители ---
COLOR_BORDER = "#2a2a2a"          # Обычные границы
COLOR_BORDER_FOCUS = "#00d94d"    # Граница при фокусе (цифровой зеленый)
COLOR_DIVIDER = "#1f1f1f"         # Разделители между секциями

# --- Состояния ---
COLOR_HOVER_OVERLAY = "rgba(255, 255, 255, 0.05)"  # Наложение при наведении
COLOR_ACTIVE_OVERLAY = "rgba(0, 217, 77, 0.1)"      # Наложение при активном состоянии

# --- Тени ---
COLOR_SHADOW = "rgba(0, 0, 0, 0.4)"   # Основная тень
COLOR_SHADOW_LIFT = "rgba(0, 217, 77, 0.15)"  # Тень с оттенком цифрового зеленого

# --- Вспомогательные функции ---

def get_color_hex(color: str) -> str:
    """Возвращает цвет в формате hex для использования в CSS/Streamlit."""
    return color

def get_accent_rgba(color: str = COLOR_ACCENT_PRIMARY, alpha: float = 0.1) -> str:
    """Возвращает акцентный цвет в формате RGBA для наложений."""
    # Преобразуем hex в RGB
    color = color.lstrip("#")
    r = int(color[0:2], 16)
    g = int(color[2:4], 16)
    b = int(color[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha})"