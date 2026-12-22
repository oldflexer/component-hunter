"""Точка входа FastAPI приложения Component Hunter."""

from contextlib import asynccontextmanager
from pathlib import Path
import time

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from dnsight.core.database import init_db
from dnsight.core.logging import get_logger
from app.api.diagnostics import metrics_collector

# Импорт Celery для регистрации задач и настройки воркера
from app.celery import celery_app  # noqa: F401

logger = get_logger("api_errors", "logs/api_errors.log", mode="a")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация БД при старте приложения."""
    init_db()
    yield


app = FastAPI(
    title="Component Hunter API",
    description="API для подбора комплектующих ПК (DNSight)",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS для фронтенда — origins из переменной окружения, по умолчанию только localhost
import os

_allowed_origins = os.environ.get(
    "ALLOWED_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000"
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _allowed_origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Логирование всех HTTP запросов с временем выполнения."""
    start_time = time.time()
    response: Response = await call_next(request)
    process_time = time.time() - start_time
    access_logger = get_logger("api_access", "logs/api_access.log", mode="a")
    access_logger.info(
        f"{request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s"
    )
    metrics_collector.record_request(
        request.method, request.url.path, response.status_code, process_time * 1000
    )
    return response

# Подключение роутеров
from app.api import components, builds, assistant, parsing, tables, change_log, settings, queries, heatmaps, diagnostics, forms, graphs, analytics, product_status, selection

app.include_router(components.router, prefix="/api/components", tags=["components"])
app.include_router(builds.router, prefix="/api/builds", tags=["builds"])
app.include_router(assistant.router, prefix="/api/assistant", tags=["assistant"])
app.include_router(parsing.router, prefix="/api/parsing", tags=["parsing"])
app.include_router(tables.router, prefix="/api/tables", tags=["tables"])
app.include_router(change_log.router, prefix="/api/change-log", tags=["change-log"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])
app.include_router(queries.router, prefix="/api/queries", tags=["queries"])
app.include_router(heatmaps.router, prefix="/api/heatmaps", tags=["heatmaps"])
app.include_router(diagnostics.router, prefix="/api/diagnostics", tags=["diagnostics"])
app.include_router(forms.router, prefix="/api/forms", tags=["forms"])
app.include_router(graphs.router, prefix="/api/graphs", tags=["graphs"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"])
app.include_router(product_status.router, prefix="/api/product-status", tags=["product-status"])
app.include_router(selection.router, prefix="/api/selection", tags=["selection"])


@app.get("/health")
def health():
    """Проверка работоспособности API."""
    return {"status": "ok"}


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Глобальный обработчик исключений — возвращает JSON вместо HTML.

    Не раскрывает внутренние детали исключения клиенту.
    """
    logger.exception("Необработанное исключение")
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера"},
    )


@app.get("/favicon.ico")
def favicon():
    from fastapi.responses import FileResponse

    return FileResponse("frontend/favicon.ico")


# Обслуживание статики фронтенда (должно быть ПОСЛЕ всех маршрутов API)
app.mount("/css", StaticFiles(directory="frontend/css"), name="frontend_css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="frontend_js")
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
