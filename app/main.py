"""Точка входа FastAPI приложения Component Hunter."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from dnsight.core.database import init_db

app = FastAPI(
    title="Component Hunter API",
    description="API для подбора комплектующих ПК (DNSight)",
    version="1.0.0",
)

# CORS для фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене ограничить конкретными доменами
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Инициализация БД при старте
@app.on_event("startup")
def on_startup():
    init_db()

# Подключение роутеров
from app.api import components, builds, assistant, parsing, tables, change_log, settings, queries

app.include_router(components.router, prefix="/api/components", tags=["components"])
app.include_router(builds.router, prefix="/api/builds", tags=["builds"])
app.include_router(assistant.router, prefix="/api/assistant", tags=["assistant"])
app.include_router(parsing.router, prefix="/api/parsing", tags=["parsing"])
app.include_router(tables.router, prefix="/api/tables", tags=["tables"])
app.include_router(change_log.router, prefix="/api/change-log", tags=["change-log"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])
app.include_router(queries.router, prefix="/api/queries", tags=["queries"])


@app.get("/health")
def health():
    """Проверка работоспособности API."""
    return {"status": "ok"}


@app.get("/favicon.ico")
def favicon():
    from fastapi.responses import FileResponse
    return FileResponse("frontend/favicon.ico")


@app.get("/")
def root():
    """Корневой endpoint — информация о API."""
    return {"message": "Component Hunter API", "docs": "/docs", "frontend": "/"}


# Обслуживание статики фронтенда (должно быть ПОСЛЕ всех маршрутов API)
app.mount("/css", StaticFiles(directory="frontend/css"), name="frontend_css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="frontend_js")
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")