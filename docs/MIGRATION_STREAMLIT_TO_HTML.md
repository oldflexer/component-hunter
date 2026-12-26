# Миграция с Streamlit на FastAPI + HTML/JS

## Обзор

Документ описывает процесс миграции пользовательского интерфейса проекта DNSight / Component Hunter со Streamlit на стек FastAPI (бэкенд) + чистый HTML/JS (фронтенд). Миграция выполнена полностью: Streamlit удалён, все 16 страниц перенесены на HTML/JS.

## Исходное состояние (Streamlit)

| Параметр | Значение |
|----------|----------|
| Точка входа | `app.py` (Streamlit) |
| Страницы | `dashboard/pages/` — 14 страниц |
| Стейт ассистента | localStorage + БД (`assistant_states`) |
| Стиль | Streamlit тема по умолчанию |
| Зависимости | streamlit, pandas |

## Конечное состояние (FastAPI + HTML/JS)

| Параметр | Значение |
|----------|----------|
| Точка входа | `uvicorn app.main:app` (FastAPI) |
| Страницы | `frontend/js/pages/` — 16 страниц |
| Стейт ассистента | localStorage + БД (`assistant_states`) |
| Стиль | Кастомная тёмная тема (CSS) |
| Зависимости | FastAPI, Uvicorn, Vanilla JS |

## Соответствие страниц

| # | Streamlit страница | HTML/JS эквивалент | Статус |
|---|-------------------|-------------------|--------|
| 1 | Сводка | `frontend/js/pages/summary.js` | ✅ Перенесён |
| 2 | Таблицы БД | `frontend/js/pages/tables.js` | ✅ Перенесён |
| 3 | Диагностика | `frontend/js/pages/diagnostics.js` | ✅ Перенесён |
| 4 | Формы | `frontend/js/pages/forms.js` | ✅ Перенесён |
| 5 | Графики | `frontend/js/pages/graphs.js` | ✅ Перенесён |
| 6 | Аналитика | `frontend/js/pages/analytics.js` | ✅ Перенесён |
| 7 | Запросы | `frontend/js/pages/queries.js` | ✅ Перенесён |
| 8 | Подбор компонентов | `frontend/js/pages/components.js` | ✅ Перенесён |
| 9 | Тепловые карты | `frontend/js/pages/heatmaps.js` | ✅ Перенесён |
| 10 | ПК-подбор | `frontend/js/pages/builds.js` | ✅ Перенесён |
| 11 | Ассистент сборки | `frontend/js/pages/assistant.js` | ✅ Перенесён |
| 12 | Настройки | `frontend/js/pages/settings.js` | ✅ Перенесён |
| 13 | Статус товаров | `frontend/js/pages/product_status.js` | ✅ Перенесён |
| 14 | История изменений | `frontend/js/pages/changelog.js` | ✅ Перенесён |
| 15 | (новая) Сборки | `frontend/js/pages/builds.js` | ✅ Добавлена |
| 16 | (новая) Аналитика с графиками | `frontend/js/pages/analytics.js` | ✅ Добавлена |

## Основные изменения

### 1. Удаление Streamlit
- Удалён `app.py` (точка входа Streamlit)
- Удалена директория `dashboard/` (все Streamlit страницы)
- Убрана зависимость `streamlit` из `requirements.txt`

### 2. FastAPI бэкенд
- `app/main.py` — точка входа FastAPI с lifespan (инициализация БД)
- 14 API роутеров в `app/api/`
- Статические файлы обслуживаются из `frontend/`
- Celery задачи для фонового парсинга (опционально, с Redis)

### 3. HTML/JS фронтенд
- `frontend/index.html` — единственная точка входа с подключением всех страниц
- `frontend/js/app.js` — роутер, навигация, общие утилиты
- `frontend/js/api.js` — API клиент с ретраями и таймаутами
- `frontend/js/pages/` — 16 страниц, каждая экспортирует объект `render(container, api)`
- `frontend/css/style.css` — кастомная тёмная тема с акцентом #00D26A

### 4. Состояние ассистента
- Хранится в БД (таблица `assistant_states`)
- Дублируется в localStorage для быстрого доступа на фронтенде
- Синхронизация через API эндпоинты `/api/assistant/*`

### 5. Docker и CI/CD
- `Dockerfile` — бэкенд (multi-stage)
- `frontend/Dockerfile` — фронтенд (Nginx для статики)
- `docker-compose.yml` — бэкенд + фронтенд + Redis
- GitHub Actions CI/CD (тесты, линтинг, сборка)

## Отличия от Streamlit

| Аспект | Streamlit | FastAPI + HTML/JS |
|--------|-----------|-------------------|
| Рендеринг | Серверный (Python) | Клиентский (JS) |
| Навигация | Мультистраничное приложение | SPA с динамической подгрузкой |
| Стейт | Session state Streamlit | localStorage + БД |
| Стиль | Встроенная тема Streamlit | Кастомная CSS (тёмная тема) |
| Производительность | Перезагрузка страницы при навигации | Мгновенная навигация без перезагрузки |
| Размер бандла | Зависит от Streamlit | ~50KB JS + CSS |

## Статус миграции

- ✅ Все 16 страниц перенесены
- ✅ Streamlit полностью удалён
- ✅ API эндпоинты покрывают всю функциональность
- ✅ Docker и CI/CD настроены
- ✅ Тесты проходят (~955 автотестов)
- ⏳ E2E тесты (Playwright) — в бэклоге
- ⏳ Тесты на утечки памяти — в бэклоге

## Запуск после миграции

```bash
# Локально
uvicorn app.main:app --reload

# Через Docker
docker-compose up --build

# Фронтенд доступен по http://localhost:8000/frontend/
# API по http://localhost:8000/api
# Swagger UI по http://localhost:8000/docs
```